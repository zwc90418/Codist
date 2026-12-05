"""把 DRW-0043/T01 标为 superseded（交接给 DRW-0044/T01）；只用 ledger_store 写入口。"""

import sys
from datetime import datetime

sys.path.insert(0, "src")

from codist import ledger_store

now = datetime.now().astimezone().isoformat(timespec="seconds")
ledger = ledger_store.Ledger(".")
payload = {
    "drawing_id": "DRW-0043",
    "kind": "superseded",
    "reason": "expected（X-03）冻结在 waived 优先口径，与已关闭的 D-28e341c7 F-02 及 P2-0004 断言冲突；操作员 2026-11-28 裁决方案 B，九条 P2 由 DRW-0044/T01 承接",
    "capability_ref": "operator@2026-11-28:unattended-M9#DRW-0043-T01-superseded",
    "superseded_by": "DRW-0044/T01",
    "task_id": "T01",
}
with ledger.locked():
    event = ledger.append(
        "task.skipped",
        {"role": "supervisor", "id": "codist.supervisor"},
        {"kind": "task", "id": "DRW-0043/T01", "rev": 1},
        payload,
        at=now,
        locked=True,
    )
print("task.skipped seq", event["seq"], now)
