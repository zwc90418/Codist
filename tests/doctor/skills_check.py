"""C-10 的 red 探针：skill 漂移自检在派工时还不存在。

命令（图里写死，不许改）::

    py -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift   # expect 1

探针先**真实调用**一次 ``doctor#skills_check``（漂移判据坏了会以别的断言失败），
再以 ``AssertionError`` 退出 1——记录“派工时没有 skill→工具漂移判据”的缺口；
实现后的拒绝面回归在 ``tests/test_skills_inventory.py::SkillDrift``。
"""

from __future__ import annotations

import unittest

from codist import doctor

from tests.support import ROOT

#: 引用 ``codist.nonexistent --bogus-flag`` 的夹具：工具没有这个模块。
DRIFT = ROOT / "tests" / "fixtures" / "skills" / "drift"


class Probe(unittest.TestCase):
    def test_c1_skill_drift(self) -> None:
        self.assertTrue(DRIFT.is_dir(), f"夹具缺失：{DRIFT}")
        report = doctor.check_skills(DRIFT)
        codes = [item["code"] for item in report.findings]
        # 判据方向先钉住：不存在的模块必须报 SKILL_DRIFT，不许当 OK 放行。
        self.assertEqual(codes, ["SKILL_DRIFT"])
        self.assertIn("codist.nonexistent", report.findings[0]["message"])
        # red 步骤本身：图把 C-10 写死成 expect_exit=1，记录“漂移自检在派工时
        # 尚未实现”的缺口；实现后的拒绝面回归在 tests/test_skills_inventory.py::SkillDrift。
        self.fail(
            "test_c1_skill_drift 期待 doctor#skills_check 对不支持的命令报"
            "SKILL_DRIFT 并阻塞，AC-48"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
