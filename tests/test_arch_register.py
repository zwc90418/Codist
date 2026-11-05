"""ARCH 注册门收据（DRW-0008/T03；A4 升 ``@2``；M4.2 升 ``@3``）。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_register, arch_schema

PRD_HASH = "f" * 64
SAMPLE = {
    "schema": "codist/arch@3",
    "arch_id": "ARCH-0001",
    "revision": 1,
    "title": "样例",
    "components": [{"id": "core"}],
    "layers": [{"id": "domain", "role": "domain", "definition": "领域规则",
                "depends_on": [], "rejects": ["含 I/O 的模块"]},
               {"id": "cli", "role": "delivery", "definition": "交付入口",
                "depends_on": ["domain"], "rejects": ["领域规则"]}],
    "modules": [{"id": "arch_schema", "component": "core", "layer": "domain"}],
    "drivers": [{"id": "D1"}],
    "adrs": [{"id": "ADR-001"}],
    "technology": [{"point": point, "na": True, "reason": "样例不涉及"}
                   for point in arch_schema.TECH_POINT_IDS],
    "build_buy": [{"need": "样例", "options": ["自造"], "chosen": "自造", "license": "n/a",
                   "maintenance": "n/a", "exit_cost": "n/a", "rejected_reason": "没有可复用项"}],
    "confirmation": {"by": "operator", "at": "2026-11-05T00:00:00+08:00"},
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
    from codist.ledger_store import Ledger
    return [e for e in Ledger(root).verified_events() if e["type"] == "arch.registered"]


class RegisterTest(unittest.TestCase):
    def test_register_then_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            path = write_arch(root, SAMPLE)
            first = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(first["ok"], first)
            self.assertFalse(first["already"])
            events = arch_events(root)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["payload"]["arch_id"], "ARCH-0001")
            self.assertEqual(events[0]["payload"]["prd"], SAMPLE["prd"])
            # @3 起事件带快照与签字摘要（REQ-95/96）。
            self.assertEqual(events[0]["payload"]["schema"], "codist/arch@3")
            self.assertEqual(events[0]["payload"]["confirmation"]["by"], "operator")
            self.assertEqual(events[0]["payload"]["snapshot"]["path"],
                             "arch/ARCH-0001.rev1.md")
            second = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(second["already"])
            self.assertEqual(len(arch_events(root)), 1)

    def test_reregister_does_not_rewrite_the_snapshot(self) -> None:
        """幂等重放不重写快照：只改 confirmation 时内容 hash 相同，但字节变了。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            path = write_arch(root, SAMPLE)
            first = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(first["ok"], first)
            snapshot = root / first["snapshot"]["path"]
            before = snapshot.read_bytes()
            changed = dict(SAMPLE)
            changed["confirmation"] = {"by": "operator", "at": "2026-11-06T00:00:00+08:00"}
            path.write_text("# ARCH\n\n```codist-arch\n"
                            + json.dumps(changed, ensure_ascii=False) + "\n```\n",
                            encoding="utf-8")
            second = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(second["ok"], second)
            self.assertTrue(second["already"])
            self.assertEqual(snapshot.read_bytes(), before, "重放不得覆盖已提交的快照")
            self.assertTrue(arch_register.rebuild_file(root)["ok"])

    def test_same_revision_with_a_different_hash_is_refused(self) -> None:
        """同一 (arch_id, revision) 改内容后不许再注册（快照路径相同，会打坏旧事件）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            path = write_arch(root, SAMPLE)
            first = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(first["ok"], first)
            changed = dict(SAMPLE, title="改过标题的同一版本")
            path.write_text("# ARCH\n\n```codist-arch\n"
                            + json.dumps(changed, ensure_ascii=False) + "\n```\n",
                            encoding="utf-8")
            second = arch_register.register_file(path, root, require_review_record=False)
            self.assertFalse(second["ok"])
            self.assertIn("E_ARCH_REVISION_REWRITTEN",
                          [item["code"] for item in second["findings"]])
            self.assertEqual(len(arch_events(root)), 1)
            self.assertTrue(arch_register.rebuild_file(root)["ok"])

    def test_registration_requires_review_placeholder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            path = write_arch(root, SAMPLE)
            result = arch_register.register_file(path, root)
            self.assertFalse(result["ok"])
            self.assertIn("E_PLACEHOLDER_MISSING", [f["code"] for f in result["findings"]])
            self.assertEqual(arch_events(root), [])

    def test_bad_mapping_is_rejected_without_event(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = dict(SAMPLE)
            block["modules"] = [{"id": "x", "component": "missing", "layer": "domain"}]
            result = arch_register.register_file(
                write_arch(root, block), root, require_review_record=False
            )
            self.assertFalse(result["ok"])
            self.assertEqual(arch_events(root), [])

    def test_missing_evidence_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = dict(SAMPLE)
            block["current_state"] = [{"claim": "无证据", "evidence": []}]
            result = arch_register.register_file(
                write_arch(root, block), root, require_review_record=False
            )
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_EVIDENCE_MISSING", [f["code"] for f in result["findings"]])

    def test_arch1_cannot_be_registered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = {key: value for key, value in SAMPLE.items()
                     if key not in ("prd", "technology", "build_buy", "confirmation")}
            block["schema"] = "codist/arch@1"
            result = arch_register.register_file(
                write_arch(root, block), root, require_review_record=False
            )
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_SCHEMA", [f["code"] for f in result["findings"]])
            self.assertEqual(arch_events(root), [])

    def test_arch2_cannot_be_registered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = {key: value for key, value in SAMPLE.items()
                     if key not in ("technology", "build_buy", "confirmation")}
            block["schema"] = "codist/arch@2"
            result = arch_register.register_file(
                write_arch(root, block), root, require_review_record=False
            )
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_SCHEMA", [f["code"] for f in result["findings"]])

    def test_wrong_prd_hash_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root, prd_hash="e" * 64)
            result = arch_register.register_file(
                write_arch(root, SAMPLE), root, require_review_record=False
            )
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
            result = arch_register.register_file(
                write_arch(root, SAMPLE), root, require_review_record=False
            )
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_PRD_NOT_LATEST", [f["code"] for f in result["findings"]])


if __name__ == "__main__":
    unittest.main()
