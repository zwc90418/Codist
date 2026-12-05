"""重复需求收据（DRW-0007/T04）。"""

import unittest

from codist import prd_duplicates


def req(req_id, statement):
    return {"req_id": req_id, "statement": statement}


class DuplicateTest(unittest.TestCase):
    def test_structural_duplicate(self) -> None:
        found = prd_duplicates.structural([req("REQ-1", "必须保留锚点。"), req("REQ-2", "必须 保留锚点")])
        self.assertEqual([item["code"] for item in found], ["E_REQ_DUPLICATE"])

    def test_near_duplicate_is_warning(self) -> None:
        found = prd_duplicates.near([req("REQ-1", "必须保留锚点并给出判定"), req("REQ-2", "必须保留锚点并给出判断")])
        self.assertEqual([item["code"] for item in found], ["E_REQ_NEAR_DUPLICATE"])
        self.assertEqual(found[0]["severity"], "warn")


if __name__ == "__main__":
    unittest.main()
