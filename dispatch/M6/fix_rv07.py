"""RV-07：把争议三段与发回证据自查保留在 REQ-19，裁决实现归 M7。"""

from __future__ import annotations

import json
import pathlib
import re

PRD = pathlib.Path(r"F:\codist\prd\PRD-0001.md")
EXTRA = (
    "findings 争议保留机械筛 → 督导判 → BLOCK_VERDICT_CONFLICT 问人三段，"
    "督导可发回证据自查（一次重派），裁决实现归 M7。"
)

text = PRD.read_text(encoding="utf-8")
match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
req = next(item for item in block["requirements"] if item["req_id"] == "REQ-19")
statement = req["statement"]
if EXTRA not in statement:
    statement = statement.rstrip("。") + "；" + EXTRA
req["statement"] = statement
assert len(statement) <= 300, len(statement)

text = text[: match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[match.end(1):]
PRD.write_text(text, encoding="utf-8", newline="\n")
print(len(statement), statement)
