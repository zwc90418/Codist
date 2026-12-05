"""AC-131 / T07：两版 PRD 的 REQ/AC 增删改与确定性排序。"""

from __future__ import annotations

import unittest

from codist import impact, impact_prd


def _block(*, revision: int, requirements: list[dict], acceptance: list[dict]) -> dict:
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": revision,
        "requirements": requirements,
        "acceptance": acceptance,
    }


def _req(identifier: str, statement: str) -> dict:
    return {
        "req_id": identifier,
        "statement": statement,
        "origin": "user",
        "source_refs": ["demo/doc#01"],
        "acceptance": ["AC-01"],
    }


def _ac(identifier: str, criterion: str) -> dict:
    return {
        "ac_id": identifier,
        "criterion": criterion,
        "verify": {"kind": "manual", "steps": ["x"]},
    }


class SymbolTest(unittest.TestCase):
    def test_drawing_declared_symbols_exist(self) -> None:
        self.assertTrue(callable(impact.prd_candidates))
        self.assertTrue(callable(impact.check))
        self.assertTrue(callable(impact_prd.candidates))
        self.assertTrue(callable(impact_prd.affected_floor))


class DiffTest(unittest.TestCase):
    def test_added_removed_changed_are_sorted_and_field_level(self) -> None:
        base = _block(
            revision=1,
            requirements=[_req("REQ-03", "旧"), _req("REQ-01", "保留")],
            acceptance=[_ac("AC-02", "删掉")],
        )
        head = _block(
            revision=2,
            requirements=[_req("REQ-01", "保留"), _req("REQ-02", "新增")],
            acceptance=[_ac("AC-01", "新验收"), _ac("AC-03", "新增验收")],
        )
        diff = impact_prd.diff_blocks(base, head)
        self.assertEqual(diff["requirements"]["added"], ["REQ-02"])
        self.assertEqual(diff["requirements"]["removed"], ["REQ-03"])
        self.assertEqual(diff["requirements"]["changed"], [])
        self.assertEqual(diff["acceptance"]["added"], ["AC-01", "AC-03"])
        self.assertEqual(diff["acceptance"]["removed"], ["AC-02"])
        self.assertEqual(diff["acceptance"]["changed"], [])

    def test_changed_entry_names_fields(self) -> None:
        base = _block(revision=1, requirements=[_req("REQ-01", "旧")], acceptance=[])
        head = _block(revision=2, requirements=[_req("REQ-01", "新")], acceptance=[])
        changed = impact_prd.diff_blocks(base, head)["requirements"]["changed"]
        self.assertEqual(changed[0]["id"], "REQ-01")
        self.assertIn("statement", changed[0]["fields"])

    def test_same_input_twice_is_byte_identical(self) -> None:
        base = _block(revision=1, requirements=[_req("REQ-01", "旧")], acceptance=[])
        head = _block(revision=2, requirements=[_req("REQ-01", "新")], acceptance=[])
        first = impact_prd.diff_blocks(base, head)
        second = impact_prd.diff_blocks(base, head)
        self.assertEqual(first, second)

    def test_changed_ids_cover_all_three_operations(self) -> None:
        diff = {
            "requirements": {
                "added": ["REQ-02"],
                "removed": ["REQ-03"],
                "changed": [{"id": "REQ-01", "fields": ["statement"]}],
            },
            "acceptance": {"added": ["AC-02"], "removed": [], "changed": []},
        }
        reqs, acs = impact_prd.changed_ids(diff)
        self.assertEqual(reqs, {"REQ-01", "REQ-02", "REQ-03"})
        self.assertEqual(acs, {"AC-02"})


class MappingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.diff = {
            "requirements": {
                "added": ["REQ-02"],
                "removed": [],
                "changed": [{"id": "REQ-01", "fields": ["statement"]}],
            },
            "acceptance": {"added": ["AC-09"], "removed": [], "changed": []},
        }
        self.drawings = [
            {
                "drawing_id": "DRW-0002",
                "scope": {"req_refs": ["REQ-02"], "ac_refs": []},
                "modules": ["beta", "alpha"],
            },
            {
                "drawing_id": "DRW-0001",
                "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-09"]},
                "modules": ["alpha", "gamma"],
            },
            {
                "drawing_id": "DRW-0003",
                "scope": {"req_refs": ["REQ-99"], "ac_refs": []},
                "modules": ["unrelated"],
            },
        ]
        self.components = {"alpha": "core", "beta": "core", "gamma": "extra"}

    def test_scope_maps_to_modules_and_components(self) -> None:
        document = impact_prd.candidates(self.diff, self.drawings, self.components)
        self.assertEqual(document["drawings"], ["DRW-0001", "DRW-0002"])
        self.assertEqual(document["modules"], ["alpha", "beta", "gamma"])
        self.assertEqual(document["components"], ["core", "extra"])
        self.assertFalse(document["no_drawing_mapping"])
        self.assertEqual(document["message"], "")

    def test_no_mapping_is_explicit(self) -> None:
        document = impact_prd.candidates(self.diff, [], {})
        self.assertTrue(document["no_drawing_mapping"])
        self.assertEqual(document["message"], "无图纸可映射")
        self.assertEqual(document["drawings"], [])
        self.assertEqual(impact_prd.affected_floor(document)["modules"], [])

    def test_no_changes_is_not_reported_as_no_mapping(self) -> None:
        empty = {
            "requirements": {"added": [], "removed": [], "changed": []},
            "acceptance": {"added": [], "removed": [], "changed": []},
        }
        document = impact_prd.candidates(empty, self.drawings, self.components)
        self.assertFalse(document["no_drawing_mapping"])
        self.assertEqual(document["message"], "两版 PRD 的 REQ/AC 无变化")

    def test_affected_floor_is_sorted(self) -> None:
        document = impact_prd.candidates(self.diff, self.drawings, self.components)
        floor = impact_prd.affected_floor(document)
        for key in ("components", "modules", "drawings", "milestones"):
            self.assertEqual(floor[key], sorted(floor[key]))
        self.assertEqual(floor["milestones"], [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
