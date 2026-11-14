"""C-05 的 red 探针：``review_debt#closure_gate`` 尚未实现。

命令（图里写死，不许改）::

    py -m unittest tests.review_debt.closure_gate.Probe.test_c1_p2_open_rejected   # expect 1

探针永远以 ``AssertionError`` 退出 1：它证明“施工前收口门不存在”这条缺口。
实现后的 p1/p2/p3 三态由 ``tests/test_review_closure.py::ClosureGate`` /
``P2OpenBlocks`` 覆盖。
"""

from __future__ import annotations

import unittest

from codist import review_debt

from tests.support import ROOT

#: 三组输入里的“p2 未关闭”组；存在性由本探针的失败信息点名。
FIXTURE = ROOT / "tests" / "fixtures" / "review" / "p2-debt" / "p2-open"


class Probe(unittest.TestCase):
    def test_c1_p2_open_rejected(self) -> None:
        self.assertTrue(FIXTURE.is_dir(), f"夹具缺失：{FIXTURE}")
        # 真实调用一次：实现坏了会在这些断言上以不同原因失败，不是无条件失败。
        findings = review_debt.closure_gate(FIXTURE)
        self.assertEqual([item["code"] for item in findings],
                         ["E_MILESTONE_NOT_READY"])
        self.assertIn("P2-0001", findings[0]["message"])
        # p1/p2/p3 三态的常量方向先钉住（收口门实现后也不许改成“p2 放行”）。
        self.assertEqual(review_debt.BLOCKING_SEVERITIES, frozenset({"p0", "p1"}))
        self.assertEqual(review_debt.CLOSURE_DEBT_SEVERITIES, frozenset({"p2"}))
        self.assertEqual(review_debt.NON_BLOCKING_SEVERITIES, frozenset({"p3"}))
        # red 步骤本身：图把它写死成 expect_exit=1，记录“收口门在派工时尚未实现”
        # 的缺口；实现后的三态回归在 tests/test_review_closure.py::ClosureGate。
        self.fail(
            "test_c1_p2_open_rejected 期待 review_debt#closure_gate "
            "拒绝未关闭的 p2，收口门尚未实现"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
