"""claims.json 读写收据（DRW-0007/T02）。"""

import tempfile
import unittest
from pathlib import Path

from codist import claims_store


class StoreTest(unittest.TestCase):
    def test_roundtrip_and_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.json"
            data = {"schema": claims_store.SCHEMA, "claims": {"#01#c01": {"verdict": "prd", "target": "REQ-1"}}}
            claims_store.save(path, data)
            self.assertEqual(claims_store.load(path), data)
            self.assertTrue(claims_store.atomic_valid({"atomic": {"owner": "op", "due_milestone": "M2"}}))
            self.assertFalse(claims_store.atomic_valid({"atomic": {"owner": "op"}}))

    def test_document_claims_have_stable_prefixed_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "reqdiscuss" / "demo"
            project.mkdir(parents=True)
            (project / "doc.md").write_text(
                "# t\n\n## 一\n\n- 必须做甲。\n- 不得做乙。\n", encoding="utf-8")
            again = (project / "doc.md").read_text(encoding="utf-8")
            first = claims_store.document_claims(project)
            (project / "doc.md").write_text(again, encoding="utf-8")
            second = claims_store.document_claims(project)
        self.assertEqual([item["id"] for item in first],
                         ["demo/doc#01#c01", "demo/doc#01#c02"])
        self.assertEqual([item["digest"] for item in first],
                         [item["digest"] for item in second])
        self.assertEqual(first[0]["anchor"], "demo/doc#01")


if __name__ == "__main__":
    unittest.main()
