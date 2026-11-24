"""需求侧一致性检查的离线测试（REQ-52 / REQ-53）。

每条断言都落在**被点名的那一项**上，不靠"消息里出现过这个词"：命令文本会被拼进
旧版报错消息里，于是"第二个目标缺失"这件事曾经被第一个目标的报错蒙混过关。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist.prd_consistency import check_requirement_refs


def _body(statement: str = "", criterion: str = "", cmd: str = "") -> dict:
    return {
        "requirements": [{"req_id": "REQ-99", "statement": statement}],
        "acceptance": [{"ac_id": "AC-99", "criterion": criterion, "verify": {"cmd": cmd}}],
    }


class RequirementRefsTest(unittest.TestCase):
    def _run(self, body: dict, root: str = ".") -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        check_requirement_refs(body, root, findings)
        return findings

    def _codes(self, findings: list[dict[str, str]], code: str) -> list[str]:
        return [f["message"] for f in findings if f["code"] == code]

    def test_unknown_event_name_is_reported(self) -> None:
        findings = self._run(_body(statement="派工前写 `supervisor.improvised`。"))
        self.assertIn("E_REQ_REF_UNKNOWN", [f["code"] for f in findings])

    def test_known_event_name_passes(self) -> None:
        findings = self._run(_body(statement="写一条 `prd.registered`。"))
        self.assertEqual(self._codes(findings, "E_REQ_REF_UNKNOWN"), [])
        handover = self._run(_body(statement="派工前写 `supervisor.handover`。"))
        self.assertEqual(self._codes(handover, "E_REQ_REF_UNKNOWN"), [])

    def test_unknown_predicate_is_reported(self) -> None:
        findings = self._run(_body(statement="前置写 `env(PYTHONPATH=src)`。"))
        self.assertIn("E_REQ_REF_UNKNOWN", [f["code"] for f in findings])

    def test_unknown_error_code_is_reported(self) -> None:
        findings = self._run(_body(statement="报 `E_NOT_A_REAL_CODE`。"))
        self.assertIn("E_REQ_REF_UNKNOWN", [f["code"] for f in findings])

    def test_ledger_code_is_accepted(self) -> None:
        findings = self._run(_body(statement="报 `E_SEGMENT_TAMPERED`。"))
        self.assertEqual(self._codes(findings, "E_REQ_REF_UNKNOWN"), [])

    def test_acceptance_criterion_is_scanned_too(self) -> None:
        findings = self._run(_body(criterion="收到 `prd.published` 后放行。"))
        self.assertIn("E_REQ_REF_UNKNOWN", [f["code"] for f in findings])

    def test_option_before_target_is_checked(self) -> None:
        """`-m unittest -v tests.test_x`：布尔选项不许把后面的目标吃掉。"""
        with tempfile.TemporaryDirectory() as tmp:
            findings = self._run(_body(cmd="{python} -m unittest -v tests.test_missing_xyz"), tmp)
        self.assertEqual(len(self._codes(findings, "E_AC_UNREACHABLE")), 1)

    def test_option_between_targets_keeps_both(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests" / "test_a.py").write_text("", encoding="utf-8")
            findings = self._run(
                _body(cmd="{python} -m unittest tests.test_a -v tests.test_missing_xyz"), tmp
            )
        messages = self._codes(findings, "E_AC_UNREACHABLE")
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("tests.test_missing_xyz", messages[0])

    def test_value_option_argument_is_not_a_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests" / "test_a.py").write_text("", encoding="utf-8")
            findings = self._run(
                _body(cmd="{python} -m unittest -k tests.test_missing_xyz tests.test_a"), tmp
            )
        self.assertEqual(self._codes(findings, "E_AC_UNREACHABLE"), [])

    def test_double_dash_does_not_hide_targets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self._run(_body(cmd="{python} -m unittest -- tests.test_missing_xyz"), tmp)
        self.assertEqual(len(self._codes(findings, "E_AC_UNREACHABLE")), 1)

    def test_missing_test_target_is_reported(self) -> None:
        """`tests/__init__.py` 存在不算目标存在：包目录不许把缺失的测试文件吞掉。"""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests" / "__init__.py").write_text("", encoding="utf-8")
            findings = self._run(
                _body(cmd="{python} -m unittest tests.test_definitely_missing"), tmp
            )
        self.assertEqual(len(self._codes(findings, "E_AC_UNREACHABLE")), 1)

    def test_package_target_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests" / "unit").mkdir(parents=True)
            (Path(tmp) / "tests" / "unit" / "__init__.py").write_text("", encoding="utf-8")
            findings = self._run(_body(cmd="{python} -m unittest tests.unit"), tmp)
        self.assertEqual(self._codes(findings, "E_AC_UNREACHABLE"), [])

    def test_every_test_target_is_checked(self) -> None:
        """第一个目标存在、第二个缺失：只许报一次，且必须点名缺失的那个。"""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests" / "test_a.py").write_text("", encoding="utf-8")
            findings = self._run(
                _body(cmd="{python} -m unittest tests.test_a tests.test_missing_xyz"), tmp
            )
        messages = self._codes(findings, "E_AC_UNREACHABLE")
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("tests.test_missing_xyz", messages[0])
        self.assertNotIn("tests.test_a", messages[0])

    def test_qualified_test_target_resolves_to_module_file(self) -> None:
        """`tests.test_a.Case.test_x` 只看 tests/test_a.py，不该因为多了点号就报缺失。"""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests" / "test_a.py").write_text("", encoding="utf-8")
            findings = self._run(_body(cmd="{python} -m unittest tests.test_a.Case.test_x"), tmp)
        self.assertEqual(self._codes(findings, "E_AC_UNREACHABLE"), [])

    def test_discover_mode_is_not_a_test_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self._run(_body(cmd="{python} -m unittest discover -s tests -t ."), tmp)
        self.assertEqual(self._codes(findings, "E_AC_UNREACHABLE"), [])

    def test_second_command_segment_is_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests" / "test_a.py").write_text("", encoding="utf-8")
            findings = self._run(
                _body(cmd="{python} -m unittest tests.test_a && {python} -m unittest tests.test_gone"),
                tmp,
            )
        messages = self._codes(findings, "E_AC_UNREACHABLE")
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("tests.test_gone", messages[0])

    def test_missing_module_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self._run(_body(cmd="{python} -m codist.definitely_missing --json"), tmp)
        self.assertEqual(len(self._codes(findings, "E_AC_UNREACHABLE")), 1)

    def test_existing_module_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "src" / "codist").mkdir(parents=True)
            (Path(tmp) / "src" / "codist" / "prd.py").write_text("", encoding="utf-8")
            findings = self._run(_body(cmd="{python} -m codist.prd check prd/PRD-0001.md"), tmp)
        self.assertEqual(self._codes(findings, "E_AC_UNREACHABLE"), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
