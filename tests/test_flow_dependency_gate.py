"""AC-11 的机器夹具：上游停在 completed 时下游保持 pending，且不产生 blocked。

流程模型没有“依赖失败”这一档：依赖未清账只是等待，不进失败四档，也不写
``task.blocked``。真实账本断言由后续 dispatch fold 覆盖；这里先锁纯判定。
"""

from __future__ import annotations

import unittest

from codist import flow_model as fm


def settle(task_id: str, tasks: dict[str, dict], statuses: dict[str, str]) -> str:
    """按依赖门决定一个任务当前能到哪：ready 才可激活，否则保持 pending。"""
    upstream = tasks[task_id]["depends_on"]
    return fm.dependency_gate(statuses[dep] for dep in upstream)


class DependencyGateFixtureTest(unittest.TestCase):
    def test_upstream_completed_keeps_downstream_pending(self) -> None:
        tasks = {
            "A": {"depends_on": []},
            "B": {"depends_on": ["A"]},
        }
        statuses = {"A": "completed", "B": "pending"}
        self.assertEqual(settle("B", tasks, statuses), "pending")
        self.assertEqual(statuses["B"], "pending")
        self.assertNotIn("blocked", statuses.values())

    def test_upstream_accepted_opens_downstream(self) -> None:
        tasks = {
            "A": {"depends_on": []},
            "B": {"depends_on": ["A"]},
        }
        statuses = {"A": "accepted", "B": "pending"}
        self.assertEqual(settle("B", tasks, statuses), "ready")

    def test_skipped_upstream_does_not_open_the_gate(self) -> None:
        self.assertEqual(fm.dependency_gate(("skipped",)), "pending")

    def test_blocked_upstream_does_not_open_the_gate(self) -> None:
        self.assertEqual(fm.dependency_gate(("blocked",)), "pending")

    def test_dependency_wait_is_never_a_blocked_state(self) -> None:
        for status in fm.STATES:
            with self.subTest(status=status):
                self.assertNotEqual(fm.dependency_gate((status,)), "blocked")
        self.assertNotIn("blocked", {fm.dependency_gate(()), fm.dependency_gate(("completed",))})

    def test_unknown_dependency_status_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            fm.dependency_gate(("missing",))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
