"""把 DRW-0028 的 T03/T04 任务块、以及 amend 命令需求，落成一份可复核的草案素材。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "dispatch/M9/STATUS-SUBCOMMAND"
OUT.mkdir(parents=True, exist_ok=True)

raw = (ROOT / "drawings/DRW-0028.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", raw, re.S).group(1))
(OUT / "DRW-0028.rev1.block.json").write_text(json.dumps(block, ensure_ascii=False, indent=2), encoding="utf-8")

for task in block["tasks"]:
    if task["task_id"] in ("T03", "T04"):
        (OUT / f"{task['task_id']}-task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
        print(task["task_id"], "keys:", sorted(task.keys()))

print("block keys:", sorted(block.keys()))
print("top-level required:", [k for k in ("schema", "drawing_id", "revision", "title", "milestone", "traces", "tasks") if k in block])
