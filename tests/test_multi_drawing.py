"""T03 收据：跨图依赖 ``DRW-xxxx/Txx``（REQ-36 / AC-53）。

同里程碑两张已注册图 + 一个跨图正例；未知图 / 未知任务 / 指向本图三个反例；
跨图环在全局图上判；派工顺序只由 ``depends_on`` 决定，图号不参与。
"""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import drawing
from codist.drawing_graph import check_cross_dependency
from codist.plan_model import ready_tasks

from tests import change_support as support


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def with_cross_dependency(block: dict, dep: str) -> dict:
    """把跨图依赖挂到新增的 T02 上（rev1 → rev2 的普通升版）。"""
    for task in block["tasks"]:
        if task["task_id"] == "T02":
            task["depends_on"] = ["T01", dep]
    return support.resign(block)


class CrossDependencyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        prd = support.seed_project(self.root)
        self.first = support.base_block(prd, drawing_id="DRW-9002", revision=1)
        support.register(self.root, self.first)
        self.second = support.foreign_block(prd, "DRW-9005")
        support.register(self.root, self.second)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def check(self, candidate: dict) -> list[dict[str, str]]:
        path = support.write_candidate(self.root, candidate)
        return drawing.check_file(path, root=self.root, today=date(2026, 11, 19))

    def test_cross_dependency_to_a_registered_drawing_passes(self) -> None:
        candidate = with_cross_dependency(
            support.repair_candidate(self.first), "DRW-9005/T01"
        )
        self.assertEqual(self.check(candidate), [])
        self.assertTrue((self.root / "drawings" / "DRW-9002.rev2.json").is_file())

    def test_unknown_drawing_is_refused(self) -> None:
        candidate = with_cross_dependency(
            support.repair_candidate(self.first), "DRW-9999/T01"
        )
        findings = self.check(candidate)
        self.assertIn("E_DEPEND_UNKNOWN_DRAWING", codes(findings))
        self.assertTrue(any("DRW-9999" in item["message"] for item in findings))

    def test_unknown_task_is_refused(self) -> None:
        candidate = with_cross_dependency(
            support.repair_candidate(self.first), "DRW-9005/T09"
        )
        findings = self.check(candidate)
        self.assertIn("E_DEPEND_UNKNOWN_DRAWING", codes(findings))
        self.assertTrue(any("T09" in item["message"] for item in findings))

    def test_self_reference_is_refused(self) -> None:
        candidate = with_cross_dependency(
            support.repair_candidate(self.first), "DRW-9002/T01"
        )
        findings = self.check(candidate)
        self.assertIn("E_DEPEND_UNKNOWN_DRAWING", codes(findings))
        self.assertTrue(any("指向本图" in item["message"] for item in findings))

    def test_bad_shape_is_refused_at_the_structure_layer(self) -> None:
        candidate = with_cross_dependency(support.repair_candidate(self.first), "DRW-9005/T1")
        findings = self.check(candidate)
        self.assertIn("E_ID_FORMAT", codes(findings))


class CrossCycleTest(unittest.TestCase):
    """跨图环：``DRW-9002/T02`` → ``DRW-9005/T01`` → ``DRW-9002/T02``。"""

    def test_cycle_across_drawings_is_reported(self) -> None:
        block = {
            "drawing_id": "DRW-9002",
            "tasks": [
                {"task_id": "T01", "depends_on": []},
                {"task_id": "T02", "depends_on": ["T01", "DRW-9005/T01"]},
            ],
        }
        cross = {
            "DRW-9005": {
                "revision": 1,
                "tasks": [{"task_id": "T01", "depends_on": ["DRW-9002/T02"]}],
            }
        }
        findings: list[dict[str, str]] = []
        check_cross_dependency(block, findings, cross)
        self.assertIn("E_DEPENDS_CYCLE", codes(findings))
        self.assertTrue(any("DRW-9005/T01" in item["message"] for item in findings))

    def test_acyclic_cross_graph_is_accepted(self) -> None:
        block = {
            "drawing_id": "DRW-9002",
            "tasks": [{"task_id": "T02", "depends_on": ["DRW-9005/T01"]}],
        }
        cross = {"DRW-9005": {"revision": 1, "tasks": [{"task_id": "T01", "depends_on": []}]}}
        findings: list[dict[str, str]] = []
        check_cross_dependency(block, findings, cross)
        self.assertEqual(findings, [])

    def test_cycle_without_this_drawing_is_not_reported_here(self) -> None:
        block = {"drawing_id": "DRW-9002", "tasks": [{"task_id": "T01", "depends_on": []}]}
        cross = {
            "DRW-9005": {"revision": 1, "tasks": [{"task_id": "T01", "depends_on": ["DRW-9006/T01"]}]},
            "DRW-9006": {"revision": 1, "tasks": [{"task_id": "T01", "depends_on": ["DRW-9005/T01"]}]},
        }
        findings: list[dict[str, str]] = []
        check_cross_dependency(block, findings, cross)
        self.assertEqual(findings, [], "别的图之间的环由它们自己的校验报告")


class DependencyOrderTest(unittest.TestCase):
    """C-02：就绪顺序只看 ``depends_on``，图号不参与。"""

    def test_dependency_beats_drawing_number(self) -> None:
        drawings = {
            "DRW-0002": {"tasks": [{"task_id": "T02", "depends_on": ["DRW-9999/T01"]}]},
            "DRW-9999": {"tasks": [{"task_id": "T01", "depends_on": []}]},
        }
        order = ready_tasks(drawings, set())
        self.assertEqual(order, [("DRW-9999", "T01"), ("DRW-0002", "T02")])

    def test_ready_set_is_a_topological_order(self) -> None:
        drawings = {
            "DRW-0003": {"tasks": [
                {"task_id": "T01", "depends_on": []},
                {"task_id": "T02", "depends_on": ["T01", "DRW-0001/T01"]},
            ]},
            "DRW-0001": {"tasks": [
                {"task_id": "T01", "depends_on": []},
                {"task_id": "T02", "depends_on": ["DRW-0003/T01"]},
            ]},
        }
        order = ready_tasks(drawings, set())
        position = {node: index for index, node in enumerate(order)}
        self.assertLess(position[("DRW-0001", "T01")], position[("DRW-0003", "T02")])
        self.assertLess(position[("DRW-0003", "T01")], position[("DRW-0001", "T02")])

    def test_accepted_cross_dependency_unblocks(self) -> None:
        drawings = {
            "DRW-0002": {"tasks": [{"task_id": "T01", "depends_on": ["DRW-9999/T01"]}]},
            "DRW-9999": {"tasks": [{"task_id": "T01", "depends_on": []}]},
        }
        self.assertEqual(ready_tasks(drawings, {"DRW-9999/T01"}),
                         [("DRW-0002", "T01"), ("DRW-9999", "T01")])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
