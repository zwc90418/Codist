"""Copy the repo to a temp dir and run ``--stage full`` on the DRW-0011 drawing.

The real repo must never run ``--stage full`` (the gate may write derived files), so the
copy is the only place the registration gate runs.  Run from the repo root::

    py dispatch/A1-DRW-0011/tools/run_full_copy.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEST = Path(os.environ.get("TEMP", ".")) / "codist-drw11-full"
OUT = ROOT / "dispatch" / "A1-DRW-0011" / "run" / "04-full-copy.out"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def _remove(path: Path) -> None:
    def clear(func, target, _exc):
        try:
            os.chmod(target, 0o777)
        except OSError:
            pass
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=clear)


def main() -> int:
    _remove(DEST)
    shutil.copytree(ROOT, DEST, ignore=IGNORE, symlinks=True)
    env = dict(os.environ, PYTHONPATH=str(DEST / "src"), PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run(
        [sys.executable, "-m", "codist.drawing", "check", "--stage", "full",
         "drawings/DRW-0011.md", "--json"],
        cwd=DEST, env=env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=600, check=False,
    )
    OUT.write_text(
        f"copy: {DEST}\n"
        f"cmd: {{python}} -m codist.drawing check --stage full drawings/DRW-0011.md --json\n"
        f"exit: {done.returncode}\n"
        f"--- stdout ---\n{done.stdout or ''}"
        f"--- stderr ---\n{done.stderr or ''}",
        encoding="utf-8",
        newline="\n",
    )
    print(f"copy={DEST} exit={done.returncode} out={OUT}")
    if done.stdout.strip():
        try:
            findings = json.loads(done.stdout)
            print(f"findings={len(findings)}")
            for item in findings:
                print(item.get("code"), item.get("path"), item.get("message"))
        except ValueError:
            print("stdout is not a JSON array")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
