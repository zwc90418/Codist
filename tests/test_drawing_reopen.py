"""重开收据（AC-93 / REQ-74 / REQ-39 的预算分句）。

四组判定：只能在已收口的图上重开；重开事件必须带 reason / capability_ref / scope；
重开次数计入预算（默认 3，第 4 次拒）；收口后的新块被冻结，只有**精确重放**放行。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import drawing
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger

BLOCK = {"drawing_id": "DRW-0004", "revision": 2}


def register(root: Path, block: dict, digest: str = "0" * 64) -> None:
    Ledger(root).append(
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        {"drawing_id": block["drawing_id"], "revision": block["revision"],
         "drawing_hash": digest, "json_hash": "0" * 64,
         "prd": {"id": "PRD-0001", "rev": 16, "hash": "0" * 64}, "task_ids": []},
    )


class ReopenTest(unittest.TestCase):
    def test_reopen_requires_closed_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                drawing.reopen_drawing({"drawing_id": "DRW-9999", "revision": 1}, Path(tmp),
                                       reason="x", capability_ref="c", scope=["T01"])

    def test_close_only_accepts_a_registered_revision(self) -> None:
        """未注册的 `(drawing_id, revision)` 不能收口（AC-92 的收口前置）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            with self.assertRaises(ValueError) as caught:
                drawing.close_drawing(dict(BLOCK, revision=9), root,
                                      reason="收口", capability_ref="op@1#a")
            self.assertIn("已注册", str(caught.exception))
            self.assertEqual(
                [event["type"] for event in Ledger(root).verified_events()],
                ["drawing.validated"],
            )

    def test_reopen_event_records_reason_capability_and_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            event = drawing.reopen_drawing(
                BLOCK, root, reason="repair 范围只到 T02",
                capability_ref="op@2#b", scope=["T02"],
            )
            self.assertEqual(event["type"], "drawing.reopened")
            payload = event["payload"]
            self.assertEqual(payload["capability_ref"], "op@2#b")
            self.assertIn("repair", payload["reason"])
            self.assertEqual(payload["scope"], ["T02"])

    def test_reopen_without_reason_or_capability_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="  ", capability_ref="op@2#b",
                                       scope=["T02"])
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="repair", capability_ref=" ",
                                       scope=["T02"])
            with self.assertRaises(ValueError):
                drawing.reopen_drawing(BLOCK, root, reason="repair", capability_ref="op@2#b",
                                       scope=[])

    def test_reopen_budget_is_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            register(root, BLOCK)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            for index in range(3):
                drawing.reopen_drawing(
                    BLOCK, root, reason=f"repair {index}",
                    capability_ref=f"op@2#r{index}", scope=["T02"],
                )
            with self.assertRaises(ValueError) as caught:
                drawing.reopen_drawing(BLOCK, root, reason="repair 3",
                                       capability_ref="op@3#r3", scope=["T02"])
            self.assertIn("预算", str(caught.exception))

    def test_closed_drawing_freezes_a_new_block_but_allows_exact_replay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            digest = drawing_hash(BLOCK)
            register(root, BLOCK, digest=digest)
            drawing.close_drawing(BLOCK, root, reason="收口", capability_ref="op@1#a")
            events = Ledger(root).verified_events()
            self.assertFalse(drawing.drawing_closed(BLOCK, events), "精确重放不算再改")
            changed = dict(BLOCK, revision=3)
            self.assertTrue(drawing.drawing_closed(changed, events), "收口后新块必须被冻结")


if __name__ == "__main__":
    unittest.main()
