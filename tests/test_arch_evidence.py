"""ARCH 证据校验收据（DRW-0008/T02）。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_evidence

PRD_HASH = "f" * 64


def codes(findings):
    return [item["code"] for item in findings]


def pin_block(prd_hash: str = PRD_HASH) -> dict:
    return {"schema": "codist/arch@3", "current_state": [],
            "prd": {"id": "PRD-0001", "rev": 17, "hash": prd_hash}}


def write_prd_registry(root: Path, prd_hash: str = PRD_HASH) -> None:
    (root / "prd").mkdir(exist_ok=True)
    (root / "prd/REGISTRY.json").write_text(json.dumps({
        "schema": "codist/prd-registry@1",
        "entries": [{"prd_id": "PRD-0001", "revision": 17, "prd_hash": prd_hash}],
    }), encoding="utf-8")


class EvidenceTest(unittest.TestCase):
    def test_existing_path_and_line_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src/x.py").write_text("a\nb\nc\n", encoding="utf-8")
            block = {"current_state": [{"claim": "x", "evidence": [{"path": "src/x.py", "line": 3}]}]}
            self.assertEqual(arch_evidence.check(block, root), [])

    def test_evidence_requires_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x.py").write_text("a\n", encoding="utf-8")
            block = {"current_state": [{"claim": "x", "evidence": [{"path": "x.py"}]}]}
            self.assertIn("E_ARCH_EVIDENCE", codes(arch_evidence.check(block, root)))

    def test_missing_evidence_and_fake_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = {"current_state": [
                {"claim": "no evidence", "evidence": []},
                {"claim": "fake", "evidence": [{"path": "nope.py", "line": 1}]},
            ]}
            found = codes(arch_evidence.check(block, root))
            self.assertIn("E_ARCH_EVIDENCE_MISSING", found)
            self.assertIn("E_ARCH_EVIDENCE_UNKNOWN", found)

    def test_line_out_of_range(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x.py").write_text("a\n", encoding="utf-8")
            block = {"current_state": [{"claim": "x", "evidence": [{"path": "x.py", "line": 9}]}]}
            self.assertIn("E_ARCH_EVIDENCE_LINE", codes(arch_evidence.check(block, root)))

    def test_prd_pin_matches_registry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            self.assertEqual(arch_evidence.check(pin_block(), root), [])

    def test_prd_pin_hash_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root, prd_hash="e" * 64)
            self.assertIn("E_ARCH_PRD_HASH", codes(arch_evidence.check(pin_block(), root)))

    def test_prd_pin_missing_registry_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIn("E_ARCH_PRD_UNKNOWN", codes(arch_evidence.check(pin_block(), root)))

    def test_prd_pin_bad_registry_is_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prd").mkdir()
            (root / "prd/REGISTRY.json").write_text("{not json", encoding="utf-8")
            self.assertIn("E_ARCH_PRD_REGISTRY", codes(arch_evidence.check(pin_block(), root)))

    def test_arch1_read_block_skips_prd_pin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            block = {"schema": "codist/arch@1", "current_state": []}
            self.assertEqual(arch_evidence.check(block, Path(tmp)), [])

    def test_arch2_read_block_skips_prd_pin(self) -> None:
        # ``@2`` 是只读兼容版本：历史块不再被要求复核 prd pin（只读不判红）。
        with tempfile.TemporaryDirectory() as tmp:
            block = {"schema": "codist/arch@2", "current_state": []}
            self.assertEqual(arch_evidence.check(block, Path(tmp)), [])


if __name__ == "__main__":
    unittest.main()
