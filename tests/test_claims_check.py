"""条款覆盖门收据（DRW-0007/T03）。"""

import unittest

from codist import claims_check


def codes(findings):
    return [item["code"] for item in findings]


class CheckTest(unittest.TestCase):
    def test_every_requirement_claimed(self) -> None:
        claims = {"a": {"verdict": "prd", "target": "REQ-1"}}
        self.assertEqual(claims_check.check(claims, ["REQ-1"]), [])

    def test_missing_and_undecided(self) -> None:
        claims = {"a": {"verdict": "undecided"}}
        found = codes(claims_check.check(claims, ["REQ-1"]))
        self.assertIn("E_CLAIM_UNDECIDED", found)
        self.assertIn("E_REQ_NO_CLAIM", found)

    def test_unknown_target(self) -> None:
        claims = {"a": {"verdict": "prd", "target": "REQ-9"}}
        self.assertIn("E_CLAIM_TARGET_UNKNOWN", codes(claims_check.check(claims, ["REQ-1"])))


if __name__ == "__main__":
    unittest.main()
