"""入口属主与宿主自检收据（DRW-0005/T04）。"""

import unittest

from codist import entry_authority, host_selfcheck


class EntryTest(unittest.TestCase):
    def test_ownerless_entry_is_rejected(self) -> None:
        found = entry_authority.check("EP-01", None)
        self.assertEqual(found[0]["code"], "E_ENTRY_NO_AUTHORITY")
        self.assertEqual(entry_authority.check("EP-01", "T01"), [])

    def test_cross_authority_needs_resolution(self) -> None:
        found = entry_authority.check("EP-01", "T02", allowed=False)
        self.assertEqual(found[0]["code"], "E_ENTRY_CROSS_AUTHORITY")
        self.assertEqual(entry_authority.check("EP-01", "T02", allowed=False,
                                               resolution_by="operator@1"), [])

    def test_host_selfcheck_reports_missing_without_values(self) -> None:
        result = host_selfcheck.check({})
        self.assertFalse(result["ok"])
        self.assertEqual(result["missing"], ["DSH_HOME"])
        self.assertTrue(host_selfcheck.check({"DSH_HOME": "x"})["ok"])


if __name__ == "__main__":
    unittest.main()
