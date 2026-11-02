"""交付物追溯收据（AC-81）。"""

import unittest

from codist import drawing_relations


class TraceTest(unittest.TestCase):
    def test_empty_block_has_no_relation_findings(self) -> None:
        findings: list[dict] = []
        drawing_relations.check_relations({"drawing_id": "DRW-9999", "revision": 1,
                                           "architecture": {}, "tasks": [], "forbidden": []},
                                          findings, root=".")
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
