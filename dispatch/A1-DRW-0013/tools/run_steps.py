"""按图纸的 29 个步骤逐条实跑，落原始输出与 summary。

用法：py dispatch/A1-DRW-0013/tools/run_steps.py --out dispatch/A1-DRW-0013/run/dryrun
只读仓库：除 --out 目录外不写文件；所有命令以仓库根为 cwd。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BLOCK = ROOT / "drawings" / "DRW-0013.md"


def block_of(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    marker = "```codist-drawing\n"
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "dispatch/A1-DRW-0013/run/dryrun"))
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    block = block_of(BLOCK)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    rows = []
    index = 0
    for task in block["tasks"]:
        for step in task["steps"]:
            index += 1
            run = step["run"]
            command = run["cmd"].replace("{python}", "py")
            proc = subprocess.run(
                command, cwd=ROOT, shell=True, capture_output=True, text=True,
                encoding="utf-8", errors="replace", env=env,
            )
            text = (proc.stdout or "") + (proc.stderr or "")
            tail = [line.rstrip() for line in text.splitlines() if line.strip()][-3:]
            row = {
                "n": index,
                "task": task["task_id"],
                "run": run["id"],
                "cmd": run["cmd"],
                "expect_exit": run.get("expect_exit"),
                "exit": proc.returncode,
                "tail": tail,
            }
            name = f"{index:02d}-{task['task_id']}-{run['id']}.out"
            (out / name).write_text(
                f"CMD: {run['cmd']}\nEXIT: {proc.returncode}\n--- output ---\n{text}\n",
                encoding="utf-8", newline="\n",
            )
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False))
    (out / "summary.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    mismatches = [row for row in rows if row["exit"] != row["expect_exit"]]
    print(f"steps={len(rows)} mismatches={len(mismatches)}")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
