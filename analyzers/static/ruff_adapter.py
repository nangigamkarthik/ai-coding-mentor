import json
import subprocess
import sys
from typing import List
from analyzers.schemas import StaticFinding


def _map_ruff_severity(code: str) -> str:
    if code.startswith("S"):
        return "HIGH"
    if code.startswith(("E9", "F")):
        return "MEDIUM"
    if code.startswith(("B", "C90")):
        return "MEDIUM"
    return "LOW"


class RuffAdapter:
    """Deterministic adapter wrapping Ruff CLI JSON output."""

    def __init__(self, timeout_seconds: int = 15) -> None:
        self.timeout_seconds = timeout_seconds

    def analyze(self, source_code: str, file_path: str = "main.py") -> List[StaticFinding]:
        cmd = [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--output-format",
            "json",
            "--select",
            "E,W,F,B,S,C90",
            "--stdin-filename",
            file_path,
            "-",
        ]
        result = subprocess.run(
            cmd,
            input=source_code,
            text=True,
            capture_output=True,
            timeout=self.timeout_seconds,
            check=False,
        )

        # Ruff exits 1 when lint findings exist, 0 when clean, 2 on internal/CLI error
        if result.returncode not in (0, 1):
            raise RuntimeError(f"Ruff failed (exit {result.returncode}): {result.stderr.strip()}")

        raw_output = result.stdout.strip()
        if not raw_output:
            return []

        items = json.loads(raw_output)
        source_lines = source_code.splitlines()
        findings: List[StaticFinding] = []

        for item in items:
            code = item.get("code") or "RUFF"
            loc = item.get("location", {})
            end_loc = item.get("end_location", loc)
            line_start = max(1, int(loc.get("row", 1)))
            line_end = max(line_start, int(end_loc.get("row", line_start)))
            snippet = source_lines[line_start - 1].strip() if line_start <= len(source_lines) else ""

            findings.append(
                StaticFinding(
                    source="ruff",
                    rule_id=f"Ruff:{code}",
                    severity=_map_ruff_severity(code),
                    confidence="HIGH",
                    message=item.get("message", "Lint violation"),
                    file_path=file_path,
                    line_start=line_start,
                    line_end=line_end,
                    code_snippet=snippet,
                )
            )

        return findings
