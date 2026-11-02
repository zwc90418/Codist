"""M2 收口 e2e 收据（DRW-0005/T05）。"""

import unittest
from pathlib import Path

from codist import closure


class M2ClosureTest(unittest.TestCase):
    def test_check_requires_a_planned_milestone(self) -> None:
        with self.assertRaises(Exception):
            closure.check("M9", Path("."))

    def test_confirm_does_not_write_for_unknown_milestone(self) -> None:
        with self.assertRaises(Exception):
            closure.confirm("M9", Path("."))


if __name__ == "__main__":
    unittest.main()
