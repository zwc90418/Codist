"""Run ``drawing check --stage full`` in the isolated %TEMP% copy only.

The real repository is never run at ``--stage full``. The copy is produced by
``prepare_full_copy.py`` (which also drops a copy-only provisional review record
when the real one does not exist yet).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "04-full-copy.out"


def main() -> int:
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("prepare_full_copy.py"))],
        check=True,
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        text=True,
    )
    copy = Path(os.environ["TEMP"]) / "codist-drw18-full"
    proc = subprocess.run(
        [sys.executable, "-m", "codist.drawing", "check", "--stage", "full", "drawings/DRW-0018.md"],
        cwd=copy,
        env={**os.environ, "PYTHONPATH": str(copy / "src"), "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    body = (proc.stdout or "") + (proc.stderr or "")
    OUT.write_text(body + f"\nEXIT={proc.returncode}\n", encoding="utf-8", newline="\n")
    print(f"EXIT={proc.returncode}")
    print(body.strip())
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
