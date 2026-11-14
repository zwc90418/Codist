"""AC-164 / REQ-139：争议裁决合同（M6 只落合同，M7 实现）。

两半：

- ``Dispute``：c1 督导裁决后按结论推进；c2 只有争议方仍反驳才
  ``BLOCK_VERDICT_CONFLICT`` 问人；c3 未裁决不得改变任务状态；c4 发回证据自查
  计**一次**重派。
- ``DisputeFilter``：机械筛先于督导判；督导通道不得与 findings 同源；只有仍反驳
  才问人。

合同是 :mod:`codist.review` 里的纯函数/内存对象：不落账、不发唤醒、不推进真实
任务状态（那归 M7）。本文件只断言，不伪造。
"""

from __future__ import annotations

import unittest

from codist import review

FINDING = {
    "severity": "P2", "code": "E_FIELD_MISSING", "path": "/a",
    "message": "这条 finding 不成立（夹具）",
}
EVIDENCE = ["reviews/RV/argue/f-01.md", "reqdiscuss/codist/2026-11-11-m6-review.md#argue"]


def _case(case_id: str = "C-1") -> review.DisputeCase:
    return review.open_dispute(
        case_id, FINDING, findings_channel="codex", evidence=EVIDENCE,
    )


class Dispute(unittest.TestCase):
    def test_c1(self) -> None:
        """c1：督导裁决后按结论推进（accepted 清 finding，rejected 回派工）。"""
        accepted = _case()
        review.supervisor_judge(accepted, verdict="accepted", channel="supervisor")
        review.conflict_decision(accepted, still_objecting=False)
        self.assertEqual(review.apply_outcome(accepted, task_state="dispatched"),
                         "finding-cleared")
        rejected = _case("C-2")
        review.supervisor_judge(rejected, verdict="rejected", channel="supervisor")
        review.conflict_decision(rejected, still_objecting=False)
        self.assertEqual(review.apply_outcome(rejected, task_state="dispatched"),
                         "dispatching")
        # 裁决前后任务状态只由 apply_outcome 按结论给出，合同里没有第二条路径。
        self.assertEqual(accepted.verdict, "accepted")
        self.assertEqual(rejected.verdict, "rejected")

    def test_c2(self) -> None:
        """c2：只有争议方仍反驳才 BLOCK_VERDICT_CONFLICT 问人。"""
        case = _case()
        review.supervisor_judge(case, verdict="rejected", channel="supervisor")
        quiet = review.conflict_decision(case, still_objecting=False)
        self.assertFalse(quiet["ask_human"])
        self.assertEqual(quiet["code"], "")
        other = _case("C-2")
        review.supervisor_judge(other, verdict="rejected", channel="supervisor")
        conflict = review.conflict_decision(other, still_objecting=True)
        self.assertTrue(conflict["ask_human"])
        self.assertEqual(conflict["code"], review.CONFLICT_CODE)
        self.assertEqual(conflict["code"], "BLOCK_VERDICT_CONFLICT")

    def test_c3(self) -> None:
        """c3：未经督导判即改变任务状态被拒，且状态不被改写。"""
        case = _case()
        with self.assertRaises(review.DisputeError) as caught:
            review.apply_outcome(case, task_state="dispatched")
        self.assertEqual(caught.exception.code, "E_DECISION_MISSING")
        self.assertIsNone(case.verdict)
        self.assertEqual(case.status, "open")
        # 只判了“发回证据”（没有结论）同样不能推进。
        review.supervisor_judge(case, verdict="evidence-required", channel="supervisor")
        with self.assertRaises(review.DisputeError):
            review.apply_outcome(case, task_state="dispatched")

    def test_c4(self) -> None:
        """c4：督导发回证据要求自查 → 计一次重派，仍停在督导判阶段。"""
        case = _case()
        result = review.supervisor_judge(
            case, verdict="evidence-required", channel="supervisor",
        )
        self.assertEqual(result["stage"], "supervisor")
        self.assertIsNone(result["verdict"])
        self.assertEqual(case.redispatches, 1)
        self.assertEqual(case.adjudicator_channel, "supervisor")
        # 补证据后再次判：仍可在同一合同里给出结论。
        review.supervisor_judge(case, verdict="accepted", channel="supervisor")
        review.conflict_decision(case, still_objecting=False)
        self.assertEqual(review.apply_outcome(case, task_state="dispatched"),
                         "finding-cleared")


class DisputeFilter(unittest.TestCase):
    def test_c1(self) -> None:
        """机械筛先于督导判：没有证据引用就进不了督导通道。"""
        filtered = review.mechanical_filter(FINDING, evidence=[])
        self.assertFalse(filtered["passed"])
        self.assertEqual(filtered["code"], "E_FIELD_MISSING")
        with self.assertRaises(review.DisputeError):
            review.open_dispute("C-1", FINDING, findings_channel="codex",
                                evidence=[])
        # 直接拿一个还停在 mechanical 阶段的对象去判：拒绝，而不是默认放行。
        pending = review.DisputeCase(
            case_id="C-2", finding=dict(FINDING), findings_channel="codex",
        )
        with self.assertRaises(review.DisputeError) as caught:
            review.supervisor_judge(pending, verdict="accepted",
                                     channel="supervisor")
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn("机械筛先于督导判", caught.exception.message)

    def test_c2(self) -> None:
        """督导通道不得与 findings 来源同源（同源被拒）。"""
        case = _case()
        with self.assertRaises(review.DisputeError) as caught:
            review.supervisor_judge(case, verdict="accepted", channel="codex")
        self.assertEqual(caught.exception.code, "E_CAPABILITY")
        self.assertIn("同源", caught.exception.message)
        self.assertIsNone(case.verdict)

    def test_c3(self) -> None:
        """只有争议方仍反驳才问人；已认同结论时不产生冲突码。"""
        case = _case()
        review.supervisor_judge(case, verdict="accepted", channel="supervisor")
        self.assertEqual(
            review.conflict_decision(case, still_objecting=False)["code"], "")
        other = _case("C-2")
        review.supervisor_judge(other, verdict="accepted", channel="supervisor")
        self.assertEqual(
            review.conflict_decision(other, still_objecting=True)["code"],
            review.CONFLICT_CODE,
        )

    def test_c4(self) -> None:
        """机械筛的每条判据都可核：档位、已清、证据、未知码。"""
        self.assertFalse(review.mechanical_filter(
            {**FINDING, "severity": "P9"}, evidence=EVIDENCE)["passed"])
        self.assertFalse(review.mechanical_filter(
            {**FINDING, "status": "closed"}, evidence=EVIDENCE)["passed"])
        self.assertFalse(review.mechanical_filter(
            FINDING, evidence=["  "])["passed"])
        self.assertFalse(review.mechanical_filter(
            {**FINDING, "code": "E_NOT_A_CODE"}, evidence=EVIDENCE,
            known_codes=["E_FIELD_MISSING"])["passed"])
        self.assertTrue(review.mechanical_filter(
            FINDING, evidence=EVIDENCE, known_codes=["E_FIELD_MISSING"])["passed"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
