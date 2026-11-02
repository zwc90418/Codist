"""注册门汇合收据（DRW-0007/T05 / REQ-76）：claims 从 CLI 到注册门只有一条判定路径。

判据：项目写了 ``claims.json`` 才算采用；未判定条款必须让 ``gate_findings`` 非空
（``prd register`` 会把它收成 ``E_SRC_COVERAGE_OPEN``），没有 claims.json 则不阻塞。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import claims_check, claims_store, sources_model

DOC = """# demo

## 一

- 必须记录每个判定。
"""


class GateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.project = Path(self._tmp.name) / "reqdiscuss" / "demo"
        self.project.mkdir(parents=True)
        (self.project / "doc.md").write_text(DOC, encoding="utf-8")
        self.claim = claims_store.document_claims(self.project)[0]
        self.requirements = {"REQ-1": ["demo/doc#01"]}

    def write_claims(self, entries: dict) -> None:
        (self.project / "claims.json").write_text(
            json.dumps({"schema": claims_store.SCHEMA, "claims": entries},
                       ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n")

    def test_absent_claims_file_means_not_adopted(self) -> None:
        self.assertEqual(claims_check.gate(self.project, self.requirements), [])

    def test_undecided_claim_blocks_the_gate_and_is_named(self) -> None:
        self.write_claims({self.claim["id"]: {"verdict": "undecided"}})
        found = claims_check.gate(self.project, self.requirements)
        hits = [item for item in found if item["code"] == "E_CLAIM_UNDECIDED"]
        self.assertEqual(len(hits), 1, found)
        self.assertIn(self.claim["id"], hits[0]["path"])

    def test_gate_findings_is_the_registration_entry(self) -> None:
        self.write_claims({self.claim["id"]: {"verdict": "undecided"}})
        findings = sources_model.gate_findings(Path(self._tmp.name), {
            "requirements": [{"req_id": "REQ-1", "source_refs": ["demo/doc#01"]}],
            "acceptance": [],
        })
        self.assertIn("E_CLAIM_UNDECIDED", [item["code"] for item in findings])

    def test_all_decided_claim_passes_the_gate(self) -> None:
        self.write_claims({self.claim["id"]: {
            "verdict": "prd", "target": "REQ-1", "digest": self.claim["digest"]}})
        self.assertEqual(claims_check.gate(self.project, self.requirements), [])

    def test_broken_claims_file_is_a_block_not_a_crash(self) -> None:
        (self.project / "claims.json").write_text("{not json", encoding="utf-8")
        found = claims_check.gate(self.project, self.requirements)
        self.assertEqual([item["code"] for item in found], ["E_CLAIM_SHAPE"])
        self.assertIn("fix", found[0])

    def test_atomic_waiver_covers_the_section_without_per_claim_entries(self) -> None:
        self.write_claims({"demo/doc#01": {
            "verdict": "waived",
            "atomic": {"owner": "supervisor", "due_milestone": "M3"}}})
        self.assertEqual(claims_check.gate(self.project, self.requirements), [])


if __name__ == "__main__":
    unittest.main()
