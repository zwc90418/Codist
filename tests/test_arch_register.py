"""ARCH 注册门收据（DRW-0008/T03；A4 升 ``@2``）。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_register
from codist.ledger_store import Ledger

PRD_HASH = "f" * 64
SAMPLE = {
    "schema": "codist/arch@2",
    "arch_id": "ARCH-0001",
    "revision": 1,
    "title": "样例",
    "components": [{"id": "core"}],
    "layers": [{"id": "domain"}],
    "modules": [{"id": "arch_schema", "component": "core", "layer": "domain"}],
    "drivers": [{"id": "D1"}],
    "adrs": [{"id": "ADR-001"}],
    "prd": {"id": "PRD-0001", "rev": 17, "hash": PRD_HASH},
    "current_state": [{"claim": "存在", "evidence": [{"path": "x.py", "line": 1}]}],
}


def write_prd_registry(root: Path, rev: int = 17, prd_hash: str = PRD_HASH) -> None:
    (root / "prd").mkdir(exist_ok=True)
    (root / "prd/REGISTRY.json").write_text(json.dumps({
        "schema": "codist/prd-registry@1",
        "entries": [{"prd_id": "PRD-0001", "revision": rev, "prd_hash": prd_hash}],
    }, ensure_ascii=False), encoding="utf-8")


def write_arch(root: Path, block: dict) -> Path:
    (root / "x.py").write_text("x\n", encoding="utf-8")
    path = root / "ARCH-0001.md"
    path.write_text("# ARCH\n\n```codist-arch\n" + json.dumps(block, ensure_ascii=False) + "\n```\n",
                    encoding="utf-8")
    return path


def arch_events(root: Path) -> list[dict]:
    return [e for e in Ledger(root).verified_events() if e["type"] == "arch.registered"]


class RegisterTest(unittest.TestCase):
    def test_register_then_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            path = write_arch(root, SAMPLE)
            first = arch_register.register_file(path, root)
            self.assertTrue(first["ok"], first)
            self.assertFalse(first["already"])
            events = arch_events(root)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["payload"]["arch_id"], "ARCH-0001")
            self.assertEqual(events[0]["payload"]["prd"], SAMPLE["prd"])
            second = arch_register.register_file(path, root)
            self.assertTrue(second["already"])
            self.assertEqual(len(arch_events(root)), 1)

    def test_bad_mapping_is_rejected_without_event(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = dict(SAMPLE)
            block["modules"] = [{"id": "x", "component": "missing", "layer": "domain"}]
            result = arch_register.register_file(write_arch(root, block), root)
            self.assertFalse(result["ok"])
            self.assertEqual(arch_events(root), [])

    def test_missing_evidence_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = dict(SAMPLE)
            block["current_state"] = [{"claim": "无证据", "evidence": []}]
            result = arch_register.register_file(write_arch(root, block), root)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_EVIDENCE_MISSING", [f["code"] for f in result["findings"]])

    def test_arch1_cannot_be_registered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = {key: value for key, value in SAMPLE.items() if key != "prd"}
            block["schema"] = "codist/arch@1"
            result = arch_register.register_file(write_arch(root, block), root)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_SCHEMA", [f["code"] for f in result["findings"]])
            self.assertEqual(arch_events(root), [])

    def test_wrong_prd_hash_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root, prd_hash="e" * 64)
            result = arch_register.register_file(write_arch(root, SAMPLE), root)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_PRD_HASH", [f["code"] for f in result["findings"]])
            self.assertEqual(arch_events(root), [])

    def test_stale_prd_pin_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            (root / "prd/REGISTRY.json").write_text(json.dumps({
                "schema": "codist/prd-registry@1",
                "entries": [
                    {"prd_id": "PRD-0001", "revision": 17, "prd_hash": PRD_HASH},
                    {"prd_id": "PRD-0001", "revision": 18, "prd_hash": "d" * 64},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            result = arch_register.register_file(write_arch(root, SAMPLE), root)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_PRD_NOT_LATEST", [f["code"] for f in result["findings"]])


if __name__ == "__main__":
    unittest.main()
