"""REQ-96 / AC-116：内容快照与离线重建（缺快照/哈希不符即拒，不猜）。

``arch register`` 先把**完整正文**写成 ``arch/<id>.rev<n>.md``，事件里带
``snapshot{path,sha256}``；``arch rebuild`` 只凭事件 + 快照重建 ``arch/REGISTRY.json``。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_register, arch_snapshot

from tests import design_chain_support as support


def codes(findings):
    return support.codes(findings)


class SnapshotTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        support.write_prd_registry(self.root)
        support.write_clock_sources(self.root)
        self.block = support.arch_block()
        self.text = support.arch_markdown(self.block)
        self.path = self.root / "ARCH-0001.md"
        self.path.write_text(self.text, encoding="utf-8", newline="\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def register(self) -> dict:
        result = arch_register.register_file(
            self.path, self.root, require_review_record=False)
        self.assertTrue(result["ok"], result)
        return result

    def test_register_writes_the_full_body_snapshot(self) -> None:
        result = self.register()
        snapshot = result["snapshot"]
        self.assertEqual(snapshot["path"], "arch/ARCH-0001.rev1.md")
        on_disk = (self.root / snapshot["path"]).read_text(encoding="utf-8")
        self.assertEqual(on_disk, self.text)
        payload = support.events(self.root)[-1]["payload"]
        self.assertEqual(payload["snapshot"], snapshot)
        self.assertEqual(arch_snapshot.digest_text(on_disk), snapshot["sha256"])

    def test_rebuild_from_events_and_snapshot(self) -> None:
        result = self.register()
        projection = arch_register.rebuild_file(self.root)
        self.assertTrue(projection["ok"], projection)
        registry = json.loads((self.root / "arch" / "REGISTRY.json").read_text(encoding="utf-8"))
        self.assertEqual(registry["schema"], arch_snapshot.REGISTRY_SCHEMA)
        self.assertEqual(registry["archs"][0]["arch_hash"], result["arch_hash"])
        self.assertEqual(registry["archs"][0]["snapshot"], result["snapshot"])
        self.assertFalse(registry["archs"][0]["legacy"])

    def test_missing_snapshot_refuses_to_rebuild(self) -> None:
        result = self.register()
        (self.root / "arch" / "REGISTRY.json").unlink(missing_ok=True)
        (self.root / result["snapshot"]["path"]).unlink()
        projection = arch_register.rebuild_file(self.root)
        self.assertFalse(projection["ok"])
        self.assertIn("E_ARCH_SNAPSHOT_MISSING", codes(projection["findings"]))
        self.assertFalse((self.root / "arch" / "REGISTRY.json").exists(), "拒绝不得写投影")

    def test_tampered_snapshot_refuses_to_rebuild(self) -> None:
        result = self.register()
        target = self.root / result["snapshot"]["path"]
        target.write_text(self.text.replace("夹具架构", "被改过的标题"), encoding="utf-8")
        projection = arch_register.rebuild_file(self.root)
        self.assertFalse(projection["ok"])
        self.assertIn("E_ARCH_SNAPSHOT_HASH", codes(projection["findings"]))

    def test_snapshot_must_be_the_registered_content(self) -> None:
        """字节一致但内容 hash 对不上：同样是篡改（不是只比 sha256）。"""
        result = self.register()
        event = support.events(self.root)[-1]
        self.assertEqual(event["payload"]["arch_hash"], result["arch_hash"])
        other = support.arch_markdown(support.arch_block(title="另一份内容"))
        (self.root / "arch" / "ARCH-0001.md").write_text(other, encoding="utf-8")
        snapshot = dict(result["snapshot"], sha256=arch_snapshot.digest_text(other))
        (self.root / snapshot["path"]).write_text(other, encoding="utf-8")
        _, findings = arch_snapshot.registry_document(
            self.root,
            [{"type": "arch.registered", "seq": 1,
              "payload": dict(event["payload"], snapshot=snapshot)}],
        )
        self.assertIn("E_ARCH_SNAPSHOT_HASH", codes(findings))

    def test_at3_event_without_snapshot_is_refused(self) -> None:
        """``schema=@3`` 却没有 snapshot：不是 legacy，是残缺事件（不许当历史放过）。"""
        support.write_prd_registry(self.root)
        payload = {
            "schema": "codist/arch@3",
            "arch_id": "ARCH-0001",
            "revision": 4,
            "arch_hash": "a" * 64,
            "prd": {"id": "PRD-0001", "rev": 19, "hash": "f" * 64},
        }
        projection = arch_snapshot.rebuild(
            self.root, [{"type": "arch.registered", "seq": 1, "payload": payload}])
        self.assertFalse(projection["ok"])
        self.assertIn("E_ARCH_SNAPSHOT_MISSING", codes(projection["findings"]))
        with self.assertRaises(Exception):
            from codist.ledger_core import validate_payload
            validate_payload("arch.registered", payload)

    def test_empty_legacy_body_is_refused(self) -> None:
        """物化正文存在但是空文件：不能因为"没有内容"就跳过核验。"""
        support.append_legacy_arch(self.root, support.arch_block(schema="codist/arch@2"))
        body = self.root / "arch" / "ARCH-0001.rev1.md"
        body.parent.mkdir(parents=True, exist_ok=True)
        body.write_text("", encoding="utf-8")
        projection = arch_register.rebuild_file(self.root)
        self.assertFalse(projection["ok"])
        self.assertIn("E_ARCH_SNAPSHOT_HASH", codes(projection["findings"]))

    def test_tampered_legacy_body_is_refused(self) -> None:
        """物化的历史正文（事件里没有 snapshot 字段）被改过：rebuild 必须拒。"""
        legacy = support.arch_block(schema="codist/arch@2")
        support.append_legacy_arch(self.root, legacy)
        body = self.root / "arch" / "ARCH-0001.rev1.md"
        body.parent.mkdir(parents=True, exist_ok=True)
        body.write_text(support.arch_markdown(
            support.arch_block(schema="codist/arch@2", title="被改过")), encoding="utf-8")
        projection = arch_register.rebuild_file(self.root)
        self.assertFalse(projection["ok"])
        self.assertIn("E_ARCH_SNAPSHOT_HASH", codes(projection["findings"]))

    def test_legacy_events_without_snapshot_are_tolerated(self) -> None:
        support.append_legacy_arch(self.root, support.arch_block(schema="codist/arch@2"))
        projection = arch_register.rebuild_file(self.root)
        self.assertTrue(projection["ok"], projection)
        self.assertTrue(projection["registry"]["archs"][0]["legacy"])
        self.assertIsNone(projection["registry"]["archs"][0]["snapshot"])

    def test_orphan_snapshots_are_reported_not_deleted(self) -> None:
        self.register()
        orphan = self.root / "arch" / "ARCH-0001.rev9.md"
        orphan.write_text(self.text, encoding="utf-8")
        projection = arch_register.rebuild_file(self.root)
        self.assertTrue(projection["ok"], projection)
        self.assertEqual(projection["registry"]["orphans"], ["ARCH-0001.rev9.md"])
        self.assertTrue(orphan.exists(), "重建不得删除快照")

    def test_dry_run_does_not_write(self) -> None:
        self.register()
        (self.root / "arch" / "REGISTRY.json").unlink(missing_ok=True)
        projection = arch_register.rebuild_file(self.root, dry_run=True)
        self.assertTrue(projection["ok"])
        self.assertFalse(projection["written"])
        self.assertFalse((self.root / "arch" / "REGISTRY.json").exists())

    def test_body_for_falls_back_to_the_current_body(self) -> None:
        path = self.root / "arch" / "ARCH-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.text, encoding="utf-8")
        self.assertEqual(arch_snapshot.body_for(self.root, "ARCH-0001", 1), self.text)
        self.assertIsNone(arch_snapshot.body_for(self.root, "ARCH-0001", 2))


class SnapshotMutationTest(unittest.TestCase):
    def test_removing_the_verifier_removes_the_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.write_prd_registry(root)
            support.write_clock_sources(root)
            path = root / "ARCH-0001.md"
            path.write_text(support.arch_markdown(support.arch_block()), encoding="utf-8")
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(result["ok"], result)
            (root / result["snapshot"]["path"]).unlink()
            self.assertIn("E_ARCH_SNAPSHOT_MISSING",
                          codes(arch_register.rebuild_file(root)["findings"]))
            with mock.patch.object(arch_snapshot, "verify_payload", lambda _root, _payload: []):
                projection = arch_register.rebuild_file(root)
            self.assertTrue(projection["ok"])
            self.assertNotIn("E_ARCH_SNAPSHOT_MISSING", codes(projection["findings"]))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
