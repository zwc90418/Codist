"""rev41：只改 REQ-142 的前报绑定口径，并给 AC-167 增 c11。"""
import json
import re
from pathlib import Path

path = Path(r"F:\codist\prd\PRD-0001.md")
text = path.read_text(encoding="utf-8")
match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
block_text = match.group(1)
block = json.loads(block_text)

block["revision"] = 41

OLD = "input.materials 绑同派发同任务上份落盘 prior_report、delta_diff 的 sha256"
NEW = "delta 前报取同任务最近一份（可跨派发、不跳轮），绑前报 sha256 与 delta_diff sha256"

req = next(item for item in block["requirements"] if item["req_id"] == "REQ-142")
assert OLD in req["statement"], req["statement"]
req["statement"] = req["statement"].replace(OLD, NEW)
assert len(req["statement"]) <= 300, len(req["statement"])

ac = next(item for item in block["acceptance"] if item["ac_id"] == "AC-167")
assert "c11" not in ac["criterion"]
ac["criterion"] = ac["criterion"].rstrip("。") + "；c11 修复轮跨派发取前报：新派发以同任务最近一份已落盘报告作 delta 前报被接收，指定更早一轮或跳过中间轮次被拒。"
case = {
    "id": "c11",
    "cmd": "{python} -m unittest tests.test_review_lenses.CrossDispatchPriorTest.test_prior_findings_requires_latest_task_round",
    "expect_exit": 0,
}
ids = [item["id"] for item in ac["verify"]["cases"]]
assert "c11" not in ids, ids
ac["verify"]["cases"].append(case)

new_block_text = json.dumps(block, ensure_ascii=False, indent=2)
text = text.replace(block_text, new_block_text, 1)

record = (
    "> 版本记录：**rev41**（2026-11-27）按操作员 2026-11-27 授权"
    "（`operator@2026-11-27:unattended-M9#REQ142-delta`）只改 REQ-142 的前报绑定口径："
    "把「`input.materials` 绑同派发同任务上份落盘 prior_report」改为"
    "「delta 前报取同任务最近一份（可跨派发、不跳轮），绑前报 sha256 与 delta_diff sha256」，"
    "使修复轮（新派发）可合法沿用增量评审，不必每轮全量重审；"
    "AC-167 增 c11 覆盖「跨派发取同任务最近一份被接收、指定更早一轮或跳轮被拒」。"
    "其余 180 条 REQ 与 206 条 AC 逐字不变。独立评审：`reviews/PRD-0001.rev41.review.json`（本版注册前完成）。\n"
)
lines = text.split("\n")
assert lines[0].startswith("# codist"), lines[0]
assert lines[2].startswith("> 版本记录：**rev40**"), lines[2]
lines.insert(2, record.rstrip("\n"))
text = "\n".join(lines)

path.write_text(text, encoding="utf-8")
print("written:", path, len(text))
print("statement len:", len(req["statement"]))
print("statement:", req["statement"])
print("criterion tail:", ac["criterion"][-140:])
print("cases:", [item["id"] for item in ac["verify"]["cases"]])
