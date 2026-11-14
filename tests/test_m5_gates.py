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
    def test_real_prd_default_exit_zero(self) -> None:
        # 契约债按 R1 棘轮基线降级为 warn（E_PRD_CONTRACT_DEBT），不应再有
        # block；UNREACHABLE 仍是既有 warning。基线外的新债会重新阻断。
        result = _run(("-m", "codist.prd", "check", "prd/PRD-0001.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("E_PRD_CONTRACT_DEBT", result.stdout)
        self.assertIn("E_AC_UNREACHABLE", result.stdout)
        self.assertNotIn("E_AC_UNVERIFIABLE", result.stdout)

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
