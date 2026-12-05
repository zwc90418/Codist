"""AC-130 / T06：``claims init --write`` 增量合并，既有 verdict/摘要原样保留。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import claims, claims_store

ROOT = Path(__file__).resolve().parents[1]
DOC = """# demo

## 一

- 必须记录每个判定。
"""

SECOND = "## 二\n\n- 不许跳过评审。\n"


def _base_claims() -> dict:
    return {
        "schema": "codist/source-claims@1",
        "project": "reqdiscuss/demo",
        "stats": {"total": 1},
        "claims": {
            "demo/doc#01#c01": {
                "verdict": "prd",
                "target": "REQ-01",
                "digest": "keep-this-digest",
                "anchor": "demo/doc#01",
            },
            "demo/doc#99#c01": {
                "verdict": "out_of_scope",
                "reason": "旧条款，新文档里已不存在",
                "digest": "stale-digest",
                "anchor": "demo/doc#99",
            },
        },
    }


class MergeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.directory = self.root / "reqdiscuss" / "demo"
        self.directory.mkdir(parents=True)
        (self.directory / "doc.md").write_text(DOC, encoding="utf-8", newline="\n")
        self.target = self.directory / "claims.json"
        self.existing = _base_claims()
        self.target.write_text(
            json.dumps(self.existing, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    def test_merge_preserves_every_existing_value(self) -> None:
        before = self.target.read_bytes()
        result = claims.init_merge(self.directory, self.target, write=True)
        self.assertFalse(result["written"])
        self.assertEqual(result["added"], 0)
        data = json.loads(self.target.read_text(encoding="utf-8"))
        self.assertEqual(data["claims"]["demo/doc#01#c01"], self.existing["claims"]["demo/doc#01#c01"])
        self.assertEqual(data["claims"]["demo/doc#99#c01"], self.existing["claims"]["demo/doc#99#c01"])
        self.assertEqual(data["project"], "reqdiscuss/demo")
        self.assertEqual(data["stats"], {"total": 1})
        # 当前文档里的条款已经在旧文件里：不写，字节不变。
        self.assertEqual(self.target.read_bytes(), before)

    def test_new_clause_gets_skeleton_and_old_values_stay(self) -> None:
        (self.directory / "doc.md").write_text(DOC + "\n" + SECOND, encoding="utf-8", newline="\n")
        result = claims.init_merge(self.directory, self.target, write=True)
        self.assertEqual(result["added"], 1)
        data = json.loads(self.target.read_text(encoding="utf-8"))
        self.assertEqual(len(data["claims"]), 3)
        self.assertEqual(data["claims"]["demo/doc#01#c01"], self.existing["claims"]["demo/doc#01#c01"])
        self.assertEqual(data["claims"]["demo/doc#99#c01"], self.existing["claims"]["demo/doc#99#c01"])
        new_id = next(
            claim_id for claim_id in data["claims"] if claim_id not in self.existing["claims"]
        )
        self.assertEqual(data["claims"][new_id]["verdict"], "undecided")
        self.assertIn("digest", data["claims"][new_id])
        self.assertIn("anchor", data["claims"][new_id])

    def test_cli_write_uses_merge_and_reports_zero_new(self) -> None:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        result = subprocess.run(
            [
                sys.executable, "-m", "codist.claims", "init",
                "--project", str(self.directory),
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
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("未改动", result.stdout)

    def test_real_claims_file_has_no_new_clause(self) -> None:
        real = ROOT / "reqdiscuss" / "codist" / "claims.json"
        existing = claims_store.load(real)
        documents = claims_store.document_claims(real.parent)
        merged, added = claims_store.merge(existing, documents)
        self.assertEqual(added, [])
        self.assertEqual(merged, existing)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
