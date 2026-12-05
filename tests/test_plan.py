"""施工进度生成器：派生、压缩与不漂移。"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from codist.plan import main
from codist.plan_inputs import derive
from codist.plan_model import compress, fold
from codist.plan_render import render

PRD = {
    "schema": "codist/prd@2",
    "prd_id": "PRD-9001",
    "revision": 1,
    "title": "样例",
    "requirements": [
        {"req_id": "REQ-01", "statement": "第一条", "origin": "user", "acceptance": ["AC-01", "AC-02"]},
        {"req_id": "REQ-02", "statement": "第二条", "origin": "inferred", "acceptance": ["AC-03"]},
    ],
    "acceptance": [
        {"ac_id": "AC-01", "criterion": "甲", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
        {"ac_id": "AC-02", "criterion": "乙", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
        {"ac_id": "AC-03", "criterion": "丙", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
    ],
}

DRAWING = {
    "schema": "codist/drawing@1",
    "drawing_id": "DRW-9001",
    "revision": 1,
    "title": "样例图",
    "milestone": "M1",
    "entry": "T01",
    "scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02", "AC-03"]},
    "tasks": [
        {
            "task_id": "T01",
            "title": "第一个任务",
            "kind": "build",
            "depends_on": [],
            "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "deliverables": [{"id": "D-01"}],
            "expected": [{"id": "X-01"}],
        },
        {
            "task_id": "T02",
            "title": "第二个任务",
            "kind": "build",
            "depends_on": ["T01"],
            "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-03"]},
            "deliverables": [{"id": "D-01"}, {"id": "D-02"}],
            "expected": [{"id": "X-01"}, {"id": "X-02"}],
        },
    ],
}

MILESTONES = {
    "schema": "codist/plan-milestones@1",
    "milestones": [{"id": "M1", "scope": "样例范围"}],
    "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M1"},
    "requirement_short": {"REQ-01": "第一条", "REQ-02": "第二条"},
    "milestone_note": "注：样例。",
}

GAPS = {"schema": "codist/plan-gaps@1", "underlying": [], "undecided": []}


def _event(seq: int, event_type: str, payload: dict) -> dict:
    return {"seq": seq, "type": event_type, "payload": payload}


def build_repo(root: Path, *, with_ledger: bool = True) -> None:
    for name in ("prd", "drawings", "ledger", "docs"):
        (root / name).mkdir(parents=True, exist_ok=True)
    (root / "prd" / "PRD-9001.md").write_text(
        "# 样例\n\n```codist-prd\n" + json.dumps(PRD, ensure_ascii=False) + "\n```\n",
        encoding="utf-8",
    )
    (root / "drawings" / "DRW-9001.md").write_text(
        "# 样例图\n\n```codist-drawing\n" + json.dumps(DRAWING, ensure_ascii=False) + "\n```\n",
        encoding="utf-8",
    )
    events = [
        _event(1, "prd.registered", {"prd_id": "PRD-9001", "revision": 1}),
        _event(2, "drawing.validated", {"drawing_id": "DRW-9001", "revision": 1}),
    ]
    lines = [json.dumps(event, ensure_ascii=False) for event in events]
    text = ("\n".join(lines) + "\n") if with_ledger else ""
    (root / "ledger" / "current.jsonl").write_text(text, encoding="utf-8")
    (root / "docs" / "plan.milestones.json").write_text(
        json.dumps(MILESTONES, ensure_ascii=False), encoding="utf-8"
    )
    (root / "docs" / "plan.gaps.json").write_text(
        json.dumps(GAPS, ensure_ascii=False), encoding="utf-8"
    )


class CompressTest(unittest.TestCase):
    def test_three_consecutive_compress_with_full_tail(self) -> None:
        self.assertEqual(
            compress(["T01", "T02", "T03"], min_run=3, separator="–", truncate=False),
            "T01–T03",
        )

    def test_four_consecutive_compress_with_short_tail(self) -> None:
        self.assertEqual(
            compress(["REQ-02", "REQ-03", "REQ-04", "REQ-05"], min_run=4, separator=" … ", truncate=True),
            "REQ-02 … 05",
        )

    def test_short_run_lists_each(self) -> None:
        self.assertEqual(
            compress(["T01", "T02"], min_run=3, separator="–", truncate=False), "T01 T02"
        )

    def test_empty_is_dash(self) -> None:
        self.assertEqual(compress([], min_run=3, separator="–", truncate=False), "—")

    def test_gap_run_is_not_compressed(self) -> None:
        self.assertEqual(
            compress(["AC-01", "AC-02", "AC-04"], min_run=3, separator=" … ", truncate=True),
            "AC-01 02 04",
        )


class DeriveTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        build_repo(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_registered_prd_and_drawing_are_recognised(self) -> None:
        state = derive(self.root)
        self.assertTrue(state["prd_registered"])
        self.assertEqual(state["active"]["id"], "DRW-9001")

    def test_fold_uses_loaded_facts(self) -> None:
        events = [
            _event(1, "prd.registered", {"prd_id": "PRD-9001", "revision": 1}),
            _event(2, "drawing.validated", {"drawing_id": "DRW-9001", "revision": 1}),
        ]
        result = fold(events, PRD, [DRAWING], (MILESTONES, GAPS))
        self.assertTrue(result["prd_registered"])
        self.assertEqual(result["current_task"], "T01")
        self.assertEqual(result["gaps"], GAPS)

    def test_current_task_is_first_without_dependencies(self) -> None:
        state = derive(self.root)
        self.assertEqual(state["current_task"], "T01")

    def test_requirement_states_split_by_current_task(self) -> None:
        state = derive(self.root)
        states = {row["id"]: row["state"] for row in state["requirements"]}
        self.assertEqual(states["REQ-01"], "当前任务")
        self.assertEqual(states["REQ-02"], "当前实施图纸")

    def test_later_task_waits_for_dependency(self) -> None:
        state = derive(self.root)
        rows = {row["id"]: row for row in state["tasks"]}
        self.assertEqual(rows["T01"]["state"], "当前任务")
        self.assertEqual(rows["T02"]["state"], "等 T01")

    def test_accepting_a_task_moves_the_current_task(self) -> None:
        ledger = self.root / "ledger" / "current.jsonl"
        ledger.write_text(
            ledger.read_text(encoding="utf-8")
            + json.dumps(
                {"seq": 3, "type": "task.accepted", "payload": {"task_id": "T01"}},
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        state = derive(self.root)
        rows = {row["id"]: row for row in state["tasks"]}
        states = {row["id"]: row["state"] for row in state["requirements"]}
        self.assertEqual(rows["T01"]["state"], "已完成")
        self.assertEqual(state["current_task"], "T02")
        self.assertEqual(states["REQ-02"], "当前任务")
        self.assertIn("，1 个已完成，", render(state))

    def test_accepted_task_is_attributed_to_its_own_drawing(self) -> None:
        other = dict(DRAWING, drawing_id="DRW-9002")
        events = [
            _event(1, "prd.registered", {"prd_id": "PRD-9001", "revision": 1}),
            _event(2, "drawing.validated", {"drawing_id": "DRW-9001", "revision": 1}),
            _event(3, "drawing.validated", {"drawing_id": "DRW-9002", "revision": 1}),
            _event(4, "task.accepted", {"task_id": "T01", "drawing_id": "DRW-9002"}),
        ]
        result = fold(events, PRD, [DRAWING, other], (MILESTONES, GAPS))
        rows = {row["id"]: row for row in result["drawings"]}
        self.assertEqual(rows["DRW-9001"]["accepted"], set())
        self.assertEqual(rows["DRW-9002"]["accepted"], {"T01"})
        self.assertEqual(result["active"]["id"], "DRW-9001")
        self.assertEqual(result["current_task"], "T01")

    def test_cold_start_without_ledger_degrades_to_prd_only(self) -> None:
        build_repo(self.root, with_ledger=False)
        state = derive(self.root)
        self.assertFalse(state["prd_registered"])
        self.assertIsNone(state["active"])
        self.assertTrue(all(row["state"] == "需求明确" for row in state["requirements"]))


class RenderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        build_repo(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_render_is_deterministic(self) -> None:
        state = derive(self.root)
        self.assertEqual(render(state), render(state))

    def test_render_has_tables_and_no_code_fence(self) -> None:
        text = render(derive(self.root))
        self.assertIn("| 需求 | 内容 | 来源 | 里程碑 | 状态 | 交付它的任务 |", text)
        self.assertIn("| T01 | 第一个任务 | 无 | REQ-01 | AC-01 | 1 | 1 | 当前任务 |", text)
        self.assertNotIn("```", text)

    def test_render_counts_acceptance_claims(self) -> None:
        text = render(derive(self.root))
        self.assertIn("合计：3 条验收，2 条已由任务认领，1 条待出图。", text)


class CommandTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        build_repo(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_write_then_check_passes(self) -> None:
        self.assertEqual(main(["--write", "--root", str(self.root)]), 0)
        self.assertEqual(main(["--check", "--root", str(self.root)]), 0)

    def test_check_fails_when_stale(self) -> None:
        self.assertEqual(main(["--write", "--root", str(self.root)]), 0)
        target = self.root / "docs" / "PROGRESS.md"
        target.write_text(target.read_text(encoding="utf-8") + "\n多余\n", encoding="utf-8")
        self.assertEqual(main(["--check", "--root", str(self.root)]), 2)

    def test_check_fails_when_missing(self) -> None:
        self.assertEqual(main(["--check", "--root", str(self.root)]), 2)

    def test_missing_milestones_reports_instead_of_raising(self) -> None:
        (self.root / "docs" / "plan.milestones.json").unlink()
        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer):
            code = main(["--check", "--root", str(self.root)])
        self.assertEqual(code, 3)
        self.assertIn("还没就位", buffer.getvalue())
        self.assertIn("plan.milestones.json", buffer.getvalue())

    def test_missing_prd_is_reported_not_traced(self) -> None:
        (self.root / "prd" / "PRD-9001.md").unlink()
        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer):
            code = main(["--check", "--root", str(self.root)])
        self.assertEqual(code, 3)
        self.assertIn("prd/*.md", buffer.getvalue())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
