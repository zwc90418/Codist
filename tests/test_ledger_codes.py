"""账本码表闭集与修复建议。"""

from __future__ import annotations

import tempfile
import unittest

from codist.ledger_codes import LEDGER_CODES, spec
from codist.ledger_core import CapabilityError, LedgerError, allowed_roles
from codist.ledger_store import Ledger


class LedgerCodesTest(unittest.TestCase):
    def test_closed_codes_have_actionable_fix(self) -> None:
        self.assertEqual(set(LEDGER_CODES), {
            "E_LEDGER_MISSING", "E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH", "E_CAPABILITY",
            "E_LEDGER_BUSY",
        })
        for code in sorted(LEDGER_CODES):
            with self.subTest(code=code):
                self.assertGreater(len(spec(code)["fix"].strip()), 12)
                error = LedgerError("fixture", code=code)
                self.assertEqual((error.code, error.detail), (code, "fixture"))

    def test_usage_and_unknown_codes_are_rejected(self) -> None:
        for code in ("E_USAGE", "E_UNKNOWN"):
            with self.subTest(code=code), self.assertRaises(KeyError):
                spec(code)

    def test_capability_error_preserves_legacy_type_and_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CapabilityError) as caught:
                Ledger(tmp).append("prd.registered", {"role": "worker", "id": "wk"}, {"kind": "prd", "id": "PRD-0001"}, {})
            self.assertIsInstance(caught.exception, LedgerError)
            self.assertEqual(caught.exception.code, "E_CAPABILITY")

    def test_system_recovered_allows_only_validator(self) -> None:
        self.assertEqual(allowed_roles("system.recovered"), frozenset({"validator"}))

    def test_validator_can_append_system_recovered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            event = ledger.append(
                "system.recovered", {"role": "validator", "id": "codist.ledger"},
                {"kind": "system", "id": "ledger"},
                {"head_seq": 3, "head_last_hash": "f" * 64, "chain_len": 3},
            )
            self.assertEqual(event["type"], "system.recovered")
            self.assertEqual(ledger.last(), event)
            self.assertEqual(ledger.verify(), 1)

    def test_worker_and_system_cannot_append_system_recovered(self) -> None:
        for role in ("worker", "system"):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as tmp:
                ledger = Ledger(tmp)
                with self.assertRaises(CapabilityError) as caught:
                    ledger.append(
                        "system.recovered", {"role": role, "id": "codist.ledger"},
                        {"kind": "system", "id": "ledger"}, {},
                    )
                self.assertEqual(caught.exception.code, "E_CAPABILITY")
                # AC-05：拒绝本身留痕（恰一条 capability.denied，不写被尝试的事件）
                events = ledger.events()
                self.assertEqual([event["type"] for event in events], ["capability.denied"])
                self.assertEqual(events[0]["payload"]["attempted_type"], "system.recovered")
                self.assertEqual(events[0]["payload"]["actor_role"], role)


if __name__ == "__main__":
    unittest.main()
