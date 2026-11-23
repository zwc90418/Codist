"""DRW-0024 注册后三件记账：激活 rev1、评审债条目、占位已在。"""

import json
import pathlib
from datetime import datetime, timedelta

from codist import activation
from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
now = datetime.now().astimezone()

ledger = Ledger(ROOT)
events = ledger.verified_events()
if not any(
    e.get("type") == "drawing.activated"
    and (e.get("payload") or {}).get("drawing") == {"id": "DRW-0024", "rev": 1}
    for e in events
):
    event = activation.activate(ROOT, "DRW-0024", 1, actor=ACTOR, at=now.replace(microsecond=0).isoformat())
    print("activated seq", event["seq"])
else:
    print("already active")

path = pathlib.Path("reviews/REVIEW-DEBT.json")
doc = json.loads(path.read_text(encoding="utf-8"))
if not any(item.get("artifact", {}).get("id") == "DRW-0024" for item in doc["items"]):
    doc["items"].append({
        "artifact": {
            "kind": "drawing",
            "id": "DRW-0024",
            "rev": 1,
            "hash": "5063bb63cf25e2b54fa19081139a1abc39c384c2ad4c5c8d9bbdfd47ed698850",
        },
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-31",
        "target_milestone": "M8",
        "reason": (
            "M8b 图 rev1（三次独立干跑：20 条 P1 中 12 条已改图，8 条按「注册不掩盖」写进各任务 prompt；"
            "处置表 dispatch/M8/M8B/dry-run-disposition3.md）。正式图纸评审在 M8b 施工后补。"
        ),
    })
    doc["updated_at"] = now.replace(microsecond=0).isoformat()
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("debt added; items =", len(doc["items"]))
else:
    print("debt already present")
