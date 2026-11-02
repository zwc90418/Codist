"""存量回填收据（DRW-0007/T06 / REQ-76）：原子节豁免替代一次性全量豁免。

原子节豁免要能同时覆盖：该节里的条款（不必逐条判定）与回指该节的 REQ；
缺 owner/due 或摘要漂移时豁免不成立。
"""

from __future__ import annotations

import unittest

from codist import claims_check, claims_store

CLAIM = "p/doc#01#c01"
ANCHOR = "p/doc#01"
REQ = {"REQ-1": [ANCHOR]}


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


if __name__ == "__main__":
    unittest.main()
