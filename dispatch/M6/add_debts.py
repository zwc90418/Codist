"""登记 ARCH rev16 / MILESTONES rev21 / DRW-0018 的占位债务。"""

from __future__ import annotations

import json
import pathlib

PATH = pathlib.Path(r"F:\codist\reviews\REVIEW-DEBT.json")
data = json.loads(PATH.read_text(encoding="utf-8"))
items = data["items"]

NEW = [
    {
        "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 16,
                     "hash": "68dbb6234694166da8610796688039aba2cad3d1a8fc05123a70a0e91f1f4fcd"},
        "due": "2026-12-31", "owner": "supervisor", "status": "placeholder",
        "reason": "M6 评审机器化之前，ARCH rev16 按 REQ-100 落占位；重钉 PRD rev30、补 req_refs、加 7 个评审模块。",
        "target_milestone": "M6",
    },
    {
        "artifact": {"kind": "milestones", "id": "MILESTONES", "rev": 21,
                     "hash": "7237bcb5682c250aaa980bcb5690a4fdaba27b0f65dfc8f5413de6fc4e35cabf"},
        "due": "2026-12-31", "owner": "supervisor", "status": "placeholder",
        "reason": "计划 rev21（M5C/M6/M7/M8）在评审机器化前落占位；影响面记录见 arch/impacts。",
        "target_milestone": "M6",
    },
    {
        "artifact": {"kind": "drawing", "id": "DRW-0018", "rev": 1,
                     "hash": "f11ca9a553cea49214d1c48c62b1e72dbd2d3a721be32b00fc151f9c138a14b6"},
        "due": "2026-12-31", "owner": "supervisor", "status": "placeholder",
        "reason": "M5C 过渡图（最后一张 @6）：T01/T02 修判据、T03 翻 @7；评审机器化前落占位。",
        "target_milestone": "M5C",
    },
]

known = {(item["artifact"]["kind"], item["artifact"]["id"], item["artifact"]["rev"]) for item in items}
for item in NEW:
    key = (item["artifact"]["kind"], item["artifact"]["id"], item["artifact"]["rev"])
    if key not in known:
        items.append(item)

data["updated_at"] = "2026-11-11"
PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("items", len(items))
