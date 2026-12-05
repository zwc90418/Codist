"""任务状态 fold 收据（DRW-0004/T01）。"""

from __future__ import annotations

import unittest

from codist.plan_model import task_state


def event(kind: str, task: str, drawing: str | None = None) -> dict:
    payload = {"task_id": task}
    if drawing is not None:
        payload["drawing_id"] = drawing
    return {"type": kind, "payload": payload}


class TaskStateTest(unittest.TestCase):
    def test_pending_to_accepted_replays(self) -> None:
        events = [event("task.activated", "T01"), event("task.completed", "T01"),
                  event("task.accepted", "T01")]
        self.assertEqual(task_state(events, "DRW-0004", "T01"), "accepted")

    def test_drawing_id_disambiguates_same_task(self) -> None:
        events = [event("task.accepted", "T01", "DRW-0004"),
                  event("task.activated", "T01", "DRW-0007")]
        self.assertEqual(task_state(events, "DRW-0004", "T01"), "accepted")
        self.assertEqual(task_state(events, "DRW-0007", "T01"), "active")

    def test_skipped_requires_attribution(self) -> None:
        # T06 判决（「不猜无归属旧记录」）：无归属的旧 task.skipped 不归给任何图纸，
        # 只有带 drawing_id 的暂缓才算 skipped；三条断言分别锁住这三种情形。
        self.assertEqual(task_state([event("task.skipped", "T02")], "DRW-0004", "T02"), "pending")
        self.assertEqual(task_state([event("task.skipped", "T02", "DRW-0004")], "DRW-0004", "T02"), "skipped")
        self.assertEqual(task_state([event("task.skipped", "T02", "DRW-0007")], "DRW-0004", "T02"), "pending")
        self.assertEqual(task_state([], "DRW-0004", "T09"), "pending")


if __name__ == "__main__":
    unittest.main()
