"""REQ-96 / AC-115：回滚 = 新 revision + ``rollback_of``（不新增事件类型，同样要签字）。

stale 按**内容**判：回滚回同一份语义内容（模块/组件/层/选型都没变）时，旧 pin 不报
``E_ARCH_STALE``；内容真变了才报。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import arch_register, arch_schema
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

    def test_rollback_registers_as_a_new_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.write_prd_registry(root)
            first = support.append_arch(root, support.arch_block(revision=3))
            path = root / "ARCH-0001.md"
            path.write_text(support.arch_markdown(rollback_block()), encoding="utf-8")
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
            "schema": "codist/drawing@6",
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
        support.append_arch(self.root, support.arch_block(revision=3, title="内容 C"))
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
