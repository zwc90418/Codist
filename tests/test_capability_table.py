"""REQ-03 的能力表闭集：事件闭集里的每个类型逐个登记发起者，未登记类型为空集。"""

from __future__ import annotations

import tempfile
import unittest

from codist import ledger_core
from codist.ledger_core import (
    EVENT_TYPES,
    CapabilityError,
    LedgerError,
    allowed_roles,
)
from codist.ledger_store import Ledger

# rev21 之前就登记过的十条映射；补表时一条都不许改。
LEGACY = {
    "prd.registered": {"validator"},
    "drawing.validated": {"validator"},
    "drawing.rejected": {"validator"},
    "proposal.raised": {"worker"},
    "note.recorded": {"worker"},
    "finding.disputed": {"worker"},
    "review.received": {"reviewer"},
    "milestones.confirmed": {"validator"},
    "capability.denied": {"validator"},
    "system.recovered": {"validator"},
}


class CapabilityTableTest(unittest.TestCase):
    def test_table_covers_every_event_type(self) -> None:
        covered = {item for item in EVENT_TYPES if allowed_roles(item)}
        self.assertEqual(covered, set(EVENT_TYPES))
        # 闭集规模只从常量派生：能力表覆盖数与 len(EVENT_TYPES) 必须一致。
        self.assertEqual(len(EVENT_TYPES), len(covered), "闭集规模必须等于能力表覆盖数")

    def test_legacy_mappings_are_unchanged(self) -> None:
        for event_type, roles in LEGACY.items():
            with self.subTest(event_type=event_type):
                self.assertEqual(set(allowed_roles(event_type)), roles)

    def test_unknown_type_allows_nobody(self) -> None:
        for name in ("not.a.type", "", "TASK.COMPLETED", "task.complete"):
            with self.subTest(name=name):
                self.assertEqual(allowed_roles(name), frozenset())

    def test_every_type_has_a_named_role(self) -> None:
        for event_type in sorted(EVENT_TYPES):
            with self.subTest(event_type=event_type):
                roles = allowed_roles(event_type)
                self.assertTrue(roles, event_type)
                self.assertLessEqual(roles, ledger_core.ROLES)


class AppendRejectionTest(unittest.TestCase):
    def test_append_unknown_type_reports_capability(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            with self.assertRaises(LedgerError) as caught:
                ledger.append("not.a.type", {"role": "supervisor", "id": "x"},
                              {"kind": "task", "id": "T01"}, {})
            self.assertEqual(caught.exception.code, "E_CAPABILITY")

    def test_append_wrong_role_reports_capability(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            with self.assertRaises(CapabilityError) as caught:
                ledger.append("task.completed", {"role": "validator", "id": "x"},
                              {"kind": "task", "id": "T01"}, {})
            self.assertEqual(caught.exception.code, "E_CAPABILITY")


if __name__ == "__main__":
    unittest.main()
