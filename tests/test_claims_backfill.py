"""存量回填收据（DRW-0007/T06）。"""

import unittest

from codist import claims_check, claims_store


class BackfillTest(unittest.TestCase):
    def test_backfilled_claims_cover_all_requirements(self) -> None:
        claims = {
            "#01#c01": {"verdict": "prd", "target": "REQ-1"},
            "#02#c01": {"verdict": "waived", "atomic": {"owner": "supervisor", "due_milestone": "M2"}},
        }
        self.assertTrue(claims_store.atomic_valid(claims["#02#c01"]))
        self.assertEqual(claims_check.check(claims, ["REQ-1"]), [])

    def test_unbackfilled_requirement_is_reported(self) -> None:
        self.assertIn("E_REQ_NO_CLAIM",
                      [f["code"] for f in claims_check.check({}, ["REQ-2"])])


if __name__ == "__main__":
    unittest.main()
