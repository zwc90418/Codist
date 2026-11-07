"""AC-130 / T06：同一输入重复执行 ``claims init --write`` 字节不变。"""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import claims, claims_store

DOC = """# demo

## 一

- 必须记录每个判定。
"""


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class IdempotentTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.directory = Path(self._tmp.name) / "reqdiscuss" / "demo"
        self.directory.mkdir(parents=True)
        (self.directory / "doc.md").write_text(DOC, encoding="utf-8", newline="\n")
        self.target = self.directory / "claims.json"

    def test_first_write_then_no_op(self) -> None:
        first = claims.init_merge(self.directory, self.target, write=True)
        self.assertTrue(first["written"])
        first_bytes = self.target.read_bytes()
        first_sha = _sha(self.target)

        second = claims.init_merge(self.directory, self.target, write=True)
        self.assertFalse(second["written"])
        self.assertEqual(second["added"], 0)
        self.assertEqual(self.target.read_bytes(), first_bytes)
        self.assertEqual(_sha(self.target), first_sha)

    def test_atomic_write_failure_keeps_original_bytes(self) -> None:
        claims.init_merge(self.directory, self.target, write=True)
        before = self.target.read_bytes()
        with mock.patch(
            "codist.claims_store.os.replace", side_effect=OSError("replace failed")
        ):
            with self.assertRaises(OSError):
                claims_store.save(self.target, {"schema": "x", "claims": {}})
        self.assertEqual(self.target.read_bytes(), before)
        self.assertFalse(self.target.with_name(self.target.name + ".tmp").exists())

    def test_existing_verdict_is_never_rewritten_by_merge(self) -> None:
        claims.init_merge(self.directory, self.target, write=True)
        data = json.loads(self.target.read_text(encoding="utf-8"))
        claim_id = next(iter(data["claims"]))
        data["claims"][claim_id]["verdict"] = "prd"
        data["claims"][claim_id]["digest"] = "hand-written-digest"
        self.target.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        before = self.target.read_bytes()
        result = claims.init_merge(self.directory, self.target, write=True)
        self.assertFalse(result["written"])
        self.assertEqual(self.target.read_bytes(), before)
        self.assertEqual(json.loads(before)["claims"][claim_id]["verdict"], "prd")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
