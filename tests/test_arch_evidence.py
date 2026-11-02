"""ARCH 证据校验收据（DRW-0008/T02）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import arch_evidence


def codes(findings):
    return [item["code"] for item in findings]


class EvidenceTest(unittest.TestCase):
    def test_existing_path_and_line_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src/x.py").write_text("a\nb\nc\n", encoding="utf-8")
            block = {"current_state": [{"claim": "x", "evidence": [{"path": "src/x.py", "line": 3}]}]}
            self.assertEqual(arch_evidence.check(block, root), [])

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


if __name__ == "__main__":
    unittest.main()
