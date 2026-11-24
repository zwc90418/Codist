"""R05A T02：ADR 两位/三位编号格式校验与同版 ARCH pin 回归测试。"""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from codist import drawing_arch_pin, drawing_codes, drawing_relations, drawing_schema
from codist.ledger_store import Ledger

from tests import arch_support, change_support


class AdrIdFormatTest(unittest.TestCase):
    def _check_adr_id(self, adr_id: str) -> list[str]:
        block = {
            "drawing_id": "DRW-0001",
            "milestone": "M8",
            "tasks": [{"task_id": "T01"}],
            "architecture": {
                "entrypoints": [{"id": "EP-01"}],
                "wiring": [{"id": "W-01"}],
                "adr": [{"id": adr_id, "decision": "keep", "reversible": True}],
            },
        }
        findings: list[dict[str, str]] = []
        drawing_schema.check_ids(block, findings)
        return [item["code"] for item in findings]

    def test_two_and_three_digit_adr_ids_pass_schema(self) -> None:
        for adr_id in ("ADR-01", "ADR-001"):
            with self.subTest(adr_id=adr_id):
                self.assertNotIn("E_ID_FORMAT", self._check_adr_id(adr_id))

    def test_one_and_four_digit_adr_ids_fail_schema(self) -> None:
        for adr_id in ("ADR-1", "ADR-0001", "ADR-０１"):
            with self.subTest(adr_id=adr_id):
                self.assertIn("E_ID_FORMAT", self._check_adr_id(adr_id))

    def test_e_arch_stale_fix_lists_both_causes(self) -> None:
        fix = drawing_codes.DRAWING_CODES["E_ARCH_STALE"].fix
        self.assertIn("升版", fix)
        self.assertIn("同版", fix)
        self.assertIn("architecture.adr", fix)

    def test_same_rev_arch_with_two_digit_adr_and_three_digit_pin_no_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = change_support.seed_project(root)
            arch_block = copy.deepcopy(arch_support.TEST_ARCH_BLOCK)
            arch_block["arch_id"] = "ARCH-9002"
            arch_block["adrs"] = [
                {
                    "id": "ADR-01",
                    "gap": "两位 ADR 历史快照",
                    "options": "两位/三位",
                    "decision": "两位兼容三位",
                    "owner": "operator",
                    "revisit": "无",
                }
            ]
            arch_hash = arch_support.install(root, block=arch_block)
            block = change_support.base_block(prd)
            block["architecture"]["arch"] = {
                "arch_id": arch_block["arch_id"],
                "revision": arch_block["revision"],
                "hash": arch_hash,
            }
            block["architecture"]["adr"] = [
                {"id": "ADR-001", "decision": "两位兼容三位", "reversible": True}
            ]
            block = change_support.resign(block)
            change_support.write_candidate(root, block)
            id_findings: list[dict[str, str]] = []
            drawing_schema.check_ids(block, id_findings)
            self.assertEqual(id_findings, [])
            rel_findings: list[dict[str, str]] = []
            drawing_relations.check_relations(block, rel_findings, root)
            self.assertEqual(rel_findings, [])
            events = Ledger(root).verified_events()
            pin_findings: list[dict[str, str]] = []
            drawing_arch_pin.check_arch_pin(block, pin_findings, root, events=events)
            self.assertNotIn("E_ARCH_STALE", [item["code"] for item in pin_findings])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
