import re
from pathlib import Path

p = Path(r"F:\codist\prd\PRD-0001.md")
t = p.read_text(encoding="utf-8")
i = t.find('"req_id": "REQ-142"')
stmt = re.search(r'"statement": "(.*?)",\n', t[i:i + 900], re.S).group(1)
old = "input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256"
cands = {
 "E": "delta 前报取同任务最近一份（跨派发可、不跳轮），绑 prior_report 与 delta_diff 的 sha256",
 "F": "delta 前报取同任务最近一份（可跨派发、不跳轮），绑 prior_report 与 delta_diff 的 sha256",
 "G": "delta 前报取同任务最近一份（跨派发可、不跳轮），绑前报与 delta_diff 的 sha256",
 "H": "delta 前报取同任务最近一份（跨派发可、不跳轮），并绑前报与 delta_diff 的 sha256",
}
for k, v in cands.items():
    s = stmt.replace(old, v)
    print(k, len(s), "OK" if len(s) <= 300 else "OVER(%d)" % (len(s) - 300), "|", s[len(s) - 110:])
print("\nold clause len:", len(old))
