"""生命周期 e2e 收据（DRW-0004/T05）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import drawing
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


class LifecycleE2ETest(unittest.TestCase):
    def test_close_freeze_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            closed = drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            self.assertEqual(closed["payload"]["reason"], "收口")
            # 收口后：精确重放放行，新块被冻结（AC-92 的“收口即冻结”分句）。
            self.assertFalse(drawing.drawing_closed(BLOCK, Ledger(root).verified_events()))
            self.assertTrue(
                drawing.drawing_closed(dict(BLOCK, revision=3), Ledger(root).verified_events())
            )
            drawing.reopen_drawing(
                BLOCK, root, reason="repair", capability_ref="op@2#b",
                approved_by="operator", scope=["T02"],
            )
            events = Ledger(root).verified_events()
            self.assertEqual([e["type"] for e in events],
                             ["drawing.validated", "drawing.closed", "drawing.reopened"])
            self.assertEqual(events[2]["payload"]["capability_ref"], "op@2#b")
            self.assertEqual(events[2]["payload"]["scope"], ["T02"])


if __name__ == "__main__":
    unittest.main()
