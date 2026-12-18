"""Deploy a prepared release on the SSM-managed Ubuntu host."""
import json
import os
import re
import subprocess
import sys

def main(secret_arn: str, hostname: str) -> None:
    raw = subprocess.check_output(["/snap/bin/aws", "secretsmanager", "get-secret-value",
                                   "--secret-id", secret_arn, "--query", "SecretString", "--output", "text"])
    config = json.loads(raw)
    allowed = {"SECRET_KEY", "POSTGRES_PASSWORD", "AI_PROVIDER", "GEMINI_API_KEY", "OPENAI_API_KEY", "REVIEW_MODEL",
               "GITHUB_APP_ID", "GITHUB_PRIVATE_KEY", "GITHUB_WEBHOOK_SECRET"}
    if len(config.get("SECRET_KEY", "")) < 32 or not re.fullmatch(r"[A-Za-z0-9_-]{24,}", config.get("POSTGRES_PASSWORD", "")):
        raise SystemExit("Provide a strong SECRET_KEY and a URL-safe database password.")
    env = {**os.environ, **{key: value for key, value in config.items() if key in allowed},
           "SITE_DOMAIN": hostname, "ENVIRONMENT": "production"}
    args = ["docker", "compose", "-p", "codementor", "-f", "docker-compose.yml", "-f", "infrastructure/docker/production.yml"]
    subprocess.run([*args, "build"], env=env, check=True)
    subprocess.run([*args, "up", "-d", "--wait", "--wait-timeout", "240"], env=env, check=True)

if __name__ == "__main__":
    main(*sys.argv[1:])
