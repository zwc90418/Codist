"""Write the three evidence files with UTF-8 output and an explicit EXIT line."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = Path(__file__).resolve().parent
COMMANDS = {
    "01-check-list.out": ["-m", "codist.drawing", "check", "--stage", "list", "drawings/DRW-0018.md"],
    "02-review-check.out": ["-m", "codist.review", "check", "--type", "drawing", "--root", "."],
    "03-unittest-all.out": ["-m", "unittest", "discover", "-s", "tests", "-t", "."],
}


def main() -> int:
    names = sys.argv[1:] or ["01-check-list.out", "02-review-check.out"]
    worst = 0
    for name in names:
        proc = subprocess.run(
            [sys.executable, *COMMANDS[name]],
            cwd=ROOT,
            env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        body = (proc.stdout or "") + (proc.stderr or "")
        (RUN / name).write_text(body + f"\nEXIT={proc.returncode}\n", encoding="utf-8", newline="\n")
        print(name, "EXIT=", proc.returncode)
        worst = worst or proc.returncode
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
