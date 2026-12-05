"""AC-130 / T06：``--reset`` 需**可核**的操作员确认；拒收时 claims.json 字节不变。

确认值不是任意非空串：必须是仓库既有的 ``operator@<时间或决定号>:<理由>`` 形式
（``codist.claims.OPERATOR_CONFIRM``）。不匹配退 2、stderr 首行 ``E_CONFIRM_REQUIRED:``；
匹配才重建，并把确认值回显到 stdout 留痕。
"""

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
VALID = "operator@2026-11-07:choose-A"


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

    def _cli(self, *extra: str) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [
                sys.executable, "-m", "codist.claims", "init",
                "--project", str(self.directory),
                *extra,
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

    def test_reset_without_operator_confirmation_raises_and_keeps_bytes(self) -> None:
        before = self.target.read_bytes()
        with self.assertRaises(PermissionError):
            claims.init_merge(self.directory, self.target, write=True, reset=True)
        self.assertEqual(self.target.read_bytes(), before)

    def test_reset_with_a_malformed_confirmation_is_rejected(self) -> None:
        before = self.target.read_bytes()
        for value in ("x", "operator", "operator@", "operator@2026-11-07",
                      "operator@2026-11-07:", "Operator@2026-11-07:reason",
                      "operator@ 2026-11-07:reason",
                      " operator@2026-11-07:choose-A",
                      "operator@2026-11-07: choose-A",
                      "operator@2026-11-07:choose-A\n"):
            with self.subTest(value=value):
                with self.assertRaises(PermissionError):
                    claims.init_merge(self.directory, self.target, write=True,
                                      reset=True, operator_confirm=value)
                self.assertEqual(self.target.read_bytes(), before)

    def test_cli_reset_without_confirmation_exits_two_and_keeps_bytes(self) -> None:
        before = self.target.read_bytes()
        result = self._cli("--reset", "--write")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertTrue(result.stderr.splitlines()[0].startswith("E_CONFIRM_REQUIRED:"))
        self.assertEqual(self.target.read_bytes(), before)

    def test_cli_reset_with_a_malformed_confirmation_exits_two_and_keeps_bytes(self) -> None:
        before = self.target.read_bytes()
        result = self._cli("--reset", "maybe", "--write")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertTrue(result.stderr.splitlines()[0].startswith("E_CONFIRM_REQUIRED:"))
        self.assertEqual(self.target.read_bytes(), before)

    def test_reset_with_operator_confirmation_rebuilds(self) -> None:
        result = claims.init_merge(
            self.directory,
            self.target,
            write=True,
            reset=True,
            operator_confirm=VALID,
        )
        self.assertTrue(result["written"])
        self.assertEqual(result["operator_confirm"], VALID)
        data = json.loads(self.target.read_text(encoding="utf-8"))
        self.assertEqual(set(data["claims"]), {"demo/doc#01#c01"})
        self.assertEqual(data["claims"]["demo/doc#01#c01"]["verdict"], "undecided")

    def test_cli_reset_with_operator_confirmation_echoes_the_value(self) -> None:
        result = self._cli("--reset", VALID, "--write")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(VALID, result.stdout)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
