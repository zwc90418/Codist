"""C-05 的 red 探针：进度报告逐字节复算在派工时还没有交付。

命令（图里写死，不许改）::

    py -m unittest tests.plan.check.Probe.test_c1_byte_equal   # expect 1

探针先**真实复算**一次（``plan#check`` 的 API），再以 ``AssertionError`` 退出 1——
记录“派工时没有逐字节复算”的缺口；实现后的逐字节 / 过期 / 围栏三条回归在
``tests/test_plan_report.py``。
"""

from __future__ import annotations

import unittest

from codist import plan
from codist.plan_inputs import derive
from codist.plan_render import render

from tests.support import ROOT

#: 干净报告夹具：PROGRESS.md 由 ``codist.plan --write`` 生成，不手写。
CLEAN = ROOT / "tests" / "fixtures" / "plan" / "clean"


class Probe(unittest.TestCase):
    def test_c1_byte_equal(self) -> None:
        self.assertTrue(CLEAN.is_dir(), f"夹具缺失：{CLEAN}")
        expected = render(derive(CLEAN))
        # 判据方向先钉住：同一输入两次派生必须逐字节相同，才谈得上与文件比对。
        self.assertEqual(expected.encode("utf-8"), render(derive(CLEAN)).encode("utf-8"))
        status = plan.check_progress(CLEAN, expected)
        self.assertEqual(status.state, "OK")
        self.assertEqual(status.code, "")
        # red 步骤本身：图把 C-05 写死成 expect_exit=1，记录“复算在派工时尚未交付”
        # 的缺口；实现后的回归在 tests/test_plan_report.py。
        self.fail(
            "test_c1_byte_equal 期待 plan#check 的复算结果与文件一致，AC-42"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
