"""REQ-91 / AC-110：里程碑确认必须引用已注册、已签字、hash 最新且无 hold 的 ARCH。

三条机器判项各有正反例：ARCH 已注册且生效 / pin 的内容 hash 最新 / 当前无未解除 hold。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_impact, milestones
from codist.canonical import content_hash, prd_hash
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests.registration_support import fixture_append


def codes(findings):
    return support.codes(findings)


class GateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.prd = support.write_prd_doc(self.root)
        self.digest = prd_hash(self.prd)
        self.arch = support.arch_block(revision=1)
        self.arch["prd"] = {"id": "PRD-0001", "rev": 19, "hash": self.digest}
        self.installed = support.append_arch(self.root, self.arch)
        support.append_prd(self.root, 19, digest=self.digest)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def draft(self, **overrides) -> dict:
        block = support.milestones_block(self.installed_ref(), {"hash": self.digest},
                                         **overrides)
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "MILESTONES.draft.md").write_text(
            support.milestones_markdown(block), encoding="utf-8", newline="\n")
        return block

    def installed_ref(self) -> dict:
        return {"id": "ARCH-0001", "rev": 1, "hash": self.installed["digest"]}

    def prepare(self, **overrides) -> dict:
        block = self.draft(**overrides)
        support.write_impact(self.root, level="none", arch_rev=1)
        plan = milestones.plan_document(block)
        support.write_placeholder(self.root, kind="milestones", artifact_id="MILESTONES",
                                  revision=1, digest=content_hash(plan))
        return block

    def test_confirm_passes_and_writes_plan_v2(self) -> None:
        self.prepare()
        self.assertEqual(milestones.main(["confirm", "--root", str(self.root)]), 0)
        plan = json.loads((self.root / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["schema"], "codist/plan-milestones@2")
        self.assertEqual(plan["arch"], self.installed_ref())
        self.assertEqual(plan["scale_hint"]["derived_count"], 2)
        payload = support.events(self.root)[-1]["payload"]
        self.assertEqual(payload["arch"], self.installed_ref())

    def test_missing_arch_block_is_rejected(self) -> None:
        block = support.milestones_block(None, {"hash": self.digest})
        del block["arch"]
        findings = milestones.check(block, self.prd, ["REQ-01", "REQ-02"], registering=True)
        self.assertIn("E_MS_ARCH_MISSING", codes(findings))

    def test_unregistered_arch_is_rejected(self) -> None:
        self.draft(arch={"id": "ARCH-0001", "rev": 7, "hash": "0" * 64})
        buffer = __import__("io").StringIO()
        with __import__("contextlib").redirect_stdout(buffer):
            code = milestones.main(["confirm", "--root", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("E_MS_ARCH_UNKNOWN", buffer.getvalue())

    def test_hash_mismatch_is_rejected(self) -> None:
        self.draft(arch={"id": "ARCH-0001", "rev": 1, "hash": "0" * 64})
        findings = milestones.arch_gate(
            {"arch": {"id": "ARCH-0001", "rev": 1, "hash": "0" * 64},
             "prd": {"id": "PRD-0001", "rev": 19}},
            self.root, support.events(self.root))
        self.assertIn("E_MS_ARCH_HASH", codes(findings))

    def test_stale_arch_is_rejected(self) -> None:
        support.append_arch(self.root, dict(self.arch, revision=2))
        support.write_impact(self.root, level="none", arch_rev=2)
        block = {"arch": self.installed_ref(),
                 "prd": {"id": "PRD-0001", "rev": 19}}
        self.assertIn("E_MS_ARCH_STALE", codes(
            milestones.arch_gate(block, self.root, support.events(self.root))))

    def test_unsigned_arch_is_rejected(self) -> None:
        other = Path(self.tmp.name) / "unsigned"
        other.mkdir()
        support.write_prd_registry(other)
        text = support.arch_markdown(self.arch)
        (other / "arch").mkdir(exist_ok=True)
        (other / "arch" / "ARCH-0001.md").write_text(text, encoding="utf-8")
        from codist.arch_snapshot import write_snapshot
        payload = {
            "schema": "codist/arch@3", "arch_id": "ARCH-0001", "revision": 1,
            "arch_hash": self.installed["digest"], "prd": self.arch["prd"],
            "snapshot": write_snapshot(other, "ARCH-0001", 1, text),
        }
        fixture_append(Ledger(other),
            "arch.registered", {"role": "validator", "id": "codist.arch"},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1}, payload)
        findings = milestones.arch_gate(
            {"arch": self.installed_ref(), "prd": {"id": "PRD-0001", "rev": 19}},
            other, support.events(other))
        self.assertIn("E_ARCH_CONFIRMATION_MISSING", codes(findings))

    def test_supervisor_signature_without_source_is_rejected(self) -> None:
        other = Path(self.tmp.name) / "source"
        other.mkdir()
        text = support.arch_markdown(self.arch)
        (other / "arch").mkdir(exist_ok=True)
        (other / "arch" / "ARCH-0001.md").write_text(text, encoding="utf-8")
        from codist.arch_snapshot import write_snapshot
        payload = {
            "schema": "codist/arch@3", "arch_id": "ARCH-0001", "revision": 1,
            "arch_hash": self.installed["digest"], "prd": self.arch["prd"],
            "snapshot": write_snapshot(other, "ARCH-0001", 1, text),
            "confirmation": {"by": "supervisor", "at": support.FIXED_AT},
        }
        fixture_append(Ledger(other),
            "arch.registered", {"role": "validator", "id": "codist.arch"},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1}, payload)
        findings = milestones.arch_gate(
            {"arch": self.installed_ref(), "prd": {"id": "PRD-0001", "rev": 19}},
            other, support.events(other))
        self.assertIn("E_ARCH_CONFIRMATION_SOURCE", codes(findings))

    def test_unresolved_hold_blocks_confirmation(self) -> None:
        self.prepare()
        support.write_impact(self.root, level="major", arch_rev=1, revision=2)
        self.assertEqual(milestones.main(["confirm", "--root", str(self.root)]), 2)
        findings = milestones.arch_gate(
            self.draft(), self.root, support.events(self.root))
        self.assertIn("E_MS_ARCH_HOLD", codes(findings))
        self.assertFalse((self.root / "docs" / "plan.milestones.json").exists())

    def test_arch1_draft_can_be_checked_but_not_confirmed(self) -> None:
        block = support.milestones_block(self.installed_ref(), {"hash": self.digest})
        block["schema"] = "codist/milestones@1"
        block.pop("arch")
        block.pop("scale_hint")
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "MILESTONES.draft.md").write_text(
            support.milestones_markdown(block), encoding="utf-8", newline="\n")
        self.assertEqual(milestones.main(["check", "--root", str(self.root)]), 0)
        self.assertEqual(milestones.main(["confirm", "--root", str(self.root)]), 2)

    def test_plan_v1_is_read_only_compatible(self) -> None:
        self.assertEqual(milestones.PLAN_LEGACY_SCHEMAS, {"codist/plan-milestones@1"})
        plan = milestones.plan_document(self.prepare())
        self.assertEqual(plan["schema"], milestones.PLAN_SCHEMA)


class GateMutationTest(unittest.TestCase):
    def test_removing_the_hold_check_removes_the_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = support.write_prd_doc(root)
            digest = prd_hash(prd)
            arch = dict(support.arch_block(revision=1),
                        prd={"id": "PRD-0001", "rev": 19, "hash": digest})
            installed = support.append_arch(root, arch)
            support.append_prd(root, 19, digest=digest)
            support.write_impact(root, level="major", arch_rev=1)
            block = {"arch": {"id": "ARCH-0001", "rev": 1, "hash": installed["digest"]},
                     "prd": {"id": "PRD-0001", "rev": 19}}
            self.assertIn("E_MS_ARCH_HOLD",
                          codes(milestones.arch_gate(block, root, support.events(root))))
            with mock.patch.object(arch_impact, "check_hold",
                                   lambda *_a, **_k: []):
                self.assertNotIn("E_MS_ARCH_HOLD",
                                 codes(milestones.arch_gate(block, root,
                                                            support.events(root))))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
