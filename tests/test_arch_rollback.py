"""REQ-96 / AC-115：回滚 = 新 revision + ``rollback_of``（不新增事件类型，同样要签字）。

stale 按**内容**判：回滚回同一份语义内容（模块/组件/层/选型都没变）时，旧 pin 不报
``E_ARCH_STALE``；内容真变了才报。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import arch_impact, arch_register, arch_schema
from codist.drawing_arch_pin import check_arch_pin
from codist.ledger_core import EVENT_TYPES

from tests import design_chain_support as support


def codes(findings):
    return support.codes(findings)


def rollback_block(**overrides):
    block = support.arch_block(revision=4, rollback_of=3, title="与 rev3 相同的内容")
    block.update(overrides)
    return block


class RollbackShapeTest(unittest.TestCase):
    def test_valid_rollback_shape(self) -> None:
        self.assertEqual(arch_schema.check_rollback(rollback_block()), [])

    def test_rollback_must_point_at_an_earlier_revision(self) -> None:
        for value in (0, -1, 4, 9, "3", True):
            with self.subTest(value=value):
                self.assertIn("E_ARCH_ROLLBACK_SHAPE",
                              codes(arch_schema.check_rollback(rollback_block(rollback_of=value))))

    def test_rollback_is_part_of_the_content_hash(self) -> None:
        plain = support.arch_block(revision=4)
        rolled = rollback_block(title="夹具架构")
        self.assertNotEqual(arch_schema.content_digest(plain),
                            arch_schema.content_digest(rolled))

    def test_rollback_reuses_arch_registered_event_type(self) -> None:
        self.assertIn("arch.registered", EVENT_TYPES)
        self.assertNotIn("arch.rolledback", EVENT_TYPES)

    def test_rollback_still_needs_confirmation(self) -> None:
        block = rollback_block()
        block.pop("confirmation")
        self.assertIn("E_ARCH_CONFIRMATION_MISSING", codes(arch_schema.validate(block)))

    def assert_rollback_rejected(self, root: Path, path: Path, detail: str) -> None:
        before = support.events(root)
        result = arch_register.register_file(path, root, require_review_record=False)
        self.assertFalse(result["ok"], result)
        self.assertEqual(codes(result["findings"]), ["E_IMPACT_HOLD"])
        self.assertIn(detail, result["findings"][0]["message"])
        self.assertEqual(support.events(root), before)
        self.assertFalse((root / "arch/ARCH-0001.rev4.md").exists())

    def test_first_registration_cannot_be_a_rollback_without_a_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.write_prd_registry(root)
            support.write_clock_sources(root)
            support.append_prd(root)
            path = root / "ARCH-0001.md"
            candidate = rollback_block()
            base = support.arch_block(revision=3)
            path.write_text(support.arch_markdown(candidate), encoding="utf-8")
            support.write_impact(root, arch_rev=4, diff=arch_impact.diff_blocks(base, candidate))
            self.assert_rollback_rejected(root, path, "rev3 未在账本注册")

            support.append_arch(root, base)
            before = support.events(root)
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(result["ok"], result)
            self.assertFalse(result.get("already", False))
            after = support.events(root)
            self.assertEqual(after[:-1], before)
            self.assertEqual(after[-1]["type"], "arch.registered")
            self.assertEqual(after[-1]["payload"]["rollback_of"], 3)
            self.assertTrue((root / "arch/ARCH-0001.rev4.md").is_file())

            (root / "arch/ARCH-0001.rev3.md").unlink()
            replay = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(replay["ok"] and replay["already"], replay)
            self.assertEqual(replay["event_seq"], result["event_seq"])
            self.assertEqual(support.events(root), after)

    def test_new_rollback_checks_target_and_comparison_snapshots(self) -> None:
        for case, detail in (("unregistered target", "rev2 未在账本注册"),
                             ("missing target snapshot", "无法核验 ARCH-0001 rev2"),
                             ("corrupt target snapshot", "无法核验 ARCH-0001 rev2"),
                             ("missing comparison snapshot", "无法核验 ARCH-0001 rev3")):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                support.write_prd_registry(root)
                support.write_clock_sources(root)
                target = support.arch_block(revision=2)
                base = support.arch_block(revision=3)
                target_path = root / "arch/ARCH-0001.rev2.md"
                if case != "unregistered target":
                    support.append_arch(root, target)
                support.append_arch(root, base)
                if case == "unregistered target":
                    target_path.write_text(support.arch_markdown(target), encoding="utf-8")
                elif case == "missing target snapshot":
                    target_path.unlink()
                elif case == "corrupt target snapshot":
                    target_path.write_text("corrupt snapshot", encoding="utf-8")
                else:
                    (root / "arch/ARCH-0001.rev3.md").unlink()
                candidate = rollback_block(rollback_of=2)
                path = root / "ARCH-0001.md"
                path.write_text(support.arch_markdown(candidate), encoding="utf-8")
                support.write_impact(root, arch_rev=4, diff=arch_impact.diff_blocks(base, candidate))
                self.assert_rollback_rejected(root, path, detail)

    def test_new_rollback_rejects_an_object_in_a_diff_string_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.write_prd_registry(root)
            support.write_clock_sources(root)
            base = support.arch_block(revision=3)
            support.append_arch(root, base)
            path = root / "ARCH-0001.md"
            candidate = rollback_block()
            path.write_text(support.arch_markdown(candidate), encoding="utf-8")
            diff = arch_impact.diff_blocks(base, candidate)
            diff["components"]["added"] = [{"id": "review"}]
            support.write_impact(root, arch_rev=4, diff=diff)
            self.assert_rollback_rejected(root, path, "components.added 必须是字符串数组")

    def test_rollback_registers_as_a_new_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.write_prd_registry(root)
            support.write_clock_sources(root)
            base = support.arch_block(revision=3)
            first = support.append_arch(root, base)
            path = root / "ARCH-0001.md"
            candidate = rollback_block()
            path.write_text(support.arch_markdown(candidate), encoding="utf-8")
            before = support.events(root)
            for bad_pair in (None, 3, 4):
                with self.subTest(bad_pair=bad_pair):
                    if bad_pair is not None:
                        support.write_impact(root, arch_rev=bad_pair,
                                             diff=support.empty_diff(2, bad_pair))
                    rejected = arch_register.register_file(path, root, require_review_record=False)
                    self.assertFalse(rejected["ok"], rejected)
                    self.assertEqual(set(codes(rejected["findings"])), {"E_IMPACT_HOLD"})
                    self.assertEqual(support.events(root), before)
                    self.assertFalse((root / "arch/ARCH-0001.rev4.md").exists())
            support.write_impact(root, arch_rev=4, revision=2,
                                 diff=arch_impact.diff_blocks(base, candidate))
            unsigned = dict(candidate)
            unsigned.pop("confirmation")
            path.write_text(support.arch_markdown(unsigned), encoding="utf-8")
            rejected = arch_register.register_file(path, root, require_review_record=False)
            self.assertFalse(rejected["ok"], rejected)
            self.assertIn("E_ARCH_CONFIRMATION_MISSING", codes(rejected["findings"]))
            self.assertEqual(support.events(root), before)
            path.write_text(support.arch_markdown(candidate), encoding="utf-8")
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(result["ok"], result)
            events = [e for e in support.events(root) if e["type"] == "arch.registered"]
            self.assertEqual([e["payload"]["revision"] for e in events], [3, 4])
            self.assertEqual(events[-1]["payload"]["rollback_of"], 3)
            self.assertNotEqual(events[-1]["payload"]["arch_hash"], first["digest"])


class RollbackStaleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _pin(self, revision: int, digest: str) -> dict:
        return {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-9001",
            "revision": 1,
            "prd": {"id": "PRD-0001", "rev": 19, "hash": "f" * 64},
            "architecture": {
                "arch": {"arch_id": "ARCH-0001", "revision": revision, "hash": digest},
                "layers": [{"id": "domain"}],
                "modules": [{"id": "core_rule", "component": "core", "layer": "domain"}],
            },
        }

    def test_rollback_to_the_same_content_does_not_report_stale(self) -> None:
        content_a = support.arch_block(revision=1, title="内容 A")
        digest_a = support.append_arch(self.root, content_a)["digest"]
        support.append_arch(self.root, support.arch_block(revision=2, title="内容 B"))
        support.append_arch(self.root, support.arch_block(revision=3, title="内容 A"))
        findings: list[dict[str, str]] = []
        check_arch_pin(self._pin(1, digest_a), findings, self.root,
                       events=support.events(self.root))
        self.assertNotIn("E_ARCH_STALE", codes(findings))

    def test_changed_content_does_report_stale(self) -> None:
        digest_a = support.append_arch(
            self.root, support.arch_block(revision=1, title="内容 A"))["digest"]
        support.append_arch(self.root, support.arch_block(revision=2, title="内容 B"))
        next_arch = support.arch_block(revision=3)
        next_arch["components"][0]["rejects"] = ["禁止新增 I/O"]
        support.append_arch(self.root, next_arch)
        findings: list[dict[str, str]] = []
        check_arch_pin(self._pin(1, digest_a), findings, self.root,
                       events=support.events(self.root))
        self.assertIn("E_ARCH_STALE", codes(findings))


class RollbackMutationTest(unittest.TestCase):
    def test_removing_the_checker_removes_the_code_from_the_register_chain(self) -> None:
        """抽掉 ``check_rollback`` 后，``arch_schema.validate``（注册链第一步）的码必须消失。"""
        from unittest import mock

        block = rollback_block(rollback_of=9)   # 9 >= revision 4
        self.assertIn("E_ARCH_ROLLBACK_SHAPE", codes(arch_schema.validate(block)))
        with mock.patch.object(arch_schema, "check_rollback", lambda _block: []):
            self.assertNotIn("E_ARCH_ROLLBACK_SHAPE", codes(arch_schema.validate(block)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
