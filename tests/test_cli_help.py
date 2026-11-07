"""AC-128 / T04：``--help`` 可发现性与未知子命令拒绝。"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("init", "next", "prd", "claims", "impact")


def _run(args: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "codist", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


class HelpTest(unittest.TestCase):
    def test_help_lists_every_stage_command(self) -> None:
        result = _run(("--help",))
        self.assertEqual(result.returncode, 0, result.stderr)
        for token in REQUIRED:
            self.assertIn(token, result.stdout)

    def test_subcommand_help_is_forwarded(self) -> None:
        result = _run(("prd", "--help"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("check", result.stdout)
        self.assertIn("register", result.stdout)
        self.assertIn("confirm", result.stdout)

    def test_unknown_subcommand_is_rejected(self) -> None:
        result = _run(("no-such-command",))
        self.assertEqual(result.returncode, 2)
        self.assertIn("未知子命令", result.stderr)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
