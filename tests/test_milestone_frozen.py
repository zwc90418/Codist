"""DRW-0003/T04 D-02：冻结门——已收口里程碑里的图不再接受新 revision。

四条主断言（新 revision 被拒、合规 override 放行、缺字段的 override 被拒、
未收口里程碑不受影响）外加一条幂等断言：账本里已有完全相同的
``(drawing_id, revision, drawing_hash)`` 时，收口后重复校验仍放行。
"""

from __future__ import annotations

import contextlib
import json
import sys
import tempfile
import types
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import drawing, prd
from codist.drawing_schema import drawing_hash
from codist.ledger_core import LedgerError
from codist.ledger_store import Ledger

from tests.drawing_support import drawing_markdown, signed_compliant, upgrade_to_v7
from tests.support import codes_of, sample_markdown, signed_sample
from tests import arch_support


@contextlib.contextmanager
def fake_checkers():
    """只留冻结门要验证的行为；其余检查器用空实现，避免夹具另造 plan/ownership。"""
    names = {
        "checklist": "check",
        "decision": "check",
        "drawing_relations": "check_relations",
        "prd_revision": "check_milestone",
        "ownership": "check_registration",
    }
    stubs = {}
    for module_name, attribute in names.items():
        module = types.ModuleType(f"codist.{module_name}")
        setattr(module, attribute, lambda block, findings, root=None: None)
        stubs[f"codist.{module_name}"] = module
    with mock.patch.dict(sys.modules, stubs):
        yield


def signed(revision: int = 1) -> dict:
    """最小 ``@7`` 图纸 + operator 签名；revision 改完再按当前块重算哈希。"""
    block = signed_compliant()
    block["revision"] = revision
    arch_support.pin(block)
    upgrade_to_v7(block)
    block["confirmation"] = {
        "by": "operator",
        "at": "2026-10-20T00:00:00.000Z",
        "drawing_hash": drawing_hash(block),
    }
    return block


def prepare_root(root: Path) -> Path:
    """注册样例 PRD 与测试 ARCH，再写一份 rev1 的已签名最小图纸；返回图纸路径。"""
    (root / "prd").mkdir()
    (root / "prd" / "PRD-0001.md").write_text(sample_markdown(signed_sample()), encoding="utf-8")
    assert prd.register_file(root / "prd" / "PRD-0001.md", root=root, today=date(2026, 11, 19))["ok"]
    arch_support.install(root)
    (root / "drawings").mkdir()
    path = root / "drawings" / "DRW-0001.md"
    path.write_text(drawing_markdown(signed(1)), encoding="utf-8")
    return path


def full_check(path: Path, root: Path) -> list[dict[str, str]]:
    with fake_checkers():
        return drawing.check_file(path, root=root, today=date(2026, 11, 19))


def list_check(path: Path, root: Path) -> list[dict[str, str]]:
    with fake_checkers():
        return drawing.check_file(path, stage="list", root=root, today=date(2026, 11, 19))


def write_revision(path: Path, revision: int) -> None:
    path.write_text(drawing_markdown(signed(revision)), encoding="utf-8")


def close_milestone(root: Path, milestone: str = "M1") -> None:
    Ledger(root).append(
        "milestone.closed",
        {"role": "validator", "id": "codist.closure"},
        {"kind": "milestone", "id": milestone},
        {"milestone_id": milestone, "evidence_digest": "a" * 64},
    )


def record_override(root: Path, payload: dict) -> None:
    Ledger(root).append(
        "operator.override",
        {"role": "supervisor", "id": "supervisor"},
        {"kind": "drawing", "id": "DRW-0001"},
        payload,
    )


class FrozenGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.path = prepare_root(self.root)
        self.assertEqual(full_check(self.path, self.root), [])

    def assert_frozen(self, findings: list[dict[str, str]]) -> None:
        self.assertTrue(findings, "冻结门必须给出拒绝")
        self.assertEqual(findings[0]["code"], "E_MILESTONE_NOT_READY")
        self.assertEqual(findings[0]["path"], "/milestone")
        self.assertIn(
            "该里程碑已收口（冻结），要改先 operator.override 并重新收口",
            findings[0]["message"],
        )

    def test_new_revision_after_close_is_frozen(self) -> None:
        close_milestone(self.root)
        before = len(Ledger(self.root).verified_events())
        write_revision(self.path, 2)

        self.assert_frozen(full_check(self.path, self.root))
        self.assertFalse((self.root / "drawings" / "DRW-0001.rev2.json").exists())
        self.assertEqual(len(Ledger(self.root).verified_events()), before)
        # --stage list 只读，不因冻结变红。
        self.assertNotIn("E_MILESTONE_NOT_READY", codes_of(list_check(self.path, self.root)))

    def test_compliant_override_allows_new_revision(self) -> None:
        close_milestone(self.root)
        record_override(
            self.root,
            {
                "reason": "冻结后仍要修图纸",
                "capability_ref": "grant:G-01",
                "scope": {"drawing_id": "DRW-0001", "revision": 2},
            },
        )
        write_revision(self.path, 2)

        self.assertEqual(full_check(self.path, self.root), [])
        self.assertTrue((self.root / "drawings" / "DRW-0001.rev2.json").exists())
        events = Ledger(self.root).verified_events()
        self.assertTrue(
            any(
                event["type"] == "drawing.validated"
                and event["payload"]["revision"] == 2
                for event in events
            )
        )

    def test_incomplete_override_is_refused(self) -> None:
        scope = {"drawing_id": "DRW-0001", "revision": 2}
        cases = {
            "缺 reason": {"capability_ref": "grant:G-01", "scope": scope},
            "缺 capability_ref": {"reason": "要改", "scope": scope},
            "reason 为空": {"reason": "   ", "capability_ref": "grant:G-01", "scope": scope},
            "capability_ref 为空": {"reason": "要改", "capability_ref": " ", "scope": scope},
        }
        for label, payload in cases.items():
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    path = prepare_root(root)
                    self.assertEqual(full_check(path, root), [])
                    close_milestone(root)
                    try:
                        record_override(root, payload)
                    except LedgerError:
                        # 缺必填键在 append 前就被 payload 形状表拒了；账本没写入，
                        # 冻结当然仍在——与“写了条残缺 override 也放行不了”同一结论。
                        self.assertNotIn(
                            "operator.override",
                            [event["type"] for event in Ledger(root).events()],
                        )
                        self.assertFalse(
                            (root / "drawings" / "DRW-0001.rev2.json").exists()
                        )
                        continue
                    write_revision(path, 2)
                    findings = full_check(path, root)
                    self.assertEqual(findings[0]["code"], "E_MILESTONE_NOT_READY")
                    self.assertFalse((root / "drawings" / "DRW-0001.rev2.json").exists())

    def test_override_scope_must_match(self) -> None:
        cases = {
            "drawing_id 不匹配": {"drawing_id": "DRW-0002", "revision": 2},
            "revision 不匹配": {"drawing_id": "DRW-0001", "revision": 1},
            "revision 不是整数": {"drawing_id": "DRW-0001", "revision": "2"},
        }
        for label, scope in cases.items():
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    path = prepare_root(root)
                    self.assertEqual(full_check(path, root), [])
                    close_milestone(root)
                    record_override(
                        root,
                        {
                            "reason": "要改",
                            "capability_ref": "grant:G-01",
                            "scope": scope,
                        },
                    )
                    write_revision(path, 2)
                    findings = full_check(path, root)
                    self.assertEqual(findings[0]["code"], "E_MILESTONE_NOT_READY")

    def test_override_revision_must_be_a_real_int(self) -> None:
        """codex P2：2.0 / True 不能冒充 2 / 1 绕过冻结。"""
        closed = {"type": "milestone.closed", "payload": {"milestone_id": "M1"}}

        def override(value: object) -> dict:
            return {"type": "operator.override", "payload": {
                "reason": "r", "capability_ref": "c",
                "scope": {"drawing_id": "DRW-0001", "revision": value}}}

        rev2 = {"drawing_id": "DRW-0001", "revision": 2, "milestone": "M1"}
        rev1 = {"drawing_id": "DRW-0001", "revision": 1, "milestone": "M1"}
        self.assertTrue(drawing._milestone_frozen(rev2, [closed, override(2.0)]))
        self.assertTrue(drawing._milestone_frozen(rev1, [closed, override(True)]))
        self.assertFalse(drawing._milestone_frozen(rev2, [closed, override(2)]))

    def test_unclosed_milestone_is_unaffected(self) -> None:
        close_milestone(self.root, "M2")
        write_revision(self.path, 2)

        self.assertEqual(full_check(self.path, self.root), [])
        self.assertTrue((self.root / "drawings" / "DRW-0001.rev2.json").exists())

    def test_repeat_validation_after_close_is_allowed(self) -> None:
        close_milestone(self.root)
        artifact = self.root / "drawings" / "DRW-0001.rev1.json"
        before_bytes = artifact.read_bytes()
        before_events = len(Ledger(self.root).verified_events())

        self.assertEqual(full_check(self.path, self.root), [])

        self.assertEqual(artifact.read_bytes(), before_bytes)
        self.assertEqual(len(Ledger(self.root).verified_events()), before_events)
        registry = json.loads((self.root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
        self.assertEqual(len(registry["entries"]), 1)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
