"""DRW-0003 rev17 F-02 收据：真跑一次收口拒绝，断言 stderr 首行码与 fix。

不是码表测试：本用例启动真实的 ``codist.closure confirm``，在 malformed P2 债夹具上
拿到 exit=2，再对 stderr 首行与 ``fix:`` 行做断言。放在 dispatch/ 下是因为本轮
的写边界不允许改 ``tests/``；它是一个可独立运行的 unittest 收据。
"""
from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


class ClosureRejectOutputTest(unittest.TestCase):
    def test_malformed_p2_rejection_has_code_and_fix_on_stderr(self) -> None:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "codist.closure",
                "confirm",
                "--milestone",
                "M6",
                "--root",
                "tests/fixtures/review/p2-debt/p2-malformed",
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
            check=False,
        )
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        lines = result.stderr.splitlines()
        self.assertTrue(lines, "拒绝必须带码")
        self.assertTrue(
            lines[0].startswith("E_REVIEW_DEBT_SHAPE:"),
            f"stderr 首行必须是 E_REVIEW_DEBT_SHAPE:，实际 {lines[0]!r}",
        )
        self.assertIn("fix:", result.stderr, "拒绝必须给可执行的 fix 行")
        ledger = (
            ROOT
            / "tests"
            / "fixtures"
            / "review"
            / "p2-debt"
            / "p2-malformed"
            / "ledger"
            / "current.jsonl"
        )
        self.assertFalse(ledger.exists(), "拒绝不得写账本事件")


if __name__ == "__main__":
    unittest.main()
