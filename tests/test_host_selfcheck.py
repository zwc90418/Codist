"""宿主只读自检收据（AC-75）。"""

import unittest

from codist import host_selfcheck


class HostTest(unittest.TestCase):
    def test_missing_env_reported_without_values(self) -> None:
        result = host_selfcheck.check({})
        self.assertEqual(result, {"ok": False, "missing": ["DSH_HOME"]})
        self.assertTrue(host_selfcheck.check({"DSH_HOME": "x"})["ok"])


if __name__ == "__main__":
    unittest.main()
