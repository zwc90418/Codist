"""ARCH 真值与提交顺序收据（DRW-0010/T01）。"""

from __future__ import annotations

import unittest

from codist import arch_truth


class TruthTest(unittest.TestCase):
    def test_commit_order_is_snapshot_event_index(self) -> None:
        order: list[str] = []
        result = arch_truth.commit(
            lambda: order.append("snapshot") or {"snapshot": "s"},
            lambda: order.append("event") or {"payload": {"arch_hash": "h1"}},
            lambda event: order.append("index"),
        )
        self.assertEqual(order, ["snapshot", "event", "index"])
        self.assertEqual(result["event"]["payload"]["arch_hash"], "h1")

    def test_rebuild_keeps_referenced_and_reports_orphans(self) -> None:
        events = [{"payload": {"arch_hash": "h1"}}]
        snapshots = {"h1": {"body": 1}, "h2": {"body": 2}}
        result = arch_truth.rebuild(events, snapshots)
        self.assertIn("h1", result["kept"])
        self.assertNotIn("h2", result["kept"])
        self.assertEqual(result["orphans"], ["h2"])
        self.assertEqual(result["index"]["h1"], events[0])


if __name__ == "__main__":
    unittest.main()
