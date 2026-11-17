"""Run one drawing command with ``{python}`` substituted; print exit/stdout/stderr.

Usage: py tools/run_cmd.py "<cmd>" [--out PATH]
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main() -> int:
    cmd = sys.argv[1].replace("{python}", sys.executable)
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=1800,
    )
    print(f"CMD: {cmd}")
    print(f"EXIT: {result.returncode}")
    print("STDOUT:")
    print(result.stdout)
    print("STDERR:")
    print(result.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
