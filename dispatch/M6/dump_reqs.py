"""把 PRD 里与 M6 评审相关的 REQ 原文导成 markdown，便于与 M6 梳理稿逐条对照。"""

from __future__ import annotations

import json
import pathlib
import re

PRD = pathlib.Path(r"F:\codist\prd\PRD-0001.md")
OUT = pathlib.Path(r"F:\codist\.tmp-prd-reqs.md")
WANT = [
    "REQ-08", "REQ-11", "REQ-12", "REQ-13", "REQ-14", "REQ-15", "REQ-16",
    "REQ-17", "REQ-18", "REQ-19", "REQ-29", "REQ-30", "REQ-31", "REQ-33",
    "REQ-57", "REQ-108", "REQ-109", "REQ-110", "REQ-111", "REQ-112",
    "REQ-113", "REQ-114", "REQ-115", "REQ-116",
]

text = PRD.read_text(encoding="utf-8")
match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
if match is None:
    raise SystemExit("no prd block")
block = json.loads(match.group(1))
by_id = {item["req_id"]: item for item in block["requirements"]}
lines = []
for req_id in WANT:
    item = by_id.get(req_id)
    if item is None:
        lines.append(f"### {req_id}\n（PRD 里没有这条）\n")
        continue
    lines.append(f"### {req_id}\n{item.get('statement', '')}\n")
    acs = [ac for ac in block.get("acceptance", []) if ac.get("req_id") == req_id]
    for ac in acs:
        lines.append(f"- AC {ac.get('ac_id')}: {ac.get('criterion', '')}")
    lines.append("")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("wrote", OUT, len(lines))
