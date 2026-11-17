"""Execute every DRW-0011 rev2 step and capture per-command evidence.

Writes ``dispatch/A1-DRW-0011/run/dryrun/<task>-<run>.out`` plus a machine manifest
``dispatch/A1-DRW-0011/run/dryrun.json``.  ``{python}`` in the drawing is executed with
the interpreter that runs this script (the ``py`` launcher resolves to it); the
manifest records both the declared command and the executed argv.

Run from the repo root::

    py dispatch/A1-DRW-0011/tools/run_dry.py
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
OUT_DIR = ROOT / "dispatch" / "A1-DRW-0011" / "run" / "dryrun"
MANIFEST = ROOT / "dispatch" / "A1-DRW-0011" / "run" / "dryrun.json"


def split(command: str) -> list[str]:
    if not command.startswith("{python}"):
        raise SystemExit(f"run_dry: command does not start with {{python}}: {command}")
    return [sys.executable] + command[len("{python}"):].split()


def main() -> int:
    block, problems = parse_document(DRAWING.read_text(encoding="utf-8"))
    if block is None or problems:
        raise SystemExit(f"run_dry: unreadable block: {problems}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    rows = []
    for task in block["tasks"]:
        task_id = task["task_id"]
        for step in task["steps"]:
            run = step["run"]
            argv = split(run["cmd"])
            done = subprocess.run(
                argv, cwd=ROOT, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=600, check=False,
            )
            label = f"{task_id}-{run['id']}"
            stdout = done.stdout or ""
            stderr = done.stderr or ""
            (OUT_DIR / f"{label}.out").write_text(
                f"cmd: {run['cmd']}\n"
                f"executed: py -m {' '.join(argv[2:])}\n"
                f"expect_exit: {run['expect_exit']}\n"
                f"exit: {done.returncode}\n"
                f"--- stdout ---\n{stdout}"
                f"--- stderr ---\n{stderr}",
                encoding="utf-8",
                newline="\n",
            )
            rows.append({
                "task": task_id,
                "n": step["n"],
                "run": run["id"],
                "do": step.get("do"),
                "intent": step.get("intent"),
                "cmd": run["cmd"],
                "executed": "py -m " + " ".join(argv[2:]),
                "expect_exit": run["expect_exit"],
                "exit": done.returncode,
                "matches": done.returncode == run["expect_exit"],
                "stdout_tail": "\n".join(stdout.splitlines()[-6:]),
                "stderr_tail": "\n".join(stderr.splitlines()[-6:]),
            })
            print(f"{label}: exit={done.returncode} expect={run['expect_exit']} "
                  f"{'ok' if done.returncode == run['expect_exit'] else 'MISMATCH'}")
    MANIFEST.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    mismatches = [row for row in rows if not row["matches"]]
    print(f"steps={len(rows)} mismatches={len(mismatches)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
