"""AC-128 / T04：统一入口与各模块 ``-m`` 的退出码/输出等价。"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(module: str, args: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )


class EntryEquivalenceTest(unittest.TestCase):
    def assert_equivalent(self, command: str, module: str, args: tuple[str, ...]) -> None:
        unified = _run("codist", (command, *args))
        direct = _run(module, args)
        self.assertEqual(
            unified.returncode,
            direct.returncode,
            f"统一入口与 {module} 退出码不同\n"
            f"stdout={unified.stdout!r}\nstderr={unified.stderr!r}",
        )
        self.assertEqual(unified.stdout, direct.stdout)
        self.assertEqual(unified.stderr, direct.stderr)

    def test_next(self) -> None:
        self.assert_equivalent("next", "codist.next", ())

    def test_next_preflight_json(self) -> None:
        self.assert_equivalent("next", "codist.next", ("--preflight", "--json"))

    def test_prd_check(self) -> None:
        self.assert_equivalent("prd", "codist.prd", ("check", "prd/PRD-0001.md"))

    def test_claims_check(self) -> None:
        self.assert_equivalent("claims", "codist.claims", ("check", "--strict"))

    def test_impact_status(self) -> None:
        self.assert_equivalent("impact", "codist.impact", ("status",))

    def test_impact_prd_candidates(self) -> None:
        self.assert_equivalent(
            "impact", "codist.impact", ("prd-candidates", "prd/PRD-0001.md")
        )

    def test_usage_error_is_same_code(self) -> None:
        self.assert_equivalent("prd", "codist.prd", ())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
