"""REQ-97 / AC-118：确定性 diff、候选集、人只能加宽、证据篡改即拒。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_impact

from tests import design_chain_support as support


def codes(findings):
    return support.codes(findings)


def base_block() -> dict:
    return support.arch_block(revision=3)


def head_block() -> dict:
    block = support.arch_block(revision=4)
    block["components"] = block["components"] + [{"id": "gates"}]
    block["modules"] = block["modules"] + [
        {"id": "arch_impact", "component": "gates", "layer": "service"},
        {"id": "arch_snapshot", "component": "gates", "layer": "io"},
    ]
    block["technology"][0] = {"point": "language_runtime", "decision": "Python 3.12",
                              "reason": "只用标准库"}
    return block


class DiffTest(unittest.TestCase):
    def test_diff_is_deterministic(self) -> None:
        first = arch_impact.diff_blocks(base_block(), head_block())
        second = arch_impact.diff_blocks(base_block(), head_block())
        self.assertEqual(first, second)
        self.assertEqual(arch_impact.diff_digest(first), arch_impact.diff_digest(second))

    def test_added_modules_and_components_are_candidates(self) -> None:
        diff = arch_impact.diff_blocks(base_block(), head_block())
        self.assertEqual(diff["components"]["added"], ["gates"])
        self.assertEqual(diff["modules"]["added"], ["arch_impact", "arch_snapshot"])
        self.assertIn("technology", diff["flags"])
        self.assertIn("modules", diff["flags"])
        candidates = arch_impact.candidate_set(diff)
        self.assertEqual(candidates["modules"], {"arch_impact", "arch_snapshot"})
        self.assertEqual(candidates["components"], {"gates"})

    def test_removed_and_relayered_modules_are_candidates(self) -> None:
        head = support.arch_block(revision=4)
        head["modules"] = [
            module for module in head["modules"] if module["id"] != "review_placeholder"
        ]
        for module in head["modules"]:
            if module["id"] == "core_rule":
                module["component"] = "review"
        diff = arch_impact.diff_blocks(support.arch_block(revision=3), head)
        self.assertEqual(diff["modules"]["removed"], ["review_placeholder"])
        self.assertEqual(diff["modules"]["relayered"][0]["id"], "core_rule")
        self.assertEqual(diff["modules"]["relayered"][0]["from"]["component"], "core")
        candidates = arch_impact.candidate_set(diff)
        self.assertEqual(candidates["modules"], {"review_placeholder", "core_rule"})

    def test_affected_drawings_are_computed_from_registered_modules(self) -> None:
        head = support.arch_block(revision=4)
        head["modules"] = [{"id": "core_rule", "component": "core", "layer": "domain"}]
        diff = arch_impact.diff_blocks(
            support.arch_block(revision=3), head,
            drawings={"DRW-0001": ["core_rule"], "DRW-0002": ["review_placeholder"]},
        )
        self.assertEqual(diff["drawings"]["affected"], ["DRW-0002"])

    def test_identical_blocks_produce_an_empty_diff(self) -> None:
        diff = arch_impact.diff_blocks(base_block(), base_block())
        self.assertEqual(diff["modules"]["added"], [])
        self.assertEqual(diff["flags"], [])
        self.assertEqual(arch_impact.candidate_set(diff)["modules"], set())


class AffectedTest(unittest.TestCase):
    def record(self, **overrides):
        diff = arch_impact.diff_blocks(base_block(), head_block())
        record = arch_impact.make_record(
            value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
            level="minor",
            affected={"components": ["gates"], "modules": ["arch_impact", "arch_snapshot"],
                      "milestones": ["M4"], "drawings": []},
            diff=diff, summary="rev4", rationale="只增模块",
            decided_by="operator", at=support.FIXED_AT,
        )
        record.update(overrides)
        return record

    def test_widened_affected_passes(self) -> None:
        self.assertEqual(arch_impact.validate_against_record(self.record()), [])

    def test_narrowed_affected_is_rejected(self) -> None:
        record = self.record()
        record["affected"]["modules"] = ["arch_impact"]
        self.assertIn("E_IMPACT_AFFECTED_NARROW",
                      codes(arch_impact.validate_against_record(record)))

    def test_narrowed_components_are_rejected(self) -> None:
        record = self.record()
        record["affected"]["components"] = []
        self.assertIn("E_IMPACT_AFFECTED_NARROW",
                      codes(arch_impact.validate_against_record(record)))

    def test_section_level_change_must_name_milestones(self) -> None:
        record = self.record()
        record["affected"]["milestones"] = []
        self.assertIn("E_IMPACT_AFFECTED_NARROW",
                      codes(arch_impact.validate_against_record(record)))

    def test_tampered_diff_hash_is_rejected(self) -> None:
        record = self.record()
        record["evidence"]["diff_sha256"] = "0" * 64
        self.assertIn("E_IMPACT_EVIDENCE",
                      codes(arch_impact.validate_against_record(record)))

    def test_record_without_embedded_diff_is_rejected(self) -> None:
        record = self.record()
        del record["evidence"]["diff"]
        self.assertIn("E_IMPACT_EVIDENCE",
                      codes(arch_impact.validate_against_record(record)))


class ContentRecheckTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_recomputed_diff_must_match_the_record(self) -> None:
        support.append_arch(self.root, base_block())
        support.append_arch(self.root, head_block())
        real = arch_impact.compute_diff(self.root, arch_id="ARCH-0001",
                                        from_rev=3, to_rev=4)[0]
        self.assertIsNotNone(real)
        honest = arch_impact.make_record(
            value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
            level="minor",
            affected={"components": ["gates"],
                      "modules": ["arch_impact", "arch_snapshot"],
                      "milestones": ["M4"], "drawings": []},
            diff=real, summary="真实 diff", rationale="按内容算",
            decided_by="operator", at=support.FIXED_AT,
        )
        self.assertEqual(arch_impact.validate_against_record(honest), [])
        self.assertEqual(arch_impact.verify_content(self.root, honest), [])

        lying = arch_impact.make_record(
            value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
            level="minor", affected={"components": [], "modules": [],
                                     "milestones": [], "drawings": []},
            diff=support.empty_diff(3, 4), summary="假装无变化", rationale="假装",
            decided_by="operator", at=support.FIXED_AT,
        )
        self.assertIn("E_IMPACT_EVIDENCE",
                      codes(arch_impact.verify_content(self.root, lying)))

    def test_missing_content_is_not_guessed(self) -> None:
        text, available = arch_impact.compute_diff(
            self.root, arch_id="ARCH-0001", from_rev=3, to_rev=4)
        self.assertIsNone(text)
        self.assertFalse(available)

    def test_registered_history_without_body_is_refused(self) -> None:
        """账本说 rev3 已注册、但正文/快照都没了：不能当成"首版"跳过复核。"""
        from codist.ledger_store import Ledger

        support.append_arch(self.root, base_block())
        support.append_arch(self.root, head_block())
        real = arch_impact.compute_diff(self.root, arch_id="ARCH-0001",
                                        from_rev=3, to_rev=4)[0]
        record = arch_impact.make_record(
            value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
            level="none",
            affected={"components": ["gates"],
                      "modules": ["arch_impact", "arch_snapshot"],
                      "milestones": ["M4"], "drawings": []},
            diff=real, summary="真实 diff", rationale="按内容算",
            decided_by="operator", at=support.FIXED_AT,
        )
        (self.root / "arch" / "ARCH-0001.rev3.md").unlink()
        (self.root / "arch" / "ARCH-0001.md").write_text(
            support.arch_markdown(head_block()), encoding="utf-8", newline="\n")
        events = Ledger(self.root).events()
        self.assertIn("E_IMPACT_EVIDENCE",
                      codes(arch_impact.verify_content(self.root, record, events)))

    def test_tampered_legacy_body_makes_the_diff_unverifiable(self) -> None:
        from codist.ledger_store import Ledger

        support.append_arch(self.root, base_block())     # rev3：物化正文 + 快照
        support.append_arch(self.root, head_block())     # rev4
        events = Ledger(self.root).events()
        self.assertTrue(arch_impact.compute_diff(
            self.root, arch_id="ARCH-0001", from_rev=3, to_rev=4, events=events)[1])
        tampered = support.arch_markdown(support.arch_block(revision=3, title="被改过"))
        (self.root / "arch" / "ARCH-0001.rev3.md").write_text(tampered, encoding="utf-8")
        payload, available = arch_impact.compute_diff(
            self.root, arch_id="ARCH-0001", from_rev=3, to_rev=4, events=events)
        self.assertFalse(available)
        self.assertIsNone(payload)
        """缺前版正文时不能用"空 diff"冒充无影响：必须按不合规拒绝。"""
        support.append_arch(self.root, base_block())
        support.append_arch(self.root, head_block())
        real = arch_impact.compute_diff(self.root, arch_id="ARCH-0001",
                                        from_rev=3, to_rev=4)[0]
        # 删掉 head 的快照，并把正文退回 rev3：rev4 的正文不可得。
        (self.root / "arch" / "ARCH-0001.rev4.md").unlink()
        (self.root / "arch" / "ARCH-0001.md").write_text(
            support.arch_markdown(base_block()), encoding="utf-8", newline="\n")
        record = arch_impact.make_record(
            value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
            level="none",
            affected={"components": ["gates"],
                      "modules": ["arch_impact", "arch_snapshot"],
                      "milestones": ["M4"], "drawings": []},
            diff=real, summary="真实 diff", rationale="按内容算",
            decided_by="operator", at=support.FIXED_AT,
        )
        self.assertEqual(arch_impact.validate_against_record(record), [])
        self.assertIn("E_IMPACT_EVIDENCE",
                      codes(arch_impact.verify_content(self.root, record)))


class DiffMutationTest(unittest.TestCase):
    def test_removing_candidate_set_removes_the_narrow_code(self) -> None:
        diff = arch_impact.diff_blocks(base_block(), head_block())
        record = arch_impact.make_record(
            value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
            level="minor",
            affected={"components": [], "modules": [], "milestones": ["M4"], "drawings": []},
            diff=diff, summary="x", rationale="x", decided_by="operator",
            at=support.FIXED_AT,
        )
        self.assertIn("E_IMPACT_AFFECTED_NARROW",
                      codes(arch_impact.validate_against_record(record)))
        empty = {"components": set(), "modules": set(), "drawings": set(), "milestones": set()}
        with mock.patch.object(arch_impact, "candidate_set", lambda _diff: empty):
            self.assertNotIn("E_IMPACT_AFFECTED_NARROW",
                             codes(arch_impact.validate_against_record(record)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
