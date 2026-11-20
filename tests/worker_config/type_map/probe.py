import unittest


class TypeMapProbe(unittest.TestCase):
    def test_unknown_type_rejected(self):
        self.fail('worker_config#type_map 尚未实现：未知 worker_type 尚无拒绝入口')
