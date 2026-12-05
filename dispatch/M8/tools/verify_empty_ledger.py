"""独立复验：空骨架当零事件、损坏账本仍拒（不看 worker 的测试）。"""

import json
import pathlib
import tempfile
from datetime import datetime, timedelta, timezone

from codist import ledger_view
from codist.ledger_store import Ledger

now = datetime.now(timezone(timedelta(hours=8)))

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root / "ledger").mkdir()
    tier = ledger_view.build_tier(root, 1, now=now)
    print("empty skeleton L1:", tier.decode("utf-8"))
    print("empty skeleton L2:", ledger_view.build_tier(root, 2, now=now))
    print("is empty_skeleton:", end=" ")
    from codist import ledger_store
    print(ledger_store.empty_skeleton(root))

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root / "ledger").mkdir()
    (root / "ledger" / "HEAD.json").write_text('{"schema": "x"}', encoding="utf-8")
    try:
        ledger_view.build_tier(root, 1, now=now)
        print("CORRUPTION NOT REJECTED — BAD")
    except Exception as exc:  # noqa: BLE001
        print("corrupted ledger rejected:", type(exc).__name__, str(exc)[:120])

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root / "ledger").mkdir()
    (root / "ledger" / "current.jsonl").write_text("not json\n", encoding="utf-8")
    try:
        Ledger(root).verified_events()
        print("BAD JSON NOT REJECTED — BAD")
    except Exception as exc:  # noqa: BLE001
        print("bad json rejected:", type(exc).__name__, str(exc)[:120])
