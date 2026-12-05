import re
from pathlib import Path

p = Path(r"F:\codist\prd\PRD-0001.md")
t = p.read_text(encoding="utf-8")
i = t.find('"req_id": "REQ-142"')
stmt = re.search(r'"statement": "(.*?)",\n', t[i:i + 900], re.S).group(1)
print("current len:", len(stmt))

cands = {
 "A": stmt.replace("input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256",
                   "delta 前报须为同任务最近一份报告（跨派发可、不跳轮），input.materials 绑其 prior_report 与 delta_diff 的 sha256"),
 "B": stmt.replace("input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256",
                   "delta 前报须为同任务最近一份报告（跨派发可、不跳轮），绑其 prior_report 与 delta_diff 的 sha256"),
 "C": stmt.replace("input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256",
                   "delta 前报须为同任务最近一份报告（跨派发可、不跳轮），绑 prior_report 与 delta_diff 的 sha256"),
 "D": stmt.replace("input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256",
                   "delta 前报为同任务最近一份报告（跨派发可、不跳轮），绑其 prior_report 与 delta_diff 的 sha256"),
}
for k, v in cands.items():
    print(k, len(v), "OK" if len(v) <= 300 else "OVER", v[-120:])
