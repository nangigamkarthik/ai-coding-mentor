import base64
import hashlib
import hmac
import json
import logging
import re
import time
from datetime import datetime, timedelta, timezone

import httpx
import jwt
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from apps.api.app.core.config import get_settings
from apps.api.app.schemas.reviews import VerificationStatus
from apps.api.app.services.review_runner import run_review
from database.models import GitHubReviewJob
from database.runtime import session_factory

router = APIRouter(prefix="/github", tags=["GitHub"])
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
LOGGER = logging.getLogger(__name__)


class Repository(BaseModel):
    id: int = Field(gt=0)
    full_name: str = Field(pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class Installation(BaseModel):
    id: int = Field(gt=0)


class Head(BaseModel):
    sha: str = Field(pattern="^[a-f0-9]{40}$")


class PullRequest(BaseModel):
    head: Head


class ReviewTarget(BaseModel):
    number: int = Field(gt=0)
    repository: Repository
    pull_request: PullRequest


class PullEvent(ReviewTarget):
    installation: Installation


def added_lines(patch: str) -> set[int]:
    added = set()
    line = None
    for entry in patch.splitlines():
        if match := HUNK.match(entry):
            line = int(match.group(1))
        elif line is not None and entry.startswith("+"):
            added.add(line)
            line += 1
        elif line is not None and entry.startswith(" "):
            line += 1
    return added


def pages(client: httpx.Client, path: str):
    for page in range(1, 31):
        result = client.get(path, params={"per_page": 100, "page": page})
        result.raise_for_status()
        items = result.json()
        yield from items
        if len(items) < 100:
            break


def review_pull_request(client: httpx.Client, event: ReviewTarget) -> None:
    repo = "/repos/" + event.repository.full_name
    pull = f"{repo}/pulls/{event.number}"
    head = event.pull_request.head.sha
    marker = f"<!-- codementor-review:{head} -->"
    if any(
        marker in (r.get("body") or "") and r.get("user", {}).get("type") == "Bot"
        for r in pages(client, pull + "/reviews")
    ):
        return
    comments = []
    scanned = 0
    for item in pages(client, pull + "/files"):
        path = item["filename"]
        if item["status"] == "removed" or not path.endswith(".py") or not item.get("patch"):
            continue
        lines = added_lines(item["patch"])
        if not lines or not re.fullmatch(r"[0-9a-f]{40}", item["sha"]):
            continue
        maximum = get_settings().MAX_CODE_SIZE_BYTES
        raw = bytearray()
        with client.stream("GET", f"{repo}/git/blobs/{item['sha']}") as response:
            response.raise_for_status()
            for chunk in response.iter_bytes(8192):
                raw.extend(chunk)
                if len(raw) > maximum * 2 + 2048:
                    break
        if len(raw) > maximum * 2 + 2048:
            continue
        blob = json.loads(raw)
        if blob.get("encoding") != "base64" or blob["size"] > maximum:
            continue
        try:
            source = base64.b64decode(blob["content"]).decode("utf-8")
        except (ValueError, UnicodeError):
            continue
        state = run_review(source, path)
        scanned += 1
        for finding in state.get("findings", []):
            if (
                finding.verification_status == VerificationStatus.CONFIRMED
                and finding.line_start in lines
            ):
                comments.append(
                    {
                        "path": path,
                        "line": finding.line_start,
                        "side": "RIGHT",
                        "body": f"{finding.source_rule} · {finding.severity.value}\n\n{finding.title}\n\n{finding.recommendation}",
                    }
                )
                if len(comments) == 30:
                    break
        if len(comments) == 30 or scanned >= 30:
            break
    if not comments:
        return
    current = client.get(pull)
    current.raise_for_status()
    if current.json()["head"]["sha"] != head:
        return
    client.post(
        pull + "/reviews",
        json={
            "commit_id": head,
            "event": "COMMENT",
            "comments": comments,
            "body": f"CodeMentor reviewed {scanned} Python files. {len(comments)} verified findings on added lines.\n\n{marker}",
        },
    ).raise_for_status()


def handle_event(event: PullEvent) -> None:
    settings = get_settings()
    now = int(time.time())
    app_jwt = jwt.encode(
        {"iat": now - 60, "exp": now + 480, "iss": settings.GITHUB_APP_ID},
        settings.GITHUB_PRIVATE_KEY.replace("\\n", "\n"),
        algorithm="RS256",
    )
    with httpx.Client(
        base_url="https://api.github.com",
        timeout=20,
        headers={
            "Authorization": "Bearer " + app_jwt,
            "Accept": "application/vnd.github+json",
        },
    ) as client:
        result = client.post(
            f"/app/installations/{event.installation.id}/access_tokens",
            json={
                "repository_ids": [event.repository.id],
                "permissions": {"contents": "read", "pull_requests": "write"},
            },
        )
        result.raise_for_status()
        client.headers["Authorization"] = "Bearer " + result.json()["token"]
        review_pull_request(client, event)


def enqueue_event(event: PullEvent) -> None:
    key = f"{event.repository.id}:{event.number}:{event.pull_request.head.sha}"
    try:
        with session_factory().begin() as session:
            session.add(
                GitHubReviewJob(
                    id=key, payload=event.model_dump(), available_at=datetime.now(timezone.utc)
                )
            )
    except IntegrityError:
        with session_factory()() as session:
            if session.get(GitHubReviewJob, key) is None:
                raise


def process_github_job() -> bool:
    now = datetime.now(timezone.utc)
    with session_factory().begin() as session:
        job = session.scalar(
            select(GitHubReviewJob)
            .where(
                GitHubReviewJob.status.in_(("QUEUED", "RUNNING")),
                GitHubReviewJob.available_at <= now,
            )
            .order_by(GitHubReviewJob.available_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if job is None:
            return False
        job.attempts += 1
        job.status = "RUNNING"
        job.available_at = now + timedelta(hours=2)
        key, attempt, event = job.id, job.attempts, PullEvent.model_validate(job.payload)
    try:
        handle_event(event)
        status = "COMPLETED"
    except Exception as error:
        LOGGER.warning("PR review attempt %s failed (%s)", attempt, type(error).__name__)
        status = "FAILED" if attempt >= 3 else "QUEUED"
    with session_factory().begin() as session:
        job = session.get(GitHubReviewJob, key, with_for_update=True)
        if job and job.attempts == attempt:
            job.status = status
            job.available_at = datetime.now(timezone.utc) + timedelta(minutes=attempt)
    return True


@router.post("/webhook", status_code=202)
async def webhook(request: Request, tasks: BackgroundTasks):
    settings = get_settings()
    if not all(
        (settings.GITHUB_APP_ID, settings.GITHUB_PRIVATE_KEY, settings.GITHUB_WEBHOOK_SECRET)
    ):
        raise HTTPException(503, "GitHub App is not configured.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 2_000_000:
            raise HTTPException(413, "Webhook body exceeds the size limit.")
        body.extend(chunk)
    expected = (
        "sha256="
        + hmac.new(settings.GITHUB_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    )
    if not hmac.compare_digest(
        expected.encode(), request.headers.get("X-Hub-Signature-256", "").encode()
    ):
        raise HTTPException(401, "Invalid webhook signature.")
    if request.headers.get("X-GitHub-Event") != "pull_request":
        return {"status": "ignored"}
    try:
        payload = json.loads(body)
        if not isinstance(payload, dict):
            raise ValueError()
        if payload.get("action") not in ("opened", "reopened", "synchronize"):
            return {"status": "ignored"}
        event = PullEvent.model_validate(payload)
    except (ValueError, ValidationError) as error:
        raise HTTPException(422, "Invalid pull request payload.") from error
    if settings.PERSISTENCE_ENABLED:
        await run_in_threadpool(enqueue_event, event)
    else:
        tasks.add_task(handle_event, event)
    return {"status": "accepted"}
