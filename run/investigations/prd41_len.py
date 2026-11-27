import json
import re
from pathlib import Path

p = Path(r"F:\codist\prd\PRD-0001.md")
t = p.read_text(encoding="utf-8")
i = t.find('"req_id": "REQ-142"')
seg = t[i:i + 900]
stmt = re.search(r'"statement": "(.*?)",\n', seg, re.S).group(1)
print("len:", len(stmt))
print(stmt)
old = "input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256"
print("\ncontains old:", old in stmt)
new = "前报取同一任务最近一份落盘报告（跨派发修复轮沿用、不得跳轮），input.materials 绑其 prior_report 与 delta_diff 的 sha256"
cand = stmt.replace(old, new)
print("cand len:", len(cand))
print(cand)
