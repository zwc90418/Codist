"""图纸自证收据（AC-88）。"""

import unittest

from codist import drawing_relations


class SelfProofTest(unittest.TestCase):
    def test_relations_entry_exists(self) -> None:
        self.assertTrue(callable(drawing_relations.check_relations))
        findings: list[dict] = []
        drawing_relations.check_relations({"drawing_id": "DRW-9999", "revision": 1,
                                           "architecture": {}, "tasks": [], "forbidden": []},
                                          findings, root=".")
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
