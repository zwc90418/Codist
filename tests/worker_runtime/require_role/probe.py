import unittest


class RequireRoleProbe(unittest.TestCase):
    def test_role_violation_denied(self):
        self.fail('worker_runtime#require_role 尚未实现：越权尚无拒绝入口')
