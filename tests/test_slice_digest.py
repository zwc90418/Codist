"""M7B T2（REQ-154 / AC-180 c1..c4）：切片摘要、写死订阅集与 fail-closed 边界测试。"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from codist import (  # noqa: E402
    arch_evidence,
    arch_schema,
    canonical,
    drawing_arch_pin,
    drawing_registry,
    ledger_store,
    prd_revision,
    review_checks,
    slice_digest,
)
from tests.registration_support import fixture_append


def _sample_glossary_entry(term: str, definition: str) -> dict[str, Any]:
    return {
        "term": term,
        "definition": definition,
        "writer": "codist.slice_digest",
        "when": "上游 pin 校验时",
        "fields": "pinned_digest,latest_digest",
        "empty_state": "空切片拒绝",
        "source_refs": ["codist/001#01"],
    }


def _sample_prd(
    *,
    schema: str = "codist/prd@2",
    rev: int = 1,
    req1_stmt: str = "使用切片摘要校验上游契约",
    req2_stmt: str = "维护无关的历史审计说明",
    ac1_criterion: str = "切片等价时免重钉",
    ac1_verify: dict[str, Any] | None = None,
    glossary: list[dict[str, Any]] | None = None,
    out_of_scope: list[dict[str, Any]] | None = None,
    extra_reqs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    reqs = [
        {
            "req_id": "REQ-01",
            "statement": req1_stmt,
            "origin": "user",
            "acceptance": ["AC-01"],
            "source_refs": ["codist/001#01"],
        },
        {
            "req_id": "REQ-02",
            "statement": req2_stmt,
            "origin": "user",
            "acceptance": ["AC-02"],
            "source_refs": ["codist/001#02"],
        },
    ]
    if extra_reqs:
        reqs.extend(extra_reqs)
    return {
        "schema": schema,
        "prd_id": "PRD-0001",
        "revision": rev,
        "glossary": glossary if glossary is not None else [
            _sample_glossary_entry("切片摘要", "按消费方订阅集合计算规范哈希"),
            _sample_glossary_entry("孤立术语", "正文未引用的背景词条"),
        ],
        "out_of_scope": out_of_scope if out_of_scope is not None else [
            {"item": "不做图形化界面", "reason": "CLI 工具"},
        ],
        "requirements": reqs,
        "acceptance": [
            {
                "ac_id": "AC-01",
                "criterion": ac1_criterion,
                "verify": ac1_verify if ac1_verify is not None else {"command": "unittest tests.test_slice_digest"},
            },
            {
                "ac_id": "AC-02",
                "criterion": "无关验收",
                "verify": {"manual": "人工核对"},
            },
        ],
    }


def _sample_arch(
    *,
    schema: str = "codist/arch@4",
    revision: int = 1,
    prd_rev: int = 1,
    prd_hash_hex: str = "0" * 64,
    mod_a_layer: str = "domain",
    comp_a_rejects: list[str] | None = None,
    comp_a_reqs: list[str] | None = None,
    layers: list[dict[str, Any]] | None = None,
    adrs: list[dict[str, Any]] | None = None,
    target_state: list[dict[str, Any]] | None = None,
    technology: list[dict[str, Any]] | None = None,
    build_buy: list[dict[str, Any]] | None = None,
    extra_modules: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    modules = [
        {"id": "mod_a", "layer": mod_a_layer, "component": "comp_a", "status": "existing"},
        {"id": "mod_b", "layer": "service", "component": "comp_b", "status": "existing"},
    ]
    if extra_modules:
        modules.extend(extra_modules)
    return {
        "schema": schema,
        "arch_id": "ARCH-0001",
        "revision": revision,
        "prd": {"id": "PRD-0001", "rev": prd_rev, "hash": prd_hash_hex},
        "layers": layers if layers is not None else [
            {"id": "domain", "depends_on": [], "role": "domain", "definition": "无 I/O", "rejects": ["禁 I/O"]},
            {"id": "service", "depends_on": ["domain"], "role": "service", "definition": "服务层", "rejects": ["禁 CLI"]},
        ],
        "components": [
            {"id": "comp_a", "req_refs": comp_a_reqs if comp_a_reqs is not None else ["REQ-01"], "rejects": comp_a_rejects if comp_a_rejects is not None else ["禁止 I/O"]},
            {"id": "comp_b", "req_refs": ["REQ-02"], "rejects": ["禁止越权"]},
        ],
        "modules": modules,
        "adrs": adrs if adrs is not None else [
            {"id": "ADR-001", "gap": "哈希算法", "options": "sha256", "decision": "sha256", "owner": "op", "revisit": "无"},
            {"id": "ADR-002", "gap": "无关决策", "options": "A/B", "decision": "A", "owner": "op", "revisit": "无"},
        ],
        "target_state": target_state if target_state is not None else [
            {"id": "M7B-A", "statement": "mod_a 目标", "modules": ["mod_a"], "req_refs": ["REQ-01"]},
            {"id": "M7B-B", "statement": "mod_b 目标", "modules": ["mod_b"], "req_refs": ["REQ-02"]},
        ],
        "technology": technology if technology is not None else [
            {"point": "language_runtime", "decision": "Python 3.12", "reason": "标准库"},
            {"point": "cli_parser", "decision": "argparse", "reason": "标准库"},
        ],
        "build_buy": build_buy if build_buy is not None else [
            {"need": "JSON 解析", "chosen": "json（标准库）", "options": ["json"], "license": "PSF", "maintenance": "CPython", "exit_cost": "低", "rejected_reason": "无"},
            {"need": "CLI 解析", "chosen": "argparse（标准库）", "options": ["argparse"], "license": "PSF", "maintenance": "CPython", "exit_cost": "低", "rejected_reason": "无"},
        ],
    }


def _sample_drawing(
    *,
    drawing_id: str = "DRW-0001",
    revision: int = 1,
    prd_rev: int = 1,
    prd_hash_hex: str = "0" * 64,
    arch_rev: int = 1,
    arch_hash_hex: str = "0" * 64,
    req_refs: list[str] | None = None,
    ac_refs: list[str] | None = None,
    modules: list[str] | None = None,
    adrs: list[str] | None = None,
    tech: list[str] | None = None,
    entrypoints: list[dict[str, Any]] | None = None,
    wiring: list[dict[str, Any]] | None = None,
    tasks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    reqs = req_refs if req_refs is not None else ["REQ-01"]
    acs = ac_refs if ac_refs is not None else ["AC-01"]
    mods = modules if modules is not None else ["mod_a"]
    block: dict[str, Any] = {
        "schema": "codist/drawing@7",
        "drawing_id": drawing_id,
        "revision": revision,
        "milestone": "M7B",
        "prd": {"id": "PRD-0001", "rev": prd_rev, "hash": prd_hash_hex},
        "scope": {"req_refs": reqs, "ac_refs": acs},
        "architecture": {
            "arch": {"arch_id": "ARCH-0001", "revision": arch_rev, "hash": arch_hash_hex},
            "modules": [{"id": mid, "layer": "domain"} for mid in mods],
            "adr": [{"id": aid} for aid in (adrs or ["ADR-001"])],
            "entrypoints": entrypoints if entrypoints is not None else [
                {"id": "EP-01", "kind": "api", "invoke": "mod_a#run", "created_by": "T01", "auth": "none", "limits": {}}
            ],
            "wiring": wiring if wiring is not None else [
                {"id": "W-01", "from": "entrypoint:EP-01", "to": "mod_a#run"}
            ],
        },
        "tasks": tasks if tasks is not None else [
            {
                "task_id": "T01",
                "kind": "build",
                "depends_on": [],
                "traces": {"req_refs": reqs, "ac_refs": acs},
                "expected": [{"id": "X-01", "assert": "ok"}],
                "done_when": {"evidence": ["C-01"]},
                "deliverables": [{"id": "D-01", "name": "src/codist/mod_a.py"}],
            }
        ],
    }
    if tech is not None:
        block["tech"] = tech
    return block


def _write_drawing_md(path: Path, block: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# {block['drawing_id']}\n\n```codist-drawing\n"
        + json.dumps(block, ensure_ascii=False, indent=2)
        + "\n```\n",
        encoding="utf-8",
    )


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def _write_arch_md(path: Path, block: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = (
        "# ARCH\n\n<!-- codist-arch:begin -->\n```codist-arch\n"
        + json.dumps(block, indent=2, sort_keys=True, ensure_ascii=False)
        + "\n```\n<!-- codist-arch:end -->\n"
    )
    path.write_text(body, encoding="utf-8")


def _write_prd_snapshot(root: Path, machine: dict[str, Any]) -> str:
    digest = canonical.prd_hash(machine)
    prd_id, rev = machine["prd_id"], machine["revision"]
    _write_json(root / "prd" / f"{prd_id}.rev{rev}.json", {
        "schema": "codist/prd-artifact@1",
        "prd_id": prd_id,
        "revision": rev,
        "prd_hash": digest,
        "machine": machine,
    })
    return digest


def _write_prd_registry(root: Path, entries: list[dict[str, Any]]) -> None:
    _write_json(root / "prd" / "REGISTRY.json", {"schema": "codist/prd-registry@1", "entries": entries})


def _write_arch_registry(root: Path, entries: list[dict[str, Any]]) -> None:
    _write_json(root / "arch" / "REGISTRY.json", {"schema": "codist/arch-registry@1", "archs": entries})


def _write_drawing_registry(root: Path, entries: list[dict[str, Any]]) -> None:
    _write_json(root / "drawings" / "REGISTRY.json", {"schema": "codist/drawing-registry@1", "entries": entries})


def _append_event(ledger: ledger_store.Ledger, ev_type: str, obj: dict[str, Any], payload: dict[str, Any]) -> None:
    fixture_append(ledger, ev_type, {"role": "validator", "id": "test"}, obj, payload)


def _seed_prd_and_arch_repo(
    root: Path, prd1: dict[str, Any], prd2: dict[str, Any], arch1: dict[str, Any], arch2: dict[str, Any] | None = None
) -> dict[str, str]:
    h_p1 = _write_prd_snapshot(root, prd1)
    h_p2 = _write_prd_snapshot(root, prd2)
    _write_prd_registry(root, [
        {"prd_id": "PRD-0001", "revision": 1, "prd_hash": h_p1},
        {"prd_id": "PRD-0001", "revision": 2, "prd_hash": h_p2},
    ])
    arch1["prd"] = {"id": "PRD-0001", "rev": 1, "hash": h_p1}
    h_a1 = arch_schema.content_digest(arch1)
    _write_arch_md(root / "arch" / "ARCH-0001.rev1.md", arch1)
    arch_entries = [{"arch_id": "ARCH-0001", "revision": 1, "arch_hash": h_a1}]
    h_a2 = h_a1
    if arch2 is not None:
        arch2["prd"] = {"id": "PRD-0001", "rev": 2, "hash": h_p2}
        h_a2 = arch_schema.content_digest(arch2)
        _write_arch_md(root / "arch" / "ARCH-0001.rev2.md", arch2)
        _write_arch_md(root / "arch" / "ARCH-0001.md", arch2)
        arch_entries.append({"arch_id": "ARCH-0001", "revision": 2, "arch_hash": h_a2})
    else:
        _write_arch_md(root / "arch" / "ARCH-0001.md", arch1)
    _write_arch_registry(root, arch_entries)

    ledger = ledger_store.Ledger(root)
    _append_event(ledger, "prd.registered", {"kind": "prd", "id": "PRD-0001", "rev": 1}, {
        "prd_id": "PRD-0001", "revision": 1, "prd_hash": h_p1, "digest": h_p1,
        "title": "test", "req_count": len(prd1["requirements"]), "ac_count": len(prd1["acceptance"]),
        "confirmed_by": "operator", "confirmed_at": "2026-11-22T00:00:00+08:00",
    })
    _append_event(ledger, "prd.registered", {"kind": "prd", "id": "PRD-0001", "rev": 2}, {
        "prd_id": "PRD-0001", "revision": 2, "prd_hash": h_p2, "digest": h_p2,
        "title": "test", "req_count": len(prd2["requirements"]), "ac_count": len(prd2["acceptance"]),
        "confirmed_by": "operator", "confirmed_at": "2026-11-22T00:00:00+08:00",
    })
    _append_event(ledger, "arch.registered", {"kind": "arch", "id": "ARCH-0001", "rev": 1},
                  {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": h_a1})
    if arch2 is not None:
        _append_event(ledger, "arch.registered", {"kind": "arch", "id": "ARCH-0001", "rev": 2},
                      {"arch_id": "ARCH-0001", "revision": 2, "arch_hash": h_a2})
    return {"prd1": h_p1, "prd2": h_p2, "arch1": h_a1, "arch2": h_a2}


class SliceDigest(unittest.TestCase):
    """AC-180 c1..c4：四类 pin 切片摘要、写死订阅集、fail-closed 与 ARCH PRD pin。"""

    def test_c1(self) -> None:
        """无关变更免重钉（out_of_scope/未引用术语/无关 REQ/无关 ARCH）；实质修改触发 E_REVIEW_RECORD_STALE（W-13）。"""
        prd1 = _sample_prd(rev=1)
        prd2_clean = _sample_prd(
            rev=2,
            req2_stmt="修改无关条款 REQ-02 的描述",
            glossary=[
                _sample_glossary_entry("切片摘要", "按消费方订阅集合计算规范哈希"),
                _sample_glossary_entry("孤立术语", "修改未引用术语定义不应污染 REQ"),
            ],
            out_of_scope=[
                {"item": "不做图形化界面", "reason": "CLI 工具"},
                {"item": "新增不做项", "reason": "明确延后"},
            ],
        )
        # 1. prd_revision 唯一 PRD diff（再导出自 slice_digest）：不污染全量 REQ
        self.assertIs(prd_revision.impact_report, slice_digest.impact_report)
        self.assertIs(prd_revision.changed_refs, slice_digest.changed_refs)
        rep_oos = prd_revision.impact_report(
            prd1,
            _sample_prd(rev=2, out_of_scope=[{"item": "不做图形化界面", "reason": "改理由"}]),
        )
        self.assertEqual(rep_oos["req_refs"], [])
        self.assertEqual(rep_oos["categories"]["out_of_scope"], ["out_of_scope:不做图形化界面"])

        rep_gloss = prd_revision.impact_report(
            prd1,
            _sample_prd(rev=2, glossary=[
                _sample_glossary_entry("切片摘要", "按消费方订阅集合计算规范哈希"),
                _sample_glossary_entry("孤立术语", "更新孤立术语定义"),
            ]),
        )
        self.assertEqual(rep_gloss["req_refs"], [])
        self.assertEqual(rep_gloss["categories"]["glossary"], ["glossary:孤立术语"])

        # 2. verify_upstream_pin("prd", ...) 切片等价
        verdict = slice_digest.verify_upstream_pin("prd", prd1, prd2_clean, {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]})
        self.assertTrue(verdict.equivalent)
        self.assertEqual(verdict.reason, "slice_equal")
        self.assertEqual(verdict.pinned_digest, verdict.latest_digest)

        # 3. 真实临时根：review_checks._check_pins 与 drawing_arch_pin._stale_applies 放行无关升级
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            arch1 = _sample_arch(revision=1)
            arch2_clean = _sample_arch(
                revision=2,
                comp_a_reqs=["REQ-01", "REQ-99"],  # 所属组件新增无关 req_ref 不污染
                extra_modules=[{"id": "mod_c", "layer": "service", "component": "comp_b", "status": "planned"}],
                adrs=[
                    {"id": "ADR-001", "gap": "哈希算法", "options": "sha256", "decision": "sha256", "owner": "op", "revisit": "无"},
                    {"id": "ADR-002", "gap": "无关决策", "options": "A/B", "decision": "改成 B", "owner": "op", "revisit": "无"},
                ],
                target_state=[
                    {"id": "M7B-A", "statement": "mod_a 目标", "modules": ["mod_a"], "req_refs": ["REQ-01"]},
                    {"id": "M7B-B", "statement": "改了无关目标", "modules": ["mod_b"], "req_refs": ["REQ-02"]},
                ],
                technology=[
                    {"point": "language_runtime", "decision": "Python 3.12", "reason": "标准库"},
                    {"point": "cli_parser", "decision": "argparse + 新增说明", "reason": "无关技术项变化"},
                ],
            )
            hashes = _seed_prd_and_arch_repo(root, prd1, prd2_clean, arch1, arch2_clean)
            drw = _sample_drawing(
                prd_rev=1, prd_hash_hex=hashes["prd1"],
                arch_rev=1, arch_hash_hex=hashes["arch1"],
                req_refs=["REQ-01"], ac_refs=["AC-01"],
                modules=["mod_a"], adrs=["ADR-001"], tech=["language_runtime"],
            )
            drw_hash = canonical.content_hash(drw)
            _write_json(root / "drawings" / "DRW-0001.rev1.json", {**drw, "drawing_hash": drw_hash})
            _write_drawing_md(root / "drawings" / "DRW-0001.md", drw)
            _write_drawing_registry(root, [{"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drw_hash}])

            # review_checks._check_pins：钉 rev1 的 PRD 与 ARCH 均因切片等价而免 stale
            findings: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [
                    {"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": hashes["prd1"]},
                    {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": hashes["arch1"]},
                ],
                findings,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            self.assertEqual(findings, [])

            # drawing_arch_pin._stale_applies：无关 ARCH 变更返回 False
            events = ledger_store.Ledger(root).verified_events()
            self.assertFalse(drawing_arch_pin._stale_applies(
                drw, root, events,
                arch_id="ARCH-0001", pinned_revision=1, newest=2,
                pin_hash=hashes["arch1"], latest_hash=hashes["arch2"],
            ))

        # 4. 负例（W-13）：PRD 实质修改已订阅 REQ-01 → impact_report 非空且 _check_pins 报 E_REVIEW_RECORD_STALE
        prd2_dirty = _sample_prd(rev=2, req1_stmt="使用切片摘要并强制双签")
        dirty_report = prd_revision.impact_report(prd1, prd2_dirty)
        self.assertIn("REQ-01", dirty_report["req_refs"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = _seed_prd_and_arch_repo(root, prd1, prd2_dirty, _sample_arch(revision=1))
            drw = _sample_drawing(prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"])
            drw_hash = canonical.content_hash(drw)
            _write_json(root / "drawings" / "DRW-0001.rev1.json", {**drw, "drawing_hash": drw_hash})
            _write_drawing_md(root / "drawings" / "DRW-0001.md", drw)
            _write_drawing_registry(root, [{"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drw_hash}])
            findings = []
            review_checks._check_pins(
                root,
                [{"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": hashes["prd1"]}],
                findings,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in findings])

    def test_c2(self) -> None:
        """订阅集写死来源（不用 coverage）；里程碑只认账本不读工作区；跨图 ref 用导出摘要、自评审钉整图 hash。"""
        # 1. consumer_subscription 写死来源（含无顶层 scope 的已注册图纸快照）
        drw_registered = _sample_drawing(req_refs=["REQ-01"], ac_refs=["AC-01"], modules=["mod_a"], adrs=["ADR-001"], tech=["json"])
        drw_registered.pop("scope")
        self.assertEqual(
            slice_digest.consumer_subscription("drawing", drw_registered, "prd"),
            {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        )
        self.assertEqual(
            slice_digest.consumer_subscription("drawing", drw_registered, "arch"),
            {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": ["ADR-001"], "tech": ["json"]},
        )
        arch = _sample_arch()
        self.assertEqual(
            slice_digest.consumer_subscription("arch", arch, "prd"),
            {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": []},
        )
        self.assertEqual(slice_digest.consumer_subscription("prd", {}, "prd"), {"full": True})
        self.assertEqual(slice_digest.consumer_subscription("milestones", {}, "milestones"), {"full": True})
        self.assertEqual(slice_digest.consumer_subscription("drawing", None, "prd", pin_only=True), {"pin_only": True})

        # 2. 篡改报告 coverage 不能缩小订阅集（仍按图纸 scope 报 E_REVIEW_RECORD_STALE）
        prd1 = _sample_prd(rev=1)
        prd2 = _sample_prd(rev=2, req1_stmt="修改了 REQ-01 的实质约束")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = _seed_prd_and_arch_repo(root, prd1, prd2, _sample_arch(revision=1))
            drw = _sample_drawing(prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"])
            drw_hash = canonical.content_hash(drw)
            _write_json(root / "drawings" / "DRW-0001.rev1.json", {**drw, "drawing_hash": drw_hash})
            _write_drawing_md(root / "drawings" / "DRW-0001.md", drw)
            _write_drawing_registry(root, [{"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drw_hash}])
            # 即使伪造报告 coverage 只写 REQ-02，bind_inputs / _check_pins 仍按图纸写死 scope=["REQ-01"] 拒绝
            fake_report = {
                "schema": "codist/review@2",
                "input": {
                    "artifact": {"kind": "drawing", "id": "DRW-0001", "rev": 1, "sha256": "a" * 64, "bytes_len": 1},
                    "rubric": "codist/review-rubric@1",
                    "materials": [],
                    "pins": [{"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": hashes["prd1"]}],
                },
                "coverage": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
            }
            pin_findings: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                fake_report["input"]["pins"],
                pin_findings,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in pin_findings])

            # 3. 里程碑 pin 只比对账本 milestones.confirmed 的 (revision, plan_digest)，绝不读工作区 docs/plan.milestones.json
            plan_digest = "b" * 64
            ledger = ledger_store.Ledger(root)
            _append_event(
                ledger, "milestones.confirmed",
                {"kind": "milestone", "id": "PLAN", "rev": 3},
                {
                    "prd_id": "PRD-0001", "prd_rev": 2,
                    "milestone_count": 1, "requirement_count": 2,
                    "plan_digest": plan_digest,
                },
            )
            # 在工作区写入完全损坏的 docs/plan.milestones.json：_check_pins 不应读取它
            broken_plan = root / "docs" / "plan.milestones.json"
            broken_plan.parent.mkdir(parents=True, exist_ok=True)
            broken_plan.write_text("{corrupt workspace plan!!!", encoding="utf-8")
            ms_ok: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "milestones", "id": "PLAN", "rev": 3, "hash": plan_digest}],
                ms_ok,
                artifact={"kind": "milestones", "id": "PLAN", "rev": 3},
            )
            self.assertEqual(ms_ok, [])
            # 删除工作区文件也同样通过
            broken_plan.unlink()
            ms_ok2: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "milestones", "id": "PLAN", "rev": 3, "hash": plan_digest}],
                ms_ok2,
                artifact={"kind": "milestones", "id": "PLAN", "rev": 3},
            )
            self.assertEqual(ms_ok2, [])
            # plan_digest 不一致 → E_REVIEW_RECORD_STALE
            ms_bad: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "milestones", "id": "PLAN", "rev": 3, "hash": "c" * 64}],
                ms_bad,
                artifact={"kind": "milestones", "id": "PLAN", "rev": 3},
            )
            self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in ms_bad])

        # 4. 图纸自评审绑定整图 drawing_hash vs 跨图 ref/depends_on 使用 drawing_export_digest
        upstream_v1 = _sample_drawing(
            drawing_id="DRW-0010", revision=1,
            entrypoints=[
                {"id": "EP-01", "kind": "api", "invoke": "mod_a#api", "created_by": "T01", "resolution_by": ["T01"], "auth": "none", "limits": {}},
                {"id": "EP-99", "kind": "api", "invoke": "mod_b#unused", "created_by": "T02", "auth": "none", "limits": {}},
            ],
            tasks=[
                {"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
                 "expected": [{"id": "X-01"}], "done_when": {"evidence": ["C-01"]}, "deliverables": [{"id": "D-01"}]},
                {"task_id": "T02", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
                 "expected": [{"id": "X-02"}], "done_when": {"evidence": ["C-02"]}, "deliverables": [{"id": "D-02"}]},
            ],
        )
        upstream_v2_unrelated = copy.deepcopy(upstream_v1)
        upstream_v2_unrelated["revision"] = 2
        upstream_v2_unrelated["tasks"][1]["expected"] = [{"id": "X-02", "note": "仅改无关任务 T02"}]
        downstream = _sample_drawing(
            drawing_id="DRW-0011", revision=1,
            entrypoints=[{"id": "EP-02", "kind": "api", "auth": "none", "limits": {}, "ref": {"drawing_id": "DRW-0010", "entrypoint": "EP-01", "revision": 1}}],
            tasks=[{"task_id": "T01", "kind": "build", "depends_on": ["DRW-0010/T01"], "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
        )
        cross_sub = slice_digest.drawing_ref_subscription(downstream, "DRW-0010")
        self.assertEqual(cross_sub, {"entrypoints": ["EP-01"], "tasks": ["T01"]})
        self.assertTrue(slice_digest.verify_upstream_pin("drawing", upstream_v1, upstream_v2_unrelated, cross_sub).equivalent)
        self.assertEqual(
            slice_digest.drawing_export_digest(upstream_v1, ["EP-01"], ["T01"]),
            slice_digest.drawing_export_digest(upstream_v2_unrelated, ["EP-01"], ["T01"]),
        )
        # 自评审必须绑定整图 hash：仅改 T02 也判不等价
        self_sub = slice_digest.drawing_ref_subscription(upstream_v1, "DRW-0010")
        self.assertEqual(self_sub, {"self_review": True})
        self.assertFalse(slice_digest.verify_upstream_pin("drawing", upstream_v1, upstream_v2_unrelated, self_sub).equivalent)

    def test_c3(self) -> None:
        """fail-closed 边界与 arch_evidence.check_prd_pin（已注册 ARCH 切片等价 vs 未注册候选 vs E_ARCH_PRD_MISMATCH）。"""
        prd = _sample_prd()
        arch = _sample_arch()
        drw = _sample_drawing()

        # 1. verify_upstream_pin 全套 fail-closed
        self.assertEqual(slice_digest.verify_upstream_pin("unknown", prd, prd, {"full": True}).reason, "unknown_kind")
        self.assertFalse(slice_digest.verify_upstream_pin("unknown", prd, prd, {"full": True}).equivalent)
        self.assertEqual(slice_digest.verify_upstream_pin("prd", None, prd, {"req_refs": ["REQ-01"]}).reason, "invalid_snapshot")
        self.assertEqual(slice_digest.verify_upstream_pin("prd", {"schema": "codist/prd@2"}, prd, {"req_refs": ["REQ-01"]}).reason, "incomplete_snapshot")
        self.assertEqual(slice_digest.verify_upstream_pin("arch", {"schema": "codist/arch@4"}, arch, {"modules": ["mod_a"]}).reason, "incomplete_snapshot")
        self.assertEqual(slice_digest.verify_upstream_pin("drawing", {"drawing_id": "DRW-1"}, drw, {"entrypoints": ["EP-01"]}).reason, "incomplete_snapshot")
        self.assertEqual(slice_digest.verify_upstream_pin("milestones", {"id": "PLAN", "rev": 1, "hash": "bad"}, {"id": "PLAN", "revision": 1, "plan_digest": "a" * 64}, {"full": True}).reason, "incomplete_snapshot")
        self.assertEqual(slice_digest.verify_upstream_pin("milestones", {"id": "NO_SUCH_PLAN", "rev": 1, "hash": "a" * 64}, {"id": "PLAN", "revision": 1, "plan_digest": "a" * 64}, {"full": True}).reason, "incomplete_snapshot")
        self.assertEqual(slice_digest.verify_upstream_pin("milestones", {"id": "PLAN", "rev": 1, "hash": "a" * 64}, {"id": "PLAN", "revision": 1, "plan_digest": "a" * 64}, {}).reason, "empty_subscription")
        self.assertEqual(slice_digest.verify_upstream_pin("prd", prd, prd, None).reason, "invalid_subscription")
        self.assertEqual(slice_digest.verify_upstream_pin("prd", prd, prd, {"req_refs": [123]}).reason, "invalid_subscription")
        self.assertEqual(slice_digest.verify_upstream_pin("prd", prd, prd, {"req_refs": [], "ac_refs": []}).reason, "empty_subscription")
        self.assertEqual(slice_digest.verify_upstream_pin("arch", arch, arch, {"modules": []}).reason, "empty_subscription")
        self.assertEqual(slice_digest.verify_upstream_pin("drawing", drw, drw, {"entrypoints": [], "tasks": []}).reason, "empty_subscription")
        self.assertEqual(slice_digest.verify_upstream_pin("prd", prd, prd, {"req_refs": ["REQ-999"]}).reason, "missing_subscribed_item")
        self.assertEqual(slice_digest.verify_upstream_pin("arch", arch, arch, {"modules": ["no_such_mod"]}).reason, "missing_subscribed_item")

        # 2. arch_evidence.check_prd_pin 四种状态
        prd1 = _sample_prd(rev=1)
        prd2_clean = _sample_prd(
            rev=2,
            out_of_scope=[{"item": "新增不做项", "reason": "不碰 ARCH 组件订阅"}],
            extra_reqs=[{
                "req_id": "REQ-99", "statement": "尚未归属 ARCH 组件",
                "origin": "user", "acceptance": ["AC-02"], "source_refs": ["codist/001#99"],
            }],
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            arch1 = _sample_arch(revision=1)
            hashes = _seed_prd_and_arch_repo(root, prd1, prd2_clean, arch1)

            # (a) 已注册 ARCH 落后但消费切片等价 → W_ARCH_PRD_BEHIND_CLEAN（warn），无 E_ARCH_PRD_NOT_LATEST
            fs_clean = arch_evidence.check_prd_pin(arch1, root)
            self.assertEqual([f["code"] for f in fs_clean], ["W_ARCH_PRD_BEHIND_CLEAN"])
            self.assertEqual(fs_clean[0]["severity"], "warn")

            # (b) 未注册 ARCH 候选（改一个字节使其不在账本 arch.registered 中）→ 仍报 E_ARCH_PRD_NOT_LATEST
            candidate = copy.deepcopy(arch1)
            candidate["revision"] = 2
            fs_unreg = arch_evidence.check_prd_pin(candidate, root)
            self.assertIn("E_ARCH_PRD_NOT_LATEST", [f["code"] for f in fs_unreg])
            self.assertNotIn("W_ARCH_PRD_BEHIND_CLEAN", [f["code"] for f in fs_unreg])

            # (c) W-29 负例：ARCH 的 PRD pin 与注册表/快照哈希不一致 → E_ARCH_PRD_HASH / E_ARCH_PRD_MISMATCH；未登记 rev → E_ARCH_PRD_UNKNOWN
            bad_pin_arch = copy.deepcopy(arch1)
            bad_pin_arch["prd"] = {"id": "PRD-0001", "rev": 1, "hash": "f" * 64}
            fs_hash = arch_evidence.check_prd_pin(bad_pin_arch, root)
            self.assertIn("E_ARCH_PRD_HASH", [f["code"] for f in fs_hash])
            self.assertNotIn("W_ARCH_PRD_BEHIND_CLEAN", [f["code"] for f in fs_hash])
            missing_rev_arch = copy.deepcopy(arch1)
            missing_rev_arch["prd"] = {"id": "PRD-0001", "rev": 99, "hash": "f" * 64}
            fs_unknown = arch_evidence.check_prd_pin(missing_rev_arch, root)
            self.assertIn("E_ARCH_PRD_UNKNOWN", [f["code"] for f in fs_unknown])
            rev1_snap = root / "prd" / "PRD-0001.rev1.json"
            rev1_backup = rev1_snap.read_text(encoding="utf-8")
            tampered_rev1 = json.loads(rev1_backup)
            tampered_rev1["prd_hash"] = "e" * 64
            _write_json(rev1_snap, tampered_rev1)
            fs_mismatch = arch_evidence.check_prd_pin(arch1, root)
            self.assertIn("E_ARCH_PRD_MISMATCH", [f["code"] for f in fs_mismatch])
            self.assertNotIn("W_ARCH_PRD_BEHIND_CLEAN", [f["code"] for f in fs_mismatch])
            rev1_snap.write_text(rev1_backup, encoding="utf-8")

            # (d) 已注册 ARCH 但磁盘 PRD 快照损坏 → fail-closed 保留 E_ARCH_PRD_NOT_LATEST
            (root / "prd" / "PRD-0001.rev2.json").write_text("{broken", encoding="utf-8")
            fs_corrupt = arch_evidence.check_prd_pin(arch1, root)
            self.assertIn("E_ARCH_PRD_NOT_LATEST", [f["code"] for f in fs_corrupt])
            self.assertNotIn("W_ARCH_PRD_BEHIND_CLEAN", [f["code"] for f in fs_corrupt])

        # (e) 已注册 ARCH 且消费的 REQ 在 PRD rev2 有实质修改 → 保留 E_ARCH_PRD_NOT_LATEST
        prd2_dirty = _sample_prd(rev=2, ac1_verify={"command": "changed verify command"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            arch1 = _sample_arch(revision=1)
            _seed_prd_and_arch_repo(root, prd1, prd2_dirty, arch1)
            fs_dirty = arch_evidence.check_prd_pin(arch1, root)
            self.assertIn("E_ARCH_PRD_NOT_LATEST", [f["code"] for f in fs_dirty])
            self.assertNotIn("W_ARCH_PRD_BEHIND_CLEAN", [f["code"] for f in fs_dirty])

    def test_c4(self) -> None:
        """所有真实切片变化均判 equivalent=False，且在评审门/图纸门真实产出 E_REVIEW_RECORD_STALE / E_ARCH_STALE（W-12/W-30）。"""
        # 1. PRD 切片敏感项：schema、订阅 REQ、关联 AC、正文命中 glossary
        prd_base = _sample_prd(rev=1)
        prd_sub = {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}
        prd_mutations = [
            ("schema", _sample_prd(rev=2, schema="codist/prd@1")),
            ("req_statement", _sample_prd(rev=2, req1_stmt="使用切片摘要并加强约束")),
            ("ac_criterion", _sample_prd(rev=2, ac1_criterion="收紧验收判据")),
            ("ac_verify", _sample_prd(rev=2, ac1_verify={"command": "unittest tests.test_slice_digest -v"})),
            ("hit_glossary", _sample_prd(rev=2, glossary=[
                _sample_glossary_entry("切片摘要", "改写被正文命中的术语定义"),
                _sample_glossary_entry("孤立术语", "正文未引用的背景词条"),
            ])),
        ]
        for label, mutated in prd_mutations:
            with self.subTest(prd_mutation=label):
                v = slice_digest.verify_upstream_pin("prd", prd_base, mutated, prd_sub)
                self.assertFalse(v.equivalent, label)
                self.assertEqual(v.reason, "slice_changed")

        # 2. ARCH 切片敏感项：schema、消费模块、所属组件（不含无关 req_refs）、layers、相关 ADR、相关 target_state、technology/build_buy
        arch_base = _sample_arch(revision=1)
        arch_sub_tech = {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": ["ADR-001"], "tech": ["language_runtime", "json"]}
        arch_sub_no_tech = {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": ["ADR-001"], "tech": []}
        arch_mutations = [
            ("schema", _sample_arch(revision=2, schema="codist/arch@3"), arch_sub_tech),
            ("module_layer", _sample_arch(revision=2, mod_a_layer="service"), arch_sub_tech),
            ("component_rejects", _sample_arch(revision=2, comp_a_rejects=["新增禁止规则"]), arch_sub_tech),
            ("component_subscribed_req_removed", _sample_arch(revision=2, comp_a_reqs=["REQ-99"]), arch_sub_tech),
            ("layers_global", _sample_arch(revision=2, layers=[
                {"id": "domain", "depends_on": [], "role": "domain", "definition": "无 I/O 与时钟", "rejects": ["禁 I/O"]},
                {"id": "service", "depends_on": ["domain"], "role": "service", "definition": "服务层", "rejects": ["禁 CLI"]},
            ]), arch_sub_tech),
            ("relevant_adr", _sample_arch(revision=2, adrs=[
                {"id": "ADR-001", "gap": "哈希算法", "options": "sha256", "decision": "sha512", "owner": "op", "revisit": "无"},
                {"id": "ADR-002", "gap": "无关决策", "options": "A/B", "decision": "A", "owner": "op", "revisit": "无"},
            ]), arch_sub_tech),
            ("relevant_target_state", _sample_arch(revision=2, target_state=[
                {"id": "M7B-A", "statement": "改写 mod_a 目标态", "modules": ["mod_a"], "req_refs": ["REQ-01"]},
                {"id": "M7B-B", "statement": "mod_b 目标", "modules": ["mod_b"], "req_refs": ["REQ-02"]},
            ]), arch_sub_tech),
            ("matching_technology", _sample_arch(revision=2, technology=[
                {"point": "language_runtime", "decision": "Python 3.13", "reason": "升级"},
                {"point": "cli_parser", "decision": "argparse", "reason": "标准库"},
            ]), arch_sub_tech),
            ("matching_build_buy", _sample_arch(revision=2, build_buy=[
                {"need": "JSON 解析", "chosen": "orjson", "options": ["orjson"], "license": "MIT", "maintenance": "社区", "exit_cost": "中", "rejected_reason": "无"},
                {"need": "CLI 解析", "chosen": "argparse（标准库）", "options": ["argparse"], "license": "PSF", "maintenance": "CPython", "exit_cost": "低", "rejected_reason": "无"},
            ]), arch_sub_tech),
            ("undeclared_tech_whole_table", _sample_arch(revision=2, technology=[
                {"point": "language_runtime", "decision": "Python 3.12", "reason": "标准库"},
                {"point": "cli_parser", "decision": "click", "reason": "未声明 tech 时整表敏感"},
            ]), arch_sub_no_tech),
        ]
        for label, mutated, sub in arch_mutations:
            with self.subTest(arch_mutation=label):
                v = slice_digest.verify_upstream_pin("arch", arch_base, mutated, sub)
                self.assertFalse(v.equivalent, label)
                self.assertEqual(v.reason, "slice_changed")

        # 3. 跨图 ref 导出契约变化（entrypoint invoke / resolution_by / 目标任务 done_when）→ equivalent=False
        up1 = _sample_drawing(
            drawing_id="DRW-0010", revision=1,
            entrypoints=[{"id": "EP-01", "kind": "api", "invoke": "mod_a#v1", "created_by": "T01", "resolution_by": ["T01"], "auth": "none", "limits": {}}],
        )
        up2_ep = copy.deepcopy(up1)
        up2_ep["architecture"]["entrypoints"][0]["invoke"] = "mod_a#v2"
        up2_task = copy.deepcopy(up1)
        up2_task["tasks"][0]["done_when"] = {"evidence": ["C-01", "C-02"]}
        self.assertFalse(slice_digest.verify_upstream_pin("drawing", up1, up2_ep, {"entrypoints": ["EP-01"], "tasks": []}).equivalent)
        self.assertFalse(slice_digest.verify_upstream_pin("drawing", up1, up2_task, {"entrypoints": [], "tasks": ["T01"]}).equivalent)

        # 4. 端到端接线（W-12 / W-30）：真实临时根下 ARCH 消费切片变化同时触发 E_REVIEW_RECORD_STALE 与 E_ARCH_STALE
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd1 = _sample_prd(rev=1)
            arch1 = _sample_arch(revision=1)
            arch2_dirty = _sample_arch(revision=2, mod_a_layer="service")
            hashes = _seed_prd_and_arch_repo(root, prd1, _sample_prd(rev=2), arch1, arch2_dirty)
            drw = _sample_drawing(
                prd_rev=1, prd_hash_hex=hashes["prd1"],
                arch_rev=1, arch_hash_hex=hashes["arch1"],
                modules=["mod_a"],
            )
            drw_hash = canonical.content_hash(drw)
            _write_json(root / "drawings" / "DRW-0001.rev1.json", {**drw, "drawing_hash": drw_hash})
            _write_drawing_md(root / "drawings" / "DRW-0001.md", drw)
            _write_drawing_registry(root, [{"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drw_hash}])

            rev_findings: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": hashes["arch1"]}],
                rev_findings,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in rev_findings])

            events = ledger_store.Ledger(root).verified_events()
            pin_findings: list[dict[str, str]] = []
            drawing_arch_pin.check_arch_pin(drw, pin_findings, root, events=events)
            self.assertIn("E_ARCH_STALE", [f["code"] for f in pin_findings])

    def test_r1_fixes_p1_and_p2(self) -> None:
        """astra r1 修复回归：P1-1..P1-5 与 P2-1（真实快照 + 真实投影 + 多跳导出 + 里程碑身份）。"""
        # P1-1a: 真实 PRD rev34 + 读不到图纸消费者 → _check_pins 不得因 prev==latest 短路放行
        prd34_env = json.loads((ROOT / "prd" / "PRD-0001.rev34.json").read_text("utf-8"))
        p1_findings: list[dict[str, str]] = []
        review_checks._check_pins(
            ROOT,
            [{"kind": "prd", "id": "PRD-0001", "rev": 34, "hash": prd34_env["prd_hash"]}],
            p1_findings,
            artifact={"kind": "drawing", "id": "DRW-9999", "rev": 1},
        )
        self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in p1_findings])

        # P1-1b: drawing_arch_pin 缺最新 hash 不得判 clean；旧图生效点豁免独立保留
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd1 = _sample_prd(rev=1)
            arch1 = _sample_arch(revision=1)
            arch2 = _sample_arch(revision=2, mod_a_layer="service")
            hashes = _seed_prd_and_arch_repo(root, prd1, _sample_prd(rev=2), arch1, arch2)
            drw_new = _sample_drawing(prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"])
            events = ledger_store.Ledger(root).verified_events()
            self.assertTrue(drawing_arch_pin._stale_applies(
                drw_new, root, events, arch_id="ARCH-0001", pinned_revision=1, newest=2,
                pin_hash=hashes["arch1"], latest_hash=None,
            ))
            # 相同 pin_hash==latest_hash 但空订阅（modules=[]）不得短路为 clean
            drw_empty_mods = _sample_drawing(prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"], modules=[])
            self.assertTrue(drawing_arch_pin._stale_applies(
                drw_empty_mods, root, None, arch_id="ARCH-0001", pinned_revision=1, newest=2,
                pin_hash=hashes["arch1"], latest_hash=hashes["arch1"],
            ))
            # 旧图生效点豁免：在最新 arch.registered 之前注册的图，即便 latest_hash=None 仍豁免
            t_old = Path(tmp) / "old_root"
            t_old.mkdir()
            h_old = _seed_prd_and_arch_repo(t_old, prd1, _sample_prd(rev=2), arch1)
            drw_old = _sample_drawing(prd_rev=1, prd_hash_hex=h_old["prd1"], arch_rev=1, arch_hash_hex=h_old["arch1"])
            ledger_old = ledger_store.Ledger(t_old)
            _append_event(ledger_old, "drawing.validated", {"kind": "drawing", "id": "DRW-0001", "rev": 1}, {
                "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": canonical.content_hash(drw_old),
                "json_hash": "0" * 64, "prd": {"id": "PRD-0001", "rev": 1, "hash": h_old["prd1"]}, "task_ids": ["T01"],
            })
            _append_event(ledger_old, "arch.registered", {"kind": "arch", "id": "ARCH-0001", "rev": 2},
                          {"arch_id": "ARCH-0001", "revision": 2, "arch_hash": hashes["arch2"]})
            self.assertFalse(drawing_arch_pin._stale_applies(
                drw_old, t_old, ledger_old.verified_events(), arch_id="ARCH-0001", pinned_revision=1, newest=2,
                pin_hash=h_old["arch1"], latest_hash=None,
            ))

        # P1-2: 残缺切片（从真实 PRD rev34 删订阅 REQ 的 AC；从真实 ARCH rev25 删订阅模块的所属组件）
        prd34_bad = copy.deepcopy(prd34_env["machine"])
        req0 = prd34_bad["requirements"][0]
        linked_ac = req0["acceptance"][0]
        prd34_bad["acceptance"] = [a for a in prd34_bad["acceptance"] if a["ac_id"] != linked_ac]
        v_prd_bad = slice_digest.verify_upstream_pin("prd", prd34_bad, prd34_bad, {"req_refs": [req0["req_id"]], "ac_refs": []})
        self.assertFalse(v_prd_bad.equivalent)
        self.assertEqual(v_prd_bad.reason, "missing_subscribed_item")
        self.assertIsNone(slice_digest.req_slice_digest(prd34_bad, [req0["req_id"]]))

        arch25, err25 = arch_schema.parse((ROOT / "arch" / "ARCH-0001.rev25.md").read_text("utf-8"))
        assert arch25 is not None and not err25
        arch25_bad = copy.deepcopy(arch25)
        mod0 = arch25_bad["modules"][0]
        arch25_bad["components"] = [c for c in arch25_bad["components"] if c["id"] != mod0["component"]]
        v_arch_bad = slice_digest.verify_upstream_pin("arch", arch25_bad, arch25_bad, {"modules": [mod0["id"]], "req_refs": [], "adrs": [], "tech": []})
        self.assertFalse(v_arch_bad.equivalent)
        self.assertEqual(v_arch_bad.reason, "missing_subscribed_item")
        self.assertIsNone(slice_digest.arch_consumer_digest(arch25_bad, {"modules": [mod0["id"]], "req_refs": [], "adrs": [], "tech": []}))
        # 历史 schema（@2/@3）不因缺少 @4 可选字段误拒
        arch3, _ = arch_schema.parse((ROOT / "arch" / "ARCH-0001.rev3.md").read_text("utf-8"))
        assert arch3 is not None
        self.assertTrue(slice_digest.verify_upstream_pin("arch", arch3, arch3, {"modules": [arch3["modules"][0]["id"]], "req_refs": [], "adrs": [], "tech": []}).equivalent)

        # P1-3: 跨图导出完整可达解析链（真实 DRW-0021.rev1：只改第二跳 stale / 只改不可达边 clean）
        drw21 = json.loads((ROOT / "drawings" / "DRW-0021.rev1.json").read_text("utf-8"))
        drw21_hop2 = copy.deepcopy(drw21)
        drw21_hop2["architecture"]["wiring"].append({"id": "W-99", "from": "dispatch#once", "to": "extra#hop2"})
        v_hop2 = slice_digest.verify_upstream_pin("drawing", drw21, drw21_hop2, {"entrypoints": ["EP-01"], "tasks": []})
        self.assertFalse(v_hop2.equivalent)
        self.assertEqual(v_hop2.reason, "slice_changed")
        drw21_unreach = copy.deepcopy(drw21)
        for edge in drw21_unreach["architecture"]["wiring"]:
            if edge.get("id") == "W-16":  # closure#check -> teaching#require_increment（不可达自 EP-01）
                edge["negative_case"] = "仅改不可达边"
        v_unreach = slice_digest.verify_upstream_pin("drawing", drw21, drw21_unreach, {"entrypoints": ["EP-01"], "tasks": []})
        self.assertTrue(v_unreach.equivalent)
        self.assertEqual(v_unreach.reason, "slice_equal")

        # P1-4: 必需 pin 补跨图 ref / depends_on（真实 DRW-0002.rev23 + 缺 pin / 目标不可核拒绝）
        req_fs: list[dict[str, str]] = []
        drw2_req = review_checks._required_pins(ROOT, {"kind": "drawing", "id": "DRW-0002", "rev": 23}, req_fs)
        self.assertEqual(req_fs, [])
        self.assertIn(("drawing", "DRW-0001", 25), [(p["kind"], p["id"], p["rev"]) for p in drw2_req])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd1 = _sample_prd(rev=1)
            arch1 = _sample_arch(revision=1)
            hashes = _seed_prd_and_arch_repo(root, prd1, _sample_prd(rev=2), arch1)
            up = _sample_drawing(drawing_id="DRW-0010", revision=1, prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"])
            up_doc = drawing_registry.artifact_document(up)
            up_raw = drawing_registry.artifact_bytes(up)
            (root / "drawings").mkdir(parents=True, exist_ok=True)
            (root / "drawings" / "DRW-0010.rev1.json").write_bytes(up_raw)
            down = _sample_drawing(
                drawing_id="DRW-0011", revision=1, prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"],
                entrypoints=[{"id": "EP-02", "kind": "api", "auth": "none", "limits": {}, "ref": {"drawing_id": "DRW-0010", "entrypoint": "EP-01", "revision": 1}}],
                tasks=[{"task_id": "T01", "kind": "build", "depends_on": ["DRW-0010/T01"], "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
            )
            down_doc = drawing_registry.artifact_document(down)
            down_raw = drawing_registry.artifact_bytes(down)
            (root / "drawings" / "DRW-0011.rev1.json").write_bytes(down_raw)
            _write_drawing_registry(root, [
                {"drawing_id": "DRW-0010", "revision": 1, "drawing_hash": up_doc["drawing_hash"]},
                {"drawing_id": "DRW-0011", "revision": 1, "drawing_hash": down_doc["drawing_hash"]},
            ])
            ledger = ledger_store.Ledger(root)
            for did, doc, raw in (("DRW-0010", up_doc, up_raw), ("DRW-0011", down_doc, down_raw)):
                _append_event(ledger, "drawing.validated", {"kind": "drawing", "id": did, "rev": 1}, {
                    "drawing_id": did, "revision": 1, "drawing_hash": doc["drawing_hash"], "json_hash": canonical.sha256_hex(raw),
                    "prd": {"id": "PRD-0001", "rev": 1, "hash": hashes["prd1"]}, "task_ids": ["T01"],
                })
            fs_ok: list[dict[str, str]] = []
            req_down = review_checks._required_pins(root, {"kind": "drawing", "id": "DRW-0011", "rev": 1}, fs_ok)
            self.assertEqual(fs_ok, [])
            self.assertIn(("drawing", "DRW-0010", 1, up_doc["drawing_hash"]), [(p["kind"], p["id"], p["rev"], p["hash"]) for p in req_down])
            # 目标版本不可核（ref 指向未注册 rev99）→ 明确拒绝
            bad_down = copy.deepcopy(down)
            bad_down["drawing_id"] = "DRW-0012"
            bad_down["architecture"]["entrypoints"][0]["ref"]["revision"] = 99
            bad_doc = drawing_registry.artifact_document(bad_down)
            bad_raw = drawing_registry.artifact_bytes(bad_down)
            (root / "drawings" / "DRW-0012.rev1.json").write_bytes(bad_raw)
            _write_drawing_registry(root, [
                {"drawing_id": "DRW-0010", "revision": 1, "drawing_hash": up_doc["drawing_hash"]},
                {"drawing_id": "DRW-0011", "revision": 1, "drawing_hash": down_doc["drawing_hash"]},
                {"drawing_id": "DRW-0012", "revision": 1, "drawing_hash": bad_doc["drawing_hash"]},
            ])
            _append_event(ledger, "drawing.validated", {"kind": "drawing", "id": "DRW-0012", "rev": 1}, {
                "drawing_id": "DRW-0012", "revision": 1, "drawing_hash": bad_doc["drawing_hash"], "json_hash": canonical.sha256_hex(bad_raw),
                "prd": {"id": "PRD-0001", "rev": 1, "hash": hashes["prd1"]}, "task_ids": ["T01"],
            })
            fs_bad: list[dict[str, str]] = []
            review_checks._required_pins(root, {"kind": "drawing", "id": "DRW-0012", "rev": 1}, fs_bad)
            self.assertIn("E_FIELD_MISSING", [f["code"] for f in fs_bad])

        # P1-5: 里程碑 PLAN 身份 + 不跳过残缺较新确认事件
        real_ms = slice_digest.latest_milestone_event(ledger_store.Ledger(ROOT).verified_events())
        assert real_ms is not None and real_ms["plan_digest"]
        bad_id_fs: list[dict[str, str]] = []
        review_checks._check_pins(
            ROOT,
            [{"kind": "milestones", "id": "NO_SUCH_PLAN", "rev": real_ms["revision"], "hash": real_ms["plan_digest"]}],
            bad_id_fs,
            artifact={"kind": "milestones", "id": "PLAN", "rev": real_ms["revision"]},
        )
        self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in bad_id_fs])
        ms_corrupt_newer = slice_digest.latest_milestone_event([
            {"type": "milestones.confirmed", "object": {"kind": "milestone", "id": "PLAN", "rev": 3}, "payload": {"plan_digest": "a" * 64}},
            {"type": "milestones.confirmed", "object": {"kind": "milestone", "id": "PLAN", "rev": 4}, "payload": "not-a-dict"},
        ])
        self.assertEqual(ms_corrupt_newer, {"id": "PLAN", "revision": 4, "plan_digest": None})
        self.assertFalse(slice_digest.verify_upstream_pin("milestones", {"id": "PLAN", "rev": 3, "hash": "a" * 64}, ms_corrupt_newer, {"full": True}).equivalent)

        # P2-1: ARCH tech 精确技术名匹配（flock 不误命中 portalocker, not flock）+ 真实投影顶层 tech 保留
        a_lock1 = _sample_arch(revision=1, technology=[
            {"point": "concurrency_model", "decision": "portalocker, not flock", "reason": "跨平台"},
            {"point": "framework_libraries", "decision": "json（标准库）", "reason": "标准库"},
        ])
        a_lock2 = _sample_arch(revision=2, technology=[
            {"point": "concurrency_model", "decision": "portalocker 2.0, not flock", "reason": "升级"},
            {"point": "framework_libraries", "decision": "json（标准库）", "reason": "标准库"},
        ])
        self.assertTrue(slice_digest.verify_upstream_pin("arch", a_lock1, a_lock2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": ["flock"]}).equivalent)
        self.assertTrue(slice_digest.verify_upstream_pin("arch", a_lock1, a_lock2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": ["lock"]}).equivalent)
        self.assertFalse(slice_digest.verify_upstream_pin("arch", a_lock1, a_lock2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": ["portalocker"]}).equivalent)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd1 = _sample_prd(rev=1)
            hashes = _seed_prd_and_arch_repo(root, prd1, _sample_prd(rev=2), a_lock1, a_lock2)
            drw_tech = _sample_drawing(
                drawing_id="DRW-0001", revision=1, prd_rev=1, prd_hash_hex=hashes["prd1"],
                arch_rev=1, arch_hash_hex=hashes["arch1"], modules=["mod_a"], tech=["json"],
            )
            # 真实投影生成函数：不保留顶层 tech
            proj_doc = drawing_registry.artifact_document(drw_tech)
            self.assertNotIn("tech", proj_doc)
            drawing_registry.write_artifact(root, drw_tech)
            (root / "drawings" / "DRW-0001.md").write_text(
                "# DRW-0001\n\n```codist-drawing\n" + json.dumps(drw_tech, ensure_ascii=False, indent=2) + "\n```\n",
                encoding="utf-8",
            )
            _write_drawing_registry(root, [{"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": proj_doc["drawing_hash"]}])
            # 仅改 concurrency_model（未命中顶层 tech=["json"]）→ 经真实投影 + 匹配正文仍 clean
            fs_clean: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": hashes["arch1"]}],
                fs_clean,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            self.assertEqual(fs_clean, [])
            # 篡改工作稿 md（hash 不再匹配登记 hash）→ 不信任工作稿，回退无 tech 整表敏感而判 stale
            tampered_drw = copy.deepcopy(drw_tech)
            tampered_drw["tech"] = ["json", "extra"]
            (root / "drawings" / "DRW-0001.md").write_text(
                "# DRW-0001\n\n```codist-drawing\n" + json.dumps(tampered_drw, ensure_ascii=False, indent=2) + "\n```\n",
                encoding="utf-8",
            )
            fs_tamp: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": hashes["arch1"]}],
                fs_tamp,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in fs_tamp])

    def test_r1_fix2_regressions(self) -> None:
        """T2-FIX2 回归：针对 codex-r1 的 4 P1 + 2 P2 逐条补齐真实反例。"""
        # 1. drawing_arch_pin: 同版 / pinned_revision >= newest 仍核订阅与快照，且保留旧图豁免
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd1 = _sample_prd(rev=1)
            arch1 = _sample_arch(revision=1)
            hashes = _seed_prd_and_arch_repo(root, prd1, _sample_prd(rev=2), arch1)
            events = ledger_store.Ledger(root).verified_events()
            drw_ok = _sample_drawing(prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"])
            self.assertFalse(drawing_arch_pin._stale_applies(
                drw_ok, root, events, arch_id="ARCH-0001", pinned_revision=1, newest=1,
                pin_hash=hashes["arch1"], latest_hash=hashes["arch1"],
            ))
            drw_empty = _sample_drawing(prd_rev=1, prd_hash_hex=hashes["prd1"], arch_rev=1, arch_hash_hex=hashes["arch1"], modules=[])
            self.assertTrue(drawing_arch_pin._stale_applies(
                drw_empty, root, events, arch_id="ARCH-0001", pinned_revision=1, newest=1,
                pin_hash=hashes["arch1"], latest_hash=hashes["arch1"],
            ))
            self.assertTrue(drawing_arch_pin._stale_applies(
                drw_empty, root, events, arch_id="ARCH-0001", pinned_revision=2, newest=1,
                pin_hash=hashes["arch1"], latest_hash=hashes["arch1"],
            ))
            self.assertTrue(drawing_arch_pin._stale_applies(
                drw_ok, root, events, arch_id="ARCH-0001", pinned_revision=1, newest=1,
                pin_hash=hashes["arch1"], latest_hash=None,
            ))
            # 同版但 ARCH 快照被删 → 不可核，不得 clean
            (root / "arch" / "ARCH-0001.rev1.md").unlink()
            (root / "arch" / "ARCH-0001.md").unlink()
            self.assertTrue(drawing_arch_pin._stale_applies(
                drw_ok, root, events, arch_id="ARCH-0001", pinned_revision=1, newest=1,
                pin_hash=hashes["arch1"], latest_hash=hashes["arch1"],
            ))

        # 2. review_checks._block_for / _check_pins: 缺匹配正文时不得拿无顶层 tech 投影放行同版 ARCH pin
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd1 = _sample_prd(rev=1)
            arch1 = _sample_arch(revision=1)
            hashes = _seed_prd_and_arch_repo(root, prd1, _sample_prd(rev=2), arch1)
            drw = _sample_drawing(
                drawing_id="DRW-0001", revision=1, prd_rev=1, prd_hash_hex=hashes["prd1"],
                arch_rev=1, arch_hash_hex=hashes["arch1"], modules=["mod_a"], tech=["json"],
            )
            proj_doc = drawing_registry.artifact_document(drw)
            drawing_registry.write_artifact(root, drw)
            _write_drawing_registry(root, [{"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": proj_doc["drawing_hash"]}])
            # 只有 codist/drawing-json@1 投影、无匹配 md 正文 → 同版 ARCH pin 也必须显式不可核
            fs_no_md: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": hashes["arch1"]}],
                fs_no_md,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in fs_no_md])
            self.assertIn("invalid_subscription", fs_no_md[0]["message"])

        # 3. slice_digest: 真实 PRD rev34 删 statement/criterion、真实 ARCH rev25 显式不存在 ADR → 不等价
        prd34 = json.loads((ROOT / "prd" / "PRD-0001.rev34.json").read_text("utf-8"))["machine"]
        req0 = prd34["requirements"][0]
        ac0_id = req0["acceptance"][0]
        prd_no_stmt = copy.deepcopy(prd34)
        prd_no_stmt["requirements"][0].pop("statement")
        v_stmt = slice_digest.verify_upstream_pin("prd", prd_no_stmt, prd_no_stmt, {"req_refs": [req0["req_id"]], "ac_refs": []})
        self.assertFalse(v_stmt.equivalent)
        self.assertEqual(v_stmt.reason, "missing_subscribed_item")
        prd_no_crit = copy.deepcopy(prd34)
        for ac in prd_no_crit["acceptance"]:
            if ac["ac_id"] == ac0_id:
                ac.pop("criterion")
        v_crit = slice_digest.verify_upstream_pin("prd", prd_no_crit, prd_no_crit, {"req_refs": [req0["req_id"]], "ac_refs": []})
        self.assertFalse(v_crit.equivalent)
        self.assertEqual(v_crit.reason, "missing_subscribed_item")
        arch25, err25 = arch_schema.parse((ROOT / "arch" / "ARCH-0001.rev25.md").read_text("utf-8"))
        assert arch25 is not None and not err25
        v_adr = slice_digest.verify_upstream_pin(
            "arch", arch25, arch25,
            {"modules": [arch25["modules"][0]["id"]], "req_refs": [], "adrs": ["ADR-999"], "tech": []},
        )
        self.assertFalse(v_adr.equivalent)
        self.assertEqual(v_adr.reason, "missing_subscribed_item")

        # 4. review_checks: 显式必需 pin 核完整 (kind,id,rev,hash)（真实 DRW-0002.rev23 ref=rev25 vs rev30 冲突）+ 不可读消费图拒绝
        drw2_path = ROOT / "drawings" / "DRW-0002.rev23.json"
        drw2_raw = drw2_path.read_bytes()
        drw2_sha = canonical.sha256_hex(drw2_raw)
        drw1_rev30 = json.loads((ROOT / "drawings" / "DRW-0001.rev30.json").read_text("utf-8"))["drawing_hash"]
        pin_rev30 = {"kind": "drawing", "id": "DRW-0001", "rev": 30, "hash": drw1_rev30}
        conflict_art = {
            "kind": "drawing", "id": "DRW-0002", "rev": 23,
            "path": "drawings/DRW-0002.rev23.json", "sha256": drw2_sha, "bytes_len": len(drw2_raw),
            "scope": {"anchors": [], "req_refs": [], "ac_refs": [], "tasks": []},
        }
        conflict_rep = {
            "input": {
                "artifact": {"kind": "drawing", "id": "DRW-0002", "rev": 23, "sha256": drw2_sha, "bytes_len": len(drw2_raw)},
                "rubric": "codist/review-rubric@1",
                "materials": {"drawings/DRW-0002.rev23.json": drw2_sha},
                "pins": [pin_rev30],
            },
            "coverage": {"anchors": [], "req_refs": [], "ac_refs": [], "tasks": []},
        }
        conflict_fs: list[dict[str, str]] = []
        ok_pin_only = review_checks._check_claimed_binding(
            ROOT, conflict_rep, conflict_art, conflict_fs, required_pins=[pin_rev30], pin_only=True,
        )
        self.assertFalse(ok_pin_only)
        self.assertTrue(any(f["code"] == "E_FIELD_MISSING" and "DRW-0001" in f["message"] for f in conflict_fs), conflict_fs)
        unreadable_fs: list[dict[str, str]] = []
        review_checks._extra_drawing_pins(ROOT, None, [pin_rev30], unreadable_fs)
        self.assertIn("E_FIELD_MISSING", [f["code"] for f in unreadable_fs])

        # 5. slice_digest.latest_milestone_event: object.kind != "milestone" 判不可核，不回退旧版
        real_events = ledger_store.Ledger(ROOT).verified_events()
        mutated_events = copy.deepcopy(real_events)
        ms_rev24 = [e for e in mutated_events if e.get("type") == "milestones.confirmed" and (e.get("object") or {}).get("rev") == 24]
        self.assertTrue(ms_rev24)
        ms_rev24[-1]["object"]["kind"] = "drawing"
        bad_ms = slice_digest.latest_milestone_event(mutated_events)
        self.assertEqual(bad_ms, {"id": "PLAN", "revision": None, "plan_digest": None})
        real_rev24 = slice_digest.latest_milestone_event(real_events)
        assert real_rev24 is not None and real_rev24["plan_digest"]
        self.assertFalse(slice_digest.verify_upstream_pin(
            "milestones", {"id": "PLAN", "rev": real_rev24["revision"], "hash": real_rev24["plan_digest"]}, bad_ms, {"full": True},
        ).equivalent)

        # 6. P2: tech 只匹配已选技术名（portalocker rather than flock 负例 + 说明词不拆成候选）
        a_rt1 = _sample_arch(revision=1, technology=[
            {"point": "concurrency_model", "decision": "portalocker rather than flock", "reason": "跨平台锁"},
            {"point": "framework_libraries", "decision": "json（标准库）", "reason": "标准库"},
        ])
        a_rt2 = _sample_arch(revision=2, technology=[
            {"point": "concurrency_model", "decision": "portalocker rather than flock", "reason": "改说明文字"},
            {"point": "framework_libraries", "decision": "json（标准库）", "reason": "标准库"},
        ])
        self.assertTrue(slice_digest.verify_upstream_pin("arch", a_rt1, a_rt2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": ["flock"]}).equivalent)
        self.assertTrue(slice_digest.verify_upstream_pin("arch", a_rt1, a_rt2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": ["rather"]}).equivalent)
        self.assertFalse(slice_digest.verify_upstream_pin("arch", a_rt1, a_rt2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": ["portalocker"]}).equivalent)

        # 7. T2-FIX3 补充加固：显式 None / 投影直传 invalid_subscription、删 source_refs / @4 component rejects、额外 tech 否定表达
        proj_sub = slice_digest.drawing_arch_subscription({"schema": "codist/drawing-json@1", "architecture": {"modules": [{"id": "mod_a"}]}})
        v_proj = slice_digest.verify_upstream_pin("arch", arch25, arch25, proj_sub)
        self.assertFalse(v_proj.equivalent)
        self.assertEqual(v_proj.reason, "invalid_subscription")
        self.assertEqual(
            slice_digest.verify_upstream_pin("arch", arch25, arch25, {"modules": [arch25["modules"][0]["id"]], "tech": None}).reason,
            "invalid_subscription",
        )
        prd_no_src = copy.deepcopy(prd34)
        prd_no_src["requirements"][0].pop("source_refs")
        self.assertEqual(
            slice_digest.verify_upstream_pin("prd", prd_no_src, prd_no_src, {"req_refs": [req0["req_id"]], "ac_refs": []}).reason,
            "missing_subscribed_item",
        )
        arch25_no_rj = copy.deepcopy(arch25)
        mod0 = arch25_no_rj["modules"][0]
        for comp in arch25_no_rj["components"]:
            if comp["id"] == mod0["component"]:
                comp.pop("rejects", None)
        self.assertEqual(
            slice_digest.verify_upstream_pin("arch", arch25_no_rj, arch25_no_rj, {"modules": [mod0["id"]], "req_refs": [], "adrs": [], "tech": []}).reason,
            "missing_subscribed_item",
        )
        self.assertEqual(slice_digest._chosen_names("only stdlib; do not introduce pydantic"), {"stdlib"})
        self.assertEqual(slice_digest._chosen_names("prefer portalocker over flock"), {"portalocker"})

    def test_r2_fix4_regressions(self) -> None:
        """T2-FIX4 回归：关闭 codex-r2 的 3 P1 / 1 P2 全部真实反例。"""
        # P1-1: 真实 DRW-0001.rev28 缺匹配正文；仅把投影 schema 改成 codist/drawing@7（无论是否重算 drawing_hash）不得判等价
        drw28_real = json.loads((ROOT / "drawings" / "DRW-0001.rev28.json").read_text("utf-8"))
        arch_pin28 = drw28_real["architecture"]["arch"]
        arch_rev28 = arch_pin28["revision"]
        arch_md28 = (ROOT / "arch" / f"ARCH-0001.rev{arch_rev28}.md").read_text("utf-8")
        arch_blk28, err_a28 = arch_schema.parse(arch_md28)
        assert arch_blk28 is not None and not err_a28
        arch_hash28 = arch_schema.content_digest(arch_blk28)
        self.assertEqual(arch_hash28, arch_pin28["hash"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "arch").mkdir(parents=True, exist_ok=True)
            (root / "arch" / f"ARCH-0001.rev{arch_rev28}.md").write_text(arch_md28, encoding="utf-8")
            _write_arch_registry(root, [{"arch_id": "ARCH-0001", "revision": arch_rev28, "arch_hash": arch_hash28}])
            tampered_proj = copy.deepcopy(drw28_real)
            tampered_proj["schema"] = "codist/drawing@7"
            _write_json(root / "drawings" / "DRW-0001.rev28.json", tampered_proj)
            _write_drawing_registry(root, [{"drawing_id": "DRW-0001", "revision": 28, "drawing_hash": drw28_real["drawing_hash"]}])
            ledger = ledger_store.Ledger(root)
            _append_event(ledger, "arch.registered", {"kind": "arch", "id": "ARCH-0001", "rev": arch_rev28},
                          {"arch_id": "ARCH-0001", "revision": arch_rev28, "arch_hash": arch_hash28})
            _append_event(ledger, "drawing.validated", {"kind": "drawing", "id": "DRW-0001", "rev": 28}, {
                "drawing_id": "DRW-0001", "revision": 28, "drawing_hash": drw28_real["drawing_hash"],
                "json_hash": "0" * 64, "prd": drw28_real["prd"], "task_ids": [t["task_id"] for t in drw28_real["tasks"]],
            })
            self.assertIsNone(review_checks._block_for(root, "drawing", "DRW-0001", 28, require_text=True))
            fs_p1_1: list[dict[str, str]] = []
            review_checks._check_pins(
                root,
                [{"kind": "arch", "id": "ARCH-0001", "rev": arch_rev28, "hash": arch_hash28}],
                fs_p1_1,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 28},
            )
            self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in fs_p1_1])
            self.assertIn("invalid_subscription", fs_p1_1[0]["message"])

        # P1-2: 真实 PRD rev34 删 REQ-01.origin 或改 AC-01.verify 为字符串；真实 ARCH rev25 所属组件清空 req_refs → 均拒
        prd34 = json.loads((ROOT / "prd" / "PRD-0001.rev34.json").read_text("utf-8"))["machine"]
        prd_no_origin = copy.deepcopy(prd34)
        for req in prd_no_origin["requirements"]:
            if req["req_id"] == "REQ-01":
                req.pop("origin")
        v_origin = slice_digest.verify_upstream_pin("prd", prd_no_origin, prd_no_origin, {"req_refs": ["REQ-01"], "ac_refs": []})
        self.assertFalse(v_origin.equivalent)
        self.assertEqual(v_origin.reason, "missing_subscribed_item")

        prd_str_verify = copy.deepcopy(prd34)
        for ac in prd_str_verify["acceptance"]:
            if ac["ac_id"] == "AC-01":
                ac["verify"] = "pytest tests/test_slice_digest.py"
        v_verify = slice_digest.verify_upstream_pin("prd", prd_str_verify, prd_str_verify, {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]})
        self.assertFalse(v_verify.equivalent)
        self.assertEqual(v_verify.reason, "missing_subscribed_item")

        arch25, err25 = arch_schema.parse((ROOT / "arch" / "ARCH-0001.rev25.md").read_text("utf-8"))
        assert arch25 is not None and not err25
        arch25_empty_rr = copy.deepcopy(arch25)
        mod0 = arch25_empty_rr["modules"][0]
        for comp in arch25_empty_rr["components"]:
            if comp["id"] == mod0["component"]:
                comp["req_refs"] = []
        v_rr = slice_digest.verify_upstream_pin(
            "arch", arch25_empty_rr, arch25_empty_rr,
            {"modules": [mod0["id"]], "req_refs": [], "adrs": [], "tech": []},
        )
        self.assertFalse(v_rr.equivalent)
        self.assertEqual(v_rr.reason, "missing_subscribed_item")
        # 历史版本（@2 / @3）不追加 @4 新要求
        for hist_rev in (3, 4):
            hist_arch, herr = arch_schema.parse((ROOT / "arch" / f"ARCH-0001.rev{hist_rev}.md").read_text("utf-8"))
            assert hist_arch is not None and not herr
            self.assertTrue(slice_digest.verify_upstream_pin(
                "arch", hist_arch, hist_arch,
                {"modules": [hist_arch["modules"][0]["id"]], "req_refs": [], "adrs": [], "tech": []},
            ).equivalent)

        # P1-3: 删消费图投影 architecture.entrypoints 并重算材料摘要，不能派生成空依赖放行；可从匹配正文恢复，恢复不了即拒
        drw2_raw = (ROOT / "drawings" / "DRW-0002.rev23.json").read_bytes()
        drw2_real = json.loads(drw2_raw)
        drw1_rev30_raw = (ROOT / "drawings" / "DRW-0001.rev30.json").read_bytes()
        drw1_rev30 = json.loads(drw1_rev30_raw.decode("utf-8"))
        pin_rev30 = {"kind": "drawing", "id": "DRW-0001", "rev": 30, "hash": drw1_rev30["drawing_hash"]}
        # 合法空数组 vs 缺字段
        empty_drawing = _sample_drawing(entrypoints=[], tasks=[])
        self.assertEqual(slice_digest.drawing_cross_refs(empty_drawing), ([], True))
        self.assertEqual(slice_digest.drawing_cross_refs({**empty_drawing, "architecture": {}}), ([], False))
        self.assertEqual(slice_digest.drawing_cross_refs({**empty_drawing, "tasks": [{"task_id": "T01"}]}), ([], False))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            drw2_stripped = copy.deepcopy(drw2_real)
            drw2_stripped["architecture"].pop("entrypoints")
            stripped_path = root / "drawings" / "DRW-0002.rev23.json"
            _write_json(stripped_path, drw2_stripped)
            (root / "drawings" / "DRW-0001.rev30.json").write_bytes(drw1_rev30_raw)
            _write_drawing_registry(root, [
                {"drawing_id": "DRW-0001", "revision": 30, "drawing_hash": drw1_rev30["drawing_hash"]},
                {"drawing_id": "DRW-0002", "revision": 23, "drawing_hash": drw2_real["drawing_hash"]},
            ])
            ledger = ledger_store.Ledger(root)
            _append_event(ledger, "drawing.validated", {"kind": "drawing", "id": "DRW-0001", "rev": 30}, {
                "drawing_id": "DRW-0001", "revision": 30, "drawing_hash": drw1_rev30["drawing_hash"],
                "json_hash": canonical.sha256_hex(drw1_rev30_raw), "prd": drw1_rev30["prd"],
                "task_ids": [t["task_id"] for t in drw1_rev30["tasks"]],
            })
            _append_event(ledger, "drawing.validated", {"kind": "drawing", "id": "DRW-0002", "rev": 23}, {
                "drawing_id": "DRW-0002", "revision": 23, "drawing_hash": drw2_real["drawing_hash"],
                "json_hash": canonical.sha256_hex(drw2_raw), "prd": drw2_real["prd"],
                "task_ids": [task["task_id"] for task in drw2_real["tasks"]],
            })
            stripped_raw = stripped_path.read_bytes()
            stripped_sha = canonical.sha256_hex(stripped_raw)
            art = {
                "kind": "drawing", "id": "DRW-0002", "rev": 23,
                "path": "drawings/DRW-0002.rev23.json", "sha256": stripped_sha, "bytes_len": len(stripped_raw),
                "scope": {"anchors": [], "req_refs": [], "ac_refs": [], "tasks": []},
            }
            rep = {
                "input": {
                    "artifact": {"kind": "drawing", "id": "DRW-0002", "rev": 23, "sha256": stripped_sha, "bytes_len": len(stripped_raw)},
                    "rubric": "codist/review-rubric@1",
                    "materials": {"drawings/DRW-0002.rev23.json": stripped_sha},
                    "pins": [pin_rev30],
                },
                "coverage": {"anchors": [], "req_refs": [], "ac_refs": [], "tasks": []},
            }
            fs_strip: list[dict[str, str]] = []
            ok_strip = review_checks._check_claimed_binding(root, rep, art, fs_strip, required_pins=[pin_rev30], pin_only=True)
            self.assertFalse(ok_strip)
            self.assertTrue(any(f["code"] == "E_FIELD_MISSING" for f in fs_strip), fs_strip)

            self.assertEqual(slice_digest.drawing_cross_refs(drw2_real), ([("DRW-0001", 25)], True))
            for field in (None, "ref", "revision", "depends_on", "delete_rows"):
                with self.subTest(removed_or_corrupted=field):
                    modified = copy.deepcopy(drw2_real)
                    for entry in modified["architecture"]["entrypoints"]:
                        if entry["id"] in {"EP-09", "EP-10"}:
                            if field == "ref":
                                entry.pop("ref")
                            elif field == "revision":
                                entry["ref"].pop("revision")
                    if field == "depends_on":
                        modified["tasks"][0]["depends_on"] = ["DRW-0001:T01"]
                    if field == "delete_rows":
                        modified["architecture"]["entrypoints"] = [
                            entry for entry in modified["architecture"]["entrypoints"]
                            if entry["id"] not in {"EP-09", "EP-10"}
                        ]
                        self.assertEqual(slice_digest.drawing_cross_refs(modified), ([], True))
                    elif field is not None:
                        self.assertEqual(slice_digest.drawing_cross_refs(modified), ([], False))
                    if field is None:
                        stripped_path.write_bytes(drw2_raw)
                        self.assertEqual(review_checks._drawing_dependencies(root, "DRW-0002", 23, None), (
                            drw2_real, [("DRW-0001", 25)],
                        ))
                    else:
                        _write_json(stripped_path, modified)
                    raw = stripped_path.read_bytes()
                    binding = {"sha256": canonical.sha256_hex(raw), "bytes_len": len(raw)}
                    rep["input"]["artifact"].update(binding)
                    rep["input"]["materials"][art["path"]] = binding["sha256"]
                    findings: list[dict[str, str]] = []
                    self.assertFalse(review_checks._check_claimed_binding(
                        root, rep, {**art, **binding}, findings, required_pins=[pin_rev30], pin_only=True,
                    ))
                    self.assertTrue(any(
                        item["path"] == "/input/pins" and item["code"] == "E_FIELD_MISSING"
                        for item in findings
                    ), findings)

            # 残缺投影但存在与登记 hash 匹配的正文 → 从正文恢复跨图 pin 并准确拦截冲突或放行正确 pin
            prd1 = _sample_prd(rev=1)
            arch1 = _sample_arch(revision=1)
            t2 = Path(tmp) / "recover"
            t2.mkdir()
            h2 = _seed_prd_and_arch_repo(t2, prd1, _sample_prd(rev=2), arch1)
            up = _sample_drawing(drawing_id="DRW-0010", revision=1, prd_rev=1, prd_hash_hex=h2["prd1"], arch_rev=1, arch_hash_hex=h2["arch1"])
            up_doc = drawing_registry.artifact_document(up)
            up_raw = drawing_registry.artifact_bytes(up)
            (t2 / "drawings").mkdir(parents=True, exist_ok=True)
            (t2 / "drawings" / "DRW-0010.rev1.json").write_bytes(up_raw)
            down = _sample_drawing(
                drawing_id="DRW-0011", revision=1, prd_rev=1, prd_hash_hex=h2["prd1"], arch_rev=1, arch_hash_hex=h2["arch1"],
                entrypoints=[{"id": "EP-02", "kind": "api", "auth": "none", "limits": {}, "ref": {"drawing_id": "DRW-0010", "entrypoint": "EP-01", "revision": 1}}],
            )
            down_doc = drawing_registry.artifact_document(down)
            _write_drawing_md(t2 / "drawings" / "DRW-0011.md", down)
            _write_drawing_registry(t2, [
                {"drawing_id": "DRW-0010", "revision": 1, "drawing_hash": up_doc["drawing_hash"]},
                {"drawing_id": "DRW-0011", "revision": 1, "drawing_hash": down_doc["drawing_hash"]},
            ])
            l2 = ledger_store.Ledger(t2)
            _append_event(l2, "drawing.validated", {"kind": "drawing", "id": "DRW-0010", "rev": 1}, {
                "drawing_id": "DRW-0010", "revision": 1, "drawing_hash": up_doc["drawing_hash"],
                "json_hash": canonical.sha256_hex(up_raw), "prd": {"id": "PRD-0001", "rev": 1, "hash": h2["prd1"]}, "task_ids": ["T01"],
            })
            for omitted in ("entrypoints", "ref", "revision", "depends_on", "delete_rows"):
                with self.subTest(recovery=omitted):
                    projection = copy.deepcopy(down_doc)
                    if omitted == "entrypoints":
                        projection["architecture"].pop(omitted)
                    elif omitted == "delete_rows":
                        projection["architecture"]["entrypoints"].clear()
                    elif omitted == "depends_on":
                        projection["tasks"][0][omitted] = ["DRW-0010:T01"]
                    else:
                        entry = projection["architecture"]["entrypoints"][0]
                        (entry if omitted == "ref" else entry["ref"]).pop(omitted)
                    _write_json(t2 / "drawings" / "DRW-0011.rev1.json", projection)
                    fs_rec: list[dict[str, str]] = []
                    recovered = review_checks._extra_drawing_pins(t2, projection, [], fs_rec, aid="DRW-0011", rev=1)
                    self.assertEqual(fs_rec, [])
                    self.assertEqual(recovered, [{"kind": "drawing", "id": "DRW-0010", "rev": 1, "hash": up_doc["drawing_hash"]}])
                    review_checks._check_pins(t2, recovered, fs_rec, artifact={"kind": "drawing", "id": "DRW-0011", "rev": 1})
                    self.assertEqual(fs_rec, [])

        # P2: 否定项（flock/fcntl）与说明词（for portability and performance）不得拆成已选技术名
        self.assertEqual(slice_digest._chosen_names("portalocker rather than flock/fcntl"), {"portalocker"})
        self.assertEqual(slice_digest._chosen_names("portalocker for portability and performance"), {"portalocker"})
        self.assertEqual(slice_digest._chosen_names("portalocker and sqlite3 rather than flock/fcntl for portability and performance"), {"portalocker", "sqlite3"})
        self.assertEqual(slice_digest._chosen_names("click-to-run"), {"click-to-run"})
        for decision, neg_tech in (
            ("portalocker rather than flock/fcntl", "fcntl"),
            ("portalocker for portability and performance", "performance"),
        ):
            a1 = _sample_arch(revision=1, technology=[
                {"point": "concurrency_model", "decision": decision, "reason": "初版理由"},
                {"point": "framework_libraries", "decision": "json（标准库）", "reason": "标准库"},
            ])
            a2 = _sample_arch(revision=2, technology=[
                {"point": "concurrency_model", "decision": decision, "reason": "仅修改说明文字"},
                {"point": "framework_libraries", "decision": "json（标准库）", "reason": "标准库"},
            ])
            with self.subTest(decision=decision, neg_tech=neg_tech):
                self.assertTrue(slice_digest.verify_upstream_pin("arch", a1, a2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": [neg_tech]}).equivalent)
                self.assertFalse(slice_digest.verify_upstream_pin("arch", a1, a2, {"modules": ["mod_a"], "req_refs": ["REQ-01"], "adrs": [], "tech": ["portalocker"]}).equivalent)


    def test_r3_fix5_drawing_entrypoints(self) -> None:
        drawing = json.loads((ROOT / "drawings" / "DRW-0002.rev23.json").read_text("utf-8"))
        for entry_id, fields in (("EP-01", ("kind", "limits", "invoke", "created_by")), ("EP-09", ("ref", "revision"))):
            subscription = {"entrypoints": [entry_id]}
            self.assertTrue(slice_digest.verify_upstream_pin("drawing", drawing, drawing, subscription).equivalent)
            for field in fields:
                with self.subTest(entry=entry_id, removed=field):
                    broken = copy.deepcopy(drawing)
                    entry = next(row for row in broken["architecture"]["entrypoints"] if row["id"] == entry_id)
                    (entry["ref"] if field == "revision" else entry).pop(field)
                    verdict = slice_digest.verify_upstream_pin("drawing", broken, broken, subscription)
                    self.assertFalse(verdict.equivalent)
                    self.assertEqual(verdict.reason, "missing_subscribed_item")
                    self.assertIsNone(slice_digest.drawing_export_digest(broken, [entry_id]))

        reference = next(row for row in drawing["architecture"]["entrypoints"] if row["id"] == "EP-09")
        reference = {**reference, "ref": {key: value for key, value in reference["ref"].items() if key != "reason"}}
        historical = _sample_drawing(entrypoints=[reference])
        self.assertIsNone(slice_digest.drawing_export_digest({**historical, "schema": "codist/drawing@3"}, ["EP-09"]))
        self.assertIsNotNone(slice_digest.drawing_export_digest({**historical, "schema": "codist/drawing@4"}, ["EP-09"]))

    def test_r3_fix5_unknown_schemas_and_enum_types(self) -> None:
        prd = json.loads((ROOT / "prd" / "PRD-0001.rev34.json").read_text("utf-8"))["machine"]
        arch, errors = arch_schema.parse((ROOT / "arch" / "ARCH-0001.rev25.md").read_text("utf-8"))
        assert arch is not None and not errors
        prd_sub = {"req_refs": ["REQ-01"]}
        arch_sub = {"modules": [arch["modules"][0]["id"]]}
        for kind, block, subscription in (("prd", prd, prd_sub), ("arch", arch, arch_sub)):
            self.assertTrue(slice_digest.verify_upstream_pin(kind, block, block, subscription).equivalent)
            for schema in (f"codist/{kind}@999", f"codist/{kind}@²", []):
                with self.subTest(kind=kind, schema=schema):
                    unknown = {**block, "schema": schema}
                    for scope in (subscription, {"pin_only": True}):
                        verdict = slice_digest.verify_upstream_pin(kind, unknown, unknown, scope)
                        self.assertFalse(verdict.equivalent)
                        self.assertEqual(verdict.reason, "incomplete_snapshot")
                    digest = (slice_digest.req_slice_digest(unknown, prd_sub["req_refs"]) if kind == "prd"
                              else slice_digest.arch_consumer_digest(unknown, arch_sub))
                    self.assertIsNone(digest)

        for field, kind, block, rows, subscription in (
            ("origin", "prd", prd, "requirements", prd_sub),
            ("role", "arch", arch, "layers", arch_sub),
            ("status", "arch", arch, "modules", arch_sub),
        ):
            with self.subTest(field=field):
                broken = copy.deepcopy(block)
                row = (next(entry for entry in broken[rows] if entry["req_id"] == "REQ-01")
                       if kind == "prd" else broken[rows][0])
                row[field] = []
                verdict = slice_digest.verify_upstream_pin(kind, broken, broken, subscription)
                self.assertFalse(verdict.equivalent)
                self.assertEqual(verdict.reason, "missing_subscribed_item")

    def test_r3_fix5_postposed_rejection(self) -> None:
        decision = "portalocker; flock/fcntl rejected"
        self.assertEqual(slice_digest._chosen_names(decision), {"portalocker"})
        self.assertEqual(slice_digest._chosen_names("portalocker/flock"), {"portalocker", "flock"})
        before = _sample_arch(technology=[{"point": "locking", "decision": decision, "reason": "original"}])
        after = copy.deepcopy(before)
        after["technology"][0]["reason"] = "updated"
        for name, reason in (("flock", "slice_equal"), ("fcntl", "slice_equal"), ("portalocker", "slice_changed")):
            with self.subTest(tech=name):
                verdict = slice_digest.verify_upstream_pin("arch", before, after, {"modules": ["mod_a"], "tech": [name]})
                self.assertEqual(verdict.reason, reason)

    def test_adr_normalization_and_same_rev_pin_regression(self) -> None:
        """R05A T02: 两位/三位 ADR 归一、精确优先不串号、同号歧义 fail-closed 及同版 E_ARCH_STALE 回归。"""
        adr01 = {"id": "ADR-01", "gap": "两位编号", "options": "A/B", "decision": "A", "owner": "op", "revisit": "无"}
        arch_two_digit = _sample_arch(revision=1, adrs=[adr01])
        for sub_adr in ("ADR-01", "ADR-001"):
            with self.subTest(sub_adr=sub_adr):
                verdict = slice_digest.verify_upstream_pin(
                    "arch", arch_two_digit, arch_two_digit, {"modules": ["mod_a"], "adrs": [sub_adr]},
                )
                self.assertTrue(verdict.equivalent)
                self.assertEqual(verdict.reason, "slice_equal")
        arch_two_digit_changed = _sample_arch(revision=2, adrs=[{**adr01, "decision": "B"}])
        changed = slice_digest.verify_upstream_pin(
            "arch", arch_two_digit, arch_two_digit_changed, {"modules": ["mod_a"], "adrs": ["ADR-001"]},
        )
        self.assertFalse(changed.equivalent)
        self.assertEqual(changed.reason, "slice_changed")

        # 精确优先不串号：ARCH 同时含 ADR-01 与 ADR-001
        adr001 = {"id": "ADR-001", "gap": "三位编号", "options": "X/Y", "decision": "X", "owner": "op", "revisit": "无"}
        arch_both = _sample_arch(revision=1, adrs=[adr01, adr001])
        arch_edit_01 = _sample_arch(revision=2, adrs=[{**adr01, "decision": "B"}, adr001])
        arch_edit_001 = _sample_arch(revision=2, adrs=[adr01, {**adr001, "decision": "Y"}])
        self.assertTrue(slice_digest.verify_upstream_pin(
            "arch", arch_both, arch_edit_01, {"modules": ["mod_a"], "adrs": ["ADR-001"]},
        ).equivalent)
        self.assertFalse(slice_digest.verify_upstream_pin(
            "arch", arch_both, arch_edit_001, {"modules": ["mod_a"], "adrs": ["ADR-001"]},
        ).equivalent)
        self.assertTrue(slice_digest.verify_upstream_pin(
            "arch", arch_both, arch_edit_001, {"modules": ["mod_a"], "adrs": ["ADR-01"]},
        ).equivalent)
        self.assertFalse(slice_digest.verify_upstream_pin(
            "arch", arch_both, arch_edit_01, {"modules": ["mod_a"], "adrs": ["ADR-01"]},
        ).equivalent)

        # 同号多义 fail-closed：ARCH 含同号多条，订阅非精确等价写法必须判 False
        ambiguous = slice_digest.verify_upstream_pin(
            "arch", arch_both, arch_both, {"modules": ["mod_a"], "adrs": ["ADR-0001"]},
        )
        self.assertFalse(ambiguous.equivalent)
        self.assertEqual(ambiguous.reason, "missing_subscribed_item")
        arch_two_same_num = _sample_arch(revision=1, adrs=[adr01, {**adr001, "id": "ADR-0001"}])
        ambiguous2 = slice_digest.verify_upstream_pin(
            "arch", arch_two_same_num, arch_two_same_num, {"modules": ["mod_a"], "adrs": ["ADR-001"]},
        )
        self.assertFalse(ambiguous2.equivalent)
        self.assertEqual(ambiguous2.reason, "missing_subscribed_item")

        # 超长数字 ADR 编号不抛 ValueError
        arch_huge_num = _sample_arch(revision=1, adrs=[adr01, {**adr001, "id": "ADR-" + "9" * 5000}])
        huge_ok = slice_digest.verify_upstream_pin(
            "arch", arch_huge_num, arch_huge_num, {"modules": ["mod_a"], "adrs": ["ADR-001"]},
        )
        self.assertTrue(huge_ok.equivalent)
        self.assertEqual(huge_ok.reason, "slice_equal")

        # 端到端回归：ARCH rev1 只有 ADR-01、图纸 pin rev1 订阅 ADR-001 → 不再误报 E_ARCH_STALE
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = _seed_prd_and_arch_repo(root, _sample_prd(rev=1), _sample_prd(rev=2), copy.deepcopy(arch_two_digit))
            drw = _sample_drawing(
                prd_rev=1, prd_hash_hex=hashes["prd1"],
                arch_rev=1, arch_hash_hex=hashes["arch1"],
                modules=["mod_a"], adrs=["ADR-001"],
            )
            events = ledger_store.Ledger(root).verified_events()
            pin_findings: list[dict[str, str]] = []
            drawing_arch_pin.check_arch_pin(drw, pin_findings, root, events=events)
            self.assertNotIn("E_ARCH_STALE", [f["code"] for f in pin_findings])
            self.assertFalse(drawing_arch_pin.stale_between(
                drw, root, events, arch_id="ARCH-0001", pinned_revision=1, newest=1,
            ))


if __name__ == "__main__":
    unittest.main()
