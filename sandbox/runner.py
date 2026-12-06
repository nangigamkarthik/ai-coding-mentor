"""Run a single Python module and its tests in an ephemeral Linux container."""

import argparse
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4

IMAGE = "codementor-sandbox:local"


def run_tests(source: str, tests: str, timeout: int = 15) -> tuple[int, str]:
    if not 1 <= timeout <= 60:
        raise ValueError("Timeout must be between 1 and 60 seconds.")
    if any(len(text.encode()) > 102400 for text in (source, tests)):
        raise ValueError("Each input must fit in 100 KiB.")
    name = "codementor-test-" + uuid4().hex
    with TemporaryDirectory(prefix="codementor-") as directory:
        root = Path(directory)
        root.chmod(0o755)
        for filename, text in (("submission.py", source), ("test_submission.py", tests)):
            path = root / filename
            path.write_text(text, encoding="utf-8")
            path.chmod(0o444)
        args = [
            "docker",
            "run",
            "--pull=never",
            "--rm",
            "--init",
            "--name",
            name,
            "--network",
            "none",
            "--cpus",
            "0.5",
            "--memory",
            "128m",
            "--memory-swap",
            "128m",
            "--pids-limit",
            "48",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "65534:65534",
            "--read-only",
            "--log-driver",
            "none",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777",
            "--mount",
            f"type=bind,src={root},dst=/work,readonly",
            IMAGE,
        ]
        process = subprocess.Popen(
            args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        output = bytearray()

        def drain() -> None:
            with process.stdout as stream:
                while chunk := stream.read(4096):
                    output.extend(chunk[: max(0, 16384 - len(output))])

        reader = Thread(target=drain, daemon=True)
        reader.start()
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            code = 124
        finally:
            if process.poll() is None:
                try:
                    subprocess.run(["docker", "rm", "-f", name], timeout=10, capture_output=True)
                finally:
                    process.kill()
                    process.wait()
            reader.join(timeout=2)
        return code, output.decode("utf-8", errors="replace")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("tests", type=Path)
    args = parser.parse_args()
    code, log = run_tests(
        args.source.read_text(encoding="utf-8"), args.tests.read_text(encoding="utf-8")
    )
    print(log)
    sys.exit(code)
