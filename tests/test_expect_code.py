"""expect_code 与四入口 stderr 首行收据（DRW-0004/T04）。"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import closure, closure_model

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r"^E_[A-Z_]+: .+")


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, *args], cwd=cwd, env=env,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=60)


class ExpectCodeTest(unittest.TestCase):
    def test_four_entrypoints_write_code_first_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [
                ["-m", "codist.prd", "check", "nope.md"],
                ["-m", "codist.drawing", "check", "nope.md"],
                ["-m", "codist.milestones", "check", "nope.md"],
                ["-m", "codist.plan", "--check"],
            ]
            for args in cases:
                with self.subTest(args=args):
                    result = run(args, root)
                    first = (result.stderr.splitlines() or [""])[0]
                    self.assertRegex(first, PATTERN, result.stderr)
                    # F-03：首行正则不够，还要钉退出码与具体码。
                    self.assertEqual(result.returncode, 3, result.stderr)
                    self.assertTrue(first.startswith("E_INPUT: "), result.stderr)

    def test_model_rejects_a_declared_code_mismatch(self) -> None:
        """REQ-75：生产判定器必须比较声明的 expect_code，不是只比退出码。"""
        inputs = {"tasks": [{
            "drawing": "DRW-0001", "task": "T01",
            "evidence": [{
                "id": "C-01", "cmd": "{python} -m unittest tests.test_plan",
                "expect_exit": 0, "expect_code": "E_EXPECTED",
            }],
        }], "acs": []}
        results = {"tasks": {
            "DRW-0001/T01/C-01": {"actual_exit": 0, "actual_code": "E_OTHER"},
        }}
        findings = closure_model.l1_closure(inputs, results)
        self.assertTrue(
            any("expect_code" in item.get("detail", "") for item in findings),
            findings,
        )
        matched = {"tasks": {
            "DRW-0001/T01/C-01": {"actual_exit": 0, "actual_code": "E_EXPECTED"},
        }}
        self.assertEqual(closure_model.l1_closure(inputs, matched), [])

    def test_model_undeclared_code_only_judges_exit_and_marks_the_receipt(self) -> None:
        inputs = {"tasks": [{
            "drawing": "DRW-0001", "task": "T01",
            "evidence": [{
                "id": "C-01", "cmd": "{python} -m unittest tests.test_plan",
                "expect_exit": 0,
            }],
        }], "acs": []}
        results = {"tasks": {
            "DRW-0001/T01/C-01": {"actual_exit": 0, "actual_code": "E_ANY"},
        }}
        self.assertEqual(closure_model.l1_closure(inputs, results), [])
        entry = closure_model.evidence_entries(inputs, results, {}, [])[0]
        self.assertTrue(entry["code_undeclared"])
        self.assertEqual(entry["actual_code"], "E_ANY")

    def test_declared_code_is_not_bypassed_by_a_red_green_pair(self) -> None:
        """声明了码的负例即使实际退出 0，也不能用红转绿配对跳过码校验。"""
        inputs = {"tasks": [{
            "drawing": "DRW-0001", "task": "T01",
            "evidence": [
                {"id": "C-01", "cmd": "{python} -m unittest tests.test_plan",
                 "expect_exit": 2, "expect_code": "E_EXPECTED"},
                {"id": "C-02", "cmd": "{python} -m unittest tests.test_plan",
                 "expect_exit": 0},
            ],
        }], "acs": []}
        results = {"tasks": {
            "DRW-0001/T01/C-01": {"actual_exit": 0, "actual_code": None},
            "DRW-0001/T01/C-02": {"actual_exit": 0, "actual_code": None},
        }}
        findings = closure_model.l1_closure(inputs, results)
        self.assertTrue(
            any("expect_code" in item.get("detail", "") for item in findings), findings
        )
        self.assertFalse(
            any(item.get("red_control_flipped") for item in findings), findings
        )

    def test_case_receipt_ok_includes_the_declared_code(self) -> None:
        ac = {
            "ac_id": "AC-1", "setup": [],
            "cases": [{"id": "c1", "cmd": "{python} -m unittest tests.test_plan",
                       "expect_exit": 0, "expect_code": "E_EXPECTED"}],
        }
        result = {"setup": [], "cases": {
            "c1": {"actual_exit": 0, "actual_code": "E_OTHER"},
        }}
        receipt = closure_model.case_results(ac, result)
        self.assertFalse(receipt["entries"][0]["ok"])
        self.assertTrue(receipt["findings"])

    def test_runner_captures_the_stderr_first_line_code(self) -> None:
        command = (
            "{python} -c "
            "__import__('sys').stderr.write('E_FIXTURE:\\n');"
            "__import__('sys').exit(2)"
        )
        result = closure._run_command(
            {"cmd": command}, ROOT, {"temporary": None, "root": None}
        )
        self.assertEqual(result["actual_exit"], 2, result)
        self.assertEqual(result["actual_code"], "E_FIXTURE")


if __name__ == "__main__":
    unittest.main()
