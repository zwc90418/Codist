"""T07：M3 临时评审记录的形状与校验（DRW-0013 T07 D-02/D-03）。

- ``reviews/PRD-0001.rev17.review.json`` 覆盖 PRD-0001 rev17 的 scope（REQ-63/66/68/78/79/80/81/89）；
- artifact.hash 等于 PRD 机器块重算值；reviewer 两个独立声明都是 false；
- 原子性候选逐条有结论、架构 verdict 逐条有 rules[]、能力逐条有归宿、复核差异逐条处置；
- 与 .md 人类可读投影同批存在；rev17 已注册，因此评审门不追溯（不产生 findings）。
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from codist import prd_revision
from codist.canonical import prd_hash
from codist.checklist import (
    review_record_arch_fit,
    review_record_atomicity,
    review_record_blind_extraction,
    review_record_capabilities,
)
from codist.drawing_parse import parse_document
from codist.prd_duplicates import atomicity_candidates
from codist.prd_parse import parse_document as parse_prd

from tests.support import ROOT

REVIEW_JSON = ROOT / "reviews" / "PRD-0001.rev17.review.json"
REVIEW_MD = ROOT / "reviews" / "PRD-0001.rev17.review.md"
CANDIDATE = ROOT / "dispatch" / "M3" / "B1c" / "DRW-0013.candidate.md"
SCOPE = ["REQ-63", "REQ-66", "REQ-68", "REQ-78", "REQ-79", "REQ-80", "REQ-81", "REQ-89"]


def _prd() -> dict:
    block, findings = parse_prd((ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


def _record() -> dict:
    return json.loads(REVIEW_JSON.read_text(encoding="utf-8"))


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


class ReviewRecordShapeTest(unittest.TestCase):
    def test_artifact_matches_rev17(self) -> None:
        prd = _prd()
        record = _record()
        self.assertEqual(record["schema"], "codist/prd-review@1")
        self.assertEqual(record["artifact"]["id"], "PRD-0001")
        self.assertEqual(record["artifact"]["rev"], 17)
        self.assertEqual(record["artifact"]["hash"], prd_hash(prd))
        self.assertEqual(
            record["artifact"]["hash"],
            "fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447",
        )

    def test_reviewer_declares_independence(self) -> None:
        reviewer = _record()["reviewer"]
        self.assertEqual(reviewer["by"], "codex")
        self.assertIs(reviewer["read_prd"], False)
        self.assertIs(reviewer["read_first_extraction"], False)

    def test_atomicity_covers_every_machine_candidate(self) -> None:
        prd = _prd()
        requirements = [row for row in prd["requirements"] if row["req_id"] in SCOPE]
        candidates = atomicity_candidates(requirements)
        self.assertEqual([row["req_id"] for row in candidates], SCOPE)
        self.assertEqual(review_record_atomicity(_record(), candidates), [])

    def test_architecture_verdicts_cover_every_req_with_rules(self) -> None:
        findings = review_record_arch_fit(_record(), SCOPE)
        self.assertEqual(findings, [], findings)
        for verdict in _record()["architecture"]["verdicts"]:
            self.assertTrue(verdict["rules"])

    def test_capabilities_have_dispositions(self) -> None:
        record = _record()
        produced = {row["id"] for row in record["capabilities"]}
        self.assertEqual(review_record_capabilities(record, produced), [])
        self.assertTrue(all(row["disposition"] in {"new_req", "merge", "infrastructure"}
                            for row in record["capabilities"]))

    def test_blind_extraction_is_early_and_dispositioned(self) -> None:
        record = _record()
        self.assertEqual(
            review_record_blind_extraction(
                record, registered=True, registration_at="2026-11-04T14:22:00+08:00"
            ),
            [],
        )
        for item in record["blind_extraction"]["diff"]:
            self.assertTrue(item["disposition"].strip())
            self.assertNotIn("at", item)

    def test_novice_choice_is_complete(self) -> None:
        from codist.arch_review import novice_choice

        self.assertEqual(novice_choice(_record()["architecture_novice"]), [])

    def test_markdown_projection_exists_and_mentions_every_req(self) -> None:
        text = REVIEW_MD.read_text(encoding="utf-8")
        for req_id in SCOPE:
            self.assertIn(req_id, text)
        self.assertIn("PRD-0001 rev17", text)
        self.assertIn("review.jsonl", text)


class RegistrationGateTest(unittest.TestCase):
    def test_registered_rev17_is_not_retroactive(self) -> None:
        block, findings = parse_document(CANDIDATE.read_text(encoding="utf-8"))
        assert block is not None and not findings, findings
        gate_findings: list[dict[str, str]] = []
        prd_revision.review_gate(block, gate_findings, ROOT)
        self.assertEqual(gate_findings, [])

    def test_unregistered_copy_would_be_checked(self) -> None:
        """同一函数对未注册版本确实会触发：缺记录时拒（证明门不是空转）。"""
        import tempfile
        import shutil

        block, findings = parse_document(CANDIDATE.read_text(encoding="utf-8"))
        assert block is not None and not findings, findings
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prd").mkdir()
            shutil.copy2(ROOT / "prd" / "PRD-0001.md", root / "prd" / "PRD-0001.md")
            (root / "reviews").mkdir()
            (root / "drawings").mkdir()
            gate: list[dict[str, str]] = []
            prd_revision.review_gate(block, gate, root)
        self.assertEqual(_codes(gate), ["E_DECISION_MISSING"])
        self.assertIn("评审记录", gate[0]["message"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
