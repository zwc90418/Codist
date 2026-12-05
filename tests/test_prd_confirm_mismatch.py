"""AC-129 / T05：已有摘要与正文不符时拒绝，且不写 confirmation。"""

from __future__ import annotations

import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import prd, prd_registration
from tests.support import sample_block, sample_markdown

ROOT = Path(__file__).resolve().parents[1]
AT = "2026-11-07T00:00:00+08:00"
AUTHORIZATION = "operator@2026-11-07T00:00:00+08:00:操作员确认本轮 PRD（夹具）"


class MismatchTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "PRD-0001.md"
        block = copy.deepcopy(sample_block())
        block["confirmation"] = {
            "by": "operator",
            "at": "2026-01-01T00:00:00+08:00",
            "digest": "0" * 64,
        }
        self.path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")

    def test_write_confirmation_raises_and_keeps_bytes(self) -> None:
        before = self.path.read_bytes()
        with self.assertRaises(prd_registration.ConfirmationMismatch):
            prd_registration.write_confirmation(
                self.path, by="operator", at=AT, authorization=AUTHORIZATION)
        self.assertEqual(self.path.read_bytes(), before)

    def test_confirm_file_raises_and_keeps_bytes(self) -> None:
        before = self.path.read_bytes()
        with self.assertRaises(prd_registration.ConfirmationMismatch):
            prd.confirm_file(self.path, at=AT)
        self.assertEqual(self.path.read_bytes(), before)

    def test_cli_exits_two_and_names_mismatch(self) -> None:
        before = self.path.read_bytes()
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [sys.executable, "-m", "codist", "prd", "confirm", str(self.path)],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("E_CONFIRMATION_MISMATCH", result.stderr)
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
