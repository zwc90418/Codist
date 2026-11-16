"""Replay every DRW-0018 rev4 step command and record exit codes/output tails."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DRAWING = ROOT / "drawings" / "DRW-0018.md"
OUT = Path(__file__).resolve().parent / "steps.json"

from codist.drawing_parse import parse_document  # noqa: E402


def main() -> int:
    block, errors = parse_document(DRAWING.read_text(encoding="utf-8"))
    assert block is not None and not errors, errors
    results = []
    for task in block["tasks"]:
        for step in task["steps"]:
            run = step["run"]
            command = run["cmd"].replace("{python}", sys.executable)
            proc = subprocess.run(
                command,
                shell=True,
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            tail = [line for line in (proc.stdout + proc.stderr).splitlines() if line.strip()]
            results.append(
                {
                    "task": task["task_id"],
                    "n": step["n"],
                    "run": run["id"],
                    "cmd": run["cmd"],
                    "expect_exit": run["expect_exit"],
                    "exit": proc.returncode,
                    "tail": tail[-3:],
                }
            )
    OUT.write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    bad = [item for item in results if item["exit"] != item["expect_exit"]]
    print(f"steps={len(results)} mismatched={len(bad)}")
    for item in bad:
        print(item["run"], item["exit"], item["expect_exit"], item["tail"])
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
