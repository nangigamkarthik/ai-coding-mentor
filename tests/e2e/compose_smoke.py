"""Exercise the deployed API through the Next.js proxy and the PostgreSQL worker."""

import json
import os
import secrets
import time
import urllib.request
from uuid import uuid4

BASE = os.getenv("CODEMENTOR_TEST_URL", "http://localhost:3000") + "/api/v1"


def request(path, *, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    payload = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE + path, data=payload, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)


def main():
    email = f"smoke-{uuid4().hex}@example.com"
    credentials = {"email": email, "password": secrets.token_urlsafe(24)}
    request("/auth/register", data={**credentials, "display_name": "Smoke test"})
    token = request("/auth/login", data=credentials)["access_token"]
    project = request("/projects", token=token, data={"name": "Smoke project"})
    result = request(
        "/reviews",
        token=token,
        data={
            "source_code": "import math\nprint(1)\n",
            "project_id": project["id"],
            "file_path": "sample.py",
        },
    )
    path = "/reviews/" + result["id"]
    for _ in range(90):
        status = request(path + "/status", token=token)["status"]
        if status in ("COMPLETED", "FAILED", "PARTIAL"):
            break
        time.sleep(1)
    assert status == "COMPLETED", status
    findings = request(path + "/findings", token=token)["findings"]
    finding = next(item for item in findings if item["source_rule"] == "Ruff:F401")
    hint = request(f"/mentor/{result['id']}/{finding['id']}?hint_level=2", token=token)
    assert hint["hint"] and hint["level"] == 2
    assert request("/mentor/progress", token=token)[finding["learning_concept"]] >= 1
    print("Verified registration, project, worker, findings, mentor, and learning progress.")


if __name__ == "__main__":
    main()
