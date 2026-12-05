"""把 scale_hint 调到与实际 10 个里程碑一致。"""

from __future__ import annotations

import json
import pathlib
import re

path = pathlib.Path(r"F:\codist\docs\MILESTONES.draft.md")
text = path.read_text(encoding="utf-8")
match = re.search(r"```codist-milestones\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
block["scale_hint"] = {
    "base": "req_ac_count",
    "derived_count": 10,
    "mode": "percent",
    "percent": 10,
    "rationale": (
        "139 条 REQ 按 10% 推导 10 个里程碑；M5B、M5C 是插入的修复轮，"
        "M7/M8 由评审拆分产生，均计入推导口径。"
    ),
}
text = text[: match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[match.end(1):]
path.write_text(text, encoding="utf-8", newline="\n")
print("derived", block["scale_hint"]["derived_count"], "milestones", len(block["milestones"]))
