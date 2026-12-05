"""C-01 的 red 探针：``review_debt#open_p2`` 尚未实现。

命令（图里写死，不许改）::

    py -m unittest tests.review_debt.open_p2.Probe.test_c1_list_open   # expect 1

探针永远以 ``AssertionError`` 退出 1：它证明“施工前 p2 清单查询不存在”这条缺口，
不是对实现后的回归断言。实现后的查询、核销与不降级由
``tests/test_findings.py::P2Debt`` / ``AutoDowngradeProbe`` 覆盖。
"""

from __future__ import annotations

import unittest

from codist import review_debt

from tests.support import ROOT

#: 三组输入里的“p2 未关闭”组；存在性由本探针的失败信息点名。
FIXTURE = ROOT / "tests" / "fixtures" / "review" / "p2-debt" / "p2-open"


class Probe(unittest.TestCase):
    def test_c1_list_open(self) -> None:
        self.assertTrue(FIXTURE.is_dir(), f"夹具缺失：{FIXTURE}")
        # 真实调用一次：实现坏了会在这些断言上以不同原因失败，不是无条件失败。
        rows = review_debt.open_p2(FIXTURE)
        self.assertEqual([row["id"] for row in rows], ["P2-0001"])
        self.assertEqual(rows[0]["severity"], "p2")
        # 先把“不降级”的常量关系钉住（这些常量施工前就存在，且必须一直是这个方向）。
        self.assertEqual(review_debt.escalate("p2", "p3"), "p2")
        self.assertEqual(review_debt.SEVERITIES, ("p0", "p1", "p2", "p3"))
        # red 步骤本身：图把它写死成 expect_exit=1，记录“清单查询在派工时尚未实现”
        # 的缺口；实现后的查询/核销/不降级回归在 tests/test_findings.py::P2Debt。
        self.fail(
            "test_c1_list_open 期待 review_debt#open_p2 "
            "列出 p2 债并拒绝降级，清单查询尚未实现"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
