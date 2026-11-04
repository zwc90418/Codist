"""``@5`` 有序多跳解析链的收据（REQ-90 / AC-109）。

判据分三层：

- 纯函数层：``entry_authority.check_ordered`` 对顺序、漏跳、多跳、重复、未知任务、
  自跳、上限与成环的判定；
- 图纸层：``check_selfproof`` 对 ``@5`` 创建形式入口的接线；
- 契约层：``@4`` 仍是字符串（数组被拒）、``@5`` 首次注册必须、``audit`` 按 ``@5`` 体检。
"""

from __future__ import annotations

import copy
import unittest

from codist import drawing_audit, entry_authority
from codist.declarations import register_check
from codist.drawing_selfproof import check_selfproof
from codist.drawing_schema import check_structure
from codist.drawing import validate_machine

from tests.drawing_support import (
    compliant_drawing,
    compliant_task,
    minimal_drawing,
    minimal_task,
    sample_block,
    strict_prd_block,
)
from tests.support import codes_of


def edge(source: str, target: str, ident: str = "W-01") -> dict:
    return {"id": ident, "from": source, "to": target}


def chain_of(owners: list[str], *, created_by: str = "T01") -> tuple[list[dict], dict[str, str], set[str]]:
    """按给定属主顺序造一条 EP-01 → s0 → s1 … 的链；返回 (wiring, owners, tasks)。"""
    wiring = [edge("entrypoint:EP-01", "mod0#run")]
    owners_map = {"mod0#run": created_by}
    tasks = {created_by}
    for index, owner in enumerate(owners, start=1):
        wiring.append(edge(f"mod{index - 1}#run", f"mod{index}#run", f"W-{index + 1:02d}"))
        owners_map[f"mod{index}#run"] = owner
        tasks.add(owner)
    return wiring, owners_map, tasks


def ordered(wiring, owners, resolution, *, created_by="T01", tasks=None):
    return entry_authority.check_ordered(
        "EP-01",
        created_by,
        resolution,
        wiring,
        owners,
        tasks if tasks is not None else {"T01"},
        "/architecture/entrypoints/0",
    )


class OrderedChainTest(unittest.TestCase):
    def test_two_hops_in_declared_order_pass(self) -> None:
        wiring, owners, tasks = chain_of(["T02", "T03"])
        self.assertEqual(ordered(wiring, owners, ["T02", "T03"], tasks=tasks), [])

    def test_first_touch_order_is_the_declared_order(self) -> None:
        wiring, owners, tasks = chain_of(["T03", "T02"])
        self.assertEqual(ordered(wiring, owners, ["T03", "T02"], tasks=tasks), [])

    def test_order_mismatch_is_rejected_with_expected_order(self) -> None:
        wiring, owners, tasks = chain_of(["T02", "T03"])
        findings = ordered(wiring, owners, ["T03", "T02"], tasks=tasks)
        self.assertEqual([item["code"] for item in findings], ["E_RESOLUTION_ORDER"])
        self.assertIn("T02 → T03", findings[0]["message"])

    def test_missing_hop_keeps_the_legacy_cross_authority_code(self) -> None:
        wiring, owners, tasks = chain_of(["T02", "T03"])
        findings = ordered(wiring, owners, ["T02"], tasks=tasks)
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_CROSS_AUTHORITY"])
        self.assertIn("T03", findings[0]["message"])

    def test_padding_a_task_that_owns_nothing_is_rejected(self) -> None:
        wiring, owners, tasks = chain_of(["T02"])
        findings = ordered(wiring, owners, ["T02", "T04"], tasks=tasks | {"T04"})
        self.assertEqual([item["code"] for item in findings], ["E_RESOLUTION_ORDER"])
        self.assertIn("T04", findings[0]["message"])

    def test_duplicate_hop_is_rejected(self) -> None:
        wiring, owners, tasks = chain_of(["T02"])
        findings = ordered(wiring, owners, ["T02", "T02"], tasks=tasks)
        self.assertEqual([item["code"] for item in findings], ["E_RESOLUTION_CHAIN"])
        self.assertIn("重复", findings[0]["message"])

    def test_unknown_task_is_rejected(self) -> None:
        wiring, owners, tasks = chain_of(["T02"])
        findings = ordered(wiring, owners, ["T02", "T99"], tasks=tasks)
        self.assertEqual([item["code"] for item in findings], ["E_RESOLUTION_CHAIN"])
        self.assertIn("T99", findings[0]["message"])

    def test_created_by_cannot_be_its_own_hop(self) -> None:
        wiring, owners, tasks = chain_of(["T02"])
        findings = ordered(wiring, owners, ["T02", "T01"], tasks=tasks)
        self.assertEqual([item["code"] for item in findings], ["E_RESOLUTION_CHAIN"])
        self.assertIn("created_by", findings[0]["message"])

    def test_more_than_eight_hops_is_rejected(self) -> None:
        owners = [f"T{index:02d}" for index in range(2, 11)]
        wiring, owners_map, tasks = chain_of(owners)
        findings = ordered(wiring, owners_map, owners, tasks=tasks)
        self.assertEqual([item["code"] for item in findings], ["E_RESOLUTION_CHAIN"])
        self.assertIn("8", findings[0]["message"])

    def test_cycle_in_the_reachable_chain_is_rejected(self) -> None:
        wiring = [
            edge("entrypoint:EP-01", "a#x"),
            edge("a#x", "b#y"),
            edge("b#y", "a#x"),
        ]
        owners = {"a#x": "T01", "b#y": "T02"}
        findings = ordered(wiring, owners, ["T02"], tasks={"T01", "T02"})
        self.assertEqual([item["code"] for item in findings], ["E_RESOLUTION_CHAIN"])
        self.assertIn("成环", findings[0]["message"])

    def test_single_string_is_still_a_valid_single_hop(self) -> None:
        wiring, owners, tasks = chain_of(["T02"])
        self.assertEqual(ordered(wiring, owners, "T02", tasks=tasks), [])

    def test_string_cannot_hide_a_second_hop(self) -> None:
        wiring, owners, tasks = chain_of(["T02", "T03"])
        findings = ordered(wiring, owners, "T02", tasks=tasks)
        self.assertEqual([item["code"] for item in findings], ["E_ENTRY_CROSS_AUTHORITY"])

    def test_no_resolution_is_fine_when_the_chain_stays_single_owner(self) -> None:
        wiring, owners, tasks = chain_of([])
        self.assertEqual(ordered(wiring, owners, [], tasks=tasks), [])


def multi_hop_drawing() -> dict:
    """``@5`` 图纸：EP-01 的链依次穿过 T01 → T02 → T03。"""
    block = compliant_drawing()
    t02 = minimal_task("T02", depends_on=("T01",), authority=("demo.late#run",))
    t03 = minimal_task("T03", depends_on=("T02",), authority=("demo.later#run",))
    for task in (t02, t03):
        task["traces"] = copy.deepcopy(block["tasks"][0]["traces"])
        task["deliverables"][0]["req_refs"] = list(block["tasks"][0]["traces"]["req_refs"])
    block["tasks"].extend([t02, t03])
    block["architecture"]["modules"].extend([
        {
            "id": "demo.late",
            "layer": "domain",
            "path_prefix": "src/codist/demo_late.py",
            "responsibility": "第二跳",
            "change_reason": "多跳链夹具",
        },
        {
            "id": "demo.later",
            "layer": "domain",
            "path_prefix": "src/codist/demo_later.py",
            "responsibility": "第三跳",
            "change_reason": "多跳链夹具",
        },
    ])
    block["architecture"]["wiring"].extend([
        {
            "id": "W-02",
            "from": "demo.domain#run",
            "to": "demo.late#run",
            "negative_case": "坏参数返回 2",
            "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
            "negative": {"cmd": "{python} -m codist.demo run --bad", "expect_exit": 2},
        },
        {
            "id": "W-03",
            "from": "demo.late#run",
            "to": "demo.later#run",
            "negative_case": "坏参数返回 2",
            "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
            "negative": {"cmd": "{python} -m codist.demo run --bad", "expect_exit": 2},
        },
    ])
    block["architecture"]["entrypoints"][0]["resolution_by"] = ["T02", "T03"]
    return block


class SelfproofIntegrationTest(unittest.TestCase):
    def test_declared_order_passes_selfproof(self) -> None:
        block = multi_hop_drawing()
        findings: list[dict[str, str]] = []
        check_selfproof(block, sample_block(), findings)
        self.assertEqual(codes_of(findings), [])

    def test_wrong_order_is_reported_by_selfproof(self) -> None:
        block = multi_hop_drawing()
        block["architecture"]["entrypoints"][0]["resolution_by"] = ["T03", "T02"]
        findings: list[dict[str, str]] = []
        check_selfproof(block, sample_block(), findings)
        self.assertEqual(codes_of(findings), ["E_RESOLUTION_ORDER"])

    def test_at5_block_is_clean_at_list_stage(self) -> None:
        block = multi_hop_drawing()
        self.assertEqual(
            validate_machine(block, stage="list", prd_block=sample_block()), []
        )


class SchemaGateTest(unittest.TestCase):
    def test_at5_requires_an_array_or_a_single_string(self) -> None:
        block = minimal_drawing(sample_block(), schema="codist/drawing@5")
        entry = block["architecture"]["entrypoints"][0]
        entry["resolution_by"] = "T01"
        findings: list[dict[str, str]] = []
        check_structure(block, "list", findings)
        self.assertEqual(codes_of(findings), [])
        entry["resolution_by"] = ["T01"]
        findings = []
        check_structure(block, "list", findings)
        self.assertEqual(codes_of(findings), [])
        entry["resolution_by"] = [""]
        findings = []
        check_structure(block, "list", findings)
        self.assertEqual(codes_of(findings), ["E_TYPE_MISMATCH"])

    def test_at4_rejects_the_array_form(self) -> None:
        block = minimal_drawing(sample_block(), schema="codist/drawing@4")
        block["architecture"]["entrypoints"][0]["resolution_by"] = ["T01"]
        findings: list[dict[str, str]] = []
        check_structure(block, "list", findings)
        self.assertEqual(codes_of(findings), ["E_TYPE_MISMATCH"])

    def test_first_registration_must_be_latest(self) -> None:
        findings: list[dict[str, str]] = []
        register_check(
            minimal_drawing(sample_block(), schema="codist/drawing@4"),
            events=[],
            entries=[],
            missing=[],
            require_checks=False,
            findings=findings,
        )
        self.assertEqual(codes_of(findings), ["E_CHECK_MISSING"])
        findings = []
        register_check(
            minimal_drawing(sample_block(), schema="codist/drawing@5"),
            events=[],
            entries=[],
            missing=[],
            require_checks=False,
            findings=findings,
        )
        self.assertEqual(codes_of(findings), ["E_CHECK_MISSING"])
        findings = []
        register_check(
            minimal_drawing(sample_block(), schema="codist/drawing@6"),
            events=[],
            entries=[],
            missing=[],
            require_checks=False,
            findings=findings,
        )
        self.assertEqual(findings, [])

    def test_audit_floor_is_still_at5(self) -> None:
        self.assertEqual(drawing_audit.AS_IF_VERSION, 5)
        self.assertEqual(drawing_audit.AS_IF_SCHEMA, "codist/drawing@5")
        self.assertEqual(
            drawing_audit.audit_version(minimal_drawing(schema="codist/drawing@5")), 5
        )
        self.assertEqual(
            drawing_audit.audit_version(minimal_drawing(schema="codist/drawing@6")), 6
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
