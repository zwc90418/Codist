"""条款切分收据（DRW-0007/T01）。"""

import unittest

from codist import anchor_claims

TEXT = """## 一

- 必须保留锚点
- 普通说明

| 项 | 值 |
|---|---|
| a | 不得删除 |

正文里必须有一条规范性句子。
"""


class ClaimTest(unittest.TestCase):
    def test_split_is_stable_and_covers_items(self) -> None:
        first = anchor_claims.split(TEXT)
        second = anchor_claims.split(TEXT)
        self.assertEqual(first, second)
        texts = [item["text"] for item in first]
        self.assertIn("必须保留锚点", texts)
        self.assertIn("a | 不得删除", texts)
        self.assertEqual(len({item["id"] for item in first}), len(first))

    def test_fence_is_ignored(self) -> None:
        text = "## x\n\n```\n- 必须不算\n```\n- 必须算\n"
        self.assertEqual([item["text"] for item in anchor_claims.split(text)], ["必须算"])


if __name__ == "__main__":
    unittest.main()
