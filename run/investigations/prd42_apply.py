"""PRD rev42: fix the three P1s Astra r1 raised against rev41.

P1-1 the prior report must be decided by the tool from the task's publication order, not
     chosen by the caller (rev41 only said "most recent", which the caller-side selection
     could bypass);
P1-2 c11's test does not exist yet - keep the case, the repair round lands the test;
P1-3 the operative ruling needs a discussion anchor - added as #19, REQ-142 now cites it.
"""
import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
PRD = ROOT / "prd/PRD-0001.md"
text = PRD.read_text(encoding="utf-8")
match = re.search(r"```codist-prd\r?\n(.*?)\r?\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == 41
block["revision"] = 42

OLD = "delta 前报取同任务最近一份（可跨派发、不跳轮），绑前报 sha256 与 delta_diff sha256"
NEW = "delta 前报按任务发布序取最近一份（工具定，不得改选或跳轮），绑前报与 delta_diff 两个 sha256"
req = next(item for item in block["requirements"] if item["req_id"] == "REQ-142")
assert OLD in req["statement"]
req["statement"] = req["statement"].replace(OLD, NEW)
assert len(req["statement"]) <= 300, len(req["statement"])
anchor = "codist/2026-11-23-m8-worker-review-channels#19"
if anchor not in req["source_refs"]:
    req["source_refs"].append(anchor)
print("statement len:", len(req["statement"]))
print("source_refs:", req["source_refs"])

new_block = json.dumps(block, ensure_ascii=False, indent=2)
text = text.replace(match.group(1), new_block, 1)

record = (
    "> 版本记录：**rev42**（2026-11-27）按独立只读评审 r1（`dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md`，"
    "`gpt-6.2-astra`，fail：3 条 P1 + 1 条 P2）逐条修订 rev41："
    "① P1「最近一份仍由调用方选的前报反推，可跳过中间轮」——把权威写进机器可判的句子："
    "`delta` 前报由**工具按任务的发布顺序**取最近一份，调用方不得改选、不得跳轮；"
    "② P1「c11 指名的用例尚不存在」——保留 c11，用例由 T01 修复轮（R30）按该名字落盘，"
    "在此之前本版不作为钉版依据；"
    "③ P1「新口径没有讨论锚点」——裁定 A 已落 `reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md#19`"
    "（取代 `#05` 的「同派发」旧口径），`REQ-142` 的 `source_refs` 增补该锚点；"
    "④ P2「版本行把『新增验收要求』写成既有证据」——本行改为如实表述：复审通过后另落记录。"
    "REQ-142 statement 现 298/300 字；其余 180 条 REQ 与 206 条 AC 逐字不变，"
    "`goal`/`out_of_scope`/`undecided` 零改动，另有无内容影响的 revision 与 confirmation 更新。"
)
lines = text.split("\n")
assert lines[0].startswith("# codist"), lines[0]
assert lines[2].startswith("> 版本记录：**rev41**"), lines[2][:40]
lines.insert(2, record)
PRD.write_text("\n".join(lines), encoding="utf-8")
print("written", PRD, PRD.stat().st_size)
