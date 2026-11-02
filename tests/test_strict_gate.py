"""严格门收据（DRW-0005/T01）。"""

import unittest
from pathlib import Path

from codist import closure


class StrictGateTest(unittest.TestCase):
    def test_unknown_milestone_is_rejected(self) -> None:
        with self.assertRaises(Exception):
            closure.check("M9", Path("."))

    def test_confirm_requires_a_known_milestone(self) -> None:
        with self.assertRaises(Exception):
            closure.confirm("M9", Path("."))


if __name__ == "__main__":
    unittest.main()
