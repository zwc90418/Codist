"""产物闭包收据（DRW-0005/T02）。"""

import unittest

from codist import drawing_relations


class ClosureTest(unittest.TestCase):
    def test_unreachable_module_is_flagged(self) -> None:
        block = {
            "drawing_id": "DRW-9999", "revision": 1,
            "architecture": {"modules": [{"id": "m", "path_prefix": "x"}],
                             "wiring": [], "entrypoints": []},
            "tasks": [], "forbidden": [],
        }
        findings: list[dict] = []
        drawing_relations.check_relations(block, findings, root=".")
        self.assertIn("E_MODULE_UNREACHABLE", [item["code"] for item in findings])

    def test_reachable_module_passes(self) -> None:
        block = {
            "drawing_id": "DRW-9999", "revision": 1,
            "architecture": {"modules": [{"id": "m", "path_prefix": "x"}],
                             "wiring": [{"id": "W-01", "from": "entrypoint:EP-01", "to": "m#main"}],
                             "entrypoints": [{"id": "EP-01", "created_by": "T01", "invoke": "x"}]},
            "tasks": [], "forbidden": [],
        }
        findings: list[dict] = []
        drawing_relations.check_relations(block, findings, root=".")
        self.assertNotIn("E_MODULE_UNREACHABLE", [item["code"] for item in findings])


if __name__ == "__main__":
    unittest.main()
