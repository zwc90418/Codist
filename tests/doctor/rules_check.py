"""C-01 的 red 探针：规则块四态判定在派工时还不存在。

命令（图里写死，不许改）::

    py -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version   # expect 1

探针按 T01 的同一写法：先**真实调用**一次 ``doctor#rules_check``（实现坏了会以
别的断言失败），再以 ``AssertionError`` 退出 1——这条 red 步骤记录的是“派工时
没有过期判定”的缺口；实现后的四态回归在 ``tests/test_rules_injection.py::RuleCheck``，
不是靠本探针转绿。
"""

from __future__ import annotations

import unittest

from codist import doctor

from tests.support import ROOT

#: 过期规则块夹具：version 与工具一致、digest 是固定的全零。
STALE = ROOT / "tests" / "fixtures" / "rules" / "stale"


class Probe(unittest.TestCase):
    def test_c1_stale_version(self) -> None:
        self.assertTrue(STALE.is_dir(), f"夹具缺失：{STALE}")
        status = doctor.check_rules(STALE)
        # 判据方向先钉住：版本一致但 digest 不符，必须报 STALE 而不是 OK。
        self.assertEqual(status.state, "STALE")
        self.assertEqual(status.version, doctor.RULES_VERSION)
        self.assertNotEqual(status.digest, doctor.rules_digest())
        self.assertEqual(status.code, "", "STALE 没有已登记码，不许伪造")
        # red 步骤本身：图把 C-01 写死成 expect_exit=1，记录“规则块判定在派工时
        # 尚未实现”的缺口；实现后的四态回归在 tests/test_rules_injection.py::RuleCheck。
        self.fail(
            "test_c1_stale_version 期待 doctor#rules_check 报过期，规则块判定尚未实现，AC-41"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
