"""AC-94 的补充断言（DRW-0004/T04 C-16）。

覆盖现有 tests.test_expect_code 没有判的三个维度：

1. 退出码：每条命令的 returncode 必须等于声明的 expect_exit；
2. expect_code：声明了期望码时，stderr 首行的码必须逐字相等；错码判不符；
3. 未声明码：不传 expect_code 时只判退出码，并把「未声明码」记进结果；
4. 半账本：四入口在缺 current.jsonl 的副本上退 2、首行 E_SEGMENT_TAMPERED。

只读：只在临时目录副本上跑，不改真账本、真图纸或 tests/ 夹具。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import closure, closure_model

ROOT = Path(__file__).resolve().parents[3]
COPY_DIRS = ("prd", "drawings", "docs", "ledger", "arch", "tests", "src")


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


def first_code(stderr: str) -> str:
    line = (stderr.splitlines() or [""])[0]
    return line.split(":", 1)[0].strip()


def judge(
    result: subprocess.CompletedProcess[str],
    expect_exit: int,
    expect_code: str | None,
) -> tuple[list[str], str | None]:
    """按 REQ-75 判一条命令；返回 (问题列表, 未声明码记录)。"""
    problems: list[str] = []
    actual_code = first_code(result.stderr)
    if result.returncode != expect_exit:
        problems.append(
            f"退出码不符：实际 {result.returncode}，期望 {expect_exit}"
        )
    if expect_code is None:
        return problems, "未声明码"
    if actual_code != expect_code:
        problems.append(
            f"stderr 首行码不符：实际 {actual_code!r}，期望 {expect_code!r}"
        )
    return problems, None


class ExpectCodeTest(unittest.TestCase):
    def test_declared_code_matches_and_mismatch_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cases = [
                (["-m", "codist.prd", "check", "nope.md", "--root", str(root)], 3),
                (["-m", "codist.drawing", "check", "--stage", "list", "nope.md",
                  "--root", str(root)], 3),
                (["-m", "codist.milestones", "check", "nope.md", "--root", str(root)], 3),
                (["-m", "codist.plan", "--check", "--root", str(root)], 3),
            ]
            for args, expected in cases:
                with self.subTest(args=args):
                    result = run(args, ROOT)
                    problems, undeclared = judge(result, expected, "E_INPUT")
                    self.assertEqual(problems, [], result.stderr)
                    self.assertIsNone(undeclared)
                    wrong, _ = judge(result, expected, "E_SEGMENT_TAMPERED")
                    self.assertTrue(wrong, "错码必须被判不符")
                    # 退出码本身也参与判定：同一条命令声明错误退出码必须判不符。
                    wrong_exit, _ = judge(result, expected + 1, "E_INPUT")
                    self.assertTrue(wrong_exit, "错退出码必须被判不符")

    def test_undeclared_code_only_judges_exit_and_records_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = run(
                ["-m", "codist.drawing", "check", "--stage", "list", "nope.md",
                 "--root", str(root)],
                ROOT,
            )
            problems, undeclared = judge(result, 3, None)
            self.assertEqual(problems, [], result.stderr)
            self.assertEqual(undeclared, "未声明码")


class ProductionConsumerTest(unittest.TestCase):
    """F-03 的核心：判定必须由生产消费面做，不是探针自己的匹配器。"""

    def _inputs(self, expect_code: str | None) -> dict:
        evidence = {
            "id": "C-01", "cmd": "{python} -m unittest tests.test_plan",
            "expect_exit": 0,
        }
        if expect_code is not None:
            evidence["expect_code"] = expect_code
        return {"tasks": [{"drawing": "DRW-0001", "task": "T01",
                           "evidence": [evidence]}], "acs": []}

    def test_declared_code_mismatch_is_rejected_by_the_consumer(self) -> None:
        findings = closure_model.l1_closure(
            self._inputs("E_EXPECTED"),
            {"tasks": {"DRW-0001/T01/C-01": {"actual_exit": 0, "actual_code": "E_OTHER"}}},
        )
        self.assertTrue(
            any("expect_code" in item.get("detail", "") for item in findings), findings
        )
        self.assertEqual(
            closure_model.l1_closure(
                self._inputs("E_EXPECTED"),
                {"tasks": {"DRW-0001/T01/C-01": {"actual_exit": 0,
                                                  "actual_code": "E_EXPECTED"}}},
            ),
            [],
        )

    def test_undeclared_code_only_judges_exit_and_marks_the_receipt(self) -> None:
        results = {"tasks": {"DRW-0001/T01/C-01": {"actual_exit": 0,
                                                     "actual_code": "E_ANY"}}}
        self.assertEqual(closure_model.l1_closure(self._inputs(None), results), [])
        entry = closure_model.evidence_entries(self._inputs(None), results, {}, [])[0]
        self.assertTrue(entry["code_undeclared"])
        self.assertEqual(entry["actual_code"], "E_ANY")


class HalfLedgerTest(unittest.TestCase):
    def test_four_entrypoints_refuse_half_ledger_with_coded_first_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in COPY_DIRS:
                shutil.copytree(
                    ROOT / name,
                    root / name,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp"),
                )
            (root / "ledger" / "current.jsonl").unlink()
            before = {
                path.relative_to(root).as_posix(): path.read_bytes()
                for path in sorted(root.rglob("*"))
                if path.is_file() and path.name != ".lock"
            }
            cases = [
                ["-m", "codist.prd", "check", str(root / "prd" / "PRD-0001.md"),
                 "--root", str(root)],
                ["-m", "codist.drawing", "check", "--stage", "list",
                 str(root / "drawings" / "DRW-0004.md"), "--root", str(root)],
                ["-m", "codist.milestones", "check",
                 str(root / "docs" / "MILESTONES.draft.md"), "--root", str(root)],
                ["-m", "codist.plan", "--check", "--root", str(root)],
            ]
            for args in cases:
                with self.subTest(args=args):
                    result = run(args, ROOT)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertEqual(first_code(result.stderr), "E_SEGMENT_TAMPERED")
                    problems, _ = judge(result, 2, "E_SEGMENT_TAMPERED")
                    self.assertEqual(problems, [], result.stderr)
            after = {
                path.relative_to(root).as_posix(): path.read_bytes()
                for path in sorted(root.rglob("*"))
                if path.is_file() and path.name != ".lock"
            }
            self.assertEqual(after, before, "拒绝不得改写副本产物或修复账本")


if __name__ == "__main__":
    unittest.main()
