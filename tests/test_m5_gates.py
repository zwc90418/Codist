"""T08 / M5 集成：prd / arch / milestones / plan / ledger 五条门禁真跑。"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(args: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )


class GatesTest(unittest.TestCase):
    def test_prd_check(self) -> None:
        # 已知冲突：PRD rev31 的 manual AC 只有 steps，缺 REQ-115/AC-141 要求的
        # why/judge/due；默认门禁必须红并点名这些 AC。生产代码没有豁免，
        # 督导用 PRD 新 revision 补齐后本断言应恢复 exit 0。
        result = _run(("-m", "codist.prd", "check", "prd/PRD-0001.md"))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("E_AC_UNVERIFIABLE", result.stdout)
        self.assertIn("manual 验收缺", result.stdout)

    def test_arch_check(self) -> None:
        result = _run(("-m", "codist.arch", "check", "arch/ARCH-0001.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_milestones_check(self) -> None:
        result = _run(("-m", "codist.milestones", "check"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_plan_check(self) -> None:
        result = _run(("-m", "codist.plan", "--check"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("与派生结果一致", result.stdout)

    def test_ledger_verify_full(self) -> None:
        result = _run(("-m", "codist.ledger", "verify", "--full"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
