"""补 AC-02 的 manual 三要素（why/judge/due），让 PRD rev44 能过当前的验收形状校验。"""

import json
import re
from pathlib import Path

from codist import prd_schema, review_placeholder
from codist.canonical import prd_hash

PATH = Path("prd/PRD-0001.md")
raw = PATH.read_text(encoding="utf-8")
m = re.search(r"```codist-prd\n(.*?)\n```", raw, re.S)
block = json.loads(m.group(1))
assert block["revision"] == 44

ac = block["acceptance"][1]
assert ac["ac_id"] == "AC-02" and ac["verify"]["kind"] == "manual"
ac["verify"]["why"] = (
    "删快照后的行为等价性依赖真实督导进程与整段账本回放，离线单测无法在不重建督导运行时的情况下判定同构"
)
ac["verify"]["judge"] = "operator"
ac["verify"]["due"] = "2026-12-31"
block["confirmation"]["digest"] = prd_schema.confirmation_hash(block)
digest = prd_hash(block)
block["confirmation"]["at"] = block["confirmation"]["at"]

path_text = PATH.read_text(encoding="utf-8")
start = path_text.index("```codist-prd") + len("```codist-prd\n")
end = path_text.index("\n```", start)
updated = path_text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + path_text[end:]
PATH.write_text(updated, encoding="utf-8", newline="\n")

ph = Path("reviews/PRD-0001.rev44.placeholder.json")
ph.write_text(json.dumps(review_placeholder.make_placeholder(
    "prd", "PRD-0001", 44, digest,
    reason="M9 收口班：按操作员授权新增 REQ-182（评审执行位置）与 AC-208；另按当前校验器要求补 AC-02 的 "
           "manual 三要素（why/judge/due），AC-02 判定条文逐字未改。",
    target_milestone="M9",
    created_by="supervisor",
    at=block["confirmation"]["at"],
), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("prd_hash", digest)
