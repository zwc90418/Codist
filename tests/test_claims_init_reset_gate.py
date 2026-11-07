"""AC-130 / T06：``--reset`` 需操作员确认；拒收时 claims.json 字节不变。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import claims

ROOT = Path(__file__).resolve().parents[1]
DOC = """# demo

## 一

- 必须记录每个判定。
"""


def _existing() -> dict:
    return {
        "schema": "codist/source-claims@1",
        "claims": {
            "demo/doc#01#c01": {
                "verdict": "prd",
                "target": "REQ-01",
                "digest": "keep-me",
            },
            "demo/doc#99#c01": {
                "verdict": "out_of_scope",
                "digest": "stale",
            },
        },
    }


class ResetGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.directory = self.root / "reqdiscuss" / "demo"
        self.directory.mkdir(parents=True)
        (self.directory / "doc.md").write_text(DOC, encoding="utf-8", newline="\n")
        self.target = self.directory / "claims.json"
        self.target.write_text(
            json.dumps(_existing(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    def test_reset_without_operator_confirmation_raises_and_keeps_bytes(self) -> None:
        before = self.target.read_bytes()
        with self.assertRaises(PermissionError):
            claims.init_merge(self.directory, self.target, write=True, reset=True)
        self.assertEqual(self.target.read_bytes(), before)

    def test_cli_reset_without_confirmation_exits_two_and_keeps_bytes(self) -> None:
        before = self.target.read_bytes()
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [
                sys.executable, "-m", "codist.claims", "init",
                "--project", str(self.directory),
                "--reset",
                "--write",
            ],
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
        self.assertIn("E_CONFIRM_REQUIRED", result.stderr)
        self.assertEqual(self.target.read_bytes(), before)

    def test_reset_with_operator_confirmation_rebuilds(self) -> None:
        result = claims.init_merge(
            self.directory,
            self.target,
            write=True,
            reset=True,
            operator_confirm="operator@2026-11-07:test-reset",
        )
        self.assertTrue(result["written"])
        data = json.loads(self.target.read_text(encoding="utf-8"))
        self.assertEqual(set(data["claims"]), {"demo/doc#01#c01"})
        self.assertEqual(data["claims"]["demo/doc#01#c01"]["verdict"], "undecided")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
