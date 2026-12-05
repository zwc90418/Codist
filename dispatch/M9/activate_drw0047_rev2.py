"""DRW-0047 rev2 落地：T01 让位（superseded）、T03 激活、图纸 rev2 激活。

顺序：先 skip（让位），再 task.activated（T03），最后 drawing.activated（rev2）。
时间一律取当前时刻，不写未来时间。
"""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import ledger_store  # noqa: E402

TZ = ZoneInfo("Asia/Shanghai")
CAP = "operator@2026-11-29:f01-spec-narrow#DRW47"
root = Path(".").resolve()
at = datetime.now(TZ).isoformat(timespec="seconds")
ledger = ledger_store.Ledger(root)
actor = {"id": "codist.supervisor", "role": "supervisor"}
obj = {"kind": "drawing", "id": "DRW-0047", "rev": 2}

events = [
    (
        "task.skipped",
        {"kind": "task", "id": "DRW-0047/T01"},
        {
            "task_id": "T01",
            "drawing_id": "DRW-0047",
            "kind": "superseded",
            "superseded_by": "DRW-0047/T03",
            "capability_ref": CAP,
            "reason": (
                "T01 的 X-03 口径与既冻结用例互斥且 expected 在派发后冻结，无法原地改；"
                "经操作员授权把口径收窄后由 rev2 新增的 T03 承接，T01 已落地的代码留在工作树作为 T03 的起点。"
            ),
        },
    ),
    (
        "task.activated",
        {"kind": "task", "id": "DRW-0047/T03"},
        {
            "task_id": "T03",
            "drawing_id": "DRW-0047",
            "capability_ref": CAP,
            "reason": "rev2 新增 T03 承接收窄后的 X-03（退出确认按真实运行边界表述）并收清 F-04/F-06 两条 P2。",
        },
    ),
    (
        "drawing.activated",
        {"kind": "drawing", "id": "DRW-0047"},
        {"drawing": {"id": "DRW-0047", "rev": 2}},
    ),
]

with ledger.locked():
    for kind, _, payload in events:
        row = ledger.append(kind, actor, obj, payload, at=at, locked=True)
        print(row["seq"], row["type"], row["at"])
