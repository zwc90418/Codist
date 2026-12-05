import unittest


class ReceiptProbe(unittest.TestCase):
    def test_missing_fields_listed(self):
        self.fail('worker_receipt#check_receipt 尚未实现：缺字段尚无清单')
