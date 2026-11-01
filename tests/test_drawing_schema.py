"""``handover`` 是机器块里的新顶层键（REQ-73）：结构层只做白名单与类型。

语义（模块必须本图声明、承接任务必须存在、同一条不许写两遍）在
``ownership.handover_issues``，这里只钉结构层，避免两处各写一套规则。
"""

from __future__ import annotations

import unittest

from codist.drawing_schema import check_structure
from codist.ownership import handover_issues


def base_block(**overrides):
    block = {
        "schema": "codist/drawing@2",
        "drawing_id": "DRW-7101",
        "revision": 1,
        "title": "handover 结构夹具",
        "milestone": "M2",
        "prd": {"id": "PRD-0001", "rev": 14, "hash": "x"},
        "scope": {"req_refs": ["REQ-73"], "ac_refs": ["AC-92"]},
        "entry": "T01",
        "architecture": {
            "layers": [{"id": "domain", "may_depend_on": [], "must_not_depend_on": []}],
            "modules": [{"id": "mod", "layer": "domain", "path_prefix": "src/codist/mod.py",
                         "responsibility": "夹具", "change_reason": "夹具"}],
            "forbidden_edges": [],
            "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60},
            "entrypoints": [],
            "wiring": [],
        },
        "tasks": [],
        "forbidden": [".git/**"],
    }
    block.update(overrides)
    return block


class HandoverStructureTest(unittest.TestCase):
    def test_handover_is_a_known_top_level_key(self) -> None:
        findings: list[dict[str, str]] = []
        check_structure(base_block(handover=[]), "list", findings)
        self.assertEqual([item for item in findings if item["path"].startswith("/handover")], [])

    def test_handover_must_be_an_array(self) -> None:
        findings: list[dict[str, str]] = []
        check_structure(base_block(handover={"module": "mod"}), "list", findings)
        self.assertIn("E_TYPE_MISMATCH", [item["code"] for item in findings])

    def test_unknown_key_is_still_rejected(self) -> None:
        findings: list[dict[str, str]] = []
        check_structure(base_block(handoverz=[]), "list", findings)
        self.assertIn("E_FIELD_UNKNOWN", [item["code"] for item in findings])

    def test_semantic_rules_stay_in_ownership(self) -> None:
        block = base_block(handover=[{"module": "other", "to_drawing": "DRW-0003",
                                      "to_task": "T01", "capability_ref": "x"}])
        codes = [issue.code for issue in handover_issues(block, [block])]
        self.assertEqual(codes, ["E_OWNER_UNKNOWN"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
