"""ARCH 注册门收据（DRW-0008/T03）。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_register
from codist.ledger_store import Ledger

SAMPLE = {
    "schema": "codist/arch@1",
    "arch_id": "ARCH-0001",
    "revision": 1,
    "title": "样例",
    "components": [{"id": "core"}],
    "layers": [{"id": "domain"}],
    "modules": [{"id": "arch_schema", "component": "core", "layer": "domain"}],
    "drivers": [{"id": "D1"}],
    "adrs": [{"id": "ADR-001"}],
    "current_state": [{"claim": "存在", "evidence": [{"path": "x.py", "line": 1}]}],
}


def write_arch(root: Path, block: dict) -> Path:
    (root / "x.py").write_text("x\n", encoding="utf-8")
    path = root / "ARCH-0001.md"
    path.write_text("# ARCH\n\n```codist-arch\n" + json.dumps(block, ensure_ascii=False) + "\n```\n", encoding="utf-8")
    return path


class RegisterTest(unittest.TestCase):
    def test_register_then_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_arch(root, SAMPLE)
            first = arch_register.register_file(path, root)
            self.assertTrue(first["ok"], first)
            self.assertFalse(first["already"])
            events = [e for e in Ledger(root).verified_events() if e["type"] == "arch.registered"]
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["payload"]["arch_id"], "ARCH-0001")
            second = arch_register.register_file(path, root)
            self.assertTrue(second["already"])
            self.assertEqual(len([e for e in Ledger(root).verified_events()
                                  if e["type"] == "arch.registered"]), 1)

    def test_bad_mapping_is_rejected_without_event(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = dict(SAMPLE)
            block["modules"] = [{"id": "x", "component": "missing", "layer": "domain"}]
            path = write_arch(root, block)
            result = arch_register.register_file(path, root)
            self.assertFalse(result["ok"])
            self.assertEqual([e for e in Ledger(root).verified_events()
                              if e["type"] == "arch.registered"], [])

    def test_missing_evidence_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = dict(SAMPLE)
            block["current_state"] = [{"claim": "无证据", "evidence": []}]
            path = write_arch(root, block)
            result = arch_register.register_file(path, root)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_EVIDENCE_MISSING", [f["code"] for f in result["findings"]])


if __name__ == "__main__":
    unittest.main()
