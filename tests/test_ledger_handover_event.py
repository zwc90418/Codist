"""M9-ARCH33 离线收据：``supervisor.handover`` 事件闭集、形状校验与账本校验。

三条断言：
1. 合法 payload（含 ``warm`` / ``takeover`` 及可选 ``snapshot`` / ``capability_ref``）
   可由 ``validator`` 追加并通过 ``Ledger.verify()`` / ``Ledger.verified_events()`` 等价全量校验；
2. 缺 ``to_session`` 或 ``mode`` 非法值被 ``LedgerError`` 拒绝且不落账；
3. ``EVENT_TYPES`` 与 ``ledger_shapes.SHAPES`` 两侧都含 ``supervisor.handover``，
   且能力表只放行 ``validator``。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import ledger_shapes
from codist.ledger_core import (
    EVENT_TYPES,
    CapabilityError,
    LedgerError,
    PayloadSchemaError,
    allowed_roles,
    envelope_report,
    payload_report,
    validate_payload,
    verify_events,
)
from codist.ledger_store import Ledger, verify as verify_ledger

VALIDATOR = {"role": "validator", "id": "codist.supervisor"}
SYSTEM_OBJ = {"kind": "system", "id": "supervisor"}
AT = "2026-11-25T02:33:13+08:00"


def handover_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "from_session": "sup-sess-01",
        "to_session": "sup-sess-02",
        "epoch": 2,
        "mode": "warm",
        "reason": "值班会话交接",
    }
    payload.update(overrides)
    return payload


class SupervisorHandoverEventTest(unittest.TestCase):
    def test_valid_payload_appends_and_passes_ledger_verify_full(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Ledger(root)
            first = store.append(
                "supervisor.handover",
                VALIDATOR,
                SYSTEM_OBJ,
                handover_payload(
                    snapshot={"active_drawing": "DRW-0024", "pending": 1},
                    capability_ref="operator@2026-11-25:supervisor-handover#ARCH33",
                ),
                at=AT,
            )
            second = store.append(
                "supervisor.handover",
                VALIDATOR,
                SYSTEM_OBJ,
                handover_payload(
                    from_session="sup-sess-02",
                    to_session="sup-sess-03",
                    epoch=3,
                    mode="takeover",
                    reason="旧会话失联冷接管",
                    snapshot="reconciled 0 orphans",
                ),
                at=AT,
            )
            self.assertEqual(first["type"], "supervisor.handover")
            self.assertEqual(second["payload"]["mode"], "takeover")
            self.assertEqual(store.verify(), 2)
            self.assertEqual(verify_ledger(root), 2)
            verified = store.verified_events()
            self.assertEqual([event["seq"] for event in verified], [1, 2])
            self.assertEqual(verify_events(verified), 2)
            self.assertEqual(envelope_report(verified)["event_count"], 2)
            self.assertEqual(payload_report(verified), 2)

    def test_missing_to_session_and_invalid_mode_are_refused(self) -> None:
        missing_to = handover_payload()
        del missing_to["to_session"]
        bad_cases = (
            ("missing_to_session", missing_to),
            ("invalid_mode_forced", handover_payload(mode="forced")),
            ("invalid_mode_empty", handover_payload(mode="")),
        )
        for label, bad_payload in bad_cases:
            with self.subTest(case=label):
                with self.assertRaises(LedgerError) as caught:
                    validate_payload("supervisor.handover", bad_payload)
                self.assertIsInstance(caught.exception, PayloadSchemaError)
                with tempfile.TemporaryDirectory() as tmp:
                    store = Ledger(tmp)
                    with self.assertRaises(LedgerError):
                        store.append(
                            "supervisor.handover", VALIDATOR, SYSTEM_OBJ, bad_payload, at=AT
                        )
                    self.assertEqual(store.events(), [])
        with tempfile.TemporaryDirectory() as tmp:
            store = Ledger(tmp)
            with self.assertRaises(CapabilityError):
                store.append(
                    "supervisor.handover",
                    {"role": "worker", "id": "w-01"},
                    SYSTEM_OBJ,
                    handover_payload(),
                    at=AT,
                )

    def test_event_is_registered_in_both_event_types_and_shapes(self) -> None:
        self.assertIn("supervisor.handover", EVENT_TYPES)
        self.assertIn("supervisor.handover", ledger_shapes.SHAPES)
        self.assertEqual(allowed_roles("supervisor.handover"), frozenset({"validator"}))
        shape = ledger_shapes.SHAPES["supervisor.handover"]
        self.assertEqual(
            set(shape.required),
            {"from_session", "to_session", "epoch", "mode", "reason"},
        )
        self.assertEqual(set(shape.optional), {"snapshot", "capability_ref"})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
