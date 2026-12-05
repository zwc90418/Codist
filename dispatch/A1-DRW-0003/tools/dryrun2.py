"""rev17 第二轮快速干跑：跑除全量套件/历史命令/待评审记录外的所有步骤。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "dispatch" / "A1-DRW-0003" / "run" / "dryrun2"
SKIP = {"C-04", "C-06", "C-07", "C-08"}


def main() -> int:
    sys.path.insert(0, str(ROOT / "src"))
    from codist.drawing import read_document

    block, problems = read_document(ROOT / "drawings" / "DRW-0003.md")
    assert block is not None and not problems, problems
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    summary = []
    failures = 0
    for task in block["tasks"]:
        for step in task["steps"]:
            run = step["run"]
            run_id = run["id"]
            if run_id in SKIP:
                summary.append({
                    "task": task["task_id"], "run": run_id, "cmd": run["cmd"],
                    "exit": None, "status": "deferred", "seconds": 0,
                })
                continue
            cmd = run["cmd"].replace("{python}", sys.executable)
            started = time.time()
            result = subprocess.run(
                cmd, shell=True, cwd=ROOT, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=300, check=False,
            )
            elapsed = round(time.time() - started, 1)
            output = (
                f"$ {run['cmd']}\nexit={result.returncode}  seconds={elapsed}\n"
                f"--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}\n"
            )
            (OUT / f"{task['task_id']}-{run_id}.out").write_text(output, encoding="utf-8")
            lines = [line for line in (result.stdout + "\n" + result.stderr).splitlines() if line.strip()]
            summary.append({
                "task": task["task_id"], "run": run_id, "cmd": run["cmd"],
                "exit": result.returncode,
                "status": "pass" if result.returncode == 0 else "fail",
                "seconds": elapsed,
                "tail": lines[-1][:160] if lines else "",
            })
            if result.returncode != 0:
                failures += 1
            print(f"{task['task_id']}/{run_id} exit={result.returncode} {elapsed}s")
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
