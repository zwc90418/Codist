"""claims.json 读写收据（DRW-0007/T02）。"""

import tempfile
import unittest
from pathlib import Path

from codist import claims_store


class StoreTest(unittest.TestCase):
    def test_roundtrip_and_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claims.json"
            data = {"schema": claims_store.SCHEMA, "claims": {"#01#c01": {"verdict": "prd", "target": "REQ-1"}}}
            claims_store.save(path, data)
            self.assertEqual(claims_store.load(path), data)
            self.assertTrue(claims_store.atomic_valid({"atomic": {"owner": "op", "due_milestone": "M2"}}))
            self.assertFalse(claims_store.atomic_valid({"atomic": {"owner": "op"}}))


if __name__ == "__main__":
    unittest.main()
