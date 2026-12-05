"""重开收据（AC-93 / REQ-74 / REQ-39 的预算分句）。

覆盖四组判定：

- ``drawing_closed`` 把“最近一次 close 之后又 reopened”算进冻结判定（重开即恢复写权）；
- 重开后只能新增 ``repair`` / ``fix-only`` 任务；
- 已受理任务的 ``traces`` / ``expected`` / ``done_when`` 不可改；
- 已交给别的图/任务的模块不能靠重开抢回（operator 新移交记录后才放行）。

全部离线：账本与产物都写在临时目录。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import drawing, drawing_checks
from codist.canonical import sha256_hex
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

BLOCK = {"drawing_id": "DRW-0004", "revision": 2}


def register(root: Path, block: dict) -> None:
    fixture_append(Ledger(root),
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        {"drawing_id": block["drawing_id"], "revision": block["revision"],
         "drawing_hash": drawing_hash(block), "json_hash": "0" * 64,
         "prd": {"id": "PRD-0001", "rev": 16, "hash": "0" * 64}, "task_ids": []},
    )


def validated(drawing_id: str, revision: int, digest: str, json_hash: str) -> dict:
    return {
        "type": "drawing.validated",
        "payload": {
            "drawing_id": drawing_id,
            "revision": revision,
            "drawing_hash": digest,
            "json_hash": json_hash,
        },
    }


def closed(drawing_id: str, revision: int, handover: list[dict] | None = None) -> dict:
    return {
        "type": "drawing.closed",
        "payload": {
            "drawing_id": drawing_id,
            "revision": revision,
            "handover": list(handover or []),
        },
    }


def reopened(drawing_id: str, revision: int, capability: str = "op@1#r") -> dict:
    return {
        "type": "drawing.reopened",
        "payload": {
            "drawing_id": drawing_id,
            "revision": revision,
            "reason": "repair",
            "approved_by": "operator",
            "capability_ref": capability,
            "scope": ["T01"],
        },
    }


def accepted(drawing_id: str, task_id: str) -> dict:
    return {
        "type": "task.accepted",
        "payload": {"drawing_id": drawing_id, "task_id": task_id},
    }


def override(drawing_id: str, module: str, capability: str = "operator@2026-11-05#reclaim") -> dict:
    return {
        "type": "operator.override",
        "payload": {
            "scope": {"drawing_id": drawing_id, "module": module},
            "reason": "收回已移交模块，重开修 T01",
            "capability_ref": capability,
        },
    }


def task(task_id: str, kind: str = "build", **fields) -> dict:
    base = {
        "task_id": task_id,
        "kind": kind,
        "traces": {"req_refs": ["REQ-74"], "ac_refs": ["AC-93"]},
        "expected": [{"id": "X-01", "kind": "machine", "run": "C-01", "assert": "exit 0"}],
        "done_when": {"evidence": ["C-01"], "fail": ["x"]},
    }
    base.update(fields)
    return base


def closed_fixture(
    root: Path,
    drawing_id: str = "DRW-0004",
    revision: int = 2,
    tasks: list[dict] | None = None,
    handover: list[dict] | None = None,
) -> tuple[list[dict], dict]:
    """写收口版本的注册产物，返回可核验事件与产物内容。"""
    tasks = tasks if tasks is not None else [task("T01")]
    data = {
        "drawing_id": drawing_id,
        "revision": revision,
        "drawing_hash": "a" * 64,
        "tasks": tasks,
    }
    raw = (json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    path = root / "drawings" / f"{drawing_id}.rev{revision}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    registry = {
        "schema": "codist/drawing-registry@1",
        "entries": [
            {"drawing_id": drawing_id, "revision": revision,
             "drawing_hash": data["drawing_hash"]},
            {"drawing_id": "DRW-0008", "revision": 1, "drawing_hash": "b" * 64},
        ],
    }
    (root / "drawings" / "REGISTRY.json").write_text(
        json.dumps(registry, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8"
    )
    events = [validated(drawing_id, revision, data["drawing_hash"], sha256_hex(raw))]
    events += [closed(drawing_id, revision, handover), reopened(drawing_id, revision)]
    return events, data


class ReopenFreezeTest(unittest.TestCase):
    def test_reopened_drawing_is_not_frozen(self) -> None:
        block = {"drawing_id": "DRW-0004", "revision": 2}
        events = [closed("DRW-0004", 2), reopened("DRW-0004", 2)]
        self.assertFalse(drawing.drawing_closed(block, events), "重开即重新取得写权")

    def test_new_close_after_reopen_freezes_again(self) -> None:
        block = {"drawing_id": "DRW-0004", "revision": 2}
        events = [
            closed("DRW-0004", 2),
            reopened("DRW-0004", 2),
            closed("DRW-0004", 2),
        ]
        self.assertTrue(drawing.drawing_closed(block, events))

    def test_reopen_for_another_drawing_does_not_unfreeze(self) -> None:
        block = {"drawing_id": "DRW-0004", "revision": 2}
        events = [closed("DRW-0004", 2), reopened("DRW-9999", 2)]
        self.assertTrue(drawing.drawing_closed(block, events))

    def test_reopen_order_uses_seq_when_present(self) -> None:
        """账本事件可能被调用方按别的顺序交给判定；带 seq 时以 seq 为准。"""
        block = {"drawing_id": "DRW-0004", "revision": 2}
        events = [
            dict(reopened("DRW-0004", 2), seq=3),
            dict(closed("DRW-0004", 2), seq=2),
        ]
        self.assertFalse(drawing.drawing_closed(block, events))
        events = [
            dict(closed("DRW-0004", 2), seq=4),
            dict(reopened("DRW-0004", 2), seq=3),
        ]
        self.assertTrue(drawing.drawing_closed(block, events))

    def test_reopen_count_is_visible(self) -> None:
        state = drawing_checks.reopen_state(
            {"drawing_id": "DRW-0004"},
            [closed("DRW-0004", 2), reopened("DRW-0004", 2), reopened("DRW-0004", 2)],
        )
        self.assertEqual(state.reopen_count, 2)
        self.assertTrue(state.reopened)
        self.assertEqual(state.closed_revision, 2)


class CloseReopenEventTest(unittest.TestCase):
    def test_close_records_scope_and_handover_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = {
                "drawing_id": "DRW-0004",
                "revision": 2,
                "handover": [
                    {"module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
                     "capability_ref": "operator@2026-11-02:thaw#REQ-85"},
                ],
            }
            register(root, block)
            event = drawing.close_drawing(
                block, root, reason="完成", capability_ref="op@1#a", scope=["T01", "T03"],
            )
            payload = event["payload"]
            self.assertEqual(payload["scope"], ["T01", "T03"])
            self.assertEqual(payload["handover"][0]["module"], "drawing")
            self.assertEqual(payload["handover"][0]["to_drawing"], "DRW-0008")

    def test_close_is_idempotent_on_the_same_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            first = drawing.close_drawing(BLOCK, root, reason="完成", capability_ref="op@1#a")
            second = drawing.close_drawing(BLOCK, root, reason="完成", capability_ref="op@1#a")
            self.assertEqual(first["seq"], second["seq"])
            self.assertEqual(
                [event["type"] for event in Ledger(root).verified_events()],
                ["drawing.validated", "drawing.closed"],
            )

    def test_close_rejects_unregistered_or_rewritten_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            rewritten = dict(BLOCK, title="改过但没注册")
            with self.assertRaises(drawing.DrawingStateError):
                drawing.close_drawing(rewritten, root, reason="完成", capability_ref="op@1#a")
            with self.assertRaises(drawing.DrawingStateError):
                drawing.close_drawing(dict(BLOCK, revision=9), root,
                                      reason="完成", capability_ref="op@1#a")

    def test_close_rejects_an_older_revision_than_the_latest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            register(root, dict(BLOCK, revision=3))
            with self.assertRaises(drawing.DrawingStateError) as caught:
                drawing.close_drawing(BLOCK, root, reason="完成", capability_ref="op@1#a")
            self.assertIn("最新", str(caught.exception))

    def test_reopen_records_reason_approver_capability_and_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            event = drawing.reopen_drawing(
                BLOCK, root, reason="repair 范围只到 T02",
                capability_ref="op@2#b", approved_by="operator", scope=["T02"],
            )
            self.assertEqual(event["type"], "drawing.reopened")
            payload = event["payload"]
            self.assertEqual(payload["capability_ref"], "op@2#b")
            self.assertEqual(payload["approved_by"], "operator")
            self.assertIn("repair", payload["reason"])
            self.assertEqual(payload["scope"], ["T02"])

    def test_reopen_without_reason_approver_or_capability_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="  ", capability_ref="op@2#b",
                                       approved_by="operator", scope=["T02"])
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="repair", capability_ref=" ",
                                       approved_by="operator", scope=["T02"])
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="repair", capability_ref="op@2#b",
                                       approved_by="", scope=["T02"])
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="repair", capability_ref="op@2#b",
                                       approved_by="operator", scope=[])

    def test_reopen_requires_currently_closed_matching_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            with self.assertRaises(drawing.DrawingStateError):
                drawing.reopen_drawing(BLOCK, root, reason="repair", capability_ref="op@2#b",
                                       approved_by="operator", scope=["T02"])
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            with self.assertRaises(drawing.DrawingStateError):
                drawing.reopen_drawing(dict(BLOCK, revision=3), root, reason="repair",
                                       capability_ref="op@2#b", approved_by="operator",
                                       scope=["T02"])

    def test_reopen_is_idempotent_for_the_same_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            first = drawing.reopen_drawing(
                BLOCK, root, reason="repair", capability_ref="op@2#b",
                approved_by="operator", scope=["T02"],
            )
            second = drawing.reopen_drawing(
                BLOCK, root, reason="repair", capability_ref="op@2#b",
                approved_by="operator", scope=["T02"],
            )
            self.assertEqual(first["seq"], second["seq"])
            with self.assertRaises(drawing.DrawingStateError):
                drawing.reopen_drawing(
                    BLOCK, root, reason="repair", capability_ref="op@3#c",
                    approved_by="operator", scope=["T02"],
                )

    def test_reopen_budget_is_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            for index in range(3):
                if index:
                    drawing.close_drawing(BLOCK, root, reason="再收口",
                                          capability_ref=f"op@1#c{index}")
                drawing.reopen_drawing(
                    BLOCK, root, reason=f"repair {index}",
                    capability_ref=f"op@2#r{index}", approved_by="operator", scope=["T02"],
                )
            drawing.close_drawing(BLOCK, root, reason="再收口", capability_ref="op@1#c9")
            with self.assertRaises(drawing.DrawingStateError) as caught:
                drawing.reopen_drawing(BLOCK, root, reason="repair 3",
                                       capability_ref="op@3#r3", approved_by="operator",
                                       scope=["T02"])
            self.assertIn("预算", str(caught.exception))
            self.assertEqual(
                [event["type"] for event in Ledger(root).verified_events()].count(
                    "drawing.reopened"),
                3,
            )


class ReopenBoundaryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _block(self, tasks: list[dict], modules: list[str] | None = None,
               handover: list[dict] | None = None) -> dict:
        block = {
            "drawing_id": "DRW-0004",
            "revision": 3,
            "tasks": tasks,
            "architecture": {
                "modules": [
                    {"id": module, "path_prefix": f"src/codist/{module}.py"}
                    for module in (modules or ["drawing"])
                ]
            },
        }
        if handover:
            block["handover"] = handover
        return block

    def _findings(self, block: dict, events: list[dict]) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        drawing_checks.check_reopen(block, findings, events, self.root)
        return findings

    def test_reopened_drawing_rejects_a_new_build_task(self) -> None:
        events, _ = closed_fixture(self.root)
        block = self._block([task("T01"), task("T06", kind="build")])
        codes = [item["code"] for item in self._findings(block, events)]
        self.assertIn("E_REOPEN_TASK_KIND", codes)

    def test_reopened_drawing_accepts_repair_and_fix_only_tasks(self) -> None:
        events, _ = closed_fixture(self.root)
        block = self._block([
            task("T01"),
            task("T06", kind="repair"),
            task("T07", kind="fix-only"),
        ])
        self.assertEqual(self._findings(block, events), [])

    def test_reopened_drawing_rejects_changed_accepted_traces(self) -> None:
        events, _ = closed_fixture(self.root)
        events.append(accepted("DRW-0004", "T01"))
        changed = task("T01", traces={"req_refs": ["REQ-39"], "ac_refs": ["AC-93"]})
        codes = [item["code"] for item in self._findings(self._block([changed]), events)]
        self.assertIn("E_REOPEN_ACCEPTED_CHANGED", codes)

    def test_reopened_drawing_rejects_changed_expected_or_done_when(self) -> None:
        events, _ = closed_fixture(self.root)
        events.append(accepted("DRW-0004", "T01"))
        changed_expected = task("T01", expected=[
            {"id": "X-01", "kind": "machine", "run": "C-01", "assert": "换了断言"},
        ])
        codes = [item["code"] for item in self._findings(self._block([changed_expected]), events)]
        self.assertIn("E_REOPEN_ACCEPTED_CHANGED", codes)
        changed_done = task("T01", done_when={"evidence": [], "fail": ["x"]})
        codes = [item["code"] for item in self._findings(self._block([changed_done]), events)]
        self.assertIn("E_REOPEN_ACCEPTED_CHANGED", codes)

    def test_reopened_drawing_rejects_changed_accepted_step_command(self) -> None:
        """换掉执行断言的步骤命令等价于换证据，必须拒。"""
        events, _ = closed_fixture(self.root)
        events.append(accepted("DRW-0004", "T01"))
        changed = task("T01")
        changed["steps"] = [{
            "n": 1, "action": "换证据",
            "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_expect_code",
                    "expect_exit": 0},
        }]
        codes = [item["code"] for item in self._findings(self._block([changed]), events)]
        self.assertIn("E_REOPEN_ACCEPTED_CHANGED", codes)

    def test_reopened_drawing_rejects_deleted_accepted_task(self) -> None:
        events, _ = closed_fixture(self.root)
        events.append(accepted("DRW-0004", "T01"))
        codes = [item["code"] for item in self._findings(self._block([]), events)]
        self.assertIn("E_REOPEN_ACCEPTED_CHANGED", codes)

    def test_reopened_drawing_allows_untouched_accepted_tasks(self) -> None:
        events, _ = closed_fixture(self.root)
        events.append(accepted("DRW-0004", "T01"))
        self.assertEqual(self._findings(self._block([task("T01")]), events), [])

    def test_reopened_drawing_fails_closed_without_the_closed_artifact(self) -> None:
        events = [closed("DRW-0004", 2), reopened("DRW-0004", 2)]
        codes = [item["code"] for item in self._findings(self._block([task("T01")]), events)]
        self.assertIn("E_REOPEN_ACCEPTED_CHANGED", codes)
        self.assertEqual(len(codes), 1, "产物读不到时只报一条，不级联猜任务")

    def test_reopened_drawing_rejects_module_reclaim(self) -> None:
        handover = [{
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }]
        events, _ = closed_fixture(self.root, handover=handover)
        codes = [item["code"] for item in self._findings(self._block([task("T01")]), events)]
        self.assertIn("E_REOPEN_OWNER_RECLAIM", codes)

    def test_reopened_drawing_rejects_self_handover_after_an_outbound_one(self) -> None:
        """同一模块后写的覆盖先写的：最后一条指回本图就是抢回。"""
        outbound = {
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }
        events, _ = closed_fixture(self.root, handover=[outbound])
        reclaim = dict(outbound, to_drawing="DRW-0004", to_task="T06",
                       capability_ref="operator@2026-11-05:reclaim#A3")
        block = self._block([task("T01")], handover=[outbound, reclaim])
        codes = [item["code"] for item in self._findings(block, events)]
        self.assertIn("E_REOPEN_OWNER_RECLAIM", codes)

    def test_reopened_drawing_allows_self_handover_only_with_override(self) -> None:
        outbound = {
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }
        events, _ = closed_fixture(self.root, handover=[outbound])
        events.append(override("DRW-0004", "drawing"))
        reclaim = dict(outbound, to_drawing="DRW-0004", to_task="T06",
                       capability_ref="operator@2026-11-05:reclaim#A3")
        block = self._block([task("T01")], handover=[outbound, reclaim])
        self.assertEqual(self._findings(block, events), [])

    def test_reopened_drawing_allows_keeping_the_outbound_handover(self) -> None:
        """重开只修别的任务、写权仍在外图：模块仍在声明里也不算抢回。"""
        handover = [{
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }]
        events, _ = closed_fixture(self.root, handover=handover)
        block = self._block([task("T01")], handover=handover)
        self.assertEqual(self._findings(block, events), [])

    def test_reopened_drawing_allows_reclaim_with_operator_override(self) -> None:
        handover = [{
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }]
        events, _ = closed_fixture(self.root, handover=handover)
        events.append(override("DRW-0004", "drawing"))
        reclaim = [{
            "module": "drawing", "to_drawing": "DRW-0004", "to_task": "T06",
            "capability_ref": "operator@2026-11-05:reclaim#A3",
        }]
        block = self._block([task("T01")], handover=reclaim)
        self.assertEqual(self._findings(block, events), [])

    def test_reopened_drawing_rejects_a_reclaim_approved_before_the_reopen(self) -> None:
        handover = [{
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }]
        events, _ = closed_fixture(self.root, handover=handover)
        # 把批准放到重开之前：这是上一轮的授权，不能重复使用。
        events.insert(1, override("DRW-0004", "drawing"))
        reclaim = [{
            "module": "drawing", "to_drawing": "DRW-0004", "to_task": "T06",
            "capability_ref": "operator@2026-11-05:reclaim#A3",
        }]
        block = self._block([task("T01")], handover=reclaim)
        codes = [item["code"] for item in self._findings(block, events)]
        self.assertIn("E_REOPEN_OWNER_RECLAIM", codes)

    def test_reopened_drawing_rejects_reclaim_without_ledger_override(self) -> None:
        """图内写 capability_ref 不是批准事实；必须另有 operator.override 事件。"""
        handover = [{
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }]
        events, _ = closed_fixture(self.root, handover=handover)
        reclaim = [{
            "module": "drawing", "to_drawing": "DRW-0004", "to_task": "T06",
            "capability_ref": "operator@2026-11-05:reclaim#A3",
        }]
        block = self._block([task("T01")], handover=reclaim)
        codes = [item["code"] for item in self._findings(block, events)]
        self.assertIn("E_REOPEN_OWNER_RECLAIM", codes)

    def test_reopened_drawing_rejects_made_up_operator_approval(self) -> None:
        handover = [{
            "module": "drawing", "to_drawing": "DRW-0008", "to_task": "T05",
            "capability_ref": "operator@2026-11-02:thaw#REQ-85",
        }]
        events, _ = closed_fixture(self.root, handover=handover)
        reclaim = [{
            "module": "drawing", "to_drawing": "DRW-0004", "to_task": "T06",
            "capability_ref": "operator-NOT-APPROVED",
        }]
        block = self._block([task("T01")], handover=reclaim)
        codes = [item["code"] for item in self._findings(block, events)]
        self.assertIn("E_REOPEN_OWNER_RECLAIM", codes)

    def test_reopened_drawing_fails_closed_when_close_has_no_handover_snapshot(self) -> None:
        """旧 close 事件没有快照、可信正文也找不到 → 不能证明没抢回，fail-closed。"""
        events, _ = closed_fixture(self.root)
        for event in events:
            if event["type"] == "drawing.closed":
                event["payload"].pop("handover", None)
        codes = [item["code"] for item in self._findings(self._block([task("T01")]), events)]
        self.assertIn("E_REOPEN_OWNER_RECLAIM", codes)

    def test_reopen_state_uses_max_seq_for_multiple_closes(self) -> None:
        block = {"drawing_id": "DRW-0004"}
        events = [
            dict(closed("DRW-0004", 4), seq=4),
            dict(reopened("DRW-0004", 3), seq=3),
            dict(closed("DRW-0004", 3), seq=2),
        ]
        state = drawing_checks.reopen_state(block, events)
        self.assertEqual(state.closed_revision, 4)
        self.assertFalse(state.reopened)

    def test_not_reopened_is_a_noop(self) -> None:
        events, _ = closed_fixture(self.root)
        events = [event for event in events if event["type"] != "drawing.reopened"]
        block = self._block([task("T06", kind="build")])
        self.assertEqual(self._findings(block, events), [])

    def test_events_none_is_a_noop(self) -> None:
        findings: list[dict[str, str]] = []
        drawing_checks.check_reopen(self._block([task("T06")]), findings, None, self.root)
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
