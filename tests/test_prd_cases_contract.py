"""``verify.kind == "cases"`` 的契约：形状、criterion 绑定与可解析性。"""

from __future__ import annotations

import tempfile
import unittest

from codist import prd
from codist.prd_consistency import unreachable_acs

from tests.support import codes_of, sample_block


def _case(
    case_id: str = "c1",
    *,
    cmd: str = "{python} -m codist.ledger rotate --force",
    expect_exit: int = 0,
) -> dict:
    return {"id": case_id, "cmd": cmd, "expect_exit": expect_exit}


def _block(
    cases: list[dict],
    criterion: str = "c1 通过、c2 被拒。",
    setup: list | None = None,
) -> dict:
    """样例 PRD 的第一条 AC 换成 ``cases``；``setup`` 写在验收级（REQ-116）。"""
    block = sample_block()
    verify: dict = {"kind": "cases", "cases": cases}
    if setup is not None:
        verify["setup"] = setup
    block["acceptance"][0] = {
        "ac_id": "AC-01",
        "criterion": criterion,
        "verify": verify,
    }
    return block


def _validate(block: dict) -> list[dict[str, str]]:
    # list 阶段不读 registry / confirmation：这里只验 verify 契约本身。
    return prd.validate_machine(block, stage="list")


def _paths(findings: list[dict[str, str]], code: str) -> list[str]:
    return [item["path"] for item in findings if item["code"] == code]


class CasesShapeTest(unittest.TestCase):
    def test_valid_cases_ac_has_no_findings(self) -> None:
        block = _block(
            [
                _case("c1"),
                _case(
                    "c2",
                    cmd="{python} -m codist.ledger verify --full",
                    expect_exit=0,
                ),
            ],
            criterion="正例 c1 必须通过；反例 c2 必须被拒。",
            setup=["{python} -m codist.ledger rotate --force"],
        )
        self.assertEqual(codes_of(_validate(block)), [])

    def test_cases_must_be_non_empty(self) -> None:
        block = _block([], criterion="没有任何 case。")
        findings = _validate(block)
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))
        self.assertIn("/acceptance/0/verify/cases", _paths(findings, "E_AC_UNVERIFIABLE"))

    def test_duplicate_case_id_is_rejected(self) -> None:
        block = _block([_case("c1"), _case("c1")], criterion="c1 通过。")
        findings = _validate(block)
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))
        self.assertIn(
            "/acceptance/0/verify/cases/1/id",
            _paths(findings, "E_AC_UNVERIFIABLE"),
        )

    def test_case_id_shape_must_be_c_number(self) -> None:
        block = _block([_case("x1")], criterion="x1 通过。")
        findings = _validate(block)
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))
        self.assertIn(
            "/acceptance/0/verify/cases/0/id",
            _paths(findings, "E_AC_UNVERIFIABLE"),
        )

    def test_expect_exit_must_be_integer(self) -> None:
        block = _block([_case("c1", expect_exit="0")], criterion="c1 通过。")
        findings = _validate(block)
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))
        self.assertIn(
            "/acceptance/0/verify/cases/0/expect_exit",
            _paths(findings, "E_AC_UNVERIFIABLE"),
        )

    def test_case_cmd_must_be_portable(self) -> None:
        # 盘符路径故意用拼接构造：这个文件自己必须过可移植性扫描，
        # 而被测命令本身必须是不可移植的（判据要拒它）。
        drive = "C" + ":" + chr(92) + "Python312" + chr(92) + "python.exe"
        commands = (
            drive + " -m codist.ledger rotate",
            "python -m codist.ledger rotate",
        )
        for command in commands:
            with self.subTest(cmd=command):
                block = _block([_case("c1", cmd=command)], criterion="c1 通过。")
                findings = _validate(block)
                self.assertIn("E_CMD_NOT_PORTABLE", codes_of(findings))
                self.assertIn(
                    "/acceptance/0/verify/cases/0/cmd",
                    _paths(findings, "E_CMD_NOT_PORTABLE"),
                )

    def test_setup_command_must_be_portable(self) -> None:
        block = _block(
            [_case("c1")],
            criterion="c1 通过。",
            setup=[
                "{python} -m codist.ledger rotate --force",
                "python -m codist.ledger verify --full",
            ],
        )
        findings = _validate(block)
        self.assertIn("E_CMD_NOT_PORTABLE", codes_of(findings))
        self.assertIn(
            "/acceptance/0/verify/setup/1",
            _paths(findings, "E_CMD_NOT_PORTABLE"),
        )

    def test_setup_null_is_rejected(self) -> None:
        """``setup: null`` 不是“0 条命令”（0 条是 ``[]``）；判不了类型即拒。"""
        block = _block([_case("c1")], criterion="c1 通过。")
        block["acceptance"][0]["verify"]["setup"] = None
        findings = _validate(block)
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))
        self.assertIn(
            "/acceptance/0/verify/setup", _paths(findings, "E_AC_UNVERIFIABLE")
        )

    def test_setup_rejects_nested_object(self) -> None:
        block = _block(
            [_case("c1")],
            criterion="c1 通过。",
            setup=[{"cmd": "{python} -m codist.ledger rotate"}],
        )
        findings = _validate(block)
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))
        self.assertIn(
            "/acceptance/0/verify/setup/0",
            _paths(findings, "E_AC_UNVERIFIABLE"),
        )

    def test_case_level_setup_is_rejected(self) -> None:
        """setup 只写在验收级；留在 case 里要被点名，避免两套口径。"""
        case = _case("c1")
        case["setup"] = ["{python} -m codist.ledger rotate --force"]
        findings = _validate(_block([case], criterion="c1 通过。"))
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))
        self.assertIn(
            "/acceptance/0/verify/cases/0/setup",
            _paths(findings, "E_AC_UNVERIFIABLE"),
        )


class CaseBindingTest(unittest.TestCase):
    def test_missing_case_id_in_criterion_is_one_finding(self) -> None:
        block = _block([_case("c1"), _case("c2")], criterion="只点名 c1。")
        findings = _validate(block)
        unbound = [item for item in findings if item["code"] == "E_AC_CASE_UNBOUND"]
        self.assertEqual(len(unbound), 1, unbound)
        self.assertIn("c2", unbound[0]["message"])
        self.assertEqual(unbound[0]["path"], "/acceptance/0/criterion")

    def test_case_id_must_match_as_whole_word(self) -> None:
        block = _block([_case("c1")], criterion="用例 c10 通过。")
        unbound = [
            item for item in _validate(block) if item["code"] == "E_AC_CASE_UNBOUND"
        ]
        self.assertEqual(len(unbound), 1, unbound)
        self.assertIn("c1", unbound[0]["message"])


class UnreachableCasesTest(unittest.TestCase):
    def _body(self, verify: dict) -> dict:
        return {
            "requirements": [{"req_id": "REQ-99", "statement": ""}],
            "acceptance": [
                {"ac_id": "AC-99", "criterion": "c1 通过。", "verify": verify}
            ],
        }

    def test_case_cmd_unreachable_module_is_reported(self) -> None:
        body = self._body(
            {
                "kind": "cases",
                "cases": [
                    {
                        "id": "c1",
                        "cmd": "{python} -m codist.no_such_module",
                        "expect_exit": 0,
                    }
                ],
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            items = unreachable_acs(body, tmp)
        self.assertEqual(len(items), 1, items)
        self.assertEqual(items[0]["ac_id"], "AC-99")
        self.assertEqual(items[0]["path"], "/acceptance/0/verify/cases/0/cmd")
        self.assertIn("codist.no_such_module", items[0]["message"])

    def test_verify_setup_unreachable_module_is_reported(self) -> None:
        body = self._body(
            {
                "kind": "cases",
                "cases": [
                    {
                        "id": "c1",
                        "cmd": "{python} --version",
                        "expect_exit": 0,
                    }
                ],
                "setup": ["{python} -m codist.no_such_setup_module"],
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            items = unreachable_acs(body, tmp)
        self.assertEqual(len(items), 1, items)
        self.assertEqual(
            items[0]["path"], "/acceptance/0/verify/setup/0"
        )
        self.assertIn("codist.no_such_setup_module", items[0]["message"])

    def test_single_command_branch_is_unchanged(self) -> None:
        body = self._body(
            {
                "kind": "command",
                "cmd": "{python} -m codist.no_such_module",
                "expect_exit": 0,
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            items = unreachable_acs(body, tmp)
        self.assertEqual(len(items), 1, items)
        self.assertEqual(items[0]["ac_id"], "AC-99")
        self.assertEqual(items[0]["path"], "/acceptance/0/verify/cmd")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
