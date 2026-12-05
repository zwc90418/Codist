import sys

from codist.ledger_store import Ledger

ledger = Ledger(".")
for drawing_id in sys.argv[1:]:
    event = ledger.append(
        "operator.override",
        {"role": "supervisor", "id": "operator"},
        {"kind": "drawing", "id": drawing_id, "rev": 6},
        {
            "capability_ref": "operator@2026-11-22T09:00+08:00:M7B-T0-A#handover",
            "reason": f"M7B T0：操作员授权把 {drawing_id} 的跨图模块正式移交给 DRW-0022，并重钉 PRD35/ARCH26；本事件只放行 rev6 的 amend。",
            "scope": {"drawing_id": drawing_id, "revision": 6},
        },
    )
    print(drawing_id, event["seq"])
