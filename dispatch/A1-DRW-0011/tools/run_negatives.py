"""Execute every DRW-0011 rev2 wiring negative and capture evidence.

Writes ``dispatch/A1-DRW-0011/run/negatives/<W-xx>.out`` plus
``run/negatives.json``.  Nothing here writes to a tracked file: the closed-drawing
fixture rejects before any event, and the note duplicate command is rejected by the
existing note.

Run from the repo root::

    py dispatch/A1-DRW-0011/tools/run_negatives.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing_parse import parse_document  # noqa: E402

DRAWING = ROOT / "drawings" / "DRW-0011.md"
OUT_DIR = ROOT / "dispatch" / "A1-DRW-0011" / "run" / "negatives"
MANIFEST = ROOT / "dispatch" / "A1-DRW-0011" / "run" / "negatives.json"


def split(command: str) -> list[str]:
    if not command.startswith("{python}"):
        raise SystemExit(f"run_negatives: bad command: {command}")
    return [sys.executable] + command[len("{python}"):].split()


def main() -> int:
    block, problems = parse_document(DRAWING.read_text(encoding="utf-8"))
    if block is None or problems:
        raise SystemExit(f"run_negatives: unreadable block: {problems}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    rows = []
    for edge in block["architecture"]["wiring"]:
        negative = edge["negative"]
        argv = split(negative["cmd"])
        done = subprocess.run(
            argv, cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=600, check=False,
        )
        stdout, stderr = done.stdout or "", done.stderr or ""
        (OUT_DIR / f"{edge['id']}.out").write_text(
            f"cmd: {negative['cmd']}\n"
            f"expect_exit: {negative['expect_exit']}\n"
            f"error_code: {negative['error_code']}\n"
            f"exit: {done.returncode}\n"
            f"--- stdout ---\n{stdout}"
            f"--- stderr ---\n{stderr}",
            encoding="utf-8",
            newline="\n",
        )
        code = negative["error_code"]
        combined = stdout + stderr
        rows.append({
            "id": edge["id"],
            "cmd": negative["cmd"],
            "expect_exit": negative["expect_exit"],
            "exit": done.returncode,
            "matches": done.returncode == negative["expect_exit"],
            "error_code": code,
            "code_in_output": code in combined,
            "stdout_tail": "\n".join(stdout.splitlines()[-4:]),
            "stderr_tail": "\n".join(stderr.splitlines()[-4:]),
        })
        print(
            f"{edge['id']}: exit={done.returncode} expect={negative['expect_exit']} "
            f"code_in_output={code in combined}"
        )
    MANIFEST.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
