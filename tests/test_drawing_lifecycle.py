"""图级收口/重开收据（DRW-0004/T03）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import dispatch, drawing
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

BLOCK = {"drawing_id": "DRW-0004", "revision": 1}


def register(root: Path, block: dict) -> None:
    fixture_append(Ledger(root),
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        {"drawing_id": block["drawing_id"], "revision": block["revision"],
         "drawing_hash": drawing_hash(block), "json_hash": "0" * 64,
         "prd": {"id": "PRD-0001", "rev": 16, "hash": "0" * 64}, "task_ids": []},
    )


class LifecycleTest(unittest.TestCase):
    def test_close_then_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            closed = drawing.close_drawing(BLOCK, root, reason="完成", capability_ref="op@1#x")
            self.assertEqual(closed["type"], "drawing.closed")
            self.assertEqual(closed["payload"]["drawing_id"], "DRW-0004")
            reopened = drawing.reopen_drawing(
                BLOCK, root, reason="补修", capability_ref="op@2#x",
                approved_by="operator", scope=["T03"],
            )
            self.assertEqual(reopened["type"], "drawing.reopened")
            self.assertEqual(reopened["payload"]["scope"], ["T03"])
            types = [e["type"] for e in Ledger(root).verified_events()]
            self.assertEqual(types, ["drawing.validated", "drawing.closed", "drawing.reopened"])

    def test_missing_capability_or_scope_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                drawing.close_drawing(BLOCK, root, reason="x", capability_ref="")
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="x", capability_ref="c",
                                       approved_by="operator", scope=[])

    def test_closed_drawing_rejects_new_revision(self) -> None:
        block = {"drawing_id": "DRW-0004", "revision": 3}
        closed = {"type": "drawing.closed", "payload": {"drawing_id": "DRW-0004"}}
        self.assertTrue(drawing.drawing_closed(block, [closed]))
        replay = {"type": "drawing.validated",
                  "payload": {"drawing_id": "DRW-0004", "revision": 3,
                              "drawing_hash": drawing_hash(block)}}
        self.assertFalse(drawing.drawing_closed(block, [closed, replay]))
        self.assertFalse(drawing.drawing_closed({"drawing_id": "DRW-0004"}, []))


    def test_closed_drawing_rejects_dispatch_before_runner(self) -> None:
        """AC-92：收口后的图再被派工 → 拒，runner 不执行、不写 dispatch.requested。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="完成", capability_ref="op@1#x")
            (root / "worker").mkdir()
            (root / "worker" / "code.json").write_text(
                '{"channels": [{"vendor": "fixture", "model": "fixture", '
                '"effort": "high", "channel": "local"}]}\n', encoding="utf-8")
            spec = dispatch.DispatchSpec(
                dispatch_id="D-1",
                kind="worker",
                target="DRW-0004/T03",
                runner=dispatch.Runner("local", "test", "test"),
                timeout_s=60,
                prompt_path="dispatch/A1-DRW-0004/prompt.md",
                prompt_sha256="0" * 64,
                worker_type="code",
                artifact_kind="code",
                stage="build",
            )
            called: list[int] = []

            def runner(_spec, _root):
                called.append(1)
                return dispatch.RawResult(0, "")

            with self.assertRaises(dispatch.DispatchError) as caught:
                dispatch.once(root, spec=spec, expected_stage="build", runner=runner)
            self.assertIn("E_SCOPE_FROZEN", str(caught.exception))
            self.assertEqual(called, [], "收口后 runner 不得执行")
            types = [event["type"] for event in Ledger(root).verified_events()]
            self.assertNotIn("dispatch.requested", types)


    def test_legacy_accepted_without_drawing_id_allows_close(self) -> None:
        """F-09：旧格式 task.accepted 没有 drawing_id，与进度视图同口径算受理。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = {
                "drawing_id": "DRW-0004",
                "revision": 1,
                "tasks": [{"task_id": "T05", "kind": "integration"}],
            }
            register(root, block)
            Ledger(root).append(
                "task.accepted",
                {"role": "supervisor", "id": "codist.supervisor"},
                {"kind": "task", "id": "T05"},
                {"task_id": "T05"},
            )
            closed = drawing.close_drawing(
                block, root, reason="完成", capability_ref="op@1#x"
            )
            self.assertEqual(closed["payload"]["drawing_id"], "DRW-0004")


if __name__ == "__main__":
    unittest.main()

