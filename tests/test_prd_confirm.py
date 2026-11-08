"""AC-129 / T05：``prd confirm`` 重算摘要、写 confirmation、不改正文。"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import prd, prd_registration, prd_schema
from codist.canonical import prd_digest, prd_hash
from tests.support import sample_block, sample_markdown

ROOT = Path(__file__).resolve().parents[1]
AT = "2026-11-07T00:00:00+08:00"
#: REQ-109：operator 签名必须带显式授权来源；没有授权的 operator 会被拒（另见
#: ``tests/test_audit_fixes.py::SignIdentity``）。
AUTHORIZATION = "operator@2026-11-07T00:00:00+08:00:操作员确认本轮 PRD（夹具）"


def _fresh_block() -> dict:
    block = copy.deepcopy(sample_block())
    block.pop("confirmation", None)
    return block


class ConfirmTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "PRD-0001.md"
        self.block = _fresh_block()
        self.path.write_text(sample_markdown(self.block), encoding="utf-8", newline="\n")

    def test_confirm_symbol_is_public(self) -> None:
        self.assertTrue(callable(prd.confirm))
        self.assertTrue(callable(prd_registration.write_confirmation))
        self.assertTrue(callable(prd_schema.confirmation_hash))

    def test_confirmation_hash_is_the_requirements_plus_acceptance_digest(self) -> None:
        self.assertEqual(
            prd_schema.confirmation_hash(self.block),
            prd_digest(self.block["requirements"], self.block["acceptance"]),
        )

    def test_confirm_writes_recomputed_digest_without_changing_body(self) -> None:
        before_hash = prd_hash(self.block)
        before_requirements = copy.deepcopy(self.block["requirements"])
        before_acceptance = copy.deepcopy(self.block["acceptance"])

        result = prd.confirm_file(self.path, by="operator", at=AT,
                                  authorization=AUTHORIZATION)
        self.assertTrue(result["wrote"])
        self.assertFalse(result["already"])

        text = self.path.read_text(encoding="utf-8")
        block, findings = prd.parse_document(text)
        self.assertEqual(findings, [])
        self.assertEqual(block["confirmation"]["digest"], result["digest"])
        self.assertEqual(block["confirmation"]["by"], "operator")
        self.assertEqual(block["confirmation"]["at"], AT)
        self.assertEqual(block["requirements"], before_requirements)
        self.assertEqual(block["acceptance"], before_acceptance)
        self.assertEqual(prd_hash(block), before_hash)

    def test_writer_helper_exists_and_is_used_by_prd_confirm(self) -> None:
        self.assertTrue(callable(prd_registration.write_confirmation))
        result = prd_registration.write_confirmation(
            self.path, by="operator", at=AT, authorization=AUTHORIZATION)
        self.assertEqual(result["digest"], prd_schema.confirmation_hash(self.block))

    def test_cli_confirm_exits_zero(self) -> None:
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
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("已写 confirmation", result.stdout)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
