"""打印 MILESTONES.draft 的机器块骨架。"""

from __future__ import annotations

import json
import pathlib
import re

text = pathlib.Path(r"F:\codist\docs\MILESTONES.draft.md").read_text(encoding="utf-8")
match = re.search(r"```codist-milestones\n(.*?)\n```", text, re.S)
print("block", bool(match))
block = json.loads(match.group(1))
print("keys", sorted(block.keys()))
print("prd", block.get("prd"))
for item in block["milestones"]:
    if item["id"] in ("M5B", "M6"):
        print(item["id"], item.get("title"), len(item["req_refs"]), item["after"])
print("n", len(block["milestones"]))
