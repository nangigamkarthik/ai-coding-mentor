"""Review a GitHub Actions pull request using the job's short-lived token."""

import json
import os
from pathlib import Path

import httpx

from apps.api.app.github.webhook import ReviewTarget, review_pull_request


def main() -> None:
    payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    run = payload["workflow_run"]
    repository = payload["repository"]
    with httpx.Client(
        base_url="https://api.github.com",
        headers={"Authorization": "Bearer " + os.environ["REVIEW_TOKEN"]},
        timeout=20,
    ) as client:
        path = f"/repos/{repository['full_name']}/commits/{run['head_sha']}/pulls"
        response = client.get(path)
        response.raise_for_status()
        for pull in response.json():
            if (
                pull["state"] == "open"
                and pull["head"]["sha"] == run["head_sha"]
                and pull["base"]["ref"] == repository["default_branch"]
                and pull["base"]["repo"]["id"] == repository["id"]
            ):
                event = ReviewTarget.model_validate({
                    "number": pull["number"], "repository": repository, "pull_request": pull
                })
                review_pull_request(client, event)


if __name__ == "__main__":
    main()
