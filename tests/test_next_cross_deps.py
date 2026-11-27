"""DRW-0037 / T01：跨图依赖、跳过语义与角色过滤在调度侧的离线契约测试。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from codist import next as next_cli
from codist import next_model
from codist.drawing_schema import drawing_hash


def _write_fixture_root(root: Path, drawings: dict[str, list[dict[str, Any]]]) -> dict[str, str]:
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "plan.milestones.json").write_text(
        json.dumps({"milestones": [{"id": "M9"}]}), encoding="utf-8",
    )
    (root / "drawings").mkdir(parents=True, exist_ok=True)
    hashes: dict[str, str] = {}
    prd_pin = {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}
    arch_pin = {"arch_id": "ARCH-0001", "revision": 1, "hash": "b" * 64}
    for did, tasks in drawings.items():
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": did,
            "revision": 1,
            "milestone": "M9",
            "prd": prd_pin,
            "architecture": {"arch": arch_pin},
            "tasks": tasks,
            "forbidden": ["ledger/**"],
        }
        hashes[did] = drawing_hash(block)
        (root / "drawings" / f"{did}.md").write_text(
            f"```codist-drawing\n{json.dumps(block, ensure_ascii=False)}\n```\n",
            encoding="utf-8",
        )
    return hashes


def _base_events(hashes: dict[str, str], drawings: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    prd_pin = {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}
    arch_pin = {"arch_id": "ARCH-0001", "revision": 1, "hash": "b" * 64}
    events: list[dict[str, Any]] = []

    def emit(kind: str, payload: dict[str, Any], obj: dict[str, Any], role: str = "validator") -> None:
        events.append({
            "seq": len(events) + 1,
            "type": kind,
            "actor": {"role": role, "id": "test"},
            "object": obj,
            "payload": payload,
        })

    emit("prd.registered", {"prd_id": "PRD-0001", "revision": 1, "prd_hash": "a" * 64},
         {"kind": "prd", "id": "PRD-0001", "rev": 1})
    emit("arch.registered", {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": "b" * 64, "prd": prd_pin},
         {"kind": "arch", "id": "ARCH-0001", "rev": 1})
    emit("milestones.confirmed", {
        "prd_id": "PRD-0001", "prd_rev": 1,
        "arch": {"id": "ARCH-0001", "rev": 1, "hash": "b" * 64},
        "plan_digest": "c" * 64,
    }, {"kind": "milestone", "id": "PLAN", "rev": 1})
    for did, tasks in drawings.items():
        emit("drawing.validated", {
            "drawing_id": did, "revision": 1, "prd": prd_pin,
            "drawing_hash": hashes[did], "json_hash": "d" * 64,
            "milestone": "M9", "task_ids": [t["task_id"] for t in tasks],
        }, {"kind": "drawing", "id": did, "rev": 1})
    return events


def _append(
    events: list[dict[str, Any]],
    kind: str,
    payload: dict[str, Any],
    obj: dict[str, Any],
    *,
    role: str = "supervisor",
) -> None:
    events.append({
        "seq": len(events) + 1,
        "type": kind,
        "actor": {"role": role, "id": f"actor-{role}"},
        "object": obj,
        "payload": payload,
    })


class CrossDependencyTest(unittest.TestCase):
    """覆盖跨图依赖、deferred 阻断、superseded 改指、角色过滤与旧合成 facts 兼容。"""

    def test_cross_drawing_accepted_satisfies_dependency(self) -> None:
        drawings = {
            "DRW-0002": [{"task_id": "T01", "title": "乙方任务", "kind": "build", "depends_on": []}],
            "DRW-0001": [{"task_id": "T01", "title": "甲方任务", "kind": "build", "depends_on": ["DRW-0002/T01"]}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = _write_fixture_root(root, drawings)

            # 乙方已 accepted 且已 closed，甲方当前激活 -> 甲方 T01 必须就绪
            events = _base_events(hashes, drawings)
            _append(events, "drawing.activated", {"drawing": {"id": "DRW-0002", "rev": 1}},
                    {"kind": "drawing", "id": "DRW-0002"})
            _append(events, "task.accepted", {"task_id": "T01", "drawing_id": "DRW-0002"},
                    {"kind": "task", "id": "DRW-0002/T01"})
            _append(events, "drawing.closed", {
                "drawing_id": "DRW-0002", "revision": 1, "drawing_hash": hashes["DRW-0002"],
                "reason": "done", "capability_ref": "op#close", "scope": ["T01"], "handover": [],
            }, {"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")
            _append(events, "drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 1}},
                    {"kind": "drawing", "id": "DRW-0001"})

            facts = next_cli.collect_facts(root, events=events)
            self.assertEqual(facts["drawing"]["id"], "DRW-0001")
            ready = next_model._ready_task(facts)
            self.assertIsNotNone(ready)
            self.assertEqual(ready["task_id"], "T01")
            self.assertIn("DRW-0002/T01", facts["accepted_tasks"])
            self.assertEqual(next_model._missing_deps(facts, drawings["DRW-0001"][0]), [])

            # 撤掉乙方 task.accepted -> 甲方 T01 不得就绪
            without_accept = [e for e in events if e["type"] != "task.accepted"]
            facts_unaccepted = next_cli.collect_facts(root, events=without_accept)
            self.assertNotIn("DRW-0002/T01", facts_unaccepted["accepted_tasks"])
            self.assertIsNone(next_model._ready_task(facts_unaccepted))
            self.assertEqual(
                next_model._missing_deps(facts_unaccepted, drawings["DRW-0001"][0]),
                ["DRW-0002/T01"],
            )

            # 乙方受理后又进入 repairing（不再是 accepted）-> 甲方 T01 不得就绪
            reopened = list(events)
            _append(reopened, "task.repairing", {"task_id": "T01", "drawing_id": "DRW-0002"},
                    {"kind": "task", "id": "DRW-0002/T01"})
            facts_revoked = next_cli.collect_facts(root, events=reopened)
            self.assertNotIn("DRW-0002/T01", facts_revoked["accepted_tasks"])
            self.assertIsNone(next_model._ready_task(facts_revoked))

    def test_deferred_skip_does_not_satisfy_dependency(self) -> None:
        drawings = {
            "DRW-0002": [{"task_id": "T01", "title": "乙方跳过", "kind": "build", "depends_on": []}],
            "DRW-0001": [
                {"task_id": "T01", "title": "本图延期", "kind": "build", "depends_on": []},
                {"task_id": "T02", "title": "依赖本图延期", "kind": "build", "depends_on": ["T01"]},
                {"task_id": "T03", "title": "依赖跨图延期", "kind": "build", "depends_on": ["DRW-0002/T01"]},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = _write_fixture_root(root, drawings)
            events = _base_events(hashes, drawings)
            _append(events, "drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 1}},
                    {"kind": "drawing", "id": "DRW-0001"})
            _append(events, "task.skipped", {
                "task_id": "T01", "drawing_id": "DRW-0001", "kind": "deferred",
                "capability_ref": "op#defer-1", "reason": "暂缓本图 T01",
            }, {"kind": "task", "id": "DRW-0001/T01"})
            _append(events, "task.skipped", {
                "task_id": "T01", "drawing_id": "DRW-0002", "kind": "deferred",
                "capability_ref": "op#defer-2", "reason": "暂缓乙方 T01",
            }, {"kind": "task", "id": "DRW-0002/T01"})

            facts = next_cli.collect_facts(root, events=events)
            self.assertEqual(facts["task_states"].get("T01"), "skipped")
            # 本图与跨图 deferred 均不得满足下游依赖
            self.assertIsNone(next_model._ready_task(facts))
            self.assertIn("DRW-0001/T01", facts["skips"])
            self.assertIn("DRW-0002/T01", facts["skips"])
            self.assertEqual(next_model._missing_deps(facts, drawings["DRW-0001"][1]), ["T01"])
            self.assertEqual(next_model._missing_deps(facts, drawings["DRW-0001"][2]), ["DRW-0002/T01"])

            # 复活并受理本图 T01 后，下游 T02 就绪，但 T03 仍因跨图 deferred 被阻断
            _append(events, "task.resumed", {
                "task_id": "T01", "drawing_id": "DRW-0001",
                "capability_ref": "op#resume-1", "reason": "恢复 T01",
            }, {"kind": "task", "id": "DRW-0001/T01"})
            _append(events, "task.accepted", {"task_id": "T01", "drawing_id": "DRW-0001"},
                    {"kind": "task", "id": "DRW-0001/T01"})
            facts_resumed = next_cli.collect_facts(root, events=events)
            self.assertNotIn("DRW-0001/T01", facts_resumed["skips"])
            ready = next_model._ready_task(facts_resumed)
            self.assertIsNotNone(ready)
            self.assertEqual(ready["task_id"], "T02")

    def test_superseded_retarget_and_fail_closed(self) -> None:
        drawings = {
            "DRW-0002": [
                {"task_id": "T01", "title": "乙方旧任务", "kind": "build", "depends_on": []},
                {"task_id": "T07", "title": "乙方接手任务", "kind": "build", "depends_on": []},
            ],
            "DRW-0001": [
                {"task_id": "T01", "title": "本图旧任务", "kind": "build", "depends_on": []},
                {"task_id": "T03", "title": "中继任务", "kind": "build", "depends_on": []},
                {"task_id": "T07", "title": "本图终态接手", "kind": "build", "depends_on": []},
                {"task_id": "T02", "title": "下游任务", "kind": "build", "depends_on": ["T01", "DRW-0002/T01"]},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = _write_fixture_root(root, drawings)
            events = _base_events(hashes, drawings)
            _append(events, "drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 1}},
                    {"kind": "drawing", "id": "DRW-0001"})
            # 本图两跳改指：T01 -> T03 -> T07；跨图一跳改指：DRW-0002/T01 -> T07 (DRW-0002/T07)
            _append(events, "task.skipped", {
                "task_id": "T01", "drawing_id": "DRW-0001", "kind": "superseded",
                "superseded_by": "T03", "capability_ref": "op#sup-1", "reason": "由 T03 接手",
            }, {"kind": "task", "id": "DRW-0001/T01"})
            _append(events, "task.skipped", {
                "task_id": "T03", "drawing_id": "DRW-0001", "kind": "superseded",
                "superseded_by": "T07", "capability_ref": "op#sup-2", "reason": "由 T07 接手",
            }, {"kind": "task", "id": "DRW-0001/T03"})
            _append(events, "task.skipped", {
                "task_id": "T01", "drawing_id": "DRW-0002", "kind": "superseded",
                "superseded_by": "T07", "capability_ref": "op#sup-3", "reason": "乙方 T07 接手",
            }, {"kind": "task", "id": "DRW-0002/T01"})
            _append(events, "task.accepted", {"task_id": "T07", "drawing_id": "DRW-0001"},
                    {"kind": "task", "id": "DRW-0001/T07"})
            _append(events, "task.accepted", {"task_id": "T07", "drawing_id": "DRW-0002"},
                    {"kind": "task", "id": "DRW-0002/T07"})

            facts = next_cli.collect_facts(root, events=events)
            ready = next_model._ready_task(facts)
            self.assertIsNotNone(ready)
            self.assertEqual(ready["task_id"], "T02")

            # 坏账：复活 superseded 必须失败关闭（SkipStateError -> NextError）
            bad_events = list(events)
            _append(bad_events, "task.resumed", {
                "task_id": "T01", "drawing_id": "DRW-0001",
                "capability_ref": "op#bad", "reason": "试图复活 superseded",
            }, {"kind": "task", "id": "DRW-0001/T01"})
            with self.assertRaises(next_cli.NextError):
                next_cli.collect_facts(root, events=bad_events)

        # 成环或缺 superseded_by：不就绪且不抛未捕获异常
        cyclic_facts = {
            "drawing": {
                "id": "DRW-0001",
                "tasks": [
                    {"task_id": "T01", "depends_on": []},
                    {"task_id": "T02", "depends_on": []},
                    {"task_id": "T03", "depends_on": ["T01"]},
                ],
            },
            "task_states": {"T01": "skipped", "T02": "skipped"},
            "accepted_tasks": ["DRW-0001/T01", "DRW-0001/T02"],
            "skips": {
                "DRW-0001/T01": {"kind": "superseded", "superseded_by": "T02"},
                "DRW-0001/T02": {"kind": "superseded", "superseded_by": "T01"},
            },
        }
        self.assertIsNone(next_model._ready_task(cyclic_facts))

        missing_target_facts = {
            "drawing": {
                "id": "DRW-0001",
                "tasks": [
                    {"task_id": "T01", "depends_on": []},
                    {"task_id": "T02", "depends_on": ["T01"]},
                ],
            },
            "task_states": {"T01": "skipped"},
            "accepted_tasks": [],
            "skips": {"DRW-0001/T01": {"kind": "superseded"}},
        }
        self.assertIsNone(next_model._ready_task(missing_target_facts))

    def test_forged_worker_accepted_is_ignored(self) -> None:
        drawings = {
            "DRW-0002": [{"task_id": "T01", "title": "乙方任务", "kind": "build", "depends_on": []}],
            "DRW-0001": [
                {"task_id": "T01", "title": "本图任务", "kind": "build", "depends_on": ["DRW-0002/T01"]},
                {"task_id": "T02", "title": "依赖本图任务", "kind": "build", "depends_on": ["T01"]},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = _write_fixture_root(root, drawings)
            events = _base_events(hashes, drawings)
            _append(events, "drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 1}},
                    {"kind": "drawing", "id": "DRW-0001"})
            # 伪造 worker 角色写入 task.accepted（事件形状合法，但角色不在 allowed_roles）
            _append(events, "task.accepted", {"task_id": "T01", "drawing_id": "DRW-0002"},
                    {"kind": "task", "id": "DRW-0002/T01"}, role="worker")
            _append(events, "task.accepted", {"task_id": "T01", "drawing_id": "DRW-0001"},
                    {"kind": "task", "id": "DRW-0001/T01"}, role="worker")
            # 伪造 worker 角色的 task.skipped 也不得污染 skips
            _append(events, "task.skipped", {
                "task_id": "T01", "drawing_id": "DRW-0002", "kind": "superseded",
                "superseded_by": "T07", "capability_ref": "fake", "reason": "forged",
            }, {"kind": "task", "id": "DRW-0002/T01"}, role="worker")

            facts = next_cli.collect_facts(root, events=events)
            self.assertEqual(facts["task_states"], {})
            self.assertEqual(facts["accepted_tasks"], [])
            self.assertEqual(facts["skips"], {})
            self.assertIsNone(next_model._ready_task(facts))

    def test_legacy_synthetic_facts_compatibility(self) -> None:
        # 既有只带 task_states 的合成事实零改动兼容
        accepted_facts = {
            "drawing": {
                "id": "DRW-0001",
                "tasks": [
                    {"task_id": "T01", "depends_on": []},
                    {"task_id": "T02", "depends_on": ["T01"]},
                    {"task_id": "T03", "depends_on": ["DRW-0001/T01"]},
                ],
            },
            "task_states": {"T01": "accepted"},
        }
        ready = next_model._ready_task(accepted_facts)
        self.assertIsNotNone(ready)
        self.assertEqual(ready["task_id"], "T02")
        self.assertEqual(next_model._missing_deps(accepted_facts, accepted_facts["drawing"]["tasks"][2]), [])

        # 旧合成 facts 里 {"T01": "skipped"} 不得被当成完成满足下游
        skipped_facts = {
            "drawing": {
                "id": "DRW-0001",
                "tasks": [
                    {"task_id": "T01", "depends_on": []},
                    {"task_id": "T02", "depends_on": ["T01"]},
                ],
            },
            "task_states": {"T01": "skipped"},
        }
        self.assertIsNone(next_model._ready_task(skipped_facts))
        self.assertEqual(next_model._missing_deps(skipped_facts, skipped_facts["drawing"]["tasks"][1]), ["T01"])

        # render_text 对 blocked_by 的非字符串项过滤
        rendered = next_model.render_text({
            "stage": "dispatch",
            "action": "test",
            "skill": "codist-supervisor",
            "blocked_by": ["有效阻塞", 123, None],
            "missing": [],
        })
        self.assertIn("- 有效阻塞\n", rendered)
        self.assertNotIn("123", rendered)
        self.assertNotIn("None", rendered)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
