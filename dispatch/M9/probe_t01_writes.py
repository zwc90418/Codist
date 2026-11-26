"""打印 DRW-0028 T01 的可写/禁写集与交付物，用于判断 F01 的修法是否在权限内。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
raw = (ROOT / "drawings/DRW-0028.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", raw, re.S).group(1))
task = next(t for t in block["tasks"] if t["task_id"] == "T01")
print("T01 forbidden:")
for item in task.get("forbidden", []):
    print("  -", item)
print("\nT01 declarations:")
print(json.dumps(task.get("declarations", {}), ensure_ascii=False, indent=2)[:1200])
print("\nT01 deliverables:")
for d in task.get("deliverables", []):
    print("  -", d.get("id"), d.get("kind"), d.get("name"))
print("\nT01 must_not:")
for m in task.get("must_not", []):
    print("  -", m)
