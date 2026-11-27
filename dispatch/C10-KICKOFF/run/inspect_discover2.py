"""只读探针 3：逐条列出旧图 machine block 里跑整仓 discover 的 run.cmd。"""
from __future__ import annotations

import json
import re
from pathlib import Path


def block_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^```codist-[a-z-]+\n(.*?)\n```$", text, re.S | re.M)
    return m.group(1) if m else ""


total = 0
for n in ("0001", "0002", "0003", "0004", "0014"):
    p = Path(f"drawings/DRW-{n}.md")
    data = json.loads(block_text(p))
    print(f"== DRW-{n} rev{data.get('revision')} ==")
    for task in data.get("tasks", []):
        for step in task.get("steps", []):
            cmd = (step.get("run") or {}).get("cmd") or ""
            if "unittest discover" in cmd:
                total += 1
                print(f"  {task.get('task_id')} {step.get('run',{}).get('id')}: {cmd}")
print("total run.cmd with unittest discover:", total)
