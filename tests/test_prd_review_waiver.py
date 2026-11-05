"""M4 过渡：adoption 之前注册的 PRD 版本可用匹配占位替代首图评审记录。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision

from tests import design_chain_support as support


def _block(revision: int = 19, digest: str = "a" * 64) -> dict:
    return {
        "schema": "codist/drawing@6",
        "drawing_id": "DRW-0014",
        "revision": 1,
        "prd": {"id": "PRD-0001", "rev": revision, "hash": digest},
    }


def _placeholder(root: Path, revision: int, digest: str) -> None:
    path = root / "reviews" / f"PRD-0001.rev{revision}.placeholder.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema": "codist/placeholder@1",
        "artifact": {"kind": "prd", "id": "PRD-0001", "rev": revision, "hash": digest},
        "reason": "M4 占位（M5 补正式评审）",
        "target_milestone": "M4",
        "prompt": "此处待开发 / 当前为占位 / 需要一次人工评审",
        "created_by": "supervisor",
        "at": support.FIXED_AT,
    }, ensure_ascii=False), encoding="utf-8")


class WaiverTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        support.append_prd(self.root, 19, digest="a" * 64)
        support.append_arch(self.root, support.arch_block(revision=4))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def gate(self, block: dict) -> list[str]:
        findings: list[dict[str, str]] = []
        prd_revision.review_gate(block, findings, self.root)
        return support.codes(findings)

    def test_pre_adoption_placeholder_passes(self) -> None:
        _placeholder(self.root, 19, "a" * 64)
        self.assertNotIn("E_DECISION_MISSING", self.gate(_block()))

    def test_missing_placeholder_still_refused(self) -> None:
        self.assertIn("E_DECISION_MISSING", self.gate(_block()))

    def test_hash_mismatch_is_refused(self) -> None:
        _placeholder(self.root, 19, "b" * 64)
        self.assertIn("E_DECISION_MISSING", self.gate(_block()))

    def test_post_adoption_placeholder_does_not_waive(self) -> None:
        support.append_prd(self.root, 20, digest="b" * 64)
        _placeholder(self.root, 20, "b" * 64)
        self.assertIn(
            "E_DECISION_MISSING", self.gate(_block(revision=20, digest="b" * 64)))


if __name__ == "__main__":
    unittest.main()
