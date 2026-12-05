"""REQ-101 / AC-125：三档 × 四通道 × 四制品类型的矩阵；每个新码都带可执行 fix。

矩阵的行是「影响面等级」，列是「解除通道」，格子里放两个会被阻塞的制品注册
（里程碑确认 / 图纸注册/升版）；同格另在两个独立根上调用 PRD、ARCH 真注册并核对事件。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from typing import Any

from codist.code_registry import KNOWN_REJECT_CODES
from codist import arch_impact, arch_register
from codist.arch_schema import content_digest
from codist.canonical import prd_hash
from codist.drawing_codes import DRAWING_CODES

from tests import design_chain_support as support
from tests.test_prd_registration import (
    ONE_ANCHOR_BASELINE, ONE_ANCHOR_COVERAGE, RegistrationRoot, prd_block,
)
from tests.support import sample_markdown

NONE, MINOR, MAJOR = "none", "minor", "major"
AFFECTED = {"components": [], "modules": ["arch_impact"],
            "milestones": ["M4"], "drawings": ["DRW-0009"]}


class Fixture:
    """一个临时根：prd rev19 + arch rev4 + 一条影响面记录 + 可选通道。"""

    def __init__(self, level: str, channel: str) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.prd = support.write_prd_history(self.root, revisions=(19,))
        support.append_arch(self.root, support.arch_block(revision=4))
        support.write_impact(self.root, level=level, arch_rev=4, affected=AFFECTED)
        if channel == "①":
            self.prd = support.write_prd_history(self.root, revisions=(19, 20))
            support.append_arch(self.root, support.arch_block(revision=5))
            support.write_impact(self.root, level=NONE, prd_rev=20, arch_rev=5)
        elif channel == "②":
            self.prd = support.write_prd_history(self.root, revisions=(19, 20))
            support.write_impact(self.root, level=NONE, prd_rev=20, arch_rev=4,
                                 revert_of=19)
        elif channel == "③":
            self.prd = support.write_prd_history(self.root, revisions=(19, 20))
            support.write_impact(self.root, level=NONE, prd_rev=20, arch_rev=4)
        elif channel == "④":
            support.write_grant(self.root, drawings=["DRW-0009"], milestones=[])
        self.events = support.events(self.root)
        self.level = level

    def close(self) -> None:
        self.tmp.cleanup()

    def milestone_blocked(self) -> bool:
        return bool(arch_impact.check_hold(
            self.root, "milestone_confirm", events=self.events,
            prd_rev=None, arch_id="ARCH-0001", arch_rev=None, now=support.FIXED_AT))

    def drawing_blocked(self) -> bool:
        return bool(arch_impact.check_hold(
            self.root, "drawing_register", events=self.events,
            prd_rev=None, arch_id="ARCH-0001", arch_rev=None,
            drawing_id="DRW-0009", modules=["arch_impact"], now=support.FIXED_AT))

    def grant_artifact(self) -> str:
        return "drawing/DRW-0009"


#: (等级, 通道) → (里程碑确认是否被挡, 图纸注册是否被挡)
EXPECTED: dict[tuple[str, str], tuple[bool, bool]] = {
    (NONE, "∅"): (False, False),
    (NONE, "①"): (False, False),
    (NONE, "②"): (False, False),
    (NONE, "③"): (False, False),
    (NONE, "④"): (False, False),
    (MINOR, "∅"): (False, True),
    (MINOR, "①"): (False, False),
    (MINOR, "②"): (False, False),
    (MINOR, "③"): (False, False),
    # 通道④ 只放行授权项：图纸放行；里程碑确认本身不再因 minor 被挡。
    (MINOR, "④"): (False, False),
    (MAJOR, "∅"): (True, True),
    (MAJOR, "①"): (False, False),
    (MAJOR, "②"): (False, False),
    (MAJOR, "③"): (False, False),
    (MAJOR, "④"): (True, False),
}


class MatrixTest(unittest.TestCase):
    def test_three_levels_four_channels_two_gated_artifacts(self) -> None:
        for level in (NONE, MINOR, MAJOR):
            for channel in ("∅", "①", "②", "③", "④"):
                fixture = Fixture(level, channel)
                try:
                    expected = EXPECTED[(level, channel)]
                    with self.subTest(level=level, channel=channel):
                        self.assertEqual(fixture.milestone_blocked(), expected[0])
                        self.assertEqual(fixture.drawing_blocked(), expected[1])
                finally:
                    fixture.close()

    def test_prd_and_arch_registration_are_never_gated(self) -> None:
        """PRD 与 ARCH 自身的注册不受下游阻塞影响：阻塞点闭集里没有它们。"""
        self.assertEqual(set(arch_impact.POINTS),
                         {"milestone_confirm", "drawing_register",
                          "dispatch_request", "milestone_close"})
        self.assertNotIn("prd_register", arch_impact.POINTS)
        self.assertNotIn("arch_register", arch_impact.POINTS)

    def test_real_prd_and_arch_registration_in_every_cell(self) -> None:
        for (level, channel), expected in EXPECTED.items():
            for artifact in ("prd", "arch"):
                with self.subTest(level=level, channel=channel, artifact=artifact):
                    fixture = Fixture(level, channel)
                    try:
                        self.assertEqual((fixture.milestone_blocked(), fixture.drawing_blocked()),
                                         expected)
                        before = support.events(fixture.root)
                        digest = prd_hash(fixture.prd)
                        pin = {"id": "PRD-0001", "rev": fixture.prd["revision"], "hash": digest}
                        registry = {"schema": "codist/prd-registry@1", "entries": [{
                            "prd_id": pin["id"], "revision": pin["rev"], "prd_hash": digest,
                        }]}
                        (fixture.root / "prd/REGISTRY.json").write_text(
                            json.dumps(registry), encoding="utf-8")
                        if artifact == "prd":
                            revision = pin["rev"] + 1
                            repo = RegistrationRoot(fixture.root)
                            repo.write_discussion(titles=["背景"], coverage=ONE_ANCHOR_COVERAGE)
                            repo.write_baseline(ONE_ANCHOR_BASELINE)
                            candidate = prd_block(revision=revision)
                            path = fixture.root / "prd-candidate.md"
                            path.write_text(sample_markdown(candidate), encoding="utf-8")
                            digest = prd_hash(candidate)
                            support.write_placeholder(fixture.root, kind="prd",
                                                      artifact_id="PRD-0001", revision=revision,
                                                      digest=digest)
                            result = repo.register(path)
                        else:
                            revision = 6
                            candidate = support.arch_block(revision=revision, prd=pin)
                            support.write_clock_sources(fixture.root)
                            path = fixture.root / "ARCH-0001.md"
                            path.write_text(support.arch_markdown(candidate), encoding="utf-8")
                            digest = content_digest(candidate)
                            support.write_placeholder(fixture.root, kind="arch",
                                                      artifact_id="ARCH-0001", revision=revision,
                                                      digest=digest)
                            result = arch_register.register_file(path, fixture.root)
                        self.assertTrue(result["ok"], result)
                        self.assertFalse(result["already"], result)
                        after = support.events(fixture.root)
                        self.assertEqual(after[:-1], before)
                        self.assertEqual(after[-1]["type"], f"{artifact}.registered")
                        self.assertEqual(after[-1]["payload"]["revision"], revision)
                        self.assertEqual(after[-1]["payload"][f"{artifact}_hash"], digest)
                    finally:
                        fixture.close()

    def test_four_artifact_types_each_have_a_contract(self) -> None:
        """四类制品的注册面各有一份契约/门：PRD/ARCH 走自身门，里程碑/图纸走 hold。"""
        self.assertEqual(arch_impact.POINTS[0], "milestone_confirm")
        self.assertEqual(arch_impact.POINTS[1], "drawing_register")
        self.assertTrue(hasattr(arch_impact, "check_hold"))
        # PRD/ARCH 的注册门是别的模块；这里只锁「不在下游 hold 的闭集里」。
        self.assertEqual(len(arch_impact.POINTS), 4)

    def test_grant_scope_does_not_leak(self) -> None:
        fixture = Fixture(MAJOR, "④")
        try:
            self.assertFalse(fixture.drawing_blocked())
            self.assertTrue(fixture.milestone_blocked())
        finally:
            fixture.close()


NEW_CODES = (
    "E_ARCH_TECH_MISSING", "E_ARCH_TECH_SHAPE", "E_ARCH_BUILD_BUY_MISSING",
    "E_ARCH_BUILD_BUY_SHAPE", "E_ARCH_CONFIRMATION_MISSING",
    "E_ARCH_CONFIRMATION_BY_INVALID", "E_ARCH_CONFIRMATION_SOURCE",
    "E_ARCH_ROLLBACK_SHAPE", "E_ARCH_LAYER_DEFINITION", "E_ARCH_LAYER_ROLE",
    "E_ARCH_SNAPSHOT_MISSING", "E_ARCH_SNAPSHOT_HASH", "E_ARCH_REVISION_REWRITTEN",
    "E_MS_ARCH_MISSING", "E_MS_ARCH_UNKNOWN", "E_MS_ARCH_HASH", "E_MS_ARCH_STALE",
    "E_MS_ARCH_HOLD", "E_MS_SCHEMA_NOT_REGISTERABLE", "E_MS_SCALE_MISSING",
    "E_MS_SCALE_SHAPE", "E_MS_SCALE_MISMATCH",
    "E_IMPACT_SHAPE", "E_IMPACT_LEVEL", "E_IMPACT_DUP_REVISION", "E_IMPACT_EVIDENCE",
    "E_IMPACT_AFFECTED_NARROW", "E_IMPACT_AFFECTED_UNSORTED", "E_IMPACT_MISSING",
    "E_IMPACT_HOLD", "E_IMPACT_GRANT_SHAPE", "E_IMPACT_GRANT_EXPIRED",
    "E_IMPACT_DEBT_MISSING",
    "E_PLACEHOLDER_MISSING", "E_PLACEHOLDER_SHAPE", "E_PLACEHOLDER_CREATOR",
    "E_REVIEW_RECORD_STALE",
    "E_REVIEW_DEBT_SHAPE", "E_REVIEW_DEBT_UNKNOWN", "E_REVIEW_DEBT_COVERAGE",
)


class WiringTest(unittest.TestCase):
    """四个阻塞点的**接线**（不是只剩 `check_hold` 孤零零一个函数）。"""

    def root_with(self, level: str, affected: dict[str, Any] | None = None) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        support.write_prd_history(root, revisions=(19,))
        support.write_prd_registry(root)
        support.append_arch(root, support.arch_block(revision=4))
        support.write_impact(root, level=level, arch_rev=4, affected=affected)
        (root / "prompt.md").write_text("prompt\n", encoding="utf-8")
        (root / "worker").mkdir()
        (root / "worker" / "code.json").write_text(
            '{"channels": [{"vendor": "offline", "model": "fake", '
            '"effort": "high", "channel": "local"}]}\n', encoding="utf-8")
        return root

    def root_with_major(self) -> Path:
        return self.root_with("major")

    def spec(self, root: Path, target: str = "DRW-0009/T01"):
        from codist import dispatch

        return dispatch.parse_spec({
            "schema": dispatch.SCHEMA,
            "dispatch_id": "D-M4-0001",
            "kind": "worker",
            "target": target,
            "runner": {"channel": "local", "vendor": "offline", "model": "fake"},
            "timeout_s": 30,
            "prompt": {"path": "prompt.md"},
            "command": ["{python}", "-c", "print('ok')"],
            "worker_type": "code",
            "artifact_kind": "code",
            "stage": "build",
        }, root)

    def test_dispatch_request_is_blocked(self) -> None:
        from codist import dispatch
        from codist.ledger_store import Ledger

        root = self.root_with_major()
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.once(root, expected_stage="build", spec=self.spec(root),
                          runner=lambda _spec, _root: dispatch.RawResult(0, ""))
        self.assertIn("E_IMPACT_HOLD", caught.exception.detail)
        self.assertEqual(
            [event for event in Ledger(root).events()
             if event["type"] == "dispatch.requested"], [])

    def test_dispatch_minor_blocks_on_the_drawing_modules(self) -> None:
        """``affected.drawings`` 为空、但目标图引用了受影响模块时，派工也必须挡。"""
        from codist import dispatch

        root = self.root_with("minor", affected={
            "components": [], "modules": ["core_rule"],
            "milestones": ["M4"], "drawings": [],
        })
        (root / "drawings").mkdir(exist_ok=True)
        (root / "drawings" / "DRW-0009.md").write_text(
            "# 图\n\n```codist-drawing\n" + json.dumps({
                "schema": "codist/drawing@7", "drawing_id": "DRW-0009", "revision": 1,
                "prd": {"id": "PRD-0001", "rev": 19, "hash": "a" * 64},
                "architecture": {"modules": [{"id": "core_rule", "component": "core",
                                              "layer": "domain"}], "layers": []},
            }) + "\n```\n", encoding="utf-8")
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.once(root, expected_stage="build", spec=self.spec(root, "DRW-0009/T01"),
                          runner=lambda _spec, _root: dispatch.RawResult(0, ""))
        self.assertIn("E_IMPACT_HOLD", caught.exception.detail)

    def test_dispatch_cannot_read_the_drawing_modules(self) -> None:
        """目标图的正文读不到：minor 下不能证明不受影响 → 挡住（不是当成"没有模块"）。"""
        from codist import dispatch

        root = self.root_with("minor", affected={
            "components": [], "modules": ["core_rule"],
            "milestones": ["M4"], "drawings": [],
        })
        (root / "drawings").mkdir(exist_ok=True)
        (root / "drawings" / "DRW-0009.md").write_text("{not json", encoding="utf-8")
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.once(root, expected_stage="build", spec=self.spec(root, "DRW-0009/T01"),
                          runner=lambda _spec, _root: dispatch.RawResult(0, ""))
        self.assertIn("E_IMPACT_HOLD", caught.exception.detail)

    def test_dispatch_refuses_a_malformed_module_declaration(self) -> None:
        """图纸能解析但 modules 声明非法（缺失/类型错/条目缺 id）：按未知拒绝。"""
        from codist import dispatch

        for architecture in ({}, {"modules": {}}, {"modules": [{}]}, {"modules": [1]}):
            with self.subTest(architecture=architecture):
                root = self.root_with("minor", affected={
                    "components": [], "modules": ["core_rule"],
                    "milestones": ["M4"], "drawings": [],
                })
                (root / "drawings").mkdir(exist_ok=True)
                (root / "drawings" / "DRW-0009.md").write_text(
                    "# 图\n\n```codist-drawing\n" + json.dumps({
                        "schema": "codist/drawing@7", "drawing_id": "DRW-0009",
                        "revision": 1,
                        "prd": {"id": "PRD-0001", "rev": 19, "hash": "a" * 64},
                        "architecture": architecture,
                    }) + "\n```\n", encoding="utf-8")
                with self.assertRaises(dispatch.DispatchError) as caught:
                    dispatch.once(root, expected_stage="build", spec=self.spec(root, "DRW-0009/T01"),
                                  runner=lambda _spec, _root: dispatch.RawResult(0, ""))
                self.assertIn("E_IMPACT_HOLD", caught.exception.detail)

    def test_broken_ledger_refuses_milestone_close_entry(self) -> None:
        """走真实入口 ``closure.confirm``：坏账本必须在证据收集之前退 2。"""
        from codist import closure
        from codist.ledger_store import Ledger

        root = self.root_with_major()
        Ledger(root).path.unlink()
        buffer = __import__("io").StringIO()
        with __import__("contextlib").redirect_stderr(buffer):
            code = closure.confirm("M4", Path(root), now="2026-11-19T00:00:00+08:00")
        self.assertEqual(code, 2)
        self.assertIn("账本不可读", buffer.getvalue())

    def test_tampered_ledger_cannot_erase_the_adoption_point(self) -> None:
        """只验 seq 的读取面会被"改一个 payload 字节"骗过：门必须读验证过的事件。"""
        from codist import dispatch
        from codist.ledger_core import LedgerError
        from codist.ledger_store import Ledger

        root = self.root_with_major()
        path = Ledger(root).path
        lines = path.read_text(encoding="utf-8").splitlines()
        tampered = []
        for line in lines:
            event = json.loads(line)
            # 把 @3 的 arch.registered 改成"没有 schema"：生效点被抹掉、哈希链已断。
            if event.get("type") == "arch.registered" and isinstance(event.get("payload"), dict):
                event["payload"].pop("schema", None)
                line = json.dumps(event, ensure_ascii=False, sort_keys=True)
            tampered.append(line)
        path.write_text("\n".join(tampered) + "\n", encoding="utf-8", newline="\n")
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.impact_gate(root, self.spec(root))
        self.assertIn("账本不可读", caught.exception.detail)
        with self.assertRaises((LedgerError, Exception)):
            dispatch.once(root, expected_stage="build", spec=self.spec(root),
                          runner=lambda _spec, _root: dispatch.RawResult(0, ""))

    def test_broken_ledger_refuses_dispatch(self) -> None:
        from codist import dispatch
        from codist.ledger_core import LedgerError
        from codist.ledger_store import Ledger

        root = self.root_with_major()
        Ledger(root).path.unlink()          # 当前段被删：读账本会失败
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.impact_gate(root, self.spec(root))
        self.assertEqual(caught.exception.kind, "io")
        self.assertIn("账本不可读", caught.exception.detail)
        # 整条 once 也是 fail-closed：读账本失败抛 LedgerError，不会静默放行。
        with self.assertRaises(LedgerError):
            dispatch.once(root, expected_stage="build", spec=self.spec(root),
                          runner=lambda _spec, _root: dispatch.RawResult(0, ""))

    def test_broken_ledger_refuses_milestone_close(self) -> None:
        from codist import closure
        from codist.ledger_store import Ledger

        root = self.root_with_major()
        Ledger(root).path.unlink()
        findings = closure._impact_hold_findings(Path(root), "M4")
        self.assertTrue(findings)
        self.assertIn("账本不可读", findings[0]["message"])

    def test_drawing_check_runs_the_gate(self) -> None:
        from codist.drawing_checks import run_checks
        from codist.ledger_store import Ledger

        root = self.root_with_major()
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-0001",
            "revision": 2,
            "milestone": "M4",
            "prd": {"id": "PRD-0001", "rev": 19, "hash": "a" * 64},
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {
                "arch": {"arch_id": "ARCH-0001", "revision": 4,
                         "hash": [event["payload"]["arch_hash"]
                                  for event in Ledger(root).events()
                                  if event["type"] == "arch.registered"][0]},
                "layers": [{"id": "domain"}],
                "modules": [{"id": "core_rule", "component": "core", "layer": "domain"}],
            },
            "tasks": [],
        }
        findings: list[dict[str, str]] = []
        run_checks(block, support.prd_block(), findings,
                   known_codes=KNOWN_REJECT_CODES,
                   ledger_events=Ledger(root).events(), root=root, today=date(2026, 11, 19))
        self.assertIn("E_IMPACT_HOLD", support.codes(findings))

    def test_milestone_close_runs_the_gate_before_collecting_evidence(self) -> None:
        from unittest import mock

        from codist import closure

        root = self.root_with_major()
        with mock.patch.object(closure, "_collect",
                               side_effect=AssertionError("hold 必须在证据收集之前判")):
            self.assertEqual(
                closure.confirm("M4", Path(root), now="2026-11-19T00:00:00+08:00"), 2
            )


class CodeTableTest(unittest.TestCase):
    def test_every_new_code_is_registered_with_a_fix(self) -> None:
        for code in NEW_CODES:
            with self.subTest(code=code):
                self.assertIn(code, DRAWING_CODES)
                self.assertTrue(DRAWING_CODES[code].fix.strip())
                self.assertEqual(DRAWING_CODES[code].severity, "block")

    def test_every_new_code_is_documented(self) -> None:
        doc = (Path(__file__).resolve().parents[1] / "docs" / "DRAWING-CODES.md").read_text(
            encoding="utf-8")
        for code in NEW_CODES:
            with self.subTest(code=code):
                self.assertIn(f"`{code}`", doc)

    def test_every_new_code_is_emitted_by_a_gate(self) -> None:
        """码不是装饰：每个新码都在某个门的源码里出现过。"""
        import importlib
        import inspect

        sources = {
            prefix: inspect.getsource(importlib.import_module(module))
            for prefix, module in (
                ("E_ARCH_LAYER_", "codist.arch_layers"),
                ("E_ARCH_SNAPSHOT_", "codist.arch_snapshot"),
                ("E_ARCH_REVISION_", "codist.arch_register"),
                ("E_ARCH_", "codist.arch_schema"),
                ("E_MS_", "codist.milestones"),
                ("E_IMPACT_", "codist.arch_impact"),
                ("E_REVIEW_DEBT_", "codist.review_debt"),
                ("E_PLACEHOLDER_", "codist.review_placeholder"),
                ("E_REVIEW_", "codist.review_placeholder"),
            )
        }
        for code in NEW_CODES:
            prefix = max((item for item in sources if code.startswith(item)),
                         key=len, default=None)
            with self.subTest(code=code):
                self.assertIsNotNone(prefix, f"{code} 没有归属模块")
                self.assertTrue(code in sources[prefix],
                                f"{code} 没在 {prefix} 归属模块的源码里出现")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()

