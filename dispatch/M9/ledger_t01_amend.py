"""记一条 task.repairing（REQ-179 amend_repair 介入）+ 重新激活 T01，然后复核未收敛阶梯。"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import ledger_store  # noqa: E402

TZ = ZoneInfo("Asia/Shanghai")
CAP = "operator@2026-11-29:review-bridge#DRW-0045"
REPAIR_REASON = (
    "REQ-179 未收敛阶梯 K=2 触发（D-56a741e4、D-2e4cb687 两轮 max_rounds_reached）："
    "按 amend_repair 记修复态，指定 T01 只收 F-02/F-04/F-07/F-12 四条；不扩写集、不放宽门禁。"
)
ACTIVATE_REASON = (
    "修复态下重新激活 T01，交常驻督导按 guidance 重新派工（新 dispatch）；"
    "阶梯在此介入后归零，若再达 K 则按 REQ-179 自动转 BLOCK_CONFIRM_REQUIRED 等人工裁决。"
)


def main() -> int:
    now = datetime.now(TZ)
    at = now.isoformat(timespec="seconds")
    ledger = ledger_store.Ledger(ROOT)
    events = [
        ("task.repairing", {"drawing_id": "DRW-0045", "task_id": "T01", "findings": ["F-02", "F-04", "F-07", "F-12"],
                            "capability_ref": CAP, "reason": REPAIR_REASON}),
        ("task.activated", {"drawing_id": "DRW-0045", "task_id": "T01", "capability_ref": CAP,
                            "reason": ACTIVATE_REASON}),
    ]
    written = []
    for event_type, payload in events:
        actor = {"id": "codist.supervisor", "role": "supervisor"}
        obj = {"kind": "task", "id": "DRW-0045/T01", "rev": 1}
        with ledger.locked():
            written.append(ledger.append(event_type, actor, obj, payload, at=at, locked=True))
    for row in written:
        print(row["seq"], row["type"], row["at"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
