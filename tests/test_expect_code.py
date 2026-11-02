"""expect_code 与四入口 stderr 首行收据（DRW-0004/T04）。"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
