"""``#39`` 通用判据：green machine 断言不能只绑 help/version/裸模块。

只判 ``expected[].kind == "machine"`` 且绑定的 run ``expect_exit == 0``。
允许 ``-m unittest`` / ``-m pytest`` 或带非 help 参数的 ``-m codist.<module>``；
拒绝 help/version、裸模块、解析不了的 argv。red 负例不判。

变异测试：把判据 monkeypatch 成恒真（返回 ``None``）后，新码必须消失——
证明测试锁的是这条判据，而不是别处的连带报错。
"""

from __future__ import annotations

import unittest
from datetime import date
from unittest import mock

from codist.drawing_task import check_task_contracts, machine_cmd_verdict

from tests.drawing_support import minimal_drawing

NEW_CODE = "E_MACHINE_RUN_NOT_ASSERTING"


def block_with(cmd: str, *, expect_exit: int = 0) -> dict:
    block = minimal_drawing()
    run = block["tasks"][0]["steps"][0]["run"]
    run["cmd"] = cmd
    run["expect_exit"] = expect_exit
    return block


def codes_for(block: dict) -> list[str]:
    findings: list[dict[str, str]] = []
    check_task_contracts(block, findings, today=date(2026, 11, 19))
    return [item["code"] for item in findings]


class GreenRejectedTest(unittest.TestCase):
    def assertRejected(self, cmd: str) -> None:
        findings: list[dict[str, str]] = []
        check_task_contracts(block_with(cmd), findings, today=date(2026, 11, 19))
        codes = [item["code"] for item in findings]
        self.assertIn(NEW_CODE, codes, f"{cmd!r} 应当被拒：{findings}")
        hit = next(item for item in findings if item["code"] == NEW_CODE)
        self.assertEqual(hit["path"], "/tasks/0/steps/0/run/cmd")

    def test_help_long(self) -> None:
        self.assertRejected("{python} -m codist.closure --help")

    def test_help_short(self) -> None:
        self.assertRejected("{python} -m codist.claims -h")

    def test_version(self) -> None:
        self.assertRejected("{python} -m codist.doctor --version")

    def test_help_after_subcommand(self) -> None:
        # 不能靠换顺序绕过：参数里任何位置出现 help 都不算断言。
        self.assertRejected("{python} -m codist.closure check --help")

    def test_help_after_double_dash(self) -> None:
        self.assertRejected("{python} -m codist.closure -- --help")

    def test_bare_codist_module(self) -> None:
        self.assertRejected("{python} -m codist.doctor")

    def test_unittest_help(self) -> None:
        self.assertRejected("{python} -m unittest --help")

    def test_unittest_short_help(self) -> None:
        self.assertRejected("{python} -m unittest -h")

    def test_pytest_version(self) -> None:
        self.assertRejected("{python} -m pytest --version")

    def test_bare_with_literal_python(self) -> None:
        self.assertRejected("python -m codist.doctor")

    def test_unknown_module(self) -> None:
        self.assertRejected("{python} -m codist")

    def test_script_not_module(self) -> None:
        self.assertRejected("{python} scripts/foo.py --check")

    def test_empty_command(self) -> None:
        self.assertRejected("   ")


class GreenAllowedTest(unittest.TestCase):
    def assertAllowed(self, cmd: str) -> None:
        codes = codes_for(block_with(cmd))
        self.assertNotIn(NEW_CODE, codes, f"{cmd!r} 不应当被拒")

    def test_unittest(self) -> None:
        self.assertAllowed("{python} -m unittest tests.test_demo")

    def test_pytest(self) -> None:
        self.assertAllowed("{python} -m pytest tests/test_demo.py")

    def test_module_subcommand(self) -> None:
        self.assertAllowed("{python} -m codist.sources check --prd prd/PRD-0001.md")

    def test_module_flag_as_argument(self) -> None:
        # 存量图的 ``--check`` / ``--stdout`` 是检查器的参数，不是 help。
        self.assertAllowed("{python} -m codist.plan --check")
        self.assertAllowed("{python} -m codist.plan --stdout")

    def test_module_flag_payload(self) -> None:
        self.assertAllowed("{python} -m codist.doctor --json")

    def test_py_launcher(self) -> None:
        self.assertAllowed("py -3 -m unittest tests.test_demo")


class RedNotJudgedTest(unittest.TestCase):
    def test_red_help_is_not_judged(self) -> None:
        codes = codes_for(block_with("{python} -m codist.closure --help", expect_exit=1))
        self.assertNotIn(NEW_CODE, codes)

    def test_red_bare_module_is_not_judged(self) -> None:
        codes = codes_for(block_with("{python} -m codist.doctor", expect_exit=2))
        self.assertNotIn(NEW_CODE, codes)


class MutationTest(unittest.TestCase):
    def test_code_disappears_when_criterion_is_always_true(self) -> None:
        block = block_with("{python} -m codist.closure --help")
        self.assertIn(NEW_CODE, codes_for(block))
        with mock.patch(
            "codist.drawing_task.machine_cmd_verdict", return_value=None
        ):
            self.assertNotIn(NEW_CODE, codes_for(block))


class VerdictUnitsTest(unittest.TestCase):
    def test_verdict_reasons(self) -> None:
        self.assertEqual(machine_cmd_verdict("{python} -m codist.x --help"), "help-flag")
        self.assertEqual(machine_cmd_verdict("{python} -m codist.x"), "bare-module")
        self.assertEqual(machine_cmd_verdict("{python} -m codist.x -h"), "help-flag")
        self.assertIsNone(machine_cmd_verdict("{python} -m codist.x check"))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
