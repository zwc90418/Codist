"""存量回填收据（DRW-0007/T06 / REQ-76）：原子节豁免替代一次性全量豁免。

原子节豁免要能同时覆盖：该节里的条款（不必逐条判定）与回指该节的 REQ；
缺 owner/due 或摘要漂移时豁免不成立。另加本仓 `reqdiscuss/codist/claims.json`
的回填收据：条款数、摘要与现实一致，门禁为 0。
"""

from __future__ import annotations

import unittest

from codist import anchor_claims, claims_check, claims_store
from codist.prd_parse import parse_document

from tests.support import ROOT

CLAIM = "p/doc#01#c01"
ANCHOR = "p/doc#01"
REQ = {"REQ-1": [ANCHOR]}
PROJECT = ROOT / "reqdiscuss" / "codist"


def documents() -> list[dict]:
    return [{"id": CLAIM, "anchor": ANCHOR, "digest": "d1"}]


def codes(findings) -> list[str]:
    return [item["code"] for item in findings]


class BackfillTest(unittest.TestCase):
    def test_atomic_section_covers_clauses_and_requirements(self) -> None:
        claims = {ANCHOR: {"verdict": "waived",
                           "atomic": {"owner": "supervisor", "due_milestone": "M2"}}}
        self.assertTrue(claims_store.atomic_valid(claims[ANCHOR]))
        self.assertEqual(claims_check.check(claims, documents(), REQ), [])

    def test_unbackfilled_requirement_is_reported(self) -> None:
        self.assertIn("E_REQ_NO_CLAIM", codes(claims_check.check({}, documents(), REQ)))

    def test_waiver_without_due_is_not_a_valid_atomic_section(self) -> None:
        claims = {ANCHOR: {"verdict": "waived", "atomic": {"owner": "supervisor"}}}
        found = codes(claims_check.check(claims, documents(), REQ))
        self.assertIn("E_CLAIM_ATOMIC", found)
        self.assertIn("E_REQ_NO_CLAIM", found)

    def test_partial_backfill_still_reports_the_rest(self) -> None:
        claims = {CLAIM: {"verdict": "prd", "target": "REQ-1", "digest": "d1"}}
        documents_two = documents() + [{"id": "p/doc#01#c02", "anchor": ANCHOR,
                                        "digest": "d1"}]
        found = codes(claims_check.check(claims, documents_two, REQ))
        self.assertIn("E_CLAIM_UNDECIDED", found)
        self.assertNotIn("E_REQ_NO_CLAIM", found, "已认领的 REQ 不应再报")

    def test_heading_only_section_is_still_claimable(self) -> None:
        claims = anchor_claims.split("## 只有标题\n")
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0]["text"], "只有标题")
        self.assertTrue(claims[0].get("empty"))

    def test_heading_levels_match_the_anchor_model(self) -> None:
        text = "## 一级\n\n- 必须保留\n\n### 二级\n\n- 不得删除\n"
        claims = anchor_claims.split(text)
        self.assertEqual({item["anchor"] for item in claims}, {"#01", "#02"})

    def test_earlier_section_does_not_shift_later_ids(self) -> None:
        before = anchor_claims.split("## 甲\n\n- 必须一\n\n## 乙\n\n- 必须二\n")
        after = anchor_claims.split("## 甲\n\n- 必须一\n- 必须加\n\n## 乙\n\n- 必须二\n")
        second_before = [item["id"] for item in before if item["anchor"] == "#02"]
        second_after = [item["id"] for item in after if item["anchor"] == "#02"]
        self.assertEqual(second_before, second_after)


class RepositoryClaimsTest(unittest.TestCase):
    """本仓已经采用的 claims.json：回填完整、摘要不漂、门禁为 0。"""

    def setUp(self) -> None:
        self.claims = claims_store.document_claims(PROJECT)
        self.data = claims_store.load(PROJECT / "claims.json")
        prd, findings = parse_document((ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.requirements = {
            item["req_id"]: [ref for ref in item.get("source_refs") or [] if isinstance(ref, str)]
            for item in prd["requirements"]
        }

    def test_every_clause_has_a_claim_and_no_orphans(self) -> None:
        self.assertEqual(set(self.data["claims"]), {item["id"] for item in self.claims})

    def test_every_claim_digest_matches_the_current_text(self) -> None:
        digests = {item["id"]: item["digest"] for item in self.claims}
        stale = [
            key for key, entry in self.data["claims"].items()
            if entry.get("digest") != digests.get(key)
        ]
        self.assertEqual(stale, [])

    def test_gate_is_clean(self) -> None:
        self.assertEqual(
            claims_check.check(self.data["claims"], self.claims, self.requirements), []
        )

    def test_tampering_one_digest_is_caught(self) -> None:
        key = next(iter(self.data["claims"]))
        self.data["claims"][key]["digest"] = "0" * 16
        found = codes(claims_check.check(self.data["claims"], self.claims, self.requirements))
        self.assertIn("E_CLAIM_STALE", found)


if __name__ == "__main__":
    unittest.main()
