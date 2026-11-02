"""注册门汇合收据（DRW-0007/T05）。"""

import unittest

from codist import claims_check


class GateTest(unittest.TestCase):
    def test_waived_requires_owner_and_due(self) -> None:
        claims = {"a": {"verdict": "waived", "atomic": {"owner": "op"}}}
        self.assertIn("E_CLAIM_ATOMIC", [f["code"] for f in claims_check.check(claims, [])])

    def test_valid_waiver_passes(self) -> None:
        claims = {"a": {"verdict": "waived", "atomic": {"owner": "op", "due_milestone": "M2"}}}
        self.assertEqual(claims_check.check(claims, []), [])


if __name__ == "__main__":
    unittest.main()
