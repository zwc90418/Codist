import re
from pathlib import Path

t = Path(r"F:\codist\prd\PRD-0001.md").read_text(encoding="utf-8")
i = t.find('"ac_id": "AC-167"')
print(t[i:i + 2600])
print("=== statement candidate final ===")
j = t.find('"req_id": "REQ-142"')
stmt = re.search(r'"statement": "(.*?)",\n', t[j:j + 900], re.S).group(1)
old = "input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256"
new = "delta 前报取同任务最近一份（可跨派发、不跳轮），绑前报 sha256 与 delta_diff sha256"
s = stmt.replace(old, new)
print(len(s), s)
