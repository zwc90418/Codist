"""确认机器块 json.dumps(indent=2) 往返逐字节一致，并打印三段目标文本长度。"""

from __future__ import annotations

import json
import pathlib
import re

PRD = pathlib.Path(r"F:\codist\prd\PRD-0001.md")
text = PRD.read_text(encoding="utf-8")
match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
rendered = json.dumps(block, ensure_ascii=False, indent=2)
print("roundtrip identical:", rendered == match.group(1))
if rendered != match.group(1):
    for index, (a, b) in enumerate(zip(rendered, match.group(1))):
        if a != b:
            print("first diff at", index, repr(rendered[index - 40:index + 40]),
                  repr(match.group(1)[index - 40:index + 40]))
            break
reqs = {item["req_id"]: item for item in block["requirements"]}
for req_id in ("REQ-127", "REQ-130"):
    print(req_id, "len", len(reqs[req_id]["statement"]))
acs = {item["ac_id"]: item for item in block["acceptance"]}
print("AC-132 cases", [case["id"] for case in acs["AC-132"]["verify"]["cases"]])
print("revision", block["revision"], "confirmation", block["confirmation"])
