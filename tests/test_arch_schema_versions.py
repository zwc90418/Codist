"""REQ-101 / AC-124：新契约版本与 payload 形状校验生效；旧版本只读兼容。"""

from __future__ import annotations

import unittest

from codist import arch_schema, milestones, review_placeholder
from codist.drawing_arch_pin import check_arch_pin
from codist.ledger_core import EVENT_TYPES, LedgerError, validate_payload

from tests import design_chain_support as support
from tests.support import ROOT


def valid_arch_payload() -> dict:
    return {
        "schema": "codist/arch@3",
        "arch_id": "ARCH-0001",
        "revision": 4,
        "arch_hash": "a" * 64,
        "prd": {"id": "PRD-0001", "rev": 19, "hash": "f" * 64},
        "component_count": 1,
        "module_count": 1,
        "snapshot": {"path": "arch/ARCH-0001.rev4.md", "sha256": "b" * 64},
        "confirmation": {"by": "supervisor", "at": support.FIXED_AT,
                         "capability_ref": "operator@x", "reason": "代签"},
        "rollback_of": 3,
    }


class SchemaVersionTest(unittest.TestCase):
    def test_current_versions_are_the_m4_2_ones(self) -> None:
        self.assertEqual(arch_schema.SCHEMA, "codist/arch@4")
        self.assertEqual(arch_schema.LEGACY_SCHEMAS, {"codist/arch@1", "codist/arch@2", "codist/arch@3"})
        self.assertEqual(milestones.SCHEMA, "codist/milestones@2")
        self.assertEqual(milestones.PLAN_SCHEMA, "codist/plan-milestones@2")
        self.assertEqual(milestones.PLAN_LEGACY_SCHEMAS, {"codist/plan-milestones@1"})
        self.assertEqual(milestones.LEGACY_SCHEMAS, {"codist/milestones@1"})
        import codist.arch_impact as arch_impact
        self.assertEqual(arch_impact.SCHEMA, "codist/impact@1")
        self.assertEqual(review_placeholder.SCHEMA, "codist/placeholder@1")

    def test_arch_versions_read_compatibility(self) -> None:
        current = support.arch_block()
        legacy2 = support.arch_block(schema="codist/arch@2")
        legacy1 = support.arch_block(schema="codist/arch@1")
        self.assertEqual(arch_schema.validate(current), [])
        self.assertEqual(arch_schema.validate_read(legacy2), [])
        self.assertEqual(arch_schema.validate_read(legacy1), [])
        self.assertIn("E_ARCH_SCHEMA", support.codes(arch_schema.validate(legacy2)))

    def test_unknown_arch_version_is_rejected(self) -> None:
        block = support.arch_block(schema="codist/arch@9")
        self.assertIn("E_ARCH_SCHEMA", support.codes(arch_schema.validate(block)))
        self.assertIn("E_ARCH_SCHEMA", support.codes(arch_schema.validate_read(block)))

    def test_rev19_snapshot_is_read_only(self) -> None:
        block, findings = arch_schema.parse((ROOT / "arch/ARCH-0001.rev19.md").read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.assertEqual(block["schema"], "codist/arch@3")
        self.assertEqual(arch_schema.validate_read(block), [])
        self.assertIn("E_ARCH_SCHEMA", support.codes(arch_schema.validate(block)))

    def test_future_at5_is_rejected(self) -> None:
        block = support.arch_block(schema="codist/arch@5")
        self.assertIn("E_ARCH_SCHEMA", support.codes(arch_schema.validate_read(block)))

    def test_real_arch_rev3_is_read_only_compatible(self) -> None:
        # rev4 注册后 arch/ARCH-0001.md 是 @3；rev3 的只读兼容用注册时物化的历史正文验证。
        block, findings = arch_schema.parse(
            (ROOT / "arch" / "ARCH-0001.rev3.md").read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.assertEqual(block["schema"], "codist/arch@2")
        self.assertEqual(arch_schema.validate_read(block), [])
        self.assertIn("E_ARCH_SCHEMA", support.codes(arch_schema.validate(block)))


class PayloadCompatTest(unittest.TestCase):
    def test_legacy_arch_event_still_validates(self) -> None:
        validate_payload("arch.registered", {
            "arch_id": "ARCH-0001", "revision": 3, "arch_hash": "a" * 64,
            "prd": {"id": "PRD-0001", "rev": 17, "hash": "f" * 64},
            "component_count": 12, "module_count": 72,
        })

    def test_current_arch_event_validates(self) -> None:
        validate_payload("arch.registered", valid_arch_payload())

    def test_bad_snapshot_is_refused(self) -> None:
        for snapshot in ({"path": "/abs/x.md", "sha256": "b" * 64},
                         {"path": "arch/x.md", "sha256": "zz"},
                         {"path": "arch/x.md"},
                         "nope"):
            with self.subTest(snapshot=snapshot):
                payload = dict(valid_arch_payload(), snapshot=snapshot)
                with self.assertRaises(LedgerError):
                    validate_payload("arch.registered", payload)

    def test_bad_confirmation_is_refused(self) -> None:
        for confirmation in ({"by": "worker", "at": support.FIXED_AT},
                             {"by": "operator"},
                             {"by": "operator", "at": support.FIXED_AT, "signed": True}):
            with self.subTest(confirmation=confirmation):
                payload = dict(valid_arch_payload(), confirmation=confirmation)
                with self.assertRaises(LedgerError):
                    validate_payload("arch.registered", payload)

    def test_bad_rollback_is_refused(self) -> None:
        payload = dict(valid_arch_payload(), rollback_of=4)
        with self.assertRaises(LedgerError):
            validate_payload("arch.registered", payload)

    def test_unknown_arch_key_is_refused(self) -> None:
        payload = dict(valid_arch_payload(), extra=1)
        with self.assertRaises(LedgerError):
            validate_payload("arch.registered", payload)

    def test_legacy_plan_event_still_validates(self) -> None:
        validate_payload("milestones.confirmed", {
            "prd_id": "PRD-0001", "prd_rev": 19, "milestone_count": 6,
            "requirement_count": 101,
        })

    def test_current_plan_event_validates(self) -> None:
        validate_payload("milestones.confirmed", {
            "prd_id": "PRD-0001", "prd_rev": 19, "milestone_count": 6,
            "requirement_count": 101,
            "arch": {"id": "ARCH-0001", "rev": 4, "hash": "a" * 64},
            "scale_hint": {"mode": "percent", "derived_count": 6},
        })

    def test_bad_plan_extras_are_refused(self) -> None:
        for extra in ({"arch": {"id": "ARCH-0001", "rev": 4}},
                      {"arch": {"id": "ARCH-0001", "rev": 0, "hash": "a" * 64}},
                      {"scale_hint": {"mode": "unknown", "derived_count": 6}},
                      {"scale_hint": {"mode": "percent", "derived_count": 0}}):
            with self.subTest(extra=extra):
                with self.assertRaises(LedgerError):
                    validate_payload("milestones.confirmed", {
                        "prd_id": "PRD-0001", "prd_rev": 19, "milestone_count": 6,
                        "requirement_count": 101, **extra,
                    })

    def test_event_closed_set_is_unchanged(self) -> None:
        # 规模由常量派生，但这里的数字是**显式 ratchet**：任何静默增删事件类型都
        # 会让这条断言红。36 = ARCH-0001 rev3 时的闭集；M6/DRW-0016/T03 新增
        # review.waived / grant.recorded / prd.resigned（REQ-110 / REQ-111）后是 39；
        # M9/T03 新增 dispatch.reconciled（REQ-172 的加性闭集）。
        # T01 加 ratchet.allocated（44 → 45），T04 加 arch.module.provisional（45 → 46）。
        # 本文件锁数量与点名，历史差集锁全名。
        self.assertEqual(len(EVENT_TYPES), 47)
        self.assertIn("evidence.waived", EVENT_TYPES)
        self.assertIn("arch.registered", EVENT_TYPES)
        self.assertIn("arch.module.provisional", EVENT_TYPES)
        self.assertIn("milestones.confirmed", EVENT_TYPES)
        self.assertIn("review.waived", EVENT_TYPES)
        self.assertIn("grant.recorded", EVENT_TYPES)
        self.assertIn("prd.resigned", EVENT_TYPES)
        self.assertIn("supervisor.handover", EVENT_TYPES)
        self.assertIn("dispatch.reconciled", EVENT_TYPES)
        self.assertNotIn("arch.rolledback", EVENT_TYPES)
        self.assertNotIn("impact.recorded", EVENT_TYPES)
        self.assertNotIn("review.placeholder", EVENT_TYPES)


class DrawingVersionTest(unittest.TestCase):
    def test_drawing_before_at6_has_no_pin_gate(self) -> None:
        for version in (1, 2, 3, 4, 5):
            with self.subTest(version=version):
                findings: list[dict[str, str]] = []
                check_arch_pin({"schema": f"codist/drawing@{version}"}, findings,
                               as_if_version=version)
                self.assertEqual(findings, [])

    def test_at6_without_pin_is_refused(self) -> None:
        findings: list[dict[str, str]] = []
        check_arch_pin({"schema": "codist/drawing@6", "drawing_id": "DRW-9001"},
                       findings, as_if_version=6)
        self.assertIn("E_ARCH_PIN_UNKNOWN", support.codes(findings))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()

