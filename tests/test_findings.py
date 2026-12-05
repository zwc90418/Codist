"""AC-26 / REQ-18：p2 收口债清单可查、可核销，且没有自动降级成 p3 的路径。

判据只读 :mod:`codist.review_debt`（清单与 severity 口径的唯一来源）；
``codist.findings`` 只被当作命令面验证退出码与首行码（W-01）。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import findings, review_debt

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "review" / "p2-debt"
P2_OPEN = FIXTURES / "p2-open"
P2_CLOSED = FIXTURES / "p2-closed"
P2_MALFORMED = FIXTURES / "p2-malformed"
CLOSED_ROOT = FIXTURES / "closed"


def _copy(source: Path) -> tuple[tempfile.TemporaryDirectory[str], Path]:
    temporary = tempfile.TemporaryDirectory(prefix="codist-p2debt-")
    root = Path(temporary.name) / "root"
    shutil.copytree(source, root)
    return temporary, root


class P2Debt(unittest.TestCase):
    """C-02 的主类：查得到、核销后消失、severity 不被改写。"""

    def test_c1_list_open_p2_only(self) -> None:
        rows = review_debt.open_p2(P2_OPEN)
        self.assertEqual([row["id"] for row in rows], ["P2-0001"])
        self.assertEqual(rows[0]["severity"], "p2")
        self.assertEqual(rows[0]["status"], "open")
        # 已核销的清单里没有未关闭 p2。
        self.assertEqual(review_debt.open_p2(P2_CLOSED), [])
        # 空清单（closed 夹具）也没有 p2 债。
        self.assertEqual(review_debt.open_p2(CLOSED_ROOT), [])

    def test_c2_close_p2_removes_it_from_the_open_list(self) -> None:
        temporary, root = _copy(P2_OPEN)
        try:
            closed = review_debt.close_p2(root, "P2-0001")
            assert closed is not None
            self.assertEqual(closed["status"], "closed")
            self.assertEqual(closed["severity"], "p2", "核销不得改写 severity")
            self.assertEqual(review_debt.open_p2(root), [])
            # 幂等：再核销一次仍是 closed，且不产生第二条记录。
            again = review_debt.close_p2(root, "P2-0001")
            assert again is not None
            self.assertEqual(again["status"], "closed")
            self.assertEqual(len(review_debt.p2_rows(root)), 1)
            # 未知 id 不是“静默成功”。
            self.assertIsNone(review_debt.close_p2(root, "P2-9999"))
        finally:
            temporary.cleanup()

    def test_c3_closed_fixture_has_no_open_p2(self) -> None:
        document = json.loads(
            (CLOSED_ROOT / "reviews" / "P2-DEBT.json").read_text(encoding="utf-8")
        )
        self.assertEqual(document["schema"], "codist/p2-debt@1")
        self.assertEqual(review_debt.validate_p2(document), [])
        self.assertEqual(review_debt.open_p2(CLOSED_ROOT), [])

    def test_c4_cli_lists_open_p2_from_the_same_ledger(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = findings.main(
                ["--severity", "p2", "--open", "--root", str(P2_OPEN)]
            )
        self.assertEqual(code, 0)
        lines = out.getvalue().splitlines()
        self.assertIn("P2-0001", lines[0])
        self.assertIn("p2 共 1 条", lines[-1])

    def test_c5_cli_severity_out_of_range_exits_2_with_the_code(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = findings.main(["--severity", "p9", "--open"])
        self.assertEqual(code, 2)
        first = err.getvalue().splitlines()[0]
        self.assertTrue(first.startswith("E_FIELD_OUT_OF_RANGE"), first)

    def test_c6_cli_negative_is_a_real_process_exit(self) -> None:
        """W-01 的字面证明：真子进程退 2，stderr 首行就是拒绝码。"""
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        done = subprocess.run(
            [sys.executable, "-m", "codist.findings", "--severity", "p9", "--open"],
            cwd=str(ROOT), env=env, capture_output=True, text=True,
            encoding="utf-8", check=False,
        )
        self.assertEqual(done.returncode, 2, done.stderr)
        first = done.stderr.splitlines()[0]
        self.assertTrue(first.startswith("E_FIELD_OUT_OF_RANGE"), first)

    def test_c7_missing_ledger_is_zero_debt_not_an_error(self) -> None:
        """真实仓库没有 P2-DEBT.json：EP-01 仍须退 0（空清单不是“已清账”声明）。"""
        with tempfile.TemporaryDirectory(prefix="codist-p2debt-empty-") as directory:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = findings.main(
                    ["--severity", "p2", "--open", "--root", directory]
                )
        self.assertEqual(code, 0)
        self.assertIn("p2 共 0 条", out.getvalue())

    def test_c8_cli_delegates_the_open_filter_to_review_debt(self) -> None:
        """--open 的唯一判据在 review_debt.open_severity，CLI 不再自己过滤。"""
        with mock.patch.object(
            review_debt, "open_severity", return_value=[]
        ) as delegated:
            with contextlib.redirect_stdout(io.StringIO()):
                code = findings.main(
                    ["--severity", "p2", "--open", "--root", str(P2_OPEN)]
                )
        self.assertEqual(code, 0)
        delegated.assert_called_once_with(str(P2_OPEN), "p2")

    def test_c9_cli_rejects_out_of_range_before_reading_the_ledger(self) -> None:
        with mock.patch.object(review_debt, "p2_problems") as read:
            with contextlib.redirect_stderr(io.StringIO()):
                code = findings.main(["--severity", "p4", "--open", "--root", "x"])
        self.assertEqual(code, 2)
        read.assert_not_called()

    def test_c10_directory_named_like_the_ledger_is_a_shape_error(self) -> None:
        """存在但不是文件（目录）不能当成“没有欠账”放行。"""
        with tempfile.TemporaryDirectory(prefix="codist-p2dir-") as directory:
            path = Path(directory) / "reviews" / "P2-DEBT.json"
            path.mkdir(parents=True)
            problems, present = review_debt.p2_problems(directory)
            self.assertTrue(present)
            self.assertTrue(problems)
            self.assertEqual({item["code"] for item in problems},
                             {"E_REVIEW_DEBT_SHAPE"})
            self.assertEqual(
                [item["code"] for item in review_debt.closure_gate(directory)],
                ["E_REVIEW_DEBT_SHAPE"],
            )


class AutoDowngradeProbe(unittest.TestCase):
    """AC-26 的“不存在 p2→p3 自动降级路径”半边。"""

    def test_c1_no_downgrade_api_or_constant_exists(self) -> None:
        names = [name for name in dir(review_debt) if "downgrade" in name.lower()]
        self.assertEqual(names, [], "review_debt 不得出现 downgrade 入口")
        for severity in review_debt.SEVERITIES:
            self.assertNotIn("downgrade", severity.lower())

    def test_c2_escalation_never_returns_a_lighter_level(self) -> None:
        for left, right, chosen in review_debt.ESCALATION_RULES:
            self.assertEqual(review_debt.escalate(left, right), chosen)
            self.assertEqual(review_debt.escalate(right, left), chosen)
        self.assertEqual(review_debt.escalate("p2", "p3"), "p2")
        self.assertEqual(review_debt.escalate("p1", "p2"), "p1")
        self.assertEqual(review_debt.escalate("p0", "p1"), "p0")
        with self.assertRaises(ValueError):
            review_debt.escalate("p0", "p4")

    def test_c3_p2_stays_p2_after_close_and_still_blocks_closure(self) -> None:
        temporary, root = _copy(P2_OPEN)
        try:
            review_debt.close_p2(root, "P2-0001")
            rows = review_debt.p2_rows(root)
            self.assertEqual(rows[0]["severity"], "p2")
            self.assertNotIn(rows[0]["severity"], {"p3", "p4"})
            # 已关闭的 p2 不再是收口债；open_p2 与 gate 同时清空。
            self.assertEqual(review_debt.open_p2(root), [])
            self.assertEqual(review_debt.closure_gate(root), [])
        finally:
            temporary.cleanup()

    def test_c4_open_p2_with_owner_and_due_is_still_rejected(self) -> None:
        """owner/due 齐全不是 p2 的豁免：未关闭 p2 一律挡收口。"""
        findings = review_debt.closure_gate(P2_OPEN)
        self.assertEqual([item["code"] for item in findings],
                         ["E_MILESTONE_NOT_READY"])
        self.assertIn("P2-0001", findings[0]["message"])

    def test_c5_shape_is_checked_before_business_rejection(self) -> None:
        """形状坏的 p2 记录不能被当成“合法的未关闭 p2”放行/降级。"""
        findings = review_debt.closure_gate(P2_MALFORMED)
        self.assertTrue(findings)
        self.assertTrue(all(item["code"] == "E_REVIEW_DEBT_SHAPE"
                            for item in findings), findings)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
