"""Run all DRW-0014 rev2 steps, capture exit/output, emit summary.json."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "drawings" / "DRW-0014.md"
OUT = ROOT / "dispatch" / "A1-DRW-0014" / "run" / "dryrun"
SUMMARY = OUT / "summary.json"


def main() -> None:
    sys.path.insert(0, str(ROOT / "src"))
    from codist.drawing import read_document

    block, findings = read_document(MD)
    if findings:
        raise SystemExit(f"parse findings: {findings}")
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
    rows = []
    index = 0
    for task in block["tasks"]:
        for step in task["steps"]:
            index += 1
            run = step["run"]
            cmd = run["cmd"].replace("{python}", sys.executable)
            completed = subprocess.run(
                cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=1200, shell=False,
            )
            body = (completed.stdout or "") + (completed.stderr or "")
            name = f"{index:02d}-{task['task_id']}-{run['id']}.out"
            (OUT / name).write_text(
                "$ " + run["cmd"] + "\n" + f"[exit {completed.returncode}]\n" + body,
                encoding="utf-8", newline="\n",
            )
            rows.append({
                "index": index,
                "task": task["task_id"],
                "run": run["id"],
                "cmd": run["cmd"],
                "expected_exit": run["expect_exit"],
                "exit": completed.returncode,
                "output": name,
                "tail": body.strip().splitlines()[-3:],
            })
            print(index, task["task_id"], run["id"], completed.returncode, flush=True)
    SUMMARY.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8", newline="\n")
    print("steps", len(rows), "mismatch",
          [row["run"] for row in rows if row["exit"] != row["expected_exit"]])


if __name__ == "__main__":
    main()
