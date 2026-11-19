#!/usr/bin/env python3
"""Run the local derivative-tool test suite and emit one JSON receipt."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys


HARNESS_VERSION = "1.0.0"
PROJECT_NAME = "image-data-transformation-tools"
ROOT = Path(__file__).resolve().parent


def run() -> dict[str, object]:
    command = [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests"), "-v"]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return {
        "harness_version": HARNESS_VERSION,
        "project_name": PROJECT_NAME,
        "status": "PASSED" if completed.returncode == 0 else "FAILED",
        "test_exit_code": completed.returncode,
        "test_command": [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        "test_output": completed.stdout + completed.stderr,
        "network_actions": 0,
    }


def main() -> int:
    receipt = run()
    print(json.dumps(receipt, ensure_ascii=False, sort_keys=True))
    return 0 if receipt["status"] == "PASSED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
