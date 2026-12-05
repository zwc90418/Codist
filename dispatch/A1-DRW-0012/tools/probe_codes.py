"""直证 ledger_core 的拒绝码：坏 skip payload / 未知事件类型（一次性临时账本）。"""

from __future__ import annotations

import sys
import tempfile

sys.path.insert(0, "F:/codist/src")

from codist.ledger_core import CapabilityError, LedgerError  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

SUPERVISOR = {"role": "supervisor", "id": "codist.supervisor"}
TASK = {"kind": "task", "id": "T04"}
SKIPPED = {
    "drawing_id": "DRW-0004",
    "task_id": "T04",
    "kind": "deferred",
    "reason": "暂缓",
    "capability_ref": "op@1#a",
}


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "skip"
    with tempfile.TemporaryDirectory() as tmp:
        ledger = Ledger(tmp)
        try:
            if mode == "skip":
                payload = {k: v for k, v in SKIPPED.items() if k != "capability_ref"}
                ledger.append("task.skipped", SUPERVISOR, TASK, payload)
                print("NO REFUSAL")
                return 1
            if mode == "type":
                from codist.ledger_core import ENVELOPE_KEYS, envelope_report

                event = {key: None for key in ENVELOPE_KEYS}
                event["type"] = "ledger.invented"
                envelope_report([event])
                print("NO REFUSAL")
                return 1
        except (LedgerError, CapabilityError) as error:
            print(f"{type(error).__name__}.code={getattr(error, 'code', None)}")
            print(f"event_written={len(ledger.events())}")
            print(f"message={error}")
            return 0
        except Exception as error:  # EnvelopeError 等在别处定义
            print(f"{type(error).__name__}.code={getattr(error, 'code', None)}")
            print(f"message={error}")
            return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
