"""AC-49 / T01：四类事实的阶段边界与唯一动作。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from codist import milestones
from codist import next as next_cli
from codist import next_model
from codist.ledger_store import Ledger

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
        from unittest.mock import patch

        events = next_cli._events(ROOT)
        with patch.object(
            next_cli, "_events", return_value=[e for e in events if e["seq"] <= 186]
        ):
            facts = next_cli.collect_facts(ROOT)
        self.assertEqual(facts["milestone"], "M5")
        self.assertFalse(facts["milestone_closed"])
        self.assertEqual(next_model.select_stage(facts), "drawing")
        self.assertEqual(next_cli._local_stage(facts), "drawing")
        self.assertIn("M5", next_model.unique_action("drawing", facts))

    def test_milestone_to_prd_pin_is_a_named_gap(self) -> None:
        facts = next_cli.collect_facts(ROOT)
        facts["pins"]["milestones"] = False
        gaps = [
            item for item in next_model.missing_artifacts(facts)
            if item["kind"] == "upstream_pin"
        ]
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

    def test_real_root_enters_m8_drawing_after_m7b_closed(self) -> None:
        """M7B 收口（seq310）后，真实根进入 M8 出图阶段。"""
        events = [event for event in Ledger(ROOT).verified_events() if event["seq"] <= 310]
        self.assertEqual(events[-1]["seq"], 310)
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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
