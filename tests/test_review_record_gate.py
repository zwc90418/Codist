"""统一注册门认 ``codist/review@2``：一处判定、四处接线（REQ-100 / REQ-131 / AC-156）。

缺陷现场（2026-11-16 复现）：

1. ``arch register`` / ``milestones confirm`` / 图纸注册门只拿
   ``review_placeholder.require_record`` 的 legacy 形状读 ``@2`` 报告，于是
   ``input.artifact{label,sha256,bytes_len,path}`` 被当成 legacy 的
   ``{kind,id,rev,hash}``，``artifact`` 与 ``scope`` 两处报缺项；
2. 就算过了形状，``review_checks._check_claimed_binding`` 对 ``kind != prd`` 会读
   ``review_store.registered_upstream_pins``（只读**已注册快照**），新版本在注册前
   永远拿不到自己的必需 pin → 「先评审后注册、先注册后评审」死锁。

本模块锁死修复后的口径：

- ``@2`` 报告交给 ``review_checks.gates``（唯一判定），必需 pin 由本次机器块声明
  的 ``pins`` 显式给出（``required_pins``），不再读快照；
- legacy ``@1`` 记录与 ``.placeholder.json`` 仍走 ``require_record``，历史注册不判红；
- ``@2`` 路径下 ``review_checks.gates`` 恰好调用一次。

所有夹具都在临时根里现造；不碰真实仓库的 ``ledger/``、``prd/REGISTRY.json``、
``arch/REGISTRY.json``、``reviews/``。
"""

from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from codist import (
    arch, arch_impact, arch_register, arch_schema, drawing_arch_pin, milestones,
    review_checks, review_placeholder, review_schema,
)
from codist.canonical import prd_hash
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests.registration_support import fixture_append

REPORT_AT = "2026-11-16T08:00:00+08:00"


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def codes(findings: list[dict[str, str]]) -> list[str]:
    return sorted({item["code"] for item in findings})


def paths(findings: list[dict[str, str]]) -> list[str]:
    return [item["path"] for item in findings]


def events(root: Path) -> list[dict]:
    ledger = Ledger(root)
    return ledger.events() if ledger.path.is_file() else []


def arch_review_lenses() -> dict:
    return {
        "biz": {"evidence": "The reviewed CLI covers the local registration workflow."},
        "break": {"evidence": "A rejected registration leaves the previous revision intact."},
        "arch": {"guards": {
            "entry_smoke": {"real_entry_e2e": True, "offline_external_isolation": True,
                            "evidence": [{"module": "cli", "observation": "An offline smoke test drives the actual entry."}]},
            "startup_config": {"centralized": True, "startup_validated": True,
                               "evidence": [{"module": "config", "observation": "Startup validates a single config source."}]},
            "narrow_design": {"narrow_flat": True, "responsibility_sliced": True,
                              "io_separated": True, "speculative_framework": False,
                              "evidence": [{"design_point": "registration boundary", "observation": "Parsing is separate from local I/O."}]},
            "simple_stack": {"overlapping_libraries": False, "unneeded_reimplementation": False,
                             "unneeded_distributed_components": False,
                             "evidence": [{"design_point": "dependency list", "observation": "The local CLI uses only the standard library."}]},
            "shared_writes": {"concurrent_shared_writes": False, "protected": False,
                              "evidence": [{"design_point": "local writer", "observation": "The reviewed path has one writer."}]},
        }},
    }


def report_of(
    root: Path,
    *,
    kind: str,
    artifact_id: str,
    revision: int,
    path: Path,
    pins: list[dict],
    scope: dict,
    coverage: dict | None = None,
    conclusion: str = "pass",
    findings: list[dict] | None = None,
    sha256: str | None = None,
) -> dict:
    """一份形状合法的 ``codist/review@2`` 报告，绑定 ``path`` 当前字节。"""
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    label = relative(root, path)
    report = {
        "schema": review_schema.SCHEMA,
        "type": kind,
        "mode": "delta",
        "stage": "已完工",
        "input": {
            "artifact": {
                "kind": kind,
                "id": artifact_id,
                "rev": revision,
                "label": f"{artifact_id} rev{revision}",
                "sha256": sha256 or actual,
                "bytes_len": len(raw),
                "path": label,
            },
            "pins": list(pins),
            "rubric": review_schema.RUBRIC,
            "materials": {label: actual},
        },
        "coverage": dict(coverage if coverage is not None else scope),
        "findings": list(findings or []),
        "exits": [],
        "conclusion": conclusion,
        "reviewer": {
            "by": "codex",
            "role": "independent-reviewer",
            "independence_declared": True,
        },
        "at": REPORT_AT,
        "brief": "夹具：@2 报告绑定本版字节、上游 pin 与机器块 scope。",
    }
    if kind == "arch":
        report["rubric"] = {"lenses": arch_review_lenses()}
    return report


def write_report(
    root: Path, artifact_id: str, revision: int, report: dict
) -> Path:
    target = review_placeholder.review_path(root, artifact_id, revision)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    return target


def write_arch_body(root: Path, block: dict) -> Path:
    path = root / "arch" / f"{block['arch_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(support.arch_markdown(block), encoding="utf-8", newline="\n")
    return path


def artifact_view(
    root: Path, path: Path, *, kind: str, artifact_id: str, revision: int,
    scope: dict,
) -> dict:
    """``review_record_gate`` 会造的独立 artifact（测试里直接喂给 gates 用）。"""
    raw = path.read_bytes()
    return {
        "kind": kind,
        "id": artifact_id,
        "rev": revision,
        "label": path.name,
        "path": relative(root, path),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes_len": len(raw),
        "scope": dict(scope),
    }


def prd_and_arch_root(root: Path, requirements: tuple[str, ...] = ("REQ-01", "REQ-02")) -> dict:
    """PRD rev19 已注册（正文 + 快照 + 账本）+ ARCH rev1 生效点。"""
    prd_block = support.prd_block(requirements)
    digest = prd_hash(prd_block)
    support.write_prd_registry(root, revision=19, prd_hash=digest)
    support.write_prd_history(root, revisions=(19,), requirements=requirements)
    return {"prd": prd_block, "prd_hash": digest}


# --------------------------------------------------------------------------- #
# ARCH
# --------------------------------------------------------------------------- #

ARCH_SCOPE = {"anchors": [], "req_refs": ["REQ-02"], "ac_refs": [], "tasks": []}
EMPTY_SCOPE = {field: [] for field in review_schema.COVERAGE_FIELDS}


class ArchRoot:
    """可注册的 ARCH 夹具：rev1 只覆盖 REQ-01，提交版覆盖 REQ-01/02。"""

    def __init__(
        self, root: Path, *, rev1_components: list[dict] | None = None,
        revision: int = 2, requirements: tuple[str, ...] = ("REQ-01", "REQ-02"),
    ) -> None:
        self.root = root
        self.revision = revision
        facts = prd_and_arch_root(root, requirements)
        support.write_clock_sources(root)
        self.prd_hash = facts["prd_hash"]
        pinned = {"id": "PRD-0001", "rev": 19, "hash": self.prd_hash}
        first = support.arch_block(revision=1, prd=pinned)
        if rev1_components is not None:
            first["components"] = rev1_components
        support.append_arch(root, first)
        self.block = support.arch_block(revision=revision, prd=pinned)
        self.path = write_arch_body(root, self.block)
        self.pins = [{
            "kind": "prd", "id": "PRD-0001", "rev": 19, "hash": self.prd_hash,
        }]

    def report(
        self, *, pins: list[dict] | None = None, scope: dict | None = None,
        **overrides: object,
    ) -> dict:
        return report_of(
            self.root,
            kind="arch",
            artifact_id="ARCH-0001",
            revision=self.revision,
            path=self.path,
            pins=self.pins if pins is None else pins,
            scope=ARCH_SCOPE if scope is None else scope,
            **overrides,  # type: ignore[arg-type]
        )

    def write_report(self, **overrides: object) -> Path:
        return write_report(
            self.root, "ARCH-0001", self.revision, self.report(**overrides)
        )

    def register(self) -> dict:
        return arch_register.register_file(self.path, self.root)


class ArchRegisterGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.fixture = ArchRoot(
            self.root,
            rev1_components=[{"id": "core", "req_refs": ["REQ-01"]}],
        )

    def test_t1_review2_pass_registers_an_unregistered_revision(self) -> None:
        """t1（死锁修复）：rev2 未注册、``@2`` pass → 注册成功，恰好多一条事件。"""
        self.assertNotIn(
            2, [
                event["payload"].get("revision")
                for event in events(self.root)
                if event.get("type") == "arch.registered"
            ],
        )
        self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())
        self.fixture.write_report()
        before = events(self.root)

        result = self.fixture.register()

        self.assertTrue(result["ok"], result.get("findings"))
        after = events(self.root)
        self.assertEqual(len(after), len(before) + 1)
        registered = [item for item in after if item["type"] == "arch.registered"]
        self.assertEqual(len(registered), 2)
        self.assertEqual(registered[-1]["payload"]["revision"], 2)
        self.assertTrue((self.root / "arch/ARCH-0001.rev2.md").is_file())

    def test_t2_review2_open_p1_is_refused_by_the_gate(self) -> None:
        """t2：``@2`` 带未闭环 P1 → 拒；码来自 gates，不是 legacy 形状。"""
        self.fixture.write_report(findings=[{
            "severity": "P1", "code": "E_FIELD_MISSING",
            "path": "/components/0", "message": "夹具：P1 未闭环",
        }])
        before = events(self.root)

        result = self.fixture.register()

        self.assertFalse(result["ok"])
        found = codes(result["findings"])
        self.assertIn("E_MILESTONE_NOT_READY", found)
        self.assertNotIn("E_REVIEW_RECORD_INCOMPLETE", found)
        self.assertEqual(events(self.root), before)
        self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())

    def test_t2b_review2_open_p0_is_refused_by_the_gate(self) -> None:
        """t2b：``@2`` 带未闭环 P0 → 同一张档位表拒绝，无事件。"""
        self.fixture.write_report(findings=[{
            "severity": "P0", "code": "E_FIELD_MISSING",
            "path": "/components/0", "message": "夹具：P0 未闭环",
        }])
        before = events(self.root)

        result = self.fixture.register()

        self.assertFalse(result["ok"])
        self.assertIn("E_MILESTONE_NOT_READY", codes(result["findings"]))
        self.assertNotIn("E_REVIEW_RECORD_INCOMPLETE", codes(result["findings"]))
        self.assertEqual(events(self.root), before)
        self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())

    def test_t3_review2_stale_sha256_is_refused(self) -> None:
        """t3：``@2`` 的 ``input.artifact.sha256`` 与文件字节不符 → 拒，无事件。"""
        self.fixture.write_report(sha256="0" * 64)
        before = events(self.root)

        result = self.fixture.register()

        self.assertFalse(result["ok"])
        self.assertIn("E_REVIEW_RECORD_STALE", codes(result["findings"]))
        self.assertEqual(events(self.root), before)
        self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())

    def test_t4_required_prd_pin_is_enforced(self) -> None:
        """t4：报告缺 prd pin / hash 与已注册 PRD 不符 → 拒绝码来自 pin 判定。"""
        cases = {
            "missing": ([],
                        lambda item: item["code"] == "E_FIELD_MISSING"
                        and item["path"].startswith("/input/pins")),
            "wrong-hash": ([{
                "kind": "prd", "id": "PRD-0001", "rev": 19, "hash": "0" * 64,
            }], lambda item: item["code"] in (
                "E_FIELD_MISSING", "E_REVIEW_RECORD_STALE",
            ) and item["path"].startswith("/input/pins")),
        }
        for name, (pins, matches) in cases.items():
            with self.subTest(name=name):
                self.fixture.write_report(pins=pins)
                before = events(self.root)
                result = self.fixture.register()
                self.assertFalse(result["ok"], result)
                self.assertTrue(
                    any(matches(item) for item in result["findings"]),
                    result["findings"],
                )
                self.assertNotIn("E_PLACEHOLDER_MISSING", codes(result["findings"]))
                self.assertEqual(events(self.root), before)
                self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())

    def test_t4b_explicit_required_pin_shape_is_validated(self) -> None:
        """P2（自评审 r1）：显式必需 pin 的坏形状不得漏过，也不得抛 TypeError。"""
        self.fixture.write_report()
        report = self.fixture.report()
        artifact = artifact_view(
            self.root, self.fixture.path, kind="arch", artifact_id="ARCH-0001",
            revision=2, scope=ARCH_SCOPE,
        )
        bad_pins = {
            "bool-rev": {"kind": "prd", "id": "PRD-0001", "rev": True,
                         "hash": self.fixture.prd_hash},
            "container-hash": {"kind": "prd", "id": "PRD-0001", "rev": 19,
                               "hash": []},
            "missing-key": {"kind": "prd", "id": "PRD-0001", "rev": 19},
            "kind-list": {"kind": [], "id": "PRD-0001", "rev": 19,
                          "hash": self.fixture.prd_hash},
            "kind-object": {"kind": {}, "id": "PRD-0001", "rev": 19,
                            "hash": self.fixture.prd_hash},
        }
        for name, pin in bad_pins.items():
            with self.subTest(name=name):
                verdict = review_checks.gates(
                    self.root, report=report, artifact=artifact,
                    required_pins=[pin],
                )["registration"]
                self.assertEqual(verdict["verdict"], "fail")
                self.assertTrue(
                    any(item["path"].startswith("/input/pins")
                        for item in verdict["findings"]),
                    verdict["findings"],
                )

    def test_t4c_report_side_bad_pin_shape_does_not_crash(self) -> None:
        """P2（自评审 r2）：报告侧坏 pin 不得在必需 pin 匹配时抛 TypeError。"""
        self.fixture.write_report(pins=[{
            "kind": "prd", "id": "PRD-0001", "rev": 19, "hash": [],
        }])
        before = events(self.root)

        result = self.fixture.register()

        self.assertFalse(result["ok"], result)
        self.assertIn("E_FIELD_MISSING", codes(result["findings"]))
        self.assertEqual(events(self.root), before)

    def test_t4d_projection_only_upstream_pin_is_refused(self) -> None:
        """P1（自评审 r3）：没有账本注册事件的“已注册版本”不能当上游 pin。"""
        prd = support.prd_block()
        prd["revision"] = 20
        digest = prd_hash(prd)
        snapshot = self.root / "prd" / "PRD-0001.rev20.json"
        snapshot.write_text(json.dumps({
            "schema": "codist/prd-artifact@1",
            "prd_id": "PRD-0001",
            "revision": 20,
            "prd_hash": digest,
            "digest": digest,
            "machine": prd,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        (self.root / "prd" / "REGISTRY.json").write_text(json.dumps({
            "schema": "codist/prd-registry@1",
            "entries": [{
                "prd_id": "PRD-0001", "revision": 20, "prd_hash": digest,
            }],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        findings: list[dict[str, str]] = []
        # 账本里只有 rev19 的事件；rev20 只有投影 + 快照。
        review_checks._check_pins(
            self.root,
            [{"kind": "prd", "id": "PRD-0001", "rev": 20, "hash": digest}],
            findings,
        )
        self.assertIn("E_REVIEW_RECORD_STALE", codes(findings))
        self.assertTrue(
            any("账本" in item["message"] for item in findings), findings
        )

    def test_t4e_projection_pin_for_another_id_is_refused(self) -> None:
        """P1（自评审 r4）：同类已有事件时，另一个 id 的纯投影版本不能当上游。"""
        prd = support.prd_block()
        prd["prd_id"] = "PRD-0002"
        prd["revision"] = 1
        digest = prd_hash(prd)
        (self.root / "prd" / "PRD-0002.rev1.json").write_text(json.dumps({
            "schema": "codist/prd-artifact@1",
            "prd_id": "PRD-0002",
            "revision": 1,
            "prd_hash": digest,
            "digest": digest,
            "machine": prd,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        registry_path = self.root / "prd" / "REGISTRY.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        registry["entries"].append({
            "prd_id": "PRD-0002", "revision": 1, "prd_hash": digest,
        })
        registry_path.write_text(
            json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )
        findings: list[dict[str, str]] = []
        # 账本有 PRD-0001 的注册事件，但 PRD-0002 只有投影 + 快照。
        review_checks._check_pins(
            self.root,
            [{"kind": "prd", "id": "PRD-0002", "rev": 1, "hash": digest}],
            findings,
        )
        self.assertIn("E_REVIEW_RECORD_STALE", codes(findings))
        self.assertTrue(
            any("投影" in item["message"] for item in findings), findings
        )

    def test_t4f_conflicting_events_on_the_artifact_itself_are_refused(self) -> None:
        """P1（自评审 r4）：被评制品自己的冲突事件也不能 last-wins。"""
        root = Path(self._tmp.name) / "conflict-artifact"
        root.mkdir()
        prd = support.prd_block()
        prd["revision"] = 1
        digest = prd_hash(prd)
        snapshot = root / "prd" / "PRD-0001.rev1.json"
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_text(json.dumps({
            "schema": "codist/prd-artifact@1",
            "prd_id": "PRD-0001",
            "revision": 1,
            "prd_hash": digest,
            "digest": digest,
            "machine": prd,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        (root / "prd" / "REGISTRY.json").write_text(json.dumps({
            "schema": "codist/prd-registry@1",
            "entries": [{
                "prd_id": "PRD-0001", "revision": 1, "prd_hash": digest,
            }],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        support.append_prd(root, 1, digest="b" * 64)
        support.append_prd(root, 1, digest=digest)
        scope = {
            "anchors": [], "req_refs": ["REQ-01", "REQ-02"],
            "ac_refs": [], "tasks": [],
        }
        report = report_of(
            root, kind="prd", artifact_id="PRD-0001", revision=1,
            path=snapshot, pins=[], scope=scope,
        )

        result = review_checks.bind_inputs(root, report, scope)

        self.assertFalse(result["ok"], result)
        self.assertIn("E_REVIEW_RECORD_STALE", codes(result["findings"]))

    def test_t4g_registration_requires_an_event_for_every_upstream_pin(self) -> None:
        """P1（自评审 r5）：注册门要求上游 pin 有账本事件，整类无事件也不放过。"""
        root = Path(self._tmp.name) / "no-prd-events"
        prd = support.prd_block()
        digest = prd_hash(prd)
        support.write_prd_registry(root, revision=19, prd_hash=digest)
        (root / "prd" / "PRD-0001.rev19.json").write_text(json.dumps({
            "schema": "codist/prd-artifact@1",
            "prd_id": "PRD-0001",
            "revision": 19,
            "prd_hash": digest,
            "digest": digest,
            "machine": prd,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        pinned = {"id": "PRD-0001", "rev": 19, "hash": digest}
        first = support.arch_block(revision=1, prd=pinned)
        first["components"] = [{"id": "core", "req_refs": ["REQ-01"]}]
        support.append_arch(root, first)  # 只有 arch 事件；没有任何 prd.registered
        block = support.arch_block(revision=2, prd=pinned)
        path = write_arch_body(root, block)
        report = report_of(
            root, kind="arch", artifact_id="ARCH-0001", revision=2,
            path=path,
            pins=[{"kind": "prd", "id": "PRD-0001", "rev": 19, "hash": digest}],
            scope=ARCH_SCOPE,
        )
        write_report(root, "ARCH-0001", 2, report)
        before = events(root)

        result = arch_register.register_file(path, root)

        self.assertFalse(result["ok"], result)
        self.assertIn("E_REVIEW_RECORD_STALE", codes(result["findings"]))
        self.assertEqual(events(root), before)
        self.assertFalse((root / "arch/ARCH-0001.rev2.md").exists())

    def test_t5_empty_artifact_scope_is_refused(self) -> None:
        """t5：本版没有新增 REQ（scope.req_refs 空）→ 拒 ``/artifact/scope``。"""
        root = Path(self._tmp.name) / "empty-scope"
        fixture = ArchRoot(root)
        fixture.block["title"] = "只改标题"
        write_arch_body(root, fixture.block)
        fixture.write_report(
            pins=[],
            scope=EMPTY_SCOPE,
            coverage={"anchors": [], "req_refs": ["REQ-01", "REQ-02"],
                      "ac_refs": [], "tasks": []},
        )
        before = events(root)

        result = fixture.register()

        self.assertFalse(result["ok"], result)
        [scope_finding] = [item for item in result["findings"] if item["path"] == "/artifact/scope"]
        self.assertEqual(scope_finding["code"], "E_FIELD_MISSING")
        self.assertIn("本版没有可确定评审范围的组件 REQ 归属变化或 layers/modules 变更",
                      scope_finding["message"])
        self.assertNotIn("E_REVIEW_RECORD_INCOMPLETE", codes(result["findings"]))
        self.assertEqual(events(root), before)

    def test_layer_change_requires_req94_coverage(self) -> None:
        root = Path(self._tmp.name) / "layer-change"
        fixture = ArchRoot(root, requirements=("REQ-01", "REQ-02", "REQ-94"))
        fixture.block["layers"][0]["definition"] = "领域层定义调整"
        write_arch_body(root, fixture.block)
        scope = dict(EMPTY_SCOPE, req_refs=["REQ-94"])
        fixture.write_report(scope=scope, coverage=EMPTY_SCOPE)
        before = events(root)
        result = fixture.register()
        self.assertFalse(result["ok"], result)
        self.assertTrue(any(item["path"] == "/coverage/req_refs" and "REQ-94" in item["message"]
                            for item in result["findings"]), result)
        self.assertEqual(events(root), before)
        fixture.write_report(scope=scope)
        result = fixture.register()
        self.assertTrue(result["ok"], result)

    def test_layer_change_reuses_verified_prd_and_blocks_unreadable_prd(self) -> None:
        root = Path(self._tmp.name) / "layer-change-prd-read"
        fixture = ArchRoot(root, requirements=("REQ-01", "REQ-02", "REQ-94"),
                           rev1_components=[{"id": "core", "req_refs": ["REQ-01"]}])
        fixture.block["layers"][0]["definition"] = "领域层定义调整"
        write_arch_body(root, fixture.block)
        fixture.write_report(scope=ARCH_SCOPE)
        before = events(root)
        prd_path = root / "prd/PRD-0001.md"
        read_text = Path.read_text

        for first_read_succeeds in (True, False):
            with self.subTest(first_read_succeeds=first_read_succeeds):
                prd_reads = []

                def read_once(path, *args, **kwargs):
                    if path == prd_path:
                        prd_reads.append(path)
                        if not first_read_succeeds or len(prd_reads) > 1:
                            raise OSError("fixture: pinned PRD body unavailable")
                    return read_text(path, *args, **kwargs)

                with mock.patch.object(Path, "read_text", read_once):
                    result = fixture.register()
                self.assertEqual(prd_reads, [prd_path])
                self.assertFalse(result["ok"], result)
                self.assertNotIn("W_ARCH_SCOPE_UNRESOLVED", codes(result["warnings"]))
                if first_read_succeeds:
                    self.assertTrue(any(item["path"] == "/coverage/req_refs" and "REQ-94" in item["message"]
                                        for item in result["findings"]), result)
                else:
                    self.assertIn("E_ARCH_REQ_UNREADABLE", codes(result["findings"]))
                    prd_reads.clear()
                    with mock.patch.object(Path, "read_text", read_once):
                        gate = arch_register._placeholder_findings(fixture.block, root, path=fixture.path)
                    self.assertEqual(prd_reads, [prd_path])
                    self.assertEqual(codes(gate), ["E_ARCH_REQ_UNREADABLE"])
                self.assertEqual(events(root), before)
                self.assertFalse((root / "arch/ARCH-0001.rev2.md").exists())

    def test_layer_change_without_req94_reports_unresolved_scope(self) -> None:
        root = Path(self._tmp.name) / "layer-change-no-req94"
        fixture = ArchRoot(root)
        fixture.block["layers"][0]["definition"] = "领域层定义调整"
        write_arch_body(root, fixture.block)
        fixture.write_report(scope=EMPTY_SCOPE, coverage=dict(EMPTY_SCOPE, req_refs=["REQ-01"]))

        result = fixture.register()

        self.assertEqual([(item["code"], item["path"]) for item in result["findings"]],
                         [("E_FIELD_MISSING", "/artifact/scope")])
        [warning] = result["warnings"]
        self.assertEqual((warning["code"], warning["severity"]), ("W_ARCH_SCOPE_UNRESOLVED", "warn"))

    def test_t1b_crlf_source_bytes_are_the_reviewed_bytes(self) -> None:
        """P2（自评审 r1）：CRLF 源文件不得因为换行归一化误报 stale。"""
        raw = self.fixture.path.read_bytes().replace(b"\n", b"\r\n")
        self.assertTrue(b"\r\n" in raw)
        self.fixture.path.write_bytes(raw)
        self.fixture.write_report()

        result = self.fixture.register()

        self.assertTrue(result["ok"], result.get("findings"))
        registered = [item for item in events(self.root)
                      if item["type"] == "arch.registered"]
        self.assertEqual(registered[-1]["payload"]["revision"], 2)

    def test_t1c_tampered_previous_snapshot_is_refused(self) -> None:
        """P1（自评审 r1）：差集的“上一版”必须先钉回注册内容。"""
        previous = self.root / "arch" / "ARCH-0001.rev1.md"
        block, problems = arch_schema.parse(
            previous.read_text(encoding="utf-8")
        )
        self.assertIsNotNone(block)
        self.assertEqual(problems, [])
        assert block is not None
        block["title"] = "被篡改的上一版（req_refs 不变）"
        previous.write_text(
            support.arch_markdown(block), encoding="utf-8", newline="\n"
        )
        self.fixture.write_report()
        before = events(self.root)

        result = self.fixture.register()

        self.assertFalse(result["ok"], result)
        self.assertIn("E_FIELD_MISSING", codes(result["findings"]))
        self.assertIn("/artifact/scope", paths(result["findings"]))
        self.assertEqual(events(self.root), before)
        self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())

    def test_t1d_projection_only_revision_cannot_shrink_the_scope(self) -> None:
        """P1（自评审 r2）：上一版必须来自账本事件，投影不能补造注册事实。"""
        root = Path(self._tmp.name) / "projection"
        fixture = ArchRoot(
            root,
            rev1_components=[{"id": "core", "req_refs": ["REQ-01"]}],
            revision=3,
        )
        # 往投影里塞一个「没有 arch.registered 事件」的 rev2：范围 {REQ-02}。
        fake = support.arch_block(revision=2, prd=fixture.block["prd"])
        fake["components"] = [{"id": "review", "req_refs": ["REQ-02"]}]
        (root / "arch" / "ARCH-0001.rev2.md").write_text(
            support.arch_markdown(fake), encoding="utf-8", newline="\n",
        )
        (root / "arch" / "REGISTRY.json").write_text(json.dumps({
            "schema": "codist/arch-registry@1",
            "archs": [{
                "arch_id": "ARCH-0001",
                "revision": 2,
                "arch_hash": arch_schema.content_digest(fake),
            }],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        # 若拿伪 rev2 当上一版，差集只剩 REQ-01，这份报告会“刚好覆盖”。
        fixture.write_report(
            scope={"anchors": [], "req_refs": ["REQ-01"], "ac_refs": [], "tasks": []},
        )
        before = events(root)

        result = fixture.register()

        self.assertFalse(result["ok"], result)
        self.assertIn("E_FIELD_MISSING", codes(result["findings"]))
        self.assertIn("/coverage/req_refs", paths(result["findings"]))
        self.assertEqual(events(root), before)
        self.assertFalse((root / "arch/ARCH-0001.rev3.md").exists())

    def test_t1e_conflicting_registration_events_are_refused(self) -> None:
        """P1（自评审 r3）：同一 rev 的冲突注册事件不得按最后一条静默取胜。"""
        fixture_append(Ledger(self.root),
            "arch.registered",
            {"role": "validator", "id": "codist.arch"},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1},
            {
                "schema": "codist/arch@3",
                "arch_id": "ARCH-0001",
                "revision": 1,
                "arch_hash": "a" * 64,
                "prd": self.fixture.block["prd"],
                "snapshot": {
                    "path": "arch/ARCH-0001.rev1.md",
                    "sha256": sha256_of(self.root / "arch/ARCH-0001.rev1.md"),
                },
            },
        )
        self.fixture.write_report()
        before = events(self.root)

        result = self.fixture.register()

        self.assertFalse(result["ok"], result)
        self.assertIn("E_FIELD_MISSING", codes(result["findings"]))
        self.assertIn("/artifact/scope", paths(result["findings"]))
        self.assertEqual(events(self.root), before)
        self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())

    def test_t12_review2_path_calls_the_single_gate_once(self) -> None:
        """t12：``@2`` 路径下 ``review_checks.gates`` 恰好被调用一次。"""
        self.fixture.write_report()
        with mock.patch.object(
            review_checks, "gates", wraps=review_checks.gates,
        ) as spy:
            result = self.fixture.register()
        self.assertTrue(result["ok"], result.get("findings"))
        self.assertEqual(spy.call_count, 1, spy.call_args_list)


class PinOnlyRegistrationTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def repin(self, *, change_reqs: bool = False,
              requirements: tuple[str, ...] = ("REQ-01", "REQ-02")) -> ArchRoot:
        fixture = ArchRoot(
            self.root,
            rev1_components=[{"id": "core", "req_refs": ["REQ-01"]}]
            if change_reqs else None,
            requirements=requirements,
        )
        revision = 20
        digest = prd_hash({**support.prd_block(requirements), "revision": revision})
        support.write_prd_registry(self.root, revision=revision, prd_hash=digest)
        support.write_prd_history(self.root, revisions=(19, revision), requirements=requirements)
        fixture.block["prd"] = {"id": "PRD-0001", "rev": revision, "hash": digest}
        fixture.block["confirmation"] = {"by": "operator", "at": REPORT_AT}
        write_arch_body(self.root, fixture.block)
        return fixture

    def register(self, fixture: ArchRoot) -> tuple[int, dict]:
        out = io.StringIO()
        with redirect_stdout(out):
            code = arch.main([
                "register", str(fixture.path), "--root", str(self.root), "--json",
            ])
        return code, json.loads(out.getvalue())

    def assert_rejected(self, fixture: ArchRoot, finding_path: str, finding_code: str) -> None:
        before = events(self.root)
        code, result = self.register(fixture)
        self.assertEqual(code, 2, result)
        self.assertFalse(result["ok"], result)
        self.assertIn((finding_path, finding_code), {
            (finding["path"], finding["code"]) for finding in result["findings"]
        })
        self.assertEqual(events(self.root), before)
        self.assertFalse((self.root / "arch/ARCH-0001.rev2.md").exists())

    def test_repin_with_latest_prd_registers(self) -> None:
        fixture = self.repin()
        pins = [{"kind": "prd", **fixture.block["prd"]}]
        fixture.write_report(pins=pins, scope=EMPTY_SCOPE)
        checked = arch_register.check_report(fixture.path, self.root, require_review_record=True)
        self.assertEqual(checked["findings"], [])
        before = events(self.root)

        code, result = self.register(fixture)

        self.assertEqual(code, 0, result)
        self.assertTrue(result["ok"], result)
        appended = events(self.root)[len(before):]
        self.assertEqual([event["type"] for event in appended], ["arch.registered"])
        self.assertEqual(appended[0]["payload"]["prd"], fixture.block["prd"])

    def test_repin_with_deleted_component_is_refused(self) -> None:
        fixture = self.repin(requirements=("REQ-01", "REQ-02", "REQ-94"))
        fixture.block["components"] = [
            component for component in fixture.block["components"] if component["id"] != "review"
        ]
        for module in fixture.block["modules"]:
            if module["component"] == "review":
                module["component"] = "core"
        write_arch_body(self.root, fixture.block)
        pins = [{"kind": "prd", **fixture.block["prd"]}]
        fixture.write_report(pins=pins, scope=EMPTY_SCOPE)

        checked = arch_register.check_report(fixture.path, self.root)
        self.assertEqual(checked["findings"], [])
        self.assertIn("W_ARCH_REQ_UNCOVERED", codes(checked["warnings"]))
        checked = arch_register.check_report(fixture.path, self.root, require_review_record=True)
        missing = [finding["message"] for finding in checked["findings"]
                   if (finding["code"], finding["path"]) == ("E_FIELD_MISSING", "/coverage/req_refs")]
        self.assertEqual(len(missing), 2, checked)
        for req in ("REQ-02", "REQ-94"):
            self.assertTrue(any(req in message for message in missing), missing)
        self.assert_rejected(fixture, "/coverage/req_refs", "E_FIELD_MISSING")

        fixture.write_report(pins=pins, scope=dict(EMPTY_SCOPE, req_refs=["REQ-94"]))
        checked = arch_register.check_report(fixture.path, self.root, require_review_record=True)
        [missing_req] = [finding for finding in checked["findings"] if finding["path"] == "/coverage/req_refs"]
        self.assertIn("REQ-02", missing_req["message"])
        self.assertNotIn("REQ-94", missing_req["message"])
        self.assert_rejected(fixture, "/coverage/req_refs", "E_FIELD_MISSING")

        before = events(self.root)
        fixture.write_report(pins=pins, scope=dict(EMPTY_SCOPE, req_refs=["REQ-02", "REQ-94"]))
        code, result = self.register(fixture)
        self.assertEqual(code, 0, result)
        self.assertEqual([event["type"] for event in events(self.root)[len(before):]], ["arch.registered"])

    def test_component_change_without_repin_is_refused(self) -> None:
        fixture = ArchRoot(self.root)
        fixture.block["components"][0]["rejects"].append("无审计记录的变更")
        write_arch_body(self.root, fixture.block)
        fixture.write_report(scope=EMPTY_SCOPE)

        self.assert_rejected(fixture, "/artifact/scope", "E_FIELD_MISSING")

    def test_revision_bump_without_repin_is_refused(self) -> None:
        fixture = ArchRoot(self.root)
        fixture.write_report(scope=EMPTY_SCOPE)

        self.assert_rejected(fixture, "/artifact/scope", "E_FIELD_MISSING")

    def test_repin_with_previous_prd_is_refused(self) -> None:
        fixture = self.repin()
        fixture.write_report(pins=fixture.pins, scope=EMPTY_SCOPE)
        self.assert_rejected(fixture, "/input/pins/0", "E_REVIEW_RECORD_STALE")

    def test_repin_without_pins_is_refused(self) -> None:
        fixture = self.repin()
        fixture.write_report(pins=[], scope=EMPTY_SCOPE)
        self.assert_rejected(fixture, "/input/pins", "E_FIELD_MISSING")

    def test_req_delta_still_needs_coverage(self) -> None:
        fixture = self.repin(change_reqs=True)
        fixture.write_report(
            pins=[{"kind": "prd", **fixture.block["prd"]}], coverage=EMPTY_SCOPE,
        )
        self.assert_rejected(fixture, "/coverage/req_refs", "E_FIELD_MISSING")

    def test_pin_only_does_not_waive_report_shape_or_independence(self) -> None:
        fixture = self.repin()
        report = fixture.report(pins=[{"kind": "prd", **fixture.block["prd"]}], scope=EMPTY_SCOPE)
        report["reviewer"]["independence_declared"] = False
        write_report(self.root, "ARCH-0001", fixture.revision, report)
        self.assert_rejected(fixture, "/reviewer/independence_declared", "E_CAPABILITY")
        report["reviewer"]["independence_declared"] = True
        report["coverage"] = None
        write_report(self.root, "ARCH-0001", fixture.revision, report)
        self.assert_rejected(fixture, "/coverage", "E_FIELD_MISSING")

    def test_repin_checks_every_declared_pin(self) -> None:
        fixture = self.repin()
        current = {"kind": "prd", **fixture.block["prd"]}
        for invalid, code in (
            ({**current, "kind": "unknown"}, "E_TYPE_MISMATCH"),
            ({**current, "id": "PRD-9999"}, "E_REVIEW_RECORD_STALE"),
            ({**current, "hash": "0" * 64}, "E_REVIEW_RECORD_STALE"),
        ):
            with self.subTest(pin=invalid):
                fixture.write_report(pins=[current, invalid], scope=EMPTY_SCOPE)
                self.assert_rejected(fixture, "/input/pins/1", code)


# --------------------------------------------------------------------------- #
# 里程碑
# --------------------------------------------------------------------------- #


class MilestonesRoot:
    """可确认的 plan 夹具：PRD rev19 + ARCH rev1 三方 pin 一致；plan 未确认。"""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.facts = support.milestones_confirm_root(root)
        # 计划 pin 的 prd 内容哈希要能由已注册快照复核：补上 rev19 的快照。
        support.write_prd_history(root, revisions=(19,))
        self.block = self.facts["plan"]
        self.prd_hash = self.facts["digest"]
        self.arch_hash = self.facts["arch"]["digest"]
        self.path = root / "docs" / "MILESTONES.draft.md"
        self.pins = [
            {"kind": "prd", "id": "PRD-0001", "rev": 19, "hash": self.prd_hash},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": self.arch_hash},
        ]
        self.scope = {
            "anchors": [], "req_refs": ["REQ-01", "REQ-02"],
            "ac_refs": [], "tasks": [],
        }

    def report(
        self, *, pins: list[dict] | None = None, scope: dict | None = None,
        **overrides: object,
    ) -> dict:
        return report_of(
            self.root,
            kind="milestones",
            artifact_id="MILESTONES",
            revision=1,
            path=self.path,
            pins=self.pins if pins is None else pins,
            scope=self.scope if scope is None else scope,
            **overrides,  # type: ignore[arg-type]
        )

    def write_report(self, **overrides: object) -> Path:
        return write_report(
            self.root, "MILESTONES", 1, self.report(**overrides)
        )

    def confirm(self) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = milestones.main(["confirm", "--root", str(self.root)])
        return code, out.getvalue(), err.getvalue()


class MilestonesReviewGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.fixture = MilestonesRoot(self.root)

    def _confirmed(self) -> list[dict]:
        return [item for item in events(self.root)
                if item["type"] == "milestones.confirmed"]

    def test_t6_review2_pass_confirms_an_unregistered_plan(self) -> None:
        """t6：新 plan rev 未注册 + ``@2`` pass → 确认成功、写事件与产物。"""
        self.assertEqual(self._confirmed(), [])
        self.fixture.write_report()

        code, out, err = self.fixture.confirm()

        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self._confirmed()), 1)
        self.assertTrue((self.root / "docs" / "plan.milestones.json").is_file())

    def test_t7_wrong_arch_pin_hash_is_refused(self) -> None:
        """t7：报告 pin 的 arch hash 与已注册 ARCH 不符 → 拒绝，不写事件。"""
        self.fixture.write_report(pins=[
            self.fixture.pins[0],
            {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": "0" * 64},
        ])

        code, out, err = self.fixture.confirm()

        self.assertEqual(code, 2, out + err)
        self.assertIn("E_REVIEW_RECORD_STALE", out)
        self.assertEqual(self._confirmed(), [])
        self.assertFalse((self.root / "docs" / "plan.milestones.json").exists())

    def test_pin_only_plan_pin_requires_ledger_digest(self) -> None:
        self.fixture.write_report()
        code, out, err = self.fixture.confirm()
        self.assertEqual(code, 0, out + err)
        confirmed = self._confirmed()[-1]
        payload = dict(confirmed["payload"])
        digest = payload.pop("plan_digest")
        pin = {"kind": "milestones", "id": "PLAN", "rev": 1, "hash": digest}
        findings: list[dict[str, str]] = []
        review_checks._check_pins(self.root, [pin], findings, require_events=True, pin_only=True)
        self.assertEqual(findings, [])

        fixture_append(Ledger(self.root),
            "milestones.confirmed", confirmed["actor"], {**confirmed["object"], "rev": 2}, payload,
        )
        review_checks._check_pins(
            self.root, [{**pin, "rev": 2}], findings, require_events=True, pin_only=True,
        )
        self.assertEqual(codes(findings), ["E_REVIEW_RECORD_STALE"])
        self.assertIn("plan_digest", findings[0]["message"])


# --------------------------------------------------------------------------- #
# 图纸
# --------------------------------------------------------------------------- #


class DrawingRoot:
    """一张未注册的 ``@6`` 图纸：PRD rev19 + ARCH rev1 已注册，任务 traces 非空。"""

    def __init__(self, root: Path) -> None:
        self.root = root
        facts = prd_and_arch_root(root)
        self.prd_hash = facts["prd_hash"]
        pinned = {"id": "PRD-0001", "rev": 19, "hash": self.prd_hash}
        installed = support.append_arch(
            root, support.arch_block(prd=pinned)
        )
        self.arch_hash = installed["digest"]
        traces = {"prd": pinned, "req_refs": [], "ac_refs": []}
        self.block = {
            "schema": "codist/drawing@6",
            "drawing_id": "DRW-0001",
            "revision": 1,
            "prd": pinned,
            "architecture": {
                "arch": {
                    "arch_id": "ARCH-0001",
                    "revision": 1,
                    "hash": self.arch_hash,
                },
                "modules": [{"id": "core_rule", "component": "core", "layer": "domain"}],
                "layers": [],
                "entrypoints": [],
            },
            "tasks": [
                {"task_id": "T01", "depends_on": [], "traces": {**traces, "req_refs": ["REQ-01"],
                                              "ac_refs": ["AC-01"]}},
                {"task_id": "T02", "depends_on": [], "traces": {**traces, "req_refs": ["REQ-02"],
                                              "ac_refs": ["AC-02"]}},
            ],
        }
        self.path = root / "drawings" / "DRW-0001.md"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            "```codist-drawing\n"
            + json.dumps(self.block, ensure_ascii=False, indent=2)
            + "\n```\n",
            encoding="utf-8", newline="\n",
        )
        self.pins = [
            {"kind": "prd", "id": "PRD-0001", "rev": 19, "hash": self.prd_hash},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": self.arch_hash},
        ]
        self.scope = {
            "anchors": [],
            "req_refs": ["REQ-01", "REQ-02"],
            "ac_refs": ["AC-01", "AC-02"],
            "tasks": ["T01", "T02"],
        }

    def report(
        self, *, pins: list[dict] | None = None, scope: dict | None = None,
        **overrides: object,
    ) -> dict:
        return report_of(
            self.root,
            kind="drawing",
            artifact_id="DRW-0001",
            revision=1,
            path=self.path,
            pins=self.pins if pins is None else pins,
            scope=self.scope if scope is None else scope,
            **overrides,  # type: ignore[arg-type]
        )

    def write_report(self, **overrides: object) -> Path:
        return write_report(self.root, "DRW-0001", 1, self.report(**overrides))

    def gate(self) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        with mock.patch.object(arch_impact, "check_hold", lambda *_a, **_k: []):
            drawing_arch_pin.check_impact_gate(
                self.block, findings, self.root,
                events=support.events(self.root),
            )
        return findings


class DrawingReviewGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.fixture = DrawingRoot(self.root)

    def test_t8_review2_pass_opens_an_unregistered_drawing(self) -> None:
        """t8：新图未注册 + ``@2`` pass → 注册门放行（无 findings）。"""
        self.assertFalse(any(
            item.get("type") == "drawing.validated"
            and item.get("payload", {}).get("drawing_id") == "DRW-0001"
            for item in events(self.root)
        ))
        self.fixture.write_report()

        findings = self.fixture.gate()

        self.assertEqual(findings, [])

    def test_t8b_submitted_block_must_match_the_reviewed_file(self) -> None:
        """P1（自评审 r1）：评审 A 却提交内容不同的 B → 拒，不得拿 A 的字节放行。"""
        self.fixture.write_report()
        submitted = json.loads(json.dumps(self.fixture.block))
        submitted["tasks"][0]["steps"] = [{"action": "被替换的实施步骤"}]
        self.assertNotEqual(
            drawing_hash(submitted), drawing_hash(self.fixture.block)
        )
        findings: list[dict[str, str]] = []
        with mock.patch.object(arch_impact, "check_hold", lambda *_a, **_k: []):
            drawing_arch_pin.check_impact_gate(
                submitted, findings, self.root,
                events=support.events(self.root),
            )
        self.assertIn("E_REVIEW_RECORD_STALE", codes(findings))
        self.assertTrue(
            any(item["path"] == "/artifact/path" for item in findings),
            findings,
        )

    def test_t9_missing_arch_pin_is_refused(self) -> None:
        """t9：报告缺 ARCH pin → 拒绝；码来自 pin 判定。"""
        self.fixture.write_report(pins=[self.fixture.pins[0]])

        findings = self.fixture.gate()

        self.assertIn("E_FIELD_MISSING", codes(findings))
        self.assertTrue(
            any(item["path"].startswith("/input/pins") for item in findings),
            findings,
        )
        self.assertNotIn("E_PLACEHOLDER_MISSING", codes(findings))


# --------------------------------------------------------------------------- #
# legacy 不回归
# --------------------------------------------------------------------------- #


class LegacyReviewGateTest(unittest.TestCase):
    """``@2`` 之外的两条路仍走 ``require_record``，且**不**调用 ``gates``。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.block = support.arch_block(revision=2)
        self.digest = arch_schema.content_digest(self.block)

    def _findings(self) -> list[dict[str, str]]:
        with mock.patch.object(
            review_checks, "gates",
            side_effect=AssertionError("legacy 记录/占位不得走 review_checks.gates"),
        ) as spy:
            findings = arch_register._placeholder_findings(self.block, self.root)
        self.assertEqual(spy.call_count, 0)
        return findings

    def test_t10_placeholder_only_still_passes(self) -> None:
        support.write_placeholder(
            self.root, kind="arch", artifact_id="ARCH-0001", revision=2,
            digest=self.digest,
        )
        self.assertEqual(self._findings(), [])

    def test_t10_legacy_review_record_still_passes(self) -> None:
        record = {
            "schema": "codist/review@1",
            "artifact": {
                "kind": "arch", "id": "ARCH-0001", "rev": 2, "hash": self.digest,
            },
            "conclusion": "pass",
            "reviewer": {
                "by": "codex",
                "role": "independent-reviewer",
                "independence_declared": True,
            },
            "at": REPORT_AT,
            "scope": {"requirements": ["REQ-01"]},
        }
        target = review_placeholder.review_path(self.root, "ARCH-0001", 2)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
        self.assertEqual(self._findings(), [])

    def test_t10_legacy_review_record_is_read_exactly_once(self) -> None:
        record = {
            "schema": "codist/review@1",
            "artifact": {
                "kind": "arch", "id": "ARCH-0001", "rev": 2, "hash": self.digest,
            },
            "conclusion": "pass",
            "reviewer": {
                "by": "codex",
                "role": "independent-reviewer",
                "independence_declared": True,
            },
            "at": REPORT_AT,
            "scope": {"requirements": ["REQ-01"]},
        }
        target = review_placeholder.review_path(self.root, "ARCH-0001", 2)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
        reads: list[str] = []
        real_read_bytes, real_read_text = Path.read_bytes, Path.read_text

        def spy_bytes(path_self: Path, *args, **kwargs):
            if path_self.resolve() == target.resolve():
                reads.append("bytes")
            return real_read_bytes(path_self, *args, **kwargs)

        def spy_text(path_self: Path, *args, **kwargs):
            if path_self.resolve() == target.resolve():
                reads.append("text")
            return real_read_text(path_self, *args, **kwargs)

        with mock.patch.object(Path, "read_bytes", spy_bytes), mock.patch.object(Path, "read_text", spy_text):
            self.assertEqual(self._findings(), [])
        self.assertEqual(reads, ["bytes"], "legacy report must be consumed from the gate's single byte read")

    def test_t10_unreadable_legacy_report_is_incomplete_not_missing(self) -> None:
        record = {
            "schema": "codist/review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 2, "hash": self.digest},
            "conclusion": "pass",
            "reviewer": {"by": "codex", "role": "independent-reviewer", "independence_declared": True},
            "at": REPORT_AT,
            "scope": {"requirements": ["REQ-01"]},
        }
        target = review_placeholder.review_path(self.root, "ARCH-0001", 2)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(record), encoding="utf-8")
        real_read_bytes = Path.read_bytes

        def deny_report(path_self: Path, *args, **kwargs):
            if path_self.resolve() == target.resolve():
                raise PermissionError("denied")
            return real_read_bytes(path_self, *args, **kwargs)

        with mock.patch.object(Path, "read_bytes", deny_report):
            findings = self._findings()
        self.assertIn("E_REVIEW_RECORD_INCOMPLETE", codes(findings))
        self.assertNotIn("E_PLACEHOLDER_MISSING", codes(findings))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
