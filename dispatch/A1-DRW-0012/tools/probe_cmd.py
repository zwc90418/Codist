"""Run one declared command in an isolated root and report exit + first code (read-only probe)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

CODE = re.compile(r"\b([EW]_[A-Z0-9_]+)\b")


def run(root: Path, command: str) -> tuple[int, str]:
    command = command.replace("{python}", sys.executable)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[3] / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        command,
        cwd=root,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    codes: list[str] = []
    text = (result.stdout or "") + "\n" + (result.stderr or "")
    for match in CODE.findall(text):
        if match not in codes:
            codes.append(match)
    return result.returncode, ",".join(codes)


def main(argv: list[str]) -> int:
    root = Path(argv[1])
    for command in argv[2:]:
        code, codes = run(root, command)
        print(f"exit={code:>3}  codes={codes or '-':<40} :: {command[:150]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
