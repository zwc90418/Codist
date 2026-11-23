"""Add DRW-0023 review-debt entry (rev9 placeholder) and keep the doc shape valid."""

import json
import pathlib
from datetime import datetime, timedelta, timezone

path = pathlib.Path("reviews/REVIEW-DEBT.json")
doc = json.loads(path.read_text(encoding="utf-8"))
artifact = {
    "kind": "drawing",
    "id": "DRW-0023",
    "rev": 9,
    "hash": "29a1f7da568996a894c1178225fe399c764cca9c7c326fab3cf2a305fb7d5be3",
}
if not any(item.get("artifact", {}).get("id") == "DRW-0023" for item in doc["items"]):
    doc["items"].append({
        "artifact": artifact,
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-31",
        "target_milestone": "M8",
        "reason": (
            "M8a 图 rev9（九轮修订后注册，drawing_hash=29a1f7da…）。评审记录是占位放行 "
            "reviews/DRW-0023.rev9.placeholder.json（里程碑确认用）；独立干跑原文在 "
            "dispatch/DRW-0023/dry-run.md（r3 的 10 条 P1 中 7 条作为已知风险随图走，"
            "其余三条 rev2–rev9 已改）。正式图纸评审在 M8a 施工收口后补审。"
        ),
    })
    doc["updated_at"] = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("added DRW-0023 entry; items =", len(doc["items"]))
else:
    print("DRW-0023 entry already present")
