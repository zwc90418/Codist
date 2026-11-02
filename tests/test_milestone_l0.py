"""里程碑 L0 收据（AC-84 / REQ-65）：三向闭包缺一条就拒并点名缺的是哪条。

覆盖闭包是纯函数（``closure_model.l0_closure``）：图的 scope 认领 REQ、任务
``traces.ac_refs`` 认领 AC。这里用最小 plan/PRD/图纸夹具把三条方向分别掰断一次，
再证明三向齐全时没有缺口、``deferred`` 计入覆盖但不计已验证。

注意：AC-84 的第一分句「scope 跨到别的里程碑的图被拒」目前没有实现——图纸侧
还没有"scope ⊆ 本图 milestone 的 REQ 子集"这条判定（需要新码 + 契约修订）。
本文件只收口 L0 已有的三向；缺口已记入评审记录，不在这里假装通过。
"""

from __future__ import annotations

import copy
import unittest

from codist import closure_model

PLAN = {
    "milestone": "M2",
    "requirement_milestone": {"REQ-01": "M2", "REQ-02": "M2", "REQ-03": "M1"},
}
PRD = {
    "requirements": [
        {"req_id": "REQ-01", "acceptance": ["AC-01"]},
        {"req_id": "REQ-02", "acceptance": ["AC-02"]},
    ],
    "acceptance": [{"ac_id": "AC-01"}, {"ac_id": "AC-02"}],
}


def drawing_block() -> dict:
    return {
        "drawing_id": "DRW-0001",
        "milestone": "M2",
        "scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]},
        "tasks": [{
            "task_id": "T01",
            "traces": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]},
        }],
    }


def _gaps(plan: dict, prd: dict, drawings: list[dict], deferred: dict | None = None):
    findings = closure_model.l0_closure(plan, prd, drawings, deferred or {})
    return [item for item in findings if item.get("gap")]


class L0Test(unittest.TestCase):
    def test_three_way_coverage_is_green(self) -> None:
        self.assertEqual(_gaps(PLAN, PRD, [drawing_block()]), [])

    def test_missing_req_coverage_is_rejected_and_named(self) -> None:
        block = drawing_block()
        block["scope"]["req_refs"].remove("REQ-02")
        gaps = _gaps(PLAN, PRD, [block])
        self.assertEqual([item["subject"] for item in gaps], ["REQ-02"])
        self.assertIn("scope.req_refs", gaps[0]["detail"])

    def test_missing_ac_claim_is_rejected_and_named(self) -> None:
        block = drawing_block()
        block["tasks"][0]["traces"]["ac_refs"].remove("AC-02")
        gaps = _gaps(PLAN, PRD, [block])
        self.assertEqual([item["subject"] for item in gaps], ["AC-02"])
        self.assertIn("traces.ac_refs", gaps[0]["detail"])

    def test_both_directions_can_fail_at_once(self) -> None:
        block = drawing_block()
        block["scope"]["req_refs"].remove("REQ-02")
        block["tasks"][0]["traces"]["ac_refs"].remove("AC-01")
        gaps = _gaps(PLAN, PRD, [block])
        self.assertEqual(sorted(item["subject"] for item in gaps), ["AC-01", "REQ-02"])

    def test_deferred_counts_for_coverage_but_not_as_verified(self) -> None:
        block = drawing_block()
        block["scope"]["req_refs"].remove("REQ-02")
        block["tasks"][0]["traces"]["ac_refs"].remove("AC-02")
        deferred = {
            "deferred": [{"req_refs": ["REQ-02"], "owner": "supervisor",
                          "due_milestone": "M3", "destination": "M3 的图"}],
            "ac_deferred": [{"ac_id": "AC-02", "owner": "supervisor",
                             "due_milestone": "M3", "destination": "M3 的图"}],
        }
        findings = closure_model.l0_closure(PLAN, PRD, [block], deferred)
        self.assertEqual([item for item in findings if item.get("gap")], [])
        deferred_items = [item for item in findings if item.get("deferred")]
        self.assertEqual(sorted(item["subject"] for item in deferred_items), ["AC-02", "REQ-02"])
        self.assertTrue(all(item["owner"] == "supervisor" for item in deferred_items))
        self.assertTrue(all(item["due_milestone"] == "M3" for item in deferred_items))

    def test_empty_milestone_is_a_gap_not_silent_green(self) -> None:
        plan = {"milestone": "M2", "requirement_milestone": {"REQ-03": "M1"}}
        self.assertEqual(
            [item["subject"] for item in _gaps(plan, PRD, [])], ["M2"])

    def test_req_missing_from_prd_is_a_gap(self) -> None:
        prd = copy.deepcopy(PRD)
        prd["requirements"] = [item for item in prd["requirements"]
                               if item["req_id"] != "REQ-02"]
        gaps = _gaps(PLAN, prd, [drawing_block()])
        self.assertEqual([item["subject"] for item in gaps], ["REQ-02"])
        self.assertIn("不在 PRD", gaps[0]["detail"])


if __name__ == "__main__":
    unittest.main()
