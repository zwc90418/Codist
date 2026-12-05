"""ADR/评审/棘轮收据（DRW-0010/T03）。"""

from __future__ import annotations

import unittest

from codist import arch_ratchet, arch_review


def codes(findings):
    return [item["code"] for item in findings]


class ReviewTest(unittest.TestCase):
    def test_adr_complete_passes(self) -> None:
        block = {"adrs": [{"gap": "g", "options": "o", "decision": "d",
                           "owner": "op", "revisit": "当 QPS > 100 时重审"}]}
        self.assertEqual(arch_review.check_adrs(block), [])

    def test_adr_missing_and_unfalsifiable(self) -> None:
        block = {"adrs": [{"gap": "g", "options": "o", "decision": "d",
                           "owner": "op", "revisit": "以后再说"}]}
        found = codes(arch_review.check_adrs(block))
        self.assertIn("E_ARCH_ADR_REVISIT", found)

    def test_review_must_check_facts_and_give_boundary(self) -> None:
        found = codes(arch_review.check_review({"facts_checked": False, "boundaries": []}))
        self.assertIn("E_ARCH_REVIEW_FACTS", found)
        self.assertIn("E_ARCH_REVIEW_BOUNDARY", found)

    def test_ratchet_growth_but_not_overdue(self) -> None:
        entries = [{"path": "baseline.py", "lines": 401, "due": "M8@2099-12-31"}]
        self.assertEqual(arch_ratchet.check(entries, {"baseline.py": 401}, 21), [])
        self.assertEqual(codes(arch_ratchet.check(entries, {"baseline.py": 402}, 21)),
                         ["E_ARCH_RATCHET_GROWTH"])


if __name__ == "__main__":
    unittest.main()
