"""交付物追溯收据（AC-81 / REQ-62）。

四组判定各有一条真收据：命令型 AC 必须被认领任务的步骤执行（按归一化目标集合，
不按字面字符串）；REQ 认领了就必须有交付物回指（或 infrastructure 登记）；
``traces`` 只证明引用存在，换了无关步骤/测试一律拒；正常图通过。
"""

from __future__ import annotations

import copy
import json
import unittest

from codist.drawing_checks import run_checks

from tests.drawing_support import (
    STRICT_ENTRY_CMD,
    strict_drawing,
    strict_prd_block,
)
from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "executability"
TRACE_CODES = frozenset({
    "E_DELIVERABLE_NO_REQ",
    "E_AC_NOT_EXECUTED",
    "E_TRACE_UNKNOWN",
})


def codes_of(block: dict, prd_block: dict | None = None) -> list[str]:
    findings: list[dict[str, str]] = []
    run_checks(block, strict_prd_block() if prd_block is None else prd_block, findings)
    return sorted(item["code"] for item in findings if item["code"] in TRACE_CODES)


def messages_of(block: dict) -> list[str]:
    findings: list[dict[str, str]] = []
    run_checks(block, strict_prd_block(), findings)
    return [item["message"] for item in findings if item["code"] == "E_AC_NOT_EXECUTED"]


class DeliverableTraceTest(unittest.TestCase):
    def test_compliant_drawing_passes(self) -> None:
        self.assertEqual(codes_of(strict_drawing()), [])

    def test_unrelated_step_is_rejected_and_names_the_ac(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest tests.test_unrelated"
        self.assertEqual(codes_of(block), ["E_AC_NOT_EXECUTED"])
        message = messages_of(block)[0]
        self.assertIn("AC-01", message)
        self.assertIn("tests.test_demo", message)

    def test_verbose_unittest_flag_is_the_same_target(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest -v tests.test_demo"
        self.assertEqual(codes_of(block), [])

    def test_multiple_targets_cover_the_ac(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest -v tests.test_demo tests.test_other"
        )
        self.assertEqual(codes_of(block), [])

    def test_entrypoint_command_ac_is_compared_by_entrypoint(self) -> None:
        prd = strict_prd_block()
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["verify"] = {
                    "kind": "command",
                    "cmd": STRICT_ENTRY_CMD,
                    "expect_exit": 0,
                }
        block = strict_drawing(prd)  # C-02 跑的就是这个入口
        self.assertEqual(codes_of(block, prd), [])

    def test_an_extra_flag_is_not_the_same_entrypoint_call(self) -> None:
        prd = strict_prd_block()
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["verify"] = {
                    "kind": "command",
                    "cmd": STRICT_ENTRY_CMD,
                    "expect_exit": 0,
                }
        block = strict_drawing(prd)
        block["tasks"][0]["steps"][1]["run"]["cmd"] = STRICT_ENTRY_CMD + " --bad"
        self.assertEqual(codes_of(block, prd), ["E_AC_NOT_EXECUTED"])

    def test_discover_scope_is_part_of_the_signature(self) -> None:
        prd = strict_prd_block()
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["verify"] = {
                    "kind": "command",
                    "cmd": "{python} -m unittest discover -s tests",
                    "expect_exit": 0,
                }
        block = strict_drawing(prd)
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest discover -s tests/unit"
        )
        self.assertEqual(codes_of(block, prd), ["E_AC_NOT_EXECUTED"])
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest discover -s tests"
        )
        self.assertEqual(codes_of(block, prd), [])

    def test_unittest_filter_is_part_of_the_signature(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest -k nonexistent tests.test_demo"
        )
        self.assertEqual(codes_of(block), ["E_AC_NOT_EXECUTED"])

    def test_claimed_ac_without_any_step_is_rejected(self) -> None:
        block = strict_drawing()
        block["scope"]["ac_refs"].append("AC-02")
        block["tasks"][0]["traces"]["ac_refs"].append("AC-02")
        self.assertEqual(codes_of(block), ["E_AC_NOT_EXECUTED"])

    def test_req_added_to_traces_without_deliverable_is_rejected(self) -> None:
        block = strict_drawing()
        block["scope"]["req_refs"].append("REQ-02")
        block["tasks"][0]["traces"]["req_refs"].append("REQ-02")
        self.assertEqual(codes_of(block), ["E_DELIVERABLE_NO_REQ"])

    def test_req_covered_when_a_deliverable_points_at_it(self) -> None:
        block = strict_drawing()
        block["scope"]["req_refs"].append("REQ-02")
        block["tasks"][0]["traces"]["req_refs"].append("REQ-02")
        block["tasks"][0]["deliverables"][0]["req_refs"].append("REQ-02")
        self.assertEqual(codes_of(block), [])

    def test_deliverable_without_req_or_infrastructure_is_rejected(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0].pop("req_refs")
        self.assertEqual(codes_of(block), ["E_DELIVERABLE_NO_REQ", "E_DELIVERABLE_NO_REQ"])

    def test_infrastructure_registration_is_accepted(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"].append({
            "id": "D-02",
            "kind": "artifact",
            "name": "临时排障输出",
            "shape": "stdout 摘要，不属于任何 REQ",
            "infrastructure": {"owner": "T01", "reason": "诊断用，随实现退役"},
        })
        self.assertEqual(codes_of(block), [])

    def test_infrastructure_without_reason_is_not_a_deliverable_claim(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0] = {
            "id": "D-01",
            "kind": "api",
            "name": "demo.run",
            "shape": "run(args) -> int",
            "infrastructure": {"owner": "T01"},
        }
        self.assertIn("E_DELIVERABLE_NO_REQ", codes_of(block))

    def test_unknown_req_ref_is_rejected(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["deliverables"][0]["req_refs"] = ["REQ-9999"]
        self.assertIn("E_TRACE_UNKNOWN", codes_of(block))

    def test_three_task_swap_does_not_leak_into_other_tasks(self) -> None:
        block = strict_drawing()
        second = copy.deepcopy(block["tasks"][0])
        second["task_id"] = "T02"
        second["depends_on"] = ["T01"]
        second["declarations"] = {}
        block["tasks"].append(second)
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest tests.test_other"
        codes = codes_of(block)
        self.assertIn("E_AC_NOT_EXECUTED", codes)
        self.assertEqual(codes.count("E_AC_NOT_EXECUTED"), 1)

    def test_fixture_eleven_matches_the_named_case(self) -> None:
        item = json.loads((FIXTURES / "04b-ac-not-executed.json").read_text(encoding="utf-8"))
        self.assertEqual(codes_of(item["block"]), item["expected_codes"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
