"""AC-49 / T01：四类事实的阶段边界与唯一动作。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import milestones
from codist import next as next_cli
from codist import next_model

ROOT = Path(__file__).resolve().parents[1]
M7B_CLOSED = ROOT / "tests" / "fixtures" / "next-m7b-closed"


def _facts(**overrides):
    facts = {
        "prd": None,
        "arch": None,
        "milestones": None,
        "drawing": None,
        "milestone": None,
        "task_states": {},
        "milestone_closed": False,
        "reviews": {},
        "dry_run": False,
        "impact_record": False,
        "pins": {"prd": None, "arch": None},
        "prd_document": None,
    }
    facts.update(overrides)
    return facts


def _drawing(tasks=None):
    return {
        "id": "DRW-9999",
        "revision": 1,
        "milestone": "M1",
        "tasks": tasks
        if tasks is not None
        else [{"task_id": "T01", "title": "第一件", "kind": "build"}],
    }


class StageBoundaryTest(unittest.TestCase):
    def test_empty_repository_is_prd_stage(self) -> None:
        facts = _facts()
        self.assertEqual(next_model.select_stage(facts), "prd")
        self.assertEqual(next_cli._local_stage(facts), "prd")
        self.assertIn("codist.prd", next_model.unique_action("prd", facts))
        self.assertEqual(next_model.skill_for("prd"), "codist-prd")

    def test_registered_prd_is_arch_stage(self) -> None:
        facts = _facts(prd={"id": "PRD-0001", "revision": 1})
        self.assertEqual(next_model.select_stage(facts), "arch")
        self.assertEqual(next_cli._local_stage(facts), "arch")
        self.assertIn("codist.arch", next_model.unique_action("arch", facts))
        self.assertEqual(next_model.skill_for("arch"), "codist-arch")

    def test_registered_arch_is_milestones_stage(self) -> None:
        facts = _facts(
            prd={"id": "PRD-0001", "revision": 1},
            arch={"id": "ARCH-0001", "revision": 1},
        )
        self.assertEqual(next_model.select_stage(facts), "milestones")
        self.assertEqual(next_cli._local_stage(facts), "milestones")
        action = next_model.unique_action("milestones", facts)
        self.assertIn("codist.milestones", action)
        self.assertIn("docs/MILESTONES.draft.md", action)
        self.assertNotIn("docs/plan.milestones.json", action)
        # 推荐命令的目标必须能被真实消费者解析。
        draft = ROOT / "docs" / "MILESTONES.draft.md"
        block, findings = milestones.parse_document(draft.read_text(encoding="utf-8"))
        self.assertIsNotNone(block)
        self.assertEqual(findings, [])
        self.assertEqual(next_model.skill_for("milestones"), "codist-milestones")

    def test_confirmed_milestone_without_drawing_is_drawing_stage(self) -> None:
        facts = _facts(
            prd={"id": "PRD-0001", "revision": 1},
            arch={"id": "ARCH-0001", "revision": 1},
            milestones={"prd_rev": 1, "arch": {"id": "ARCH-0001", "rev": 1}},
        )
        self.assertEqual(next_model.select_stage(facts), "drawing")
        self.assertEqual(next_cli._local_stage(facts), "drawing")
        self.assertIn("codist.drawing", next_model.unique_action("drawing", facts))
        self.assertEqual(next_model.skill_for("drawing"), "codist-drawing")

    def test_pending_task_is_dispatch_stage_with_one_action(self) -> None:
        facts = _facts(
            prd={"id": "PRD-0001", "revision": 1},
            arch={"id": "ARCH-0001", "revision": 1},
            milestones={"prd_rev": 1, "arch": {"id": "ARCH-0001", "rev": 1}},
            drawing=_drawing(),
            milestone="M1",
        )
        self.assertEqual(next_model.select_stage(facts), "dispatch")
        self.assertEqual(next_cli._local_stage(facts), "dispatch")
        action = next_model.unique_action("dispatch", facts)
        self.assertIn("DRW-9999/T01", action)
        self.assertNotIn("；", action)
        self.assertEqual(next_model.skill_for("dispatch"), "codist-supervisor")

    def test_accepted_task_and_closed_milestone_is_done(self) -> None:
        facts = _facts(
            prd={"id": "PRD-0001", "revision": 1},
            arch={"id": "ARCH-0001", "revision": 1},
            milestones={"prd_rev": 1, "arch": {"id": "ARCH-0001", "rev": 1}},
            drawing=_drawing(),
            milestone="M1",
            task_states={"T01": "accepted"},
            milestone_closed=True,
        )
        self.assertEqual(next_model.select_stage(facts), "done")
        self.assertEqual(next_cli._local_stage(facts), "done")

    def test_cli_and_model_agree_on_four_facts(self) -> None:
        cases = [
            _facts(),
            _facts(prd={"id": "PRD-0001", "revision": 1}),
            _facts(
                prd={"id": "PRD-0001", "revision": 1},
                arch={"id": "ARCH-0001", "revision": 1},
            ),
            _facts(
                prd={"id": "PRD-0001", "revision": 1},
                arch={"id": "ARCH-0001", "revision": 1},
                milestones={"prd_rev": 1, "arch": {"id": "ARCH-0001", "rev": 1}},
            ),
        ]
        for facts in cases:
            with self.subTest(stage=next_model.select_stage(facts)):
                self.assertEqual(
                    next_cli._local_stage(facts), next_model.select_stage(facts)
                )

    def test_drawing_drift_is_blocked_not_dispatched(self) -> None:
        facts = _facts(
            prd={"id": "PRD-0001", "revision": 1},
            arch={"id": "ARCH-0001", "revision": 1},
            milestones={"prd_rev": 1, "arch": {"id": "ARCH-0001", "rev": 1}},
            drawing=_drawing([{"task_id": "T99", "title": "漂移后的任务"}]),
            milestone="M1",
            drawing_drift=True,
            drawing_drift_reason="图纸正文 drawing_hash 与 drawing.validated 事件不一致",
        )
        self.assertEqual(next_model.select_stage(facts), "dispatch")
        self.assertEqual(next_cli._local_stage(facts), "dispatch")
        action = next_model.unique_action("dispatch", facts)
        self.assertIn("修复图纸漂移", action)
        self.assertNotIn("T99", action)
        document = next_model.preflight_document(facts)
        self.assertIn("drawing_hash", " ".join(document["blocked_by"]))
        self.assertTrue(any(item["kind"] == "artifact" for item in document["missing"]))

    def test_read_drawing_rejects_unverified_body(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "drawings").mkdir()
            block = {
                "drawing_id": "DRW-9999",
                "revision": 1,
                "milestone": "M1",
                "tasks": [{"task_id": "T99", "title": "漂移后的任务"}],
            }
            (root / "drawings" / "DRW-9999.md").write_text(
                "# fixture\n\n```codist-drawing\n"
                + json.dumps(block, ensure_ascii=False, indent=2)
                + "\n```\n",
                encoding="utf-8",
                newline="\n",
            )
            payload = {
                "drawing_id": "DRW-9999",
                "revision": 1,
                "drawing_hash": "0" * 64,
                "milestone": "M1",
            }
            drawing = next_cli._read_drawing(root, payload)
            self.assertTrue(drawing["drift"])
            self.assertIn("drawing_hash", drawing["drift"])

    def test_closed_milestone_advances_to_next_plan_item(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "docs").mkdir()
        (root / "docs/plan.milestones.json").write_text(
            json.dumps({"milestones": [{"id": "M4"}, {"id": "M5"}]}), encoding="utf-8")
        facts = next_cli.collect_facts(root, events=self._projection_events({}, [("milestone_closed", "M4")]))
        self.assertEqual(facts["milestone"], "M5")
        self.assertFalse(facts["milestone_closed"])
        self.assertEqual(next_model.select_stage(facts), "drawing")
        self.assertEqual(next_cli._local_stage(facts), "drawing")
        self.assertIn("M5", next_model.unique_action("drawing", facts))

    def test_milestone_to_prd_pin_is_a_named_gap(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        events = self._projection_events({}, [])
        events[-1]["payload"]["prd_rev"] = 2
        facts = next_cli.collect_facts(root, events=events)
        self.assertEqual(next_model.select_stage(facts), "drawing")
        gaps = [item for item in next_model.missing_artifacts(facts) if item["kind"] == "upstream_pin"]
        self.assertTrue(any(item["object"] == "里程碑→PRD" for item in gaps))

    def test_ready_task_respects_depends_on(self) -> None:
        """可派工任务必须等依赖受理：T01 受理后只放行 T04，T02/T03 仍被拦住。

        用 DRW-0015 的真实任务图作**合成事实**：M5 收口后真实根已经推进到 M6，
        不能再拿真实根的当前阶段当 M5 派工夹具（HEAD 上这条用例已因状态漂移而红）。
        """
        tasks = [
            {"task_id": "T01", "kind": "build", "depends_on": []},
            {"task_id": "T02", "kind": "build", "depends_on": ["T04"]},
            {"task_id": "T03", "kind": "build", "depends_on": ["T04"]},
            {"task_id": "T04", "kind": "build", "depends_on": ["T01"]},
            {"task_id": "T05", "kind": "build", "depends_on": ["T04"]},
            {"task_id": "T06", "kind": "build", "depends_on": ["T04"]},
            {"task_id": "T07", "kind": "build", "depends_on": ["T04"]},
            {"task_id": "T08", "kind": "integration",
             "depends_on": ["T01", "T02", "T03", "T04", "T05", "T06", "T07"]},
        ]
        facts = _facts(
            prd={"id": "PRD-0001", "revision": 19},
            arch={"id": "ARCH-0001", "revision": 4},
            milestones={"prd_rev": 19, "arch": {"id": "ARCH-0001", "rev": 4}},
            drawing={"id": "DRW-0015", "revision": 2, "milestone": "M5",
                     "tasks": tasks},
            milestone="M5",
            task_states={"T01": "accepted"},
        )
        self.assertEqual(next_model.select_stage(facts), "dispatch")
        self.assertEqual(next_cli._local_stage(facts), "dispatch")
        action = next_model.unique_action("dispatch", facts)
        local_action = next_cli._local_action("dispatch", facts)
        self.assertIn("T04", action)
        self.assertIn("T04", local_action)
        self.assertNotIn("T02", action)
        self.assertNotIn("T02", local_action)

    def test_fixture_enters_m8_drawing_after_m7b_closed(self) -> None:
        """M7B 收口后，快照中的计划推进到 M8 出图阶段。"""
        events = self._projection_events({}, [("milestone_closed", milestone) for milestone in (
            "M1", "M2", "M3", "M4", "M5", "M5B", "M5C", "M6", "M7", "M7B")])
        self.assertEqual(events[-1]["type"], "milestone.closed")
        self.assertEqual(events[-1]["payload"]["milestone_id"], "M7B")
        facts = next_cli.collect_facts(M7B_CLOSED, events=events)
        self.assertEqual(facts["milestone"], "M8")
        self.assertIsNone(facts["drawing"])
        self.assertEqual(next_model.select_stage(facts), "drawing")
        self.assertEqual(next_cli._local_stage(facts), "drawing")
        self.assertIsNone(next_model._ready_task(facts))
        preflight = next_model.preflight_document(facts)
        self.assertIn("写 M8 的第一张图纸", preflight["action"])
        self.assertEqual(
            next_cli._local_document(facts)["blocked_by"],
            ["账本没有当前里程碑的 drawing.validated 事件"],
        )

    def _build_projection_root(self, root: Path, drawing_ids: tuple[str, ...]) -> dict[str, str]:
        from codist.drawing_schema import drawing_hash

        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "plan.milestones.json").write_text(
            json.dumps({"milestones": [{"id": "M9"}]}), encoding="utf-8",
        )
        (root / "drawings").mkdir(parents=True, exist_ok=True)
        hashes: dict[str, str] = {}
        prd_pin = {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}
        arch_pin = {"arch_id": "ARCH-0001", "revision": 1, "hash": "b" * 64}
        for did in drawing_ids:
            block = {
                "schema": "codist/drawing@7",
                "drawing_id": did,
                "revision": 1,
                "milestone": "M9",
                "prd": prd_pin,
                "architecture": {"arch": arch_pin},
                "tasks": [{"task_id": "T01", "title": f"{did} task", "kind": "build"}],
                "forbidden": ["ledger/**"],
            }
            hashes[did] = drawing_hash(block)
            (root / "drawings" / f"{did}.md").write_text(
                f"```codist-drawing\n{json.dumps(block, ensure_ascii=False)}\n```\n",
                encoding="utf-8",
            )
        return hashes

    def _projection_events(self, hashes: dict[str, str], steps: list[tuple[str, str]]) -> list[dict]:
        prd_pin = {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}
        arch_pin = {"id": "ARCH-0001", "rev": 1, "hash": "b" * 64}
        events: list[dict] = []

        def emit(kind: str, payload: dict, obj: dict, role: str = "validator") -> None:
            events.append({
                "seq": len(events) + 1, "type": kind,
                "actor": {"role": role, "id": "test"}, "object": obj, "payload": payload,
            })

        emit("prd.registered", {"prd_id": "PRD-0001", "revision": 1, "prd_hash": "a" * 64},
             {"kind": "prd", "id": "PRD-0001", "rev": 1})
        emit("arch.registered", {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": "b" * 64, "prd": prd_pin},
             {"kind": "arch", "id": "ARCH-0001", "rev": 1})
        emit("milestones.confirmed", {
            "prd_id": "PRD-0001", "prd_rev": 1,
            "arch": {"id": "ARCH-0001", "rev": 1, "hash": "b" * 64}, "plan_digest": "c" * 64,
        }, {"kind": "milestone", "id": "PLAN", "rev": 1})
        for action, did in steps:
            if action == "validated":
                emit("drawing.validated", {
                    "drawing_id": did, "revision": 1, "prd": prd_pin,
                    "drawing_hash": hashes[did], "json_hash": "d" * 64,
                    "milestone": "M9", "task_ids": ["T01"],
                }, {"kind": "drawing", "id": did, "rev": 1})
            elif action == "activated":
                emit("drawing.activated", {"drawing": {"id": did, "rev": 1}},
                     {"kind": "drawing", "id": did}, role="supervisor")
            elif action == "accepted":
                emit("task.accepted", {"task_id": "T01", "drawing_id": did},
                     {"kind": "task", "id": f"{did}/T01"}, role="supervisor")
            elif action == "closed":
                emit("drawing.closed", {
                    "drawing_id": did, "revision": 1, "drawing_hash": hashes[did],
                    "reason": "done", "capability_ref": "op#close", "scope": ["T01"], "handover": [],
                }, {"kind": "drawing", "id": did, "rev": 1})
            elif action == "reopened":
                emit("drawing.reopened", {
                    "drawing_id": did, "revision": 1, "reason": "reopen",
                    "approved_by": "operator", "capability_ref": "op#reopen", "scope": ["T01"],
                }, {"kind": "drawing", "id": did, "rev": 1}, role="supervisor")
            elif action == "activated_rev2":
                emit("drawing.activated", {"drawing": {"id": did, "rev": 2}},
                     {"kind": "drawing", "id": did}, role="supervisor")
            elif action == "unauthorized_activated":
                emit("drawing.activated", {"drawing": {"id": did, "rev": 1}},
                     {"kind": "drawing", "id": did}, role="worker")
            elif action == "unauthorized_closed":
                emit("drawing.closed", {
                    "drawing_id": did, "revision": 1, "drawing_hash": hashes[did],
                    "reason": "forged", "capability_ref": "op#forged", "scope": ["T01"], "handover": [],
                }, {"kind": "drawing", "id": did, "rev": 1}, role="worker")
            elif action == "unauthorized_reopened":
                emit("drawing.reopened", {
                    "drawing_id": did, "revision": 1, "reason": "forged",
                    "approved_by": "worker", "capability_ref": "op#forged", "scope": ["T01"],
                }, {"kind": "drawing", "id": did, "rev": 1}, role="worker")
            elif action == "milestone_closed":
                emit("milestone.closed", {"milestone_id": did, "evidence_digest": "1" * 64},
                     {"kind": "milestone", "id": did})
        return events

    def test_closed_drawing_excluded_and_latest_event_unclosed_selected(self) -> None:
        """裁定 R1：闭图不得进入候选集，未闭图按 validated/activated 最晚 seq 选出。"""
        import tempfile

        cases = [
            (
                "r1_closed_a_then_validated_and_activated_b",
                [("validated", "DRW-0001"), ("activated", "DRW-0001"), ("accepted", "DRW-0001"),
                 ("closed", "DRW-0001"), ("validated", "DRW-0002"), ("activated", "DRW-0002")],
                "DRW-0002",
            ),
            (
                "m9b_closed_a_validated_later_than_b_then_b_activated",
                [("validated", "DRW-0002"), ("validated", "DRW-0001"), ("activated", "DRW-0001"),
                 ("accepted", "DRW-0001"), ("closed", "DRW-0001"), ("activated", "DRW-0002")],
                "DRW-0002",
            ),
            (
                "unclosed_activated_beats_later_validated_unclosed",
                [("validated", "DRW-0002"), ("validated", "DRW-0003"), ("activated", "DRW-0002")],
                "DRW-0002",
            ),
            (
                "closed_a_never_selected_while_unclosed_b_exists",
                [("validated", "DRW-0002"), ("validated", "DRW-0001"), ("accepted", "DRW-0001"),
                 ("closed", "DRW-0001")],
                "DRW-0002",
            ),
            (
                "reopened_drawing_reenters_unclosed_candidates",
                [("validated", "DRW-0002"), ("validated", "DRW-0001"), ("closed", "DRW-0001"),
                 ("reopened", "DRW-0001")],
                "DRW-0001",
            ),
            (
                "unregistered_revision_activation_is_ignored",
                [("validated", "DRW-0001"), ("validated", "DRW-0002"), ("activated_rev2", "DRW-0001")],
                "DRW-0002",
            ),
            (
                "unauthorized_actor_events_do_not_change_selection",
                [("validated", "DRW-0001"), ("validated", "DRW-0002"),
                 ("unauthorized_activated", "DRW-0001"), ("unauthorized_closed", "DRW-0002")],
                "DRW-0002",
            ),
            (
                "unauthorized_reopen_does_not_revive_closed_drawing",
                [("validated", "DRW-0002"), ("validated", "DRW-0001"), ("closed", "DRW-0001"),
                 ("unauthorized_reopened", "DRW-0001")],
                "DRW-0002",
            ),
        ]
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            hashes = self._build_projection_root(root, ("DRW-0001", "DRW-0002", "DRW-0003"))
            for label, steps, expected_id in cases:
                with self.subTest(case=label):
                    facts = next_cli.collect_facts(root, events=self._projection_events(hashes, steps))
                    self.assertNotIn("active_drawing", facts)
                    self.assertEqual(facts["drawing"]["id"], expected_id)
                    self.assertEqual(next_model.select_stage(facts), "dispatch")
                    self.assertEqual(next_model._pending_task(facts)["task_id"], "T01")

    def test_all_closed_drawings_fallback_to_last_validated_close_stage(self) -> None:
        """裁定 R1：当前里程碑无未闭图时兜底最后 validated，仍派生 close / done 阶段。"""
        import tempfile

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            hashes = self._build_projection_root(root, ("DRW-0001", "DRW-0002"))
            single_events = self._projection_events(
                hashes,
                [("validated", "DRW-0001"), ("activated", "DRW-0001"),
                 ("accepted", "DRW-0001"), ("closed", "DRW-0001")],
            )
            facts = next_cli.collect_facts(root, events=single_events)
            self.assertNotIn("active_drawing", facts)
            self.assertEqual(facts["drawing"]["id"], "DRW-0001")
            self.assertEqual(next_model.select_stage(facts), "close")
            self.assertIsNone(next_model._pending_task(facts))

            # 双图全闭：最后注册的是 DRW-0002，最后激活并关闭的是 DRW-0001，兜底仍选 DRW-0002；
            # 里程碑关闭后从 close 推进到 done。
            dual_steps = [
                ("validated", "DRW-0001"), ("validated", "DRW-0002"),
                ("activated", "DRW-0002"), ("accepted", "DRW-0002"), ("closed", "DRW-0002"),
                ("activated", "DRW-0001"), ("accepted", "DRW-0001"), ("closed", "DRW-0001"),
            ]
            dual_facts = next_cli.collect_facts(root, events=self._projection_events(hashes, dual_steps))
            self.assertEqual(dual_facts["drawing"]["id"], "DRW-0002")
            self.assertEqual(next_model.select_stage(dual_facts), "close")
            self.assertIsNone(next_model._pending_task(dual_facts))

            done_facts = next_cli.collect_facts(
                root, events=self._projection_events(hashes, [*dual_steps, ("milestone_closed", "M9")]),
            )
            self.assertEqual(done_facts["drawing"]["id"], "DRW-0002")
            self.assertEqual(next_model.select_stage(done_facts), "done")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
