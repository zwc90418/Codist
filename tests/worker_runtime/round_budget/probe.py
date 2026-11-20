import unittest


class RoundBudgetProbe(unittest.TestCase):
    def test_ended_without_started_rejected(self):
        self.fail('worker_runtime#round_budget 尚未实现：缺 started 的 ended 尚无拒绝入口')
