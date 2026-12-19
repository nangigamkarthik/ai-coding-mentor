"""Review a GitHub Actions pull request using the job's short-lived token."""

import json
import os
from pathlib import Path

import httpx

from apps.api.app.github.webhook import ReviewTarget, review_pull_request


def main() -> None:
    payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    event = ReviewTarget.model_validate(payload)
    with httpx.Client(
        base_url="https://api.github.com",
        headers={"Authorization": "Bearer " + os.environ["REVIEW_TOKEN"]},
        timeout=20,
    ) as client:
        review_pull_request(client, event)


if __name__ == "__main__":
    main()
