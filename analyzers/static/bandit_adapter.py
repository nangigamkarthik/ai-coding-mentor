import json
import os
import subprocess
import sys
import tempfile
from typing import List
from analyzers.schemas import StaticFinding


class BanditAdapter:
    """Deterministic adapter wrapping Bandit security scanner JSON output."""

    def __init__(self, timeout_seconds: int = 20) -> None:
        self.timeout_seconds = timeout_seconds

    def analyze(self, source_code: str, file_path: str = "main.py") -> List[StaticFinding]:
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".py",
                encoding="utf-8",
                delete=False,
            ) as tmp:
                tmp.write(source_code)
                tmp_path = tmp.name

            cmd = [
                sys.executable,
                "-m",
                "bandit",
                "-f",
                "json",
                "-q",
                tmp_path,
            ]
            result = subprocess.run(
                cmd,
                text=True,
                capture_output=True,
                timeout=self.timeout_seconds,
                check=False,
            )

            # Bandit exits 0 (no issues), 1 (issues found), >1 (error)
            if result.returncode not in (0, 1):
                raise RuntimeError(f"Bandit failed (exit {result.returncode}): {result.stderr.strip()}")

            raw_output = result.stdout.strip()
            if not raw_output:
                return []

            data = json.loads(raw_output)
            findings: List[StaticFinding] = []
            for issue in data.get("results", []):
                test_id = issue.get("test_id", "B000")
                line_num = max(1, int(issue.get("line_number", 1)))
                findings.append(
                    StaticFinding(
                        source="bandit",
                        rule_id=f"Bandit:{test_id}",
                        severity=str(issue.get("issue_severity", "MEDIUM")).upper(),
                        confidence=str(issue.get("issue_confidence", "MEDIUM")).upper(),
                        message=issue.get("issue_text", "Security issue detected"),
                        file_path=file_path,
                        line_start=line_num,
                        line_end=line_num,
                        code_snippet=str(issue.get("code", "")).strip(),
                    )
                )
            return findings
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
