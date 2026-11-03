"""条款覆盖门收据（REQ-76 / DRW-0007/T03）：逐条判定与覆盖闭包。

判定是纯函数：``check(claims, documents, requirements)``。这里逐条掰断：
未判定、target 不存在、waived 缺 owner/due、摘要漂移、账本多余条目、REQ 无人认领。
"""

from __future__ import annotations

import unittest

from codist import claims_check

REQ = {"REQ-1": ["p/doc#01"]}
CLAIM = "p/doc#01#c01"


def documents() -> list[dict]:
    return [{"id": CLAIM, "anchor": "p/doc#01", "digest": "d1", "file": "doc.md"}]


def codes(findings) -> list[str]:
    return [item["code"] for item in findings]


def entry(verdict: str, **fields) -> dict:
    return {"verdict": verdict, **fields}


class CheckTest(unittest.TestCase):
    def test_prd_claim_covers_the_requirement(self) -> None:
        claims = {CLAIM: entry("prd", target="REQ-1", digest="d1")}
        self.assertEqual(claims_check.check(claims, documents(), REQ), [])

    def test_missing_claim_is_undecided_and_leaves_req_unclaimed(self) -> None:
        found = codes(claims_check.check({}, documents(), REQ))
        self.assertIn("E_CLAIM_UNDECIDED", found)
        self.assertIn("E_REQ_NO_CLAIM", found)

    def test_explicit_undecided_is_reported(self) -> None:
        found = codes(claims_check.check({CLAIM: entry("undecided")}, documents(), REQ))
        self.assertIn("E_CLAIM_UNDECIDED", found)

    def test_unknown_prd_target_is_rejected(self) -> None:
        found = codes(claims_check.check(
            {CLAIM: entry("prd", target="REQ-9")}, documents(), REQ))
        self.assertIn("E_CLAIM_TARGET_UNKNOWN", found)

    def test_merged_target_must_be_a_known_claim(self) -> None:
        found = codes(claims_check.check(
            {CLAIM: entry("merged", target="p/doc#01#c99")}, documents(), REQ))
        self.assertIn("E_CLAIM_TARGET_UNKNOWN", found)

    def test_out_of_scope_needs_a_reason(self) -> None:
        found = codes(claims_check.check(
            {CLAIM: entry("out_of_scope")}, documents(), REQ))
        self.assertIn("E_CLAIM_NO_REASON", found)

    def test_waiver_needs_owner_and_due(self) -> None:
        claims = {"p/doc#01": entry("waived", atomic={"owner": "supervisor"})}
        found = codes(claims_check.check(claims, documents(), REQ))
        self.assertIn("E_CLAIM_ATOMIC", found)
        self.assertIn("E_CLAIM_UNDECIDED", found, "waived 无效时条款仍算未判定")

    def test_valid_waiver_covers_its_clauses_and_requirement(self) -> None:
        claims = {"p/doc#01": entry("waived", atomic={
            "owner": "supervisor", "due_milestone": "M3"})}
        self.assertEqual(claims_check.check(claims, documents(), REQ), [])

    def test_digest_drift_invalidates_the_verdict(self) -> None:
        found = codes(claims_check.check(
            {CLAIM: entry("prd", target="REQ-1", digest="old")}, documents(), REQ))
        self.assertIn("E_CLAIM_STALE", found)
        self.assertIn("E_REQ_NO_CLAIM", found, "漂移的判定不能算已认领")

    def test_claim_gone_from_documents_is_reported(self) -> None:
        claims = {CLAIM: entry("prd", target="REQ-1", digest="d1"),
                  "p/doc#02#c01": entry("prd", target="REQ-1")}
        found = codes(claims_check.check(claims, documents(), REQ))
        self.assertIn("E_CLAIM_UNKNOWN", found)

    def test_missing_digest_is_a_stale_verdict(self) -> None:
        found = codes(claims_check.check(
            {CLAIM: entry("prd", target="REQ-1")}, documents(), REQ))
        self.assertIn("E_CLAIM_STALE", found)
        self.assertIn("E_REQ_NO_CLAIM", found, "没有摘要的判定不能算已认领")

    def test_empty_digest_is_a_stale_verdict(self) -> None:
        found = codes(claims_check.check(
            {CLAIM: entry("prd", target="REQ-1", digest="   ")}, documents(), REQ))
        self.assertIn("E_CLAIM_STALE", found)

    def test_merged_chain_to_a_decided_clause_passes(self) -> None:
        documents = [
            {"id": "p/doc#01#c01", "anchor": "p/doc#01", "digest": "d1"},
            {"id": "p/doc#01#c02", "anchor": "p/doc#01", "digest": "d2"},
        ]
        claims = {
            "p/doc#01#c01": entry("merged", target="p/doc#01#c02", digest="d1"),
            "p/doc#01#c02": entry("prd", target="REQ-1", digest="d2"),
        }
        self.assertEqual(claims_check.check(claims, documents, REQ), [])

    def test_merged_self_reference_is_rejected(self) -> None:
        found = codes(claims_check.check(
            {CLAIM: entry("merged", target=CLAIM, digest="d1")}, documents(), REQ))
        self.assertIn("E_CLAIM_TARGET_UNKNOWN", found)

    def test_merged_cycle_is_rejected(self) -> None:
        documents = [
            {"id": "p/doc#01#c01", "anchor": "p/doc#01", "digest": "d1"},
            {"id": "p/doc#01#c02", "anchor": "p/doc#01", "digest": "d2"},
        ]
        claims = {
            "p/doc#01#c01": entry("merged", target="p/doc#01#c02", digest="d1"),
            "p/doc#01#c02": entry("merged", target="p/doc#01#c01", digest="d2"),
        }
        found = codes(claims_check.check(claims, documents, REQ))
        self.assertIn("E_CLAIM_TARGET_UNKNOWN", found)

    def test_merged_chain_to_undecided_is_rejected(self) -> None:
        documents = [
            {"id": "p/doc#01#c01", "anchor": "p/doc#01", "digest": "d1"},
            {"id": "p/doc#01#c02", "anchor": "p/doc#01", "digest": "d2"},
        ]
        claims = {
            "p/doc#01#c01": entry("merged", target="p/doc#01#c02", digest="d1"),
            "p/doc#01#c02": entry("undecided", digest="d2"),
        }
        found = codes(claims_check.check(claims, documents, REQ))
        self.assertIn("E_CLAIM_TARGET_UNKNOWN", found)


if __name__ == "__main__":
    unittest.main()
