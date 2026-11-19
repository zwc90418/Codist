"""入口调用链属主收据（AC-74 / REQ-58）。

判定是调用链级的：从入口沿 wiring 走到底，链上每个 ``模块#符号`` 都必须由
``created_by`` 拥有；声明 ``resolution_by`` 后，该任务拥有的符号才放行。
"""

from __future__ import annotations

import unittest
from datetime import date

from codist.code_registry import KNOWN_REJECT_CODES
from codist import entry_authority
from codist.drawing_checks import run_checks

from tests.drawing_support import strict_prd_block, two_task_drawing


def edge(source: str, target: str) -> dict:
    return {"id": "W-01", "from": source, "to": target}


class ChainTest(unittest.TestCase):
    def test_chain_walks_transitively_and_skips_entrypoint_nodes(self) -> None:
        wiring = [
            edge("entrypoint:EP-01", "closure#main"),
            edge("closure#main", "closure_model#l0_closure"),
            edge("closure#main", "closure_model#l1_closure"),
            edge("entrypoint:EP-02", "closure#confirm"),
        ]
        self.assertEqual(
            entry_authority.chain("EP-01", wiring),
            ["closure#main", "closure_model#l0_closure", "closure_model#l1_closure"],
        )

    def test_chain_is_cycle_safe(self) -> None:
        wiring = [edge("a#x", "b#y"), edge("b#y", "a#x"), edge("entrypoint:EP-01", "a#x")]
        self.assertEqual(entry_authority.chain("EP-01", wiring), ["a#x", "b#y"])

    def test_cross_authority_is_rejected_with_owner_named(self) -> None:
        owners = {"closure#main": "T02", "ledger_core#validate_payload": "T01"}
        symbols = ["closure#main", "ledger_core#validate_payload"]
        findings = entry_authority.check("EP-01", "T02", symbols, owners, "/architecture/entrypoints/0")
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_CROSS_AUTHORITY"])
        message = findings[0]["message"]
        self.assertIn("ledger_core#validate_payload", message)
        self.assertIn("T01", message)
        self.assertIn("T02", message)

    def test_resolution_by_allows_a_dual_owner(self) -> None:
        owners = {"closure#main": "T02", "ledger_core#validate_payload": "T01"}
        symbols = ["closure#main", "ledger_core#validate_payload"]
        findings = entry_authority.check(
            "EP-01", "T02", symbols, owners, "/architecture/entrypoints/0", resolution_by="T01"
        )
        self.assertEqual(findings, [])

    def test_resolution_by_only_covers_the_named_task(self) -> None:
        owners = {"a#x": "T01", "b#y": "T03"}
        findings = entry_authority.check(
            "EP-01", "T02", ["a#x", "b#y"], owners, "/architecture/entrypoints/0", resolution_by="T01"
        )
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_CROSS_AUTHORITY"])
        self.assertIn("b#y", findings[0]["message"])

    def test_symbols_without_owner_are_left_to_orphan_check(self) -> None:
        self.assertEqual(
            entry_authority.check("EP-01", "T01", ["unknown#symbol"], {}, "/architecture/entrypoints/0"),
            [],
        )

    def test_missing_creator_is_left_to_the_unknown_creator_check(self) -> None:
        self.assertEqual(
            entry_authority.check("EP-01", None, ["a#x"], {"a#x": "T01"}, "/architecture/entrypoints/0"),
            [],
        )

    def test_drawing_validation_rejects_a_cross_authority_chain(self) -> None:
        block = two_task_drawing()
        block["architecture"]["wiring"].append({
            "id": "W-03",
            "from": "demo.domain#run",
            "to": "demo.late#run",
            "negative_case": "坏参数返回 2",
            "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
            "negative": {"cmd": "{python} -m codist.demo run --bad", "expect_exit": 2},
        })
        findings: list[dict[str, str]] = []
        run_checks(block, strict_prd_block(), findings, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(
            [item["code"] for item in findings if item["code"] == "E_ENTRY_CROSS_AUTHORITY"],
            ["E_ENTRY_CROSS_AUTHORITY"],
        )
        self.assertIn("demo.late#run", findings[-1]["message"])

    def test_drawing_validation_accepts_a_declared_dual_owner(self) -> None:
        block = two_task_drawing()
        block["architecture"]["wiring"].append({
            "id": "W-03",
            "from": "demo.domain#run",
            "to": "demo.late#run",
            "negative_case": "坏参数返回 2",
            "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
            "negative": {"cmd": "{python} -m codist.demo run --bad", "expect_exit": 2},
        })
        entry = block["architecture"]["entrypoints"][0]
        entry["resolution_by"] = ["T02"]  # @5：解析归 T02，行为仍归 T01
        self.assertEqual(entry["created_by"], "T01")
        findings: list[dict[str, str]] = []
        run_checks(block, strict_prd_block(), findings, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(findings, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
