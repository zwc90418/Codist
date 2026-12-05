"""AC-129 / T05：重复确认不改正文、不改已写摘要、不产生第二条 confirmation。"""

from __future__ import annotations

import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import prd
from tests.support import sample_block, sample_markdown

ROOT = Path(__file__).resolve().parents[1]
AT = "2026-11-07T00:00:00+08:00"
AUTHORIZATION = "operator@2026-11-07T00:00:00+08:00:操作员确认本轮 PRD（夹具）"


class IdempotentTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "PRD-0001.md"
        block = copy.deepcopy(sample_block())
        block.pop("confirmation", None)
        self.path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")

    def test_second_confirm_changes_no_bytes(self) -> None:
        first = prd.confirm_file(self.path, by="operator", at=AT,
                                 authorization=AUTHORIZATION)
        self.assertTrue(first["wrote"])
        after_first = self.path.read_bytes()
        second = prd.confirm_file(self.path, by="operator", at="2027-01-01T00:00:00+08:00",
                                  authorization=AUTHORIZATION)
        self.assertTrue(second["already"])
        self.assertFalse(second["wrote"])
        self.assertEqual(self.path.read_bytes(), after_first)

        block, findings = prd.parse_document(self.path.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.assertEqual(block["confirmation"]["digest"], first["digest"])
        self.assertEqual(block["confirmation"]["at"], AT)

    def test_cli_twice_is_byte_stable(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        command = [
            sys.executable, "-m", "codist", "prd", "confirm", str(self.path)
        ]
        first = subprocess.run(
            command, cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60, check=False,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        after_first = self.path.read_bytes()
        second = subprocess.run(
            command, cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60, check=False,
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.path.read_bytes(), after_first)
        self.assertIn("已确认（未改动）", second.stdout)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
