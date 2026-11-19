"""M2 收口严格门收据（DRW-0005/T05 C-01 / AC-83 的收口侧）。

收口侧与出图侧共用同一份 ``prd_consistency.unreachable_acs``：收口默认开严格门，
不可达 AC 变成 ``E_AC_UNREACHABLE`` 缺口并点名 AC；``strict=False`` 时消失，
这条对照证明开关真的被收口消费，而不是摆设。
"""

from __future__ import annotations

import io
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest import mock

from codist import closure, closure_model

MILESTONE = "M2"
BAD_CMD = "{python} -m unittest tests.test_definitely_missing_xyz"


def _plan() -> dict:
    return {
        "milestones": [{"id": MILESTONE}],
        "requirement_milestone": {"REQ-64": MILESTONE},
    }


def _prd() -> dict:
    return {
        "requirements": [{"req_id": "REQ-64", "acceptance": ["AC-83"]}],
        "acceptance": [
            {"ac_id": "AC-83", "criterion": "c",
             "verify": {"kind": "command", "cmd": BAD_CMD, "expect_exit": 0}}
        ],
    }


class ClosureStrictGateTest(unittest.TestCase):
    def _collect(self, *, strict: bool) -> dict:
        with mock.patch.object(closure, "_load_plan", return_value=_plan()), \
                mock.patch.object(closure, "_load_prd", return_value=_prd()), \
                mock.patch.object(closure, "_load_blocks", return_value=[]), \
                mock.patch.object(closure, "_load_projection", return_value={}), \
                mock.patch.object(closure, "_events", return_value=[]), \
                mock.patch.object(closure, "_run_evidence",
                                  return_value={"tasks": {}, "acs": {}}):
            return closure._collect(Path("."), MILESTONE, strict=strict, today=date(2026, 11, 19))

    def test_unreachable_ac_blocks_and_is_named(self) -> None:
        data = self._collect(strict=True)
        hits = [gap for gap in data["gaps"] if gap.get("code") == "E_AC_UNREACHABLE"]
        self.assertEqual([gap["subject"] for gap in hits], ["AC-83"], data["gaps"])
        self.assertIn("AC-83", hits[0]["detail"])
        self.assertTrue(data["gaps"], "有不可达 AC 时收口不得判绿")

    def test_dropping_strict_drops_the_closure_gate(self) -> None:
        data = self._collect(strict=False)
        hits = [gap for gap in data["gaps"] if gap.get("code") == "E_AC_UNREACHABLE"]
        self.assertEqual(hits, [], "strict=False 时不应报；报了就说明开关没被消费")

    def test_text_output_names_the_code_not_a_generic_one(self) -> None:
        data = self._collect(strict=True)
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            closure._print_text(
                {"milestone": MILESTONE, "counts": {"reqs": 1, "acs": 1,
                                                   "task_evidence": 0, "ac_evidence": 1},
                 "gaps": data["gaps"], "red_control_flipped": [],
                 "content_digest": "0" * 64, "event": None},
                "check",
            )
        printed = buffer.getvalue()
        self.assertIn("- E_AC_UNREACHABLE [L1] AC-83", printed)

    def test_self_reference_is_marked_and_not_counted_as_pass(self) -> None:
        """自指证据不许伪装成 actual_exit=0：留 self_skipped、不算缺口、也不说已验证。"""
        state = {"temporary": None, "root": None}
        skipped = closure._run_command(
            {"cmd": "{python} -m codist.closure check --milestone M9"}, Path("."), state)
        self.assertTrue(skipped["self_skipped"])
        self.assertIsNone(skipped["actual_exit"])

        findings = closure_model.l1_closure(
            {"tasks": [], "acs": [{"ac_id": "AC-01", "kind": "command",
                                   "cmd": "{python} -m codist.closure check --milestone M9",
                                   "expect_exit": 0}]},
            {"tasks": {}, "acs": {"AC-01": skipped}},
        )
        gaps = [item for item in findings if item.get("gap")]
        self.assertEqual([item["subject"] for item in gaps], ["AC-01"],
                         "自指未执行必须是缺口，不能当通过")
        self.assertTrue(gaps[0].get("self_skipped"))

    def test_help_is_not_mistaken_for_a_recursive_run(self) -> None:
        """``closure --help`` 只走 argparse，不应被当成自指证据跳过（旧规则会）。"""
        state = {"temporary": None, "root": None}
        result = closure._run_command(
            {"cmd": "{python} -m codist.closure --help"}, Path("."), state)
        self.assertFalse(result.get("self_skipped"))
        self.assertEqual(result["actual_exit"], 0)

    def test_test_modules_are_no_longer_skipped_by_name(self) -> None:
        """旧的按名字跳过会误伤 tests.test_milestone_frozen/test_contract_closure_e2e。"""
        state = {"temporary": None, "root": None}
        for command in ("{python} -m unittest tests.test_milestone_frozen",
                        "{python} -m unittest tests.test_contract_closure_e2e"):
            with mock.patch.object(closure.subprocess, "run") as run:
                run.return_value = subprocess.CompletedProcess(command, 0, b"", b"")
                result = closure._run_command({"cmd": command}, Path("."), state)
            self.assertFalse(result.get("self_skipped"), command)
            self.assertEqual(result["actual_exit"], 0)
            run.assert_called_once()

    def test_only_a_real_module_invocation_counts_as_closure_run(self) -> None:
        self.assertTrue(closure._is_closure_run(
            [sys.executable, "-m", "codist.closure", "check"]))
        self.assertFalse(closure._is_closure_run(
            [sys.executable, "-c", "import codist.closure"]))
        self.assertFalse(closure._is_closure_run(
            [sys.executable, "-m", "unittest", "tests.test_closure_idempotent"]))


if __name__ == "__main__":
    unittest.main()
