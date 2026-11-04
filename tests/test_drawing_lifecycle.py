"""图级收口/重开收据（DRW-0004/T03）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import drawing
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger

BLOCK = {"drawing_id": "DRW-0004", "revision": 1}


def register(root: Path, block: dict) -> None:
    Ledger(root).append(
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


if __name__ == "__main__":
    unittest.main()
