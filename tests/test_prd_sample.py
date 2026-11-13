"""样例 PRD-0001 的黄金向量：文档、哈希、两阶段校验必须对得上。

样例来自 ``docs/PRD.draft.md`` §4.2。测试直接解析文档而不是复制一份，
这样"文档里的样例"和"校验器认的样例"不会各说各话。
"""

from __future__ import annotations

import unittest

from codist import prd
from codist.canonical import canonical_bytes, prd_digest, prd_hash

from tests.support import PRD_DOC, sample_block

DIGEST = "defa5886f9f9989dccf7fa0e189607eb1173da21e7d38ee465b6e00ef0ee6d19"
PRD_HASH = "2d6c17991b62cc8888d824d3437425b046222b0f1fa02247016dd72c14bbfa06"


class SampleVectorTest(unittest.TestCase):
    def test_document_has_one_machine_block(self) -> None:
        text = PRD_DOC.read_text(encoding="utf-8")
        block, findings = prd.parse_document(text)
        self.assertEqual(findings, [])
        self.assertIsInstance(block, dict)

    def test_digest_matches_document(self) -> None:
        block = sample_block(compliant=False)
        self.assertEqual(
            prd_digest(block["requirements"], block["acceptance"]),
            block["confirmation"]["digest"],
        )
        self.assertEqual(block["confirmation"]["digest"], DIGEST)

    def test_prd_hash_matches_document(self) -> None:
        self.assertEqual(prd_hash(sample_block(compliant=False)), PRD_HASH)

    def test_full_check_passes(self) -> None:
        self.assertEqual(prd.validate_machine(sample_block(), stage="full"), [])

    def test_list_check_passes(self) -> None:
        self.assertEqual(prd.validate_machine(sample_block(), stage="list"), [])

    def test_confirmation_is_not_in_prd_hash(self) -> None:
        block = sample_block()
        before = prd_hash(block)
        block["confirmation"]["by"] = "supervisor"
        block["confirmation"]["digest"] = "0" * 64
        self.assertEqual(prd_hash(block), before)

    def test_digest_ignores_out_of_scope(self) -> None:
        block = sample_block()
        before = prd_digest(block["requirements"], block["acceptance"])
        block["out_of_scope"] = [{"item": "别的事", "reason": "不属于本切片"}]
        self.assertEqual(prd_digest(block["requirements"], block["acceptance"]), before)

    def test_canonical_ignores_key_order(self) -> None:
        self.assertEqual(canonical_bytes({"b": 1, "a": [2, 3]}), canonical_bytes({"a": [2, 3], "b": 1}))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
