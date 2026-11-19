"""T05 收据：skip/resume（REQ-40 / AC-56）。

``superseded`` 永久不可复活且下游边按 ``superseded_by`` 自动改指；``deferred`` 可
``task.resumed`` 回 ``pending``（id 不变、不插队）；任何 revision 的依赖指向 skipped
任务都报 ``E_DEPEND_SKIPPED``；事件闭集与 payload 形状（授权字段、superseded_by）
由 ``ledger_core`` 拒绝。
"""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import drawing
from codist.ledger_core import CapabilityError, EVENT_TYPES, LedgerError
from codist.ledger_store import Ledger
from codist.plan_model import (
    SkipStateError,
    fold_skips,
    qualified,
    ready_tasks,
    retarget,
    task_state,
)

from tests import change_support as support


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def skipped(drawing_id: str, task_id: str, *, kind: str, superseded_by: str | None = None,
            capability: str = "operator@2026-11-05#skip", reason: str = "夹具") -> dict:
    payload = {
        "task_id": task_id,
        "drawing_id": drawing_id,
        "kind": kind,
        "capability_ref": capability,
        "reason": reason,
    }
    if superseded_by is not None:
        payload["superseded_by"] = superseded_by
    return {"type": "task.skipped", "payload": payload}


def resumed(drawing_id: str, task_id: str, *, capability: str = "operator@2026-11-05#resume",
            reason: str = "夹具") -> dict:
    return {
        "type": "task.resumed",
        "payload": {
            "task_id": task_id,
            "drawing_id": drawing_id,
            "capability_ref": capability,
            "reason": reason,
        },
    }


class SkipFoldTest(unittest.TestCase):
    def test_superseded_is_retargeted_not_resumed(self) -> None:
        events = [skipped("DRW-0004", "T02", kind="superseded", superseded_by="T07")]
        skips = fold_skips(events, "DRW-0004")
        self.assertEqual(skips[qualified("DRW-0004", "T02")]["kind"], "superseded")
        self.assertEqual(retarget("T02", "DRW-0004", skips), "T07")
        with self.assertRaises(SkipStateError):
            fold_skips(events + [resumed("DRW-0004", "T02")], "DRW-0004")

    def test_superseded_without_replacement_is_refused(self) -> None:
        with self.assertRaises(SkipStateError):
            fold_skips([skipped("DRW-0004", "T02", kind="superseded")], "DRW-0004")

    def test_deferred_resumes_to_pending_with_same_id(self) -> None:
        events = [skipped("DRW-0004", "T04", kind="deferred")]
        self.assertEqual(task_state(events, "DRW-0004", "T04"), "skipped")
        events.append(resumed("DRW-0004", "T04"))
        self.assertEqual(task_state(events, "DRW-0004", "T04"), "pending")
        self.assertEqual(fold_skips(events, "DRW-0004"), {}, "deferred 复活后离开 skip 表")

    def test_resume_without_a_skip_record_is_refused(self) -> None:
        with self.assertRaises(SkipStateError):
            fold_skips([resumed("DRW-0004", "T04")], "DRW-0004")

    def test_missing_authorisation_is_refused(self) -> None:
        for field in ("capability_ref", "reason"):
            with self.subTest(field=field):
                event = skipped("DRW-0004", "T04", kind="deferred")
                event["payload"][field] = ""
                with self.assertRaises(SkipStateError):
                    fold_skips([event], "DRW-0004")

    def test_bad_kind_is_refused(self) -> None:
        with self.assertRaises(SkipStateError):
            fold_skips([skipped("DRW-0004", "T04", kind="dropped")], "DRW-0004")

    def test_superseded_cannot_be_downgraded_to_deferred(self) -> None:
        """superseded 是永久终态：再 skip 成 deferred 之后 resume 也不行。"""
        events = [
            skipped("DRW-0004", "T02", kind="superseded", superseded_by="T07"),
            skipped("DRW-0004", "T02", kind="deferred"),
            resumed("DRW-0004", "T02"),
        ]
        with self.assertRaises(SkipStateError):
            fold_skips(events, "DRW-0004")

    def test_ready_tasks_excludes_skipped_nodes(self) -> None:
        drawings = {"DRW-0004": {"tasks": [
            {"task_id": "T01", "depends_on": []},
            {"task_id": "T02", "depends_on": ["T01"]},
        ]}}
        skips = fold_skips([skipped("DRW-0004", "T01", kind="deferred")], "DRW-0004")
        self.assertEqual(ready_tasks(drawings, set(), skips=skips), [],
                         "skipped 任务不在就绪集合里，也不能满足下游")


class SkipLedgerShapeTest(unittest.TestCase):
    """C-03：task.resumed 进闭集；skipped/resumed 的授权字段与 superseded_by 被拒错。"""

    SUPERVISOR = {"role": "supervisor", "id": "codist.supervisor"}
    TASK = {"kind": "task", "id": "T04"}

    def test_task_resumed_is_registered(self) -> None:
        self.assertIn("task.resumed", EVENT_TYPES)
        from codist.ledger_core import allowed_roles

        self.assertEqual(allowed_roles("task.resumed"), frozenset({"supervisor"}))

    def test_valid_skip_and_resume_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            ledger.append("task.skipped", self.SUPERVISOR, self.TASK,
                          skipped("DRW-0004", "T04", kind="deferred")["payload"])
            ledger.append("task.resumed", self.SUPERVISOR, self.TASK,
                          resumed("DRW-0004", "T04")["payload"])
            self.assertEqual(len(ledger.verified_events()), 2)

    def assert_refused(self, payload_getter, event_type: str = "task.skipped") -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            with self.assertRaises(LedgerError):
                ledger.append(event_type, self.SUPERVISOR, self.TASK, payload_getter())
            self.assertEqual(ledger.events(), [], "拒收的 payload 不得落账")

    def test_missing_capability_ref_is_refused(self) -> None:
        payload = skipped("DRW-0004", "T04", kind="deferred")["payload"]
        payload.pop("capability_ref")
        self.assert_refused(lambda: payload)

    def test_missing_reason_is_refused(self) -> None:
        payload = skipped("DRW-0004", "T04", kind="deferred")["payload"]
        payload.pop("reason")
        self.assert_refused(lambda: payload)

    def test_superseded_requires_superseded_by(self) -> None:
        payload = skipped("DRW-0004", "T04", kind="superseded")["payload"]
        self.assert_refused(lambda: payload)

    def test_deferred_must_not_carry_superseded_by(self) -> None:
        payload = skipped("DRW-0004", "T04", kind="deferred",
                          superseded_by="T07")["payload"]
        self.assert_refused(lambda: payload)

    def test_resume_must_not_carry_kind(self) -> None:
        payload = resumed("DRW-0004", "T04")["payload"]
        payload["kind"] = "deferred"
        self.assert_refused(lambda: payload, event_type="task.resumed")

    def test_worker_cannot_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CapabilityError):
                Ledger(tmp).append(
                    "task.skipped", {"role": "worker", "id": "w-01"}, self.TASK,
                    skipped("DRW-0004", "T04", kind="deferred")["payload"],
                )


class SkippedDependencyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.block = support.two_task_rev1(self.root, drawing_id="DRW-9002")
        self.path = support.write_block(self.root, self.block)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def check(self) -> list[dict[str, str]]:
        return drawing.check_file(self.path, root=self.root, today=date(2026, 11, 19))

    def test_deferred_dependency_is_refused(self) -> None:
        support.mark_skipped(self.root, "DRW-9002", "T01", kind="deferred")
        findings = self.check()
        self.assertIn("E_DEPEND_SKIPPED", codes(findings))
        self.assertTrue(any("T01" in item["message"] for item in findings))

    def test_resumed_dependency_is_accepted(self) -> None:
        support.mark_skipped(self.root, "DRW-9002", "T01", kind="deferred")
        support.mark_resumed(self.root, "DRW-9002", "T01")
        self.assertEqual(self.check(), [])

    def test_superseded_replacement_that_creates_a_self_loop_is_refused(self) -> None:
        # T02 依赖 T01，而 T01 被 T02 取代：改指后 T02 依赖自己。
        support.mark_skipped(self.root, "DRW-9002", "T01", kind="superseded",
                             superseded_by="T02")
        findings = self.check()
        self.assertIn("E_DEPEND_SKIPPED", codes(findings))
        self.assertTrue(any("自环" in item["message"] for item in findings))

    def test_superseded_replacement_in_another_task_is_accepted(self) -> None:
        from codist.drawing_graph import check_skipped_dependency

        block = {"drawing_id": "DRW-0004", "tasks": [
            {"task_id": "T01", "depends_on": []},
            {"task_id": "T02", "depends_on": []},
            {"task_id": "T03", "depends_on": ["T02"]},
        ]}
        skips = fold_skips(
            [skipped("DRW-0004", "T02", kind="superseded", superseded_by="T01")],
            "DRW-0004",
        )
        findings: list[dict[str, str]] = []
        check_skipped_dependency(block, findings, skips, {})
        self.assertEqual(findings, [], "承接任务真实存在且不成环，就自动改指")

    def test_superseded_with_unknown_replacement_is_refused(self) -> None:
        support.mark_skipped(self.root, "DRW-9002", "T01", kind="superseded",
                             superseded_by="T09")
        findings = self.check()
        self.assertIn("E_DEPEND_SKIPPED", codes(findings))

    def test_resuming_a_superseded_task_is_refused(self) -> None:
        support.mark_skipped(self.root, "DRW-9002", "T02", kind="superseded",
                             superseded_by="T01")
        support.mark_resumed(self.root, "DRW-9002", "T02")
        findings = self.check()
        self.assertIn("E_DEPEND_SKIPPED", codes(findings))
        self.assertTrue(any("无法 fold" in item["message"] for item in findings))


class CrossDrawingSkipTest(unittest.TestCase):
    """跨图依赖指向 superseded 任务时，改指目标属于**被依赖那张图**，不是本图。"""

    def test_retarget_uses_the_target_drawing(self) -> None:
        skips = fold_skips(
            [skipped("DRW-9005", "T01", kind="superseded", superseded_by="T07")],
            "DRW-9005",
        )
        self.assertEqual(retarget("DRW-9005/T01", "DRW-9002", skips), "DRW-9005/T07")
        self.assertEqual(retarget("T01", "DRW-9005", skips), "T07")

    def test_cross_dependency_on_a_superseded_task_is_not_refused(self) -> None:
        from codist.drawing_graph import check_skipped_dependency

        block = {"drawing_id": "DRW-9002", "tasks": [
            {"task_id": "T02", "depends_on": ["DRW-9005/T01"]},
        ]}
        skips = fold_skips(
            [skipped("DRW-9005", "T01", kind="superseded", superseded_by="T07")],
            "DRW-9005",
        )
        cross = {"DRW-9005": {"revision": 1, "tasks": [
            {"task_id": "T01", "depends_on": []},
            {"task_id": "T07", "depends_on": []},
        ]}}
        findings: list[dict[str, str]] = []
        check_skipped_dependency(block, findings, skips, cross)
        self.assertEqual(findings, [], "承接任务在目标图里真实存在，就不算违规")

    def test_cross_dependency_with_missing_replacement_is_refused(self) -> None:
        from codist.drawing_graph import check_skipped_dependency

        block = {"drawing_id": "DRW-9002", "tasks": [
            {"task_id": "T02", "depends_on": ["DRW-9005/T01"]},
        ]}
        skips = fold_skips(
            [skipped("DRW-9005", "T01", kind="superseded", superseded_by="T07")],
            "DRW-9005",
        )
        cross = {"DRW-9005": {"revision": 1, "tasks": [{"task_id": "T01"}]}}
        findings: list[dict[str, str]] = []
        check_skipped_dependency(block, findings, skips, cross)
        self.assertIn("E_DEPEND_SKIPPED", codes(findings))


    def test_cross_drawing_replacement_cycle_is_refused(self) -> None:
        """A/T01 → B/T01；B/T01 被 B/T02 取代，而 B/T02 又依赖 A/T01：改指后成环。"""
        from codist.drawing_graph import check_cross_dependency, check_skipped_dependency

        first = {"drawing_id": "DRW-0001", "tasks": [
            {"task_id": "T01", "depends_on": ["DRW-0002/T01"]},
        ]}
        second = {"drawing_id": "DRW-0002", "tasks": [
            {"task_id": "T01", "depends_on": []},
            {"task_id": "T02", "depends_on": ["DRW-0001/T01"]},
        ]}
        skips = fold_skips(
            [skipped("DRW-0002", "T01", kind="superseded", superseded_by="T02")],
            "DRW-0002",
        )
        for block, others in ((first, {"DRW-0002": second}),
                              (second, {"DRW-0001": first})):
            with self.subTest(drawing=block["drawing_id"]):
                findings: list[dict[str, str]] = []
                check_cross_dependency(block, findings, others)
                check_skipped_dependency(block, findings, skips, others)
                self.assertIn("E_DEPEND_SKIPPED", codes(findings))
                self.assertTrue(any("成环" in item["message"] for item in findings))


    def test_multi_hop_cross_retarget_cycle_is_refused_from_either_side(self) -> None:
        """DFS 只列部分环；这里用一个“先发现外图内部环”的图钉住 SCC 判定。"""
        from codist.drawing_graph import check_cross_dependency, check_skipped_dependency

        def block(drawing_id: str, deps: dict[str, list[str]]) -> dict:
            return {"drawing_id": drawing_id, "tasks": [
                {"task_id": task, "depends_on": depends}
                for task, depends in deps.items()
            ]}

        first = block("DRW-0001", {
            "T01": ["T03", "DRW-0002/T01"], "T02": ["T04"], "T03": [], "T04": [],
        })
        second = block("DRW-0002", {"T01": ["DRW-0001/T03"]})
        skips = fold_skips([
            skipped("DRW-0001", "T03", kind="superseded", superseded_by="T02"),
            skipped("DRW-0001", "T04", kind="superseded", superseded_by="T01"),
        ], "DRW-0001")
        for current, others in ((first, {"DRW-0002": second}),
                                (second, {"DRW-0001": first})):
            with self.subTest(drawing=current["drawing_id"]):
                findings: list[dict[str, str]] = []
                check_cross_dependency(current, findings, others)
                check_skipped_dependency(current, findings, skips, others)
                self.assertIn("E_DEPEND_SKIPPED", codes(findings))

    def test_pre_existing_cycle_is_not_reported_as_a_retarget_cycle(self) -> None:
        """原本就存在的环只由原始图检查报，不能被算成“改指引入的新环”。"""
        from codist.drawing_graph import check_graph, check_skipped_dependency

        block = {"drawing_id": "DRW-0001", "tasks": [
            {"task_id": "T01", "depends_on": ["T02", "T03"]},
            {"task_id": "T02", "depends_on": ["T04"]},
            {"task_id": "T03", "depends_on": ["T04"]},
            {"task_id": "T04", "depends_on": ["T01"]},
        ]}
        skips = fold_skips(
            [skipped("DRW-0001", "T02", kind="superseded", superseded_by="T03")],
            "DRW-0001",
        )
        raw: list[dict[str, str]] = []
        check_graph(block, raw)
        self.assertIn("E_DEPENDS_CYCLE", codes(raw))
        effective: list[dict[str, str]] = []
        check_skipped_dependency(block, effective, skips, {})
        self.assertEqual(effective, [], "原始环不该被改指检查重复报成 E_DEPEND_SKIPPED")


    def test_retargeted_self_loop_is_reported_once(self) -> None:
        """新增自环已经由逐依赖检查报过，SCC 阶段不许在同一个分量里再报一次。"""
        from codist.drawing_graph import check_skipped_dependency

        block = {"drawing_id": "DRW-0001", "tasks": [
            {"task_id": "T01", "depends_on": ["T02", "T03"]},
            {"task_id": "T02", "depends_on": ["T01"]},
            {"task_id": "T03", "depends_on": []},
        ]}
        skips = fold_skips(
            [skipped("DRW-0001", "T03", kind="superseded", superseded_by="T01")],
            "DRW-0001",
        )
        findings: list[dict[str, str]] = []
        check_skipped_dependency(block, findings, skips, {})
        self.assertEqual(codes(findings).count("E_DEPEND_SKIPPED"), 1)


class ResumeOrderTest(unittest.TestCase):
    """C-02：复活不插队，顺序仍由 depends_on 决定。"""

    def test_resumed_task_waits_for_its_dependency(self) -> None:
        drawings = {
            "DRW-0004": {"tasks": [
                {"task_id": "T01", "depends_on": []},
                {"task_id": "T04", "depends_on": ["T05"]},
                {"task_id": "T05", "depends_on": ["T01"]},
            ]}
        }
        events = [
            skipped("DRW-0004", "T04", kind="deferred"),
            resumed("DRW-0004", "T04"),
        ]
        skips = fold_skips(events, "DRW-0004")
        order = ready_tasks(drawings, {"T01"}, skips=skips)
        self.assertEqual(order, [("DRW-0004", "T01"), ("DRW-0004", "T05"),
                                 ("DRW-0004", "T04")])
        self.assertNotEqual(order[0], ("DRW-0004", "T04"), "复活后不得插到队首")

    def test_superseded_dependency_is_retargeted_before_ordering(self) -> None:
        drawings = {
            "DRW-0004": {"tasks": [
                {"task_id": "T02", "depends_on": []},
                {"task_id": "T03", "depends_on": ["T02"]},
                {"task_id": "T07", "depends_on": []},
            ]}
        }
        skips = fold_skips(
            [skipped("DRW-0004", "T02", kind="superseded", superseded_by="T07")],
            "DRW-0004",
        )
        self.assertEqual(retarget("T02", "DRW-0004", skips), "T07")
        order = ready_tasks(drawings, set(), skips=skips)
        position = {node: index for index, node in enumerate(order)}
        self.assertLess(position[("DRW-0004", "T07")], position[("DRW-0004", "T03")])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
