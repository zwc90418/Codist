"""第二次介入：task.repairing（findings=F-10/F-02/F-11/F-12）+ 重新激活 T01。"""

from __future__ import annotations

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
    "REQ-179 第二次介入（两个缺失轮：D-fc610a4d、D-978f6b59）：四条目标项已核销，剩 F-10/F-02（P1）"
    "与 F-11/F-12（P2）。按 amend_repair 记修复态；本轮硬约束：不加新机制、不新增存储、净行数<=0。"
)
ACTIVATE_REASON = (
    "第二次介入下重新激活 T01（guidance a4667734）；这是最后一次自动重派，再达 K=2 不再介入，转人工封锁。"
)


def main() -> int:
    at = datetime.now(TZ).isoformat(timespec="seconds")
    ledger = ledger_store.Ledger(ROOT)
    events = [
        ("task.repairing", {"drawing_id": "DRW-0045", "task_id": "T01",
                            "findings": ["F-10", "F-02", "F-11", "F-12"],
                            "capability_ref": CAP, "reason": REPAIR_REASON}),
        ("task.activated", {"drawing_id": "DRW-0045", "task_id": "T01",
                            "capability_ref": CAP, "reason": ACTIVATE_REASON}),
    ]
    for event_type, payload in events:
        actor = {"id": "codist.supervisor", "role": "supervisor"}
        obj = {"kind": "task", "id": "DRW-0045/T01", "rev": 1}
        with ledger.locked():
            row = ledger.append(event_type, actor, obj, payload, at=at, locked=True)
        print(row["seq"], row["type"], row["at"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
