"""AC-82 / REQ-63：公共能力覆盖棘轮（DRW-0013 T01）。

六组断言，全部离线、确定性：

1. 冻结基线集合 == 当前枚举集合（码表 + 各 CLI subparsers/开关）；
2. 新增未认领的码被拒，补 REQ/AC 认领后放行；
3. 本图引入的未认领开关/子命令被拒，登记 infrastructure 后放行；
4. 把冻结基线整批再登记成 infrastructure 被拒；
5. 同一 owner 第 11 条 infrastructure 被拒；
6. 基线内既有条目与旧图只写 owner/reason 的交付物不影响注册。
"""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from codist import drawing
from codist.checklist import (
    BASELINE_SCHEMA,
    capability_ratchet,
    check_capabilities,
    enumerate_inventory,
    load_baseline,
    unclaimed_capabilities,
)
from codist.drawing_parse import parse_document

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "capability-trace"


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _block(path: Path) -> dict:
    block, findings = parse_document(path.read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


class BaselineMatchesEnumerationTest(unittest.TestCase):
    def test_baseline_is_exactly_the_current_inventory(self) -> None:
        items, error = load_baseline(ROOT)
        self.assertEqual(error, "")
        assert items is not None
        baseline = {item["capability"] for item in items}
        current = set(enumerate_inventory())
        self.assertEqual(baseline, current, "基线必须与当前枚举逐条相等，不能随手加条目洗掉新能力")

    def test_every_baseline_item_has_owner_and_due(self) -> None:
        data = _json(ROOT / "docs" / "capability-baseline.json")
        self.assertEqual(data["schema"], BASELINE_SCHEMA)
        self.assertEqual(data["ratchet"]["total"], len(data["items"]))
        for item in data["items"]:
            self.assertIn(item["kind"], {"code", "cli"})
            self.assertTrue(item["owner"].strip())
            self.assertTrue(item["due"].strip())


class RepoLevelRatchetTest(unittest.TestCase):
    """码表级枚举：新增能力要么被 REQ/AC 认领，要么被某张图登记成 infrastructure。"""

    def setUp(self) -> None:
        self.inventory = _json(FIXTURES / "inventory.json")["items"]
        baseline = _json(FIXTURES / "baseline.json")
        self.baseline = [item["capability"] for item in baseline["items"]]
        self.claims = _json(FIXTURES / "claims.json")["claims"]

    def test_unclaimed_new_code_is_rejected(self) -> None:
        findings = unclaimed_capabilities(self.inventory + ["code:E_NEW"], self.baseline, self.claims)
        self.assertEqual(_codes(findings), [])
        unclaimed = unclaimed_capabilities(
            self.inventory + ["code:E_NEW_UNCLAIMED"], self.baseline, self.claims
        )
        self.assertEqual(_codes(unclaimed), ["E_DELIVERABLE_NO_REQ"])
        self.assertIn("code:E_NEW_UNCLAIMED", unclaimed[0]["message"])

    def test_req_claim_makes_a_new_code_pass(self) -> None:
        findings = unclaimed_capabilities(
            self.inventory + ["code:E_NEW"], self.baseline, self.claims
        )
        self.assertEqual(findings, [])

    def test_unclaimed_new_switch_is_rejected_and_infrastructure_makes_it_pass(self) -> None:
        switch = "cli:codist.sample#opt:--new"
        self.assertEqual(
            _codes(unclaimed_capabilities(self.inventory + [switch], self.baseline, self.claims)),
            [],
        )
        other = "cli:codist.sample#opt:--other"
        rejected = unclaimed_capabilities(self.inventory + [other], self.baseline, self.claims)
        self.assertEqual(_codes(rejected), ["E_DELIVERABLE_NO_REQ"])
        self.assertIn(other, rejected[0]["message"])

    def test_new_subcommand_without_claim_is_rejected(self) -> None:
        subcommand = "cli:codist.sample#bogus"
        rejected = unclaimed_capabilities(self.inventory + [subcommand], self.baseline, {})
        self.assertEqual(_codes(rejected), ["E_DELIVERABLE_NO_REQ"])


class DrawingRatchetTest(unittest.TestCase):
    def test_bulk_reregistration_of_the_baseline_is_rejected(self) -> None:
        infrastructure = [
            {"capability": capability, "owner": "supervisor", "reason": "整批登记"}
            for capability in self._baseline()
        ]
        findings = capability_ratchet(self._baseline(), self._baseline(), infrastructure)
        self.assertEqual(len(findings), len(infrastructure))
        self.assertEqual(set(_codes(findings)), {"E_DECISION_REOPENED"})
        for finding in findings:
            self.assertIn("冻结基线", finding["message"])

    def test_eleventh_infrastructure_for_one_owner_is_rejected(self) -> None:
        inventory = [f"code:E_BULK{number:02d}" for number in range(1, 12)]
        infrastructure = [
            {"capability": capability, "owner": "supervisor", "reason": "批量"}
            for capability in inventory
        ]
        findings = capability_ratchet(inventory, [], infrastructure)
        self.assertEqual(_codes(findings), ["E_FIELD_OUT_OF_RANGE"])
        self.assertIn("超过 10 条", findings[0]["message"])
        self.assertIn("code:E_BULK11", findings[0]["message"])

    def test_baseline_entries_do_not_block_registration(self) -> None:
        block = {
            "schema": "codist/drawing@6",
            "tasks": [
                {
                    "task_id": "T01",
                    "deliverables": [
                        {
                            "id": "D-01",
                            "kind": "artifact",
                            "name": "src/codist/legacy.py",
                            "infrastructure": {"owner": "supervisor", "reason": "存量交付物"},
                        }
                    ],
                }
            ],
        }
        findings: list[dict[str, str]] = []
        check_capabilities(block, findings, ROOT)
        self.assertEqual(findings, [])

    def test_unclaimed_capability_in_a_drawing_is_rejected(self) -> None:
        block = _block(FIXTURES / "bad" / "drawings" / "DRW-9001.md")
        findings: list[dict[str, str]] = []
        check_capabilities(block, findings, FIXTURES / "bad")
        self.assertEqual(_codes(findings), ["E_DELIVERABLE_NO_REQ"])
        self.assertIn("code:E_NOT_IN_BASELINE", findings[0]["message"])

    def test_bad_drawing_fixture_is_rejected_by_the_cli(self) -> None:
        path = FIXTURES / "bad" / "drawings" / "DRW-9001.md"
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = drawing.main([
                "check", "--stage", "list", str(path), "--root", str(FIXTURES / "bad")
            ])
        self.assertEqual(code, 2)
        self.assertIn("E_DELIVERABLE_NO_REQ", out.getvalue())

    def _baseline(self) -> list[str]:
        data = _json(FIXTURES / "baseline.json")
        return [item["capability"] for item in data["items"]]


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
