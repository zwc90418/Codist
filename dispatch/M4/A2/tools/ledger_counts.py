"""演练探针：副本账本的事件计数收据（真实账本必须保持 170，副本里 +2）。

用法（在仓库副本根）::

    py -3 dispatch/M4/A2/tools/ledger_counts.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist.ledger_store import Ledger  # noqa: E402


def main() -> int:
    events = Ledger(".").verified_events()
    print("events", len(events))
    print("types", dict(sorted(Counter(event["type"] for event in events).items())))
    arch4 = [event for event in events if event["type"] == "arch.registered"
             and event["payload"].get("revision") == 4]
    print("arch.registered rev4", len(arch4), [event["seq"] for event in arch4])
    plan10 = [event for event in events if event["type"] == "milestones.confirmed"
              and event["object"].get("rev") == 10]
    print("milestones.confirmed rev10", len(plan10), [event["seq"] for event in plan10])
    plan = json.loads(Path("docs/plan.milestones.json").read_text(encoding="utf-8"))
    print("plan schema", plan["schema"])
    print("plan arch", plan.get("arch"))
    print("plan scale_hint", plan.get("scale_hint", {}).get("mode"),
          plan.get("scale_hint", {}).get("derived_count"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
