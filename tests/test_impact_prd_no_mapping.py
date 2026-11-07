"""AC-131 / T07：无图纸可映射时必须显式写「无图纸可映射」。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import impact, impact_prd
from codist.canonical import canonical_bytes

ROOT = Path(__file__).resolve().parents[1]


def _machine(revision: int, statement: str) -> dict:
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": revision,
        "title": "fixture",
        "goal": "fixture",
        "requirements": [
            {
                "req_id": "REQ-01",
                "statement": statement,
                "origin": "user",
                "source_refs": ["demo/doc#01"],
                "acceptance": ["AC-01"],
            }
        ],
        "acceptance": [
            {
                "ac_id": "AC-01",
                "criterion": statement,
                "verify": {"kind": "manual", "steps": ["x"]},
            }
        ],
        "out_of_scope": [],
        "undecided": [],
    }


class NoMappingCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "prd").mkdir()
        base = _machine(1, "旧")
        head = _machine(2, "新")
        artifact = {
            "schema": "codist/prd-artifact@1",
            "prd_id": "PRD-0001",
            "revision": 1,
            "prd_hash": "0" * 64,
            "digest": "0" * 64,
            "machine": base,
        }
        (self.root / "prd" / "PRD-0001.rev1.json").write_bytes(
            canonical_bytes(artifact) + b"\n"
        )
        (self.root / "prd" / "PRD-0001.md").write_text(
            "# fixture\n\n```codist-prd\n"
            + json.dumps(head, ensure_ascii=False, indent=2)
            + "\n```\n",
            encoding="utf-8",
            newline="\n",
        )

    def test_cli_prints_explicit_message_and_exits_zero(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [
                sys.executable, "-m", "codist.impact", "prd-candidates",
                "prd/PRD-0001.md", "--root", str(self.root),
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
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("无图纸可映射", result.stdout)
        self.assertIn("drawings: []", result.stdout)

    def test_json_has_explicit_flag(self) -> None:
        result = subprocess.run(
            [
                sys.executable, "-m", "codist.impact", "prd-candidates",
                "prd/PRD-0001.md", "--root", str(self.root), "--json",
            ],
            cwd=ROOT,
            env={
                **os.environ,
                "PYTHONPATH": str(ROOT / "src"),
                "PYTHONIOENCODING": "utf-8",
            },
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        document = json.loads(result.stdout)
        self.assertTrue(document["no_drawing_mapping"])
        self.assertEqual(document["message"], "无图纸可映射")

    def test_no_changes_is_not_no_mapping(self) -> None:
        document = impact_prd.candidates(
            {
                "requirements": {"added": [], "removed": [], "changed": []},
                "acceptance": {"added": [], "removed": [], "changed": []},
            },
            [],
            {},
        )
        self.assertFalse(document["no_drawing_mapping"])
        self.assertEqual(document["message"], "两版 PRD 的 REQ/AC 无变化")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
