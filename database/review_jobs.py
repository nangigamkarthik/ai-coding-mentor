from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ai.graph.state import ReviewState
from apps.api.app.schemas.reviews import (
    FindingSchema,
    ReviewResponse,
    ReviewStatus,
    VerificationStatus,
)
from database.models import AgentRun, Finding, LearningProgress, Review, User
from database.runtime import session_factory

ACTIVE_STATUSES = (
    "PARSING",
    "STATIC_ANALYSIS",
    "ROUTING",
    "RUNNING_AGENTS",
    "AGGREGATING",
    "VERIFYING",
)


def review_response(row: Review) -> ReviewResponse:
    scores = {
        name: getattr(row, f"score_{name}")
        for name in ("correctness", "security", "maintainability", "testing")
        if getattr(row, f"score_{name}") is not None
    }
    return ReviewResponse(
        id=row.id,
        project_id=row.project_id,
        status=row.status,
        language=row.language,
        overall_score=row.overall_score,
        scores=scores or None,
        findings_count=sum(finding.verification_status != "REJECTED" for finding in row.findings),
        created_at=row.created_at,
        completed_at=row.completed_at,
        **(row.diagnostics or {}),
    )


def owned_reviews(user_id: str):
    return select(Review).where(Review.user_id == user_id).options(selectinload(Review.findings))


def public_findings(row: Review) -> list[FindingSchema]:
    findings = []
    for item in sorted(row.findings, key=lambda finding: (finding.line_start, finding.title)):
        if item.verification_status != "REJECTED":
            values = {
                name: getattr(item, name) for name in FindingSchema.model_fields if name != "file"
            }
            findings.append(FindingSchema(file=item.file_path, **values))
    return findings


def claim_job() -> tuple[str, datetime, str, str] | None:
    now = datetime.now(timezone.utc)
    expired = now - timedelta(minutes=20)
    with session_factory().begin() as session:
        row = session.scalar(
            select(Review)
            .where(
                or_(
                    Review.status == ReviewStatus.QUEUED.value,
                    Review.status.in_(ACTIVE_STATUSES) & (Review.started_at < expired),
                )
            )
            .order_by(Review.created_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if row is None:
            return None
        if row.submission is None:
            row.status = ReviewStatus.FAILED.value
            row.completed_at = now
            return None
        row.status = ReviewStatus.STATIC_ANALYSIS.value
        row.started_at = now
        return row.id, now, row.submission.source_code, row.submission.file_path


def update_job(
    review_id: str, attempt: datetime, *, status: ReviewStatus, result: ReviewState | None = None
) -> None:
    with session_factory().begin() as session:
        row = session.scalar(
            select(Review)
            .where(
                Review.id == review_id,
                Review.started_at == attempt,
                Review.status.in_(ACTIVE_STATUSES),
            )
            .with_for_update()
        )
        if row is None:
            return
        row.status = status.value
        if result is None and status != ReviewStatus.FAILED:
            return
        row.completed_at = datetime.now(timezone.utc)
        if result is None:
            return
        row.overall_score = result.get("overall_score")
        row.diagnostics = {
            "conflicts": result.get("conflicts", []),
            "specialist_status": {
                agent["name"]: agent["status"] for agent in result.get("agent_results", [])
            },
        }
        for name, value in result.get("scores", {}).items():
            setattr(row, f"score_{name}", value)
        for finding in result.get("findings", []):
            data = finding.model_dump(mode="json", exclude={"file"})
            for name, limit in (("title", 255), ("source_rule", 100), ("learning_concept", 255)):
                data[name] = data[name][:limit]
            session.add(Finding(review_id=row.id, file_path=finding.file, **data))
        for agent in result.get("agent_results", []):
            session.add(
                AgentRun(
                    review_id=row.id,
                    agent_type=agent["name"],
                    status=agent["status"],
                    latency_ms=agent["latency_ms"],
                    model=agent["model"],
                )
            )
        if row.user_id:
            concepts = {
                finding.learning_concept[:255]
                for finding in result.get("findings", [])
                if finding.verification_status == VerificationStatus.CONFIRMED
            }
            record_learning_progress(session, row.user_id, concepts, row.completed_at)


def record_learning_progress(
    session: Session, user_id: str, concepts: set[str], now: datetime
) -> None:
    if not concepts or not session.get(User, user_id, with_for_update=True):
        return
    existing = {
        entry.concept: entry
        for entry in session.scalars(
            select(LearningProgress).where(
                LearningProgress.user_id == user_id,
                LearningProgress.concept.in_(concepts),
            )
        )
    }
    for concept in concepts:
        if entry := existing.get(concept):
            entry.review_count += 1
            entry.last_reviewed_at = now
        else:
            session.add(LearningProgress(user_id=user_id, concept=concept, last_reviewed_at=now))
