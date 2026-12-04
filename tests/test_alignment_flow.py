"""REQ-155 / AC-181：对齐流、局部隔离、记录后新图/新版本策略、kind:align 与 retires[] 四谓词（M7B T4）。

全部离线，覆盖 AC-181 的 c1..c4 及设计 §3 T4 全部 5 组用例：
- c1: 缺记录 / 校验不过 / degraded_unknown 全冻结常规 build/fix（E_ALIGNMENT_REQUIRED），
      complete 精准放行非冲突目标并冻结与 pending 相交目标；收敛动作（impact_cone record、
      drawing amend --reason align、kind:align 派工、对齐后收口）放行，但独立门（缺签名、
      未注册 ARCH、缺 kind:align 任务的 --reason align）仍拒绝；
- c2: 记录后新 drawing_id 认领被改 REQ 可注册，跨图 depends_on / ref 指向待对齐图被拒，
      被依赖方对齐后放行；既有图新版本新增/修改锥覆盖 REQ 被拒，只加锥外新 REQ 放行；
- c3: kind:align 要求 declarations.retires 非空且仅取四谓词（absent_symbol / absent_literal(>=3) /
      absent_file / additive_only）；伪造 additive_only 被拒，真增量（新增 REQ/AC 或 cases 末尾追加）
      放行；注册期仅豁免 align 认领的目标 AC 可达（同图其他 AC 仍严判，不需 --no-strict）；
- c4: align 任务从"注册时新 AC 未通过/未落盘"到"删旧符号、改实现、受理后收口通过"全闭环，
      并验证 absent_symbol / absent_literal / absent_file 收口判据。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import tempfile
import unittest
from datetime import date, datetime, time
from pathlib import Path
from typing import Any
from unittest import mock

from codist import (
    alignment, arch_impact, clock, closure, declarations, dispatch, drawing,
    drawing_prd, drawing_registry, impact_cone, impact_cone_inputs,
    prd_registry,
)
from codist.canonical import prd_digest, prd_hash, sha256_hex
from codist.drawing_schema import drawing_hash
from codist.impact_points import CODE_MISMATCH, SCHEMA_V2, alignment_gate, mk_finding
from codist.ledger_store import Ledger

from tests import change_support as c_support
from tests import design_chain_support as support
from tests import drawing_support as drw_support
from tests.support import write_review_record
from tests.registration_support import fixture_append

FIXED_DAY = date(2026, 11, 22)
NOW = "2026-11-22T12:00:00+08:00"
AMEND_MOMENT = datetime.combine(FIXED_DAY, time(12)).astimezone()


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _prd_doc(
    revision: int,
    reqs: list[dict[str, Any]],
    acs: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": revision,
        "title": f"夹具 PRD rev{revision}",
        "requirements": reqs,
        "acceptance": acs,
    }


def _register_prd(root: Path, block: dict[str, Any]) -> str:
    h = prd_hash(block)
    d = prd_digest(block.get("requirements"), block.get("acceptance"))
    prd_registry.write_artifact(root, block, h, d)
    prd_registry.append_registry(root, {
        "prd_id": block["prd_id"], "revision": block["revision"],
        "prd_hash": h, "digest": d, "at": support.FIXED_AT,
    })
    support.write_prd_block(root, block)
    write_review_record(root, block)
    fixture_append(Ledger(root),
        "prd.registered", {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": block["prd_id"], "rev": block["revision"]},
        {
            "prd_id": block["prd_id"], "revision": block["revision"],
            "prd_hash": h, "digest": d, "title": block["title"],
            "req_count": len(block["requirements"]), "ac_count": len(block["acceptance"]),
            "confirmed_by": "operator", "confirmed_at": support.FIXED_AT,
        },
    )
    return h


def _resign(block: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(block)
    out.pop("confirmation", None)
    out["confirmation"] = {
        "by": "operator", "at": support.FIXED_AT, "drawing_hash": drawing_hash(out),
    }
    return out


def _write_candidate(root: Path, block: dict[str, Any], *, archive: bool = False) -> Path:
    signed = _resign(block) if "confirmation" in block else block
    c_support.write_dry_run(root, signed)
    path = c_support.write_block(root, signed)
    if archive:
        arch_path = root / "drawings" / "archive" / f"{signed['drawing_id']}.rev{signed['revision']}.md"
        arch_path.parent.mkdir(parents=True, exist_ok=True)
        arch_path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    return path


def _register_drawing(root: Path, block: dict[str, Any], *, reason: str | None = None) -> str:
    signed = _resign(block)
    dhash = drawing_hash(signed)
    art = drawing_registry.write_artifact(root, signed)
    jhash = sha256_hex(art.read_bytes())
    _write_candidate(root, signed, archive=True)
    drawing_registry.append_registry(root, {
        "drawing_id": signed["drawing_id"], "revision": signed["revision"],
        "drawing_hash": dhash, "prd_hash": signed["prd"]["hash"], "at": support.FIXED_AT,
    })
    payload: dict[str, Any] = {
        "drawing_id": signed["drawing_id"], "revision": signed["revision"],
        "drawing_hash": dhash, "json_hash": jhash, "prd": signed["prd"],
        "task_ids": sorted(t["task_id"] for t in signed.get("tasks") or ()),
        "milestone": signed["milestone"],
    }
    if reason is not None:
        payload["reason"] = reason
    fixture_append(Ledger(root),
        "drawing.validated", {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": signed["drawing_id"], "rev": signed["revision"]},
        payload,
    )
    return dhash


def _accept_task(root: Path, drawing_id: str, task_id: str, *, reason: str | None = None) -> None:
    payload: dict[str, Any] = {"drawing_id": drawing_id, "task_id": task_id}
    if reason is not None:
        payload["reason"] = reason
    Ledger(root).append(
        "task.accepted", {"role": "supervisor", "id": "sup"},
        {"kind": "task", "id": f"{drawing_id}/{task_id}"},
        payload,
    )


def _spec(root: Path, target: str) -> dispatch.DispatchSpec:
    (root / "prompt.md").write_text("prompt\n", encoding="utf-8")
    (root / "worker").mkdir(exist_ok=True)
    (root / "worker" / "code.json").write_text(
        '{"channels": [{"vendor": "offline", "model": "fake", "effort": "high", "channel": "local"}]}\n',
        encoding="utf-8",
    )
    return dispatch.parse_spec({
        "schema": dispatch.SCHEMA, "dispatch_id": "D-T4-0001", "kind": "worker",
        "target": target, "runner": {"channel": "local", "vendor": "offline", "model": "fake"},
        "timeout_s": 30, "prompt": {"path": "prompt.md"},
        "command": ["{python}", "-c", "print('ok')"],
        "worker_type": "code", "artifact_kind": "code", "stage": "build",
    }, root)


def _build_defenses(root: Path, cone: dict[str, Any], evidence_rel: str = "docs/ev.md") -> dict[str, Any]:
    ev_file = root / evidence_rel
    ev_file.parent.mkdir(parents=True, exist_ok=True)
    ev_file.write_text("evidence\n", encoding="utf-8", newline="\n")
    return {
        "contract_break": [
            {
                "kind": k, "target": t, "verdict": "no_break",
                "rationale": f"{k}:{t} 已核验", "evidence": evidence_rel,
            }
            for k, t in impact_cone.second_order_targets(cone)
        ],
        "scope_drift": "无越界扩范围",
        "silent_degrade": "fail-closed 不降级",
    }


def _write_v2_record(
    root: Path,
    base_pair: dict[str, Any],
    head_pair: dict[str, Any],
    a_prev: dict[str, Any],
    a_head: dict[str, Any],
    *,
    level: str = "minor",
    milestones_aff: list[str] = ("M1",),
) -> tuple[dict[str, Any], dict[str, Any]]:
    bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=base_pair, head_pair=head_pair)
    cone = impact_cone.compute(bundle)
    td = _build_defenses(root, cone)
    drw_idx = impact_cone.drawings_modules_index(bundle["drawings"])
    diff = arch_impact.diff_blocks(a_prev, a_head, drawings=drw_idx)
    rec: dict[str, Any] = {
        "schema": impact_cone.SCHEMA_V2, "pair": head_pair, "level": level,
        "affected": {
            "components": sorted(set(cone["first_order"]["components"]) | set(diff["components"]["added"]) | set(diff["components"]["removed"])),
            "modules": sorted(set(cone["first_order"]["modules"]) | set(diff["modules"]["added"]) | set(diff["modules"]["removed"])),
            "milestones": sorted(set(milestones_aff)),
            "drawings": sorted(set(cone["first_order"]["drawings"]) | set(diff["drawings"]["affected"])),
        },
        "evidence": {"diff_sha256": arch_impact.diff_digest(diff), "summary": "M7B T4 夹具", "diff": diff, "verified_content": True},
        "rationale": "需求变更对齐", "decided_by": "operator", "at": support.FIXED_AT, "revision": 1,
        "cone": cone, "three_defenses": td, "source_callers_hint": [],
    }
    impact_cone.write_record(root, rec)
    return rec, cone


def _seed_plan(root: Path, req_milestone: dict[str, str], milestones_list: list[dict[str, Any]]) -> None:
    docs = root / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    plan = {
        "schema": "codist/plan-milestones@2",
        "milestones": milestones_list,
        "requirement_milestone": req_milestone,
    }
    (docs / "plan.milestones.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")


def _compliant_v7_drawing(
    prd: dict[str, Any],
    drawing_id: str,
    revision: int,
    milestone: str,
    arch_pin: dict[str, Any],
    *,
    module: str,
    req_refs: list[str],
    ac_refs: list[str],
    ac_cmd: str,
    test_file: str,
) -> dict[str, Any]:
    blk = drw_support.compliant_drawing()
    prd_pin = {"id": prd["prd_id"], "rev": prd["revision"], "hash": prd_hash(prd)}
    blk.update({
        "schema": "codist/drawing@7",
        "drawing_id": drawing_id,
        "revision": revision,
        "milestone": milestone,
        "prd": prd_pin,
        "scope": {"req_refs": req_refs, "ac_refs": ac_refs},
        "entry": "T01",
    })
    blk["architecture"]["arch"] = arch_pin
    blk["architecture"]["layers"] = [
        {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli"]},
    ]
    blk["architecture"]["modules"] = [{
        "id": module, "layer": "domain", "path_prefix": f"src/codist/{module}.py",
        "responsibility": f"{module} 职责", "change_reason": req_refs[0],
    }]
    blk["architecture"]["entrypoints"] = [{
        "id": "EP-01", "kind": "api", "created_by": "T01",
        "invoke": ac_cmd, "auth": "none", "limits": {"timeout_s": 30},
        "e2e": {"cmd": ac_cmd, "expect_exit": 0},
    }]
    blk["architecture"]["wiring"] = [{
        "id": "W-01", "from": "entrypoint:EP-01", "to": f"{module}#run",
        "negative_case": "非法输入",
        "e2e": {"cmd": ac_cmd, "expect_exit": 0},
        "negative": {"cmd": "{python} -m codist.prd check --help", "expect_exit": 0, "error_code": "E_USAGE"},
    }]
    t1 = copy.deepcopy(blk["tasks"][0])
    t1.update({
        "task_id": "T01",
        "kind": "build",
        "depends_on": [],
        "prerequisite": [f"prd_registered({prd['prd_id']},{prd['revision']})"],
        "steps": [{
            "n": 1, "do": f"执行 {ac_refs[0]} 验收测试", "intent": "green",
            "expect": f"`{test_file}` 断言通过且返回退出码 0",
            "run": {"id": "C-01", "cmd": ac_cmd, "expect_exit": 0},
        }],
        "done_when": {"evidence": ["C-01"], "fail": ["断言失败或退出码非 0"]},
        "deliverables": [{
            "id": "D-01", "kind": "artifact", "name": f"src/codist/{module}.py",
            "shape": f"{module}#run", "req_refs": list(req_refs),
            "produces": [{"kind": "symbol", "ref": f"{module}#run"}],
            "not_consumed": {"owner": "T01", "reason": "独立模块出口"},
        }],
        "expected": [{"id": "X-01", "kind": "machine", "run": "C-01", "assert": f"{ac_refs[0]} 退出 0"}],
        "traces": {"prd": prd_pin, "req_refs": list(req_refs), "ac_refs": list(ac_refs)},
        "touches": [],
    })
    t1["declarations"] = {
        "authority_of": [f"{module}#run"],
        "created": [
            {"path": f"src/codist/{module}.py", "reason": "模块源码"},
            {"path": test_file, "reason": "验收测试"},
        ],
    }
    blk["tasks"] = [t1]
    return _resign(blk)


def _add_task_to_drawing(
    base_drw: dict[str, Any],
    prd: dict[str, Any],
    arch_pin: dict[str, Any],
    *,
    task_id: str,
    kind: str,
    req_refs: list[str],
    ac_refs: list[str],
    ac_cmd: str,
    test_file: str,
    module: str,
    symbol: str,
    retires: list[dict[str, Any]] | None = None,
    new_scope: dict[str, list[str]] | None = None,
    t1_ac_refs: list[str] | None = None,
) -> dict[str, Any]:
    cand = copy.deepcopy(base_drw)
    prd_pin = {"id": prd["prd_id"], "rev": prd["revision"], "hash": prd_hash(prd)}
    cand["revision"] = int(base_drw["revision"]) + 1
    cand["prd"] = prd_pin
    cand["architecture"]["arch"] = arch_pin
    if new_scope is not None:
        cand["scope"] = new_scope
    cand["tasks"][0]["traces"]["prd"] = prd_pin
    if t1_ac_refs is not None:
        cand["tasks"][0]["traces"]["ac_refs"] = list(t1_ac_refs)
    t2 = copy.deepcopy(cand["tasks"][0])
    t2.update({
        "task_id": task_id,
        "title": f"{task_id} {kind}",
        "kind": kind,
        "depends_on": ["T01"],
        "prerequisite": [f"prd_registered({prd['prd_id']},{prd['revision']})"],
        "steps": [{
            "n": 1, "do": f"执行 {ac_refs[0]} 验收测试", "intent": "green",
            "expect": f"`{test_file}` 断言通过且返回退出码 0",
            "run": {"id": "C-02", "cmd": ac_cmd, "expect_exit": 0},
        }],
        "done_when": {"evidence": ["C-02"], "fail": ["断言失败或退出码非 0"]},
        "deliverables": [{
            "id": "D-02", "kind": "artifact", "name": test_file if kind == "align" else f"src/codist/{module}.py",
            "shape": f"{module}#{symbol}", "req_refs": list(req_refs),
            "produces": [{"kind": "test", "ref": test_file}] if kind == "align" else [{"kind": "symbol", "ref": f"{module}#{symbol}"}],
            "consumes": [{"kind": "symbol", "ref": f"{module}#run"}],
            "not_consumed": {"owner": task_id, "reason": "对齐终点交付"},
        }],
        "expected": [{"id": "X-02", "kind": "machine", "run": "C-02", "assert": f"{ac_refs[0]} 退出 0"}],
        "traces": {"prd": prd_pin, "req_refs": list(req_refs), "ac_refs": list(ac_refs)},
        "touches": [],
    })
    decl: dict[str, Any] = {
        "created": [{"path": test_file, "reason": "新增测试"}],
    }
    if kind != "align":
        decl["authority_of"] = [f"{module}#{symbol}"]
        cand["architecture"]["entrypoints"][0]["resolution_by"] = [task_id]
        cand["architecture"]["wiring"].append({
            "id": f"W-{len(cand['architecture']['wiring']) + 1:02d}",
            "from": "entrypoint:EP-01", "to": f"{module}#{symbol}",
            "negative_case": "非法输入（同一条命令）",
            "e2e": {"cmd": cand["architecture"]["entrypoints"][0]["invoke"], "expect_exit": 0},
            "negative": {"cmd": "{python} -m codist.prd check --help", "expect_exit": 0, "error_code": "E_USAGE"},
        })
    if retires is not None:
        decl["retires"] = retires
    t2["declarations"] = decl
    cand["tasks"].append(t2)
    return _resign(cand)


def _seed_two_pair_repo(
    root: Path,
    *,
    unclaimed_change: bool = False,
    new_ac_cmd: str = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new",
    add_req3: bool = False,
    accept_d1_t1: bool = False,
) -> dict[str, Any]:
    """构建完整双版本 PRD/ARCH + 已注册 DRW-0001(含 REQ-01) 与 DRW-0002(含 REQ-02，锥外)。"""
    (root / "src" / "codist").mkdir(parents=True, exist_ok=True)
    (root / "src" / "codist" / "__init__.py").write_text("", encoding="utf-8")
    (root / "src" / "codist" / "alpha.py").write_text(
        "def old_fn():\n    return 'LEGACY_TOKEN_OLD'\n\ndef run():\n    return old_fn()\n",
        encoding="utf-8",
    )
    (root / "src" / "codist" / "beta.py").write_text("def run():\n    return 'beta'\n", encoding="utf-8")
    (root / "src" / "codist" / "gamma.py").write_text("def run():\n    return 'gamma'\n", encoding="utf-8")
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
    (root / "tests" / "test_alpha_v1.py").write_text(
        "import unittest\nfrom codist import alpha\nclass AlphaV1(unittest.TestCase):\n"
        "    def test_ok(self):\n        self.assertTrue(callable(alpha.run))\n",
        encoding="utf-8",
    )
    (root / "tests" / "test_beta.py").write_text(
        "import unittest\nfrom codist import beta\nclass Beta(unittest.TestCase):\n"
        "    def test_ok(self):\n        self.assertEqual(beta.run(), 'beta')\n",
        encoding="utf-8",
    )
    (root / "tests" / "test_gamma.py").write_text(
        "import unittest\nfrom codist import gamma\nclass Gamma(unittest.TestCase):\n"
        "    def test_ok(self):\n        self.assertEqual(gamma.run(), 'gamma')\n",
        encoding="utf-8",
    )

    cmd_a1 = "{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok"
    cmd_b = "{python} -m unittest tests.test_beta.Beta.test_ok"
    cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"

    reqs1 = [
        {"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01", "AC-04"], "source_refs": ["codist/d#01"]},
        {"req_id": "REQ-02", "statement": "旧条款二", "origin": "user", "acceptance": ["AC-02"], "source_refs": ["codist/d#02"]},
    ]
    acs1 = [
        {"ac_id": "AC-01", "criterion": "旧验一", "verify": {"kind": "command", "cmd": cmd_a1, "expect_exit": 0}},
        {"ac_id": "AC-04", "criterion": "基础可调用验", "verify": {"kind": "command", "cmd": cmd_a1, "expect_exit": 0}},
        {"ac_id": "AC-02", "criterion": "旧验二", "verify": {"kind": "command", "cmd": cmd_b, "expect_exit": 0}},
    ]
    if unclaimed_change:
        reqs1.append({"req_id": "REQ-99", "statement": "无人认领旧条款", "origin": "user", "acceptance": ["AC-99"], "source_refs": ["codist/d#99"]})
        acs1.append({"ac_id": "AC-99", "criterion": "无人认领验", "verify": {"kind": "command", "cmd": cmd_g, "expect_exit": 0}})
    p1 = _prd_doc(1, reqs1, acs1)
    h1 = _register_prd(root, p1)
    pin_p1 = {"id": "PRD-0001", "rev": 1, "hash": h1}

    a4_raw = support.arch_block(
        revision=4,
        prd=pin_p1,
        components=[
            {"id": "core", "req_refs": ["REQ-01"], "rejects": ["禁越层"]},
            {"id": "aux", "req_refs": ["REQ-02"], "rejects": ["禁越层"]},
        ],
        modules=[
            {"id": "alpha", "component": "core", "layer": "domain", "status": "existing"},
            {"id": "beta", "component": "aux", "layer": "domain", "status": "existing"},
            {"id": "gamma", "component": "aux", "layer": "domain", "status": "existing"},
        ],
    )
    inst_a4 = support.append_arch(root, a4_raw)
    pin_a4 = {"arch_id": "ARCH-0001", "revision": 4, "hash": inst_a4["digest"]}

    _seed_plan(
        root,
        {"REQ-01": "M1", "REQ-02": "M2", **({"REQ-03": "M2"} if add_req3 else {}), **({"REQ-99": "M2"} if unclaimed_change else {})},
        [{"id": "M1", "after": []}, {"id": "M2", "after": []}],
    )

    d1 = _compliant_v7_drawing(p1, "DRW-0001", 1, "M1", pin_a4, module="alpha", req_refs=["REQ-01"], ac_refs=["AC-01", "AC-04"], ac_cmd=cmd_a1, test_file="tests/test_alpha_v1.py")
    _register_drawing(root, d1)
    if accept_d1_t1:
        _accept_task(root, "DRW-0001", "T01")

    d2 = _compliant_v7_drawing(p1, "DRW-0002", 1, "M2", pin_a4, module="beta", req_refs=["REQ-02"], ac_refs=["AC-02"], ac_cmd=cmd_b, test_file="tests/test_beta.py")
    _register_drawing(root, d2)

    reqs2 = copy.deepcopy(reqs1)
    acs2 = copy.deepcopy(acs1)
    if unclaimed_change:
        reqs2[2]["statement"] = "无人认领新条款（触发 degraded_unknown）"
    else:
        reqs2[0]["statement"] = "新条款一：收紧行为并退役旧符号"
        acs2[0]["criterion"] = "新验一：仅走新实现"
        acs2[0]["verify"]["cmd"] = new_ac_cmd
    if add_req3:
        reqs2.append({"req_id": "REQ-03", "statement": "锥外新增条款三", "origin": "user", "acceptance": ["AC-03"], "source_refs": ["codist/d#03"]})
        acs2.append({"ac_id": "AC-03", "criterion": "锥外新增验三", "verify": {"kind": "command", "cmd": cmd_g, "expect_exit": 0}})
    p2 = _prd_doc(2, reqs2, acs2)
    h2 = _register_prd(root, p2)
    pin_p2 = {"id": "PRD-0001", "rev": 2, "hash": h2}

    a5_raw = copy.deepcopy(a4_raw)
    a5_raw["revision"] = 5
    a5_raw["prd"] = pin_p2
    if add_req3:
        a5_raw["components"][1]["req_refs"] = ["REQ-02", "REQ-03"]
    inst_a5 = support.append_arch(root, a5_raw)
    pin_a5 = {"arch_id": "ARCH-0001", "revision": 5, "hash": inst_a5["digest"]}

    return {
        "p1": p1, "p2": p2, "pin_p1": pin_p1, "pin_p2": pin_p2,
        "a4": a4_raw, "a5": a5_raw, "pin_a4": pin_a4, "pin_a5": pin_a5,
        "d1": d1, "d2": d2,
        "base_pair": {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4},
        "head_pair": {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5},
    }


class AlignmentFlow(unittest.TestCase):
    """AC-181 c1..c4：局部隔离、记录后图纸策略、kind:align 与 retires[] 全闭环。"""

    def test_c1(self) -> None:
        """c1：缺记录或 degraded_unknown 全冻结常规 build/fix；complete 精准放行非冲突目标；收敛动作放行而独立门仍拒。"""
        # 1) 缺记录与 degraded_unknown：常规 build/fix 一律冻结（E_ALIGNMENT_REQUIRED），连锥外 DRW-0002 也冻结
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=True)
            events = support.events(root)
            for pt, kw in (
                ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"]}),
                ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"]}),
            ):
                got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
                self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            self.assertEqual(cone["status"], "degraded_unknown")
            with self.assertRaises(dispatch.DispatchError) as exc:
                dispatch.impact_gate(root, _spec(root, "DRW-0002/T01"), now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", exc.exception.detail)
            reg_hold = arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0002", modules=["beta"], now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(reg_hold))
            # 收敛动作在 degraded_unknown 下依然放行：真实新增 kind:align 的候选块与已注册 kind:align 任务放行
            real_align = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
                module="alpha", symbol="run_v2", retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=real_align, now=NOW), [])
            _register_drawing(root, real_align, reason="scope")
            ev_align = support.events(root)
            self.assertEqual(arch_impact.check_hold(root, "dispatch_request", events=ev_align, drawing_id="DRW-0001", task="DRW-0001/T02", modules=["alpha"], now=NOW), [])
            # 冒充 --reason align（不含 kind:align 任务或 block=None）仍被拒
            fake_align = copy.deepcopy(env["d1"])
            fake_align["revision"] = 2
            self.assertIn(
                "E_ALIGNMENT_REQUIRED",
                _codes(arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=fake_align, now=NOW)),
            )
            self.assertIn(
                "E_ALIGNMENT_REQUIRED",
                _codes(arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=None, now=NOW)),
            )

        # 2) complete 记录：精准放行锥外目标，冻结待对齐目标；独立门（缺签名/未注册 ARCH）仍拒
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(clock, "utc_now", return_value=AMEND_MOMENT),
        ):
            root = Path(tmp)
            new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
            env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            self.assertEqual(cone["status"], "complete")
            events = support.events(root)
            self.assertEqual(alignment.pending(cone, events, {"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
            # 锥外 DRW-0002/T01 精准放行；锥内 DRW-0001/T01 冻结 E_ALIGNMENT_REQUIRED
            dispatch.impact_gate(root, _spec(root, "DRW-0002/T01"), now=NOW)
            with self.assertRaises(dispatch.DispatchError) as exc1:
                dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", exc1.exception.detail)

            cand = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            # 独立门：缺 confirmation 签名或未注册 ARCH 仍拒（不因 align 放宽独立门）
            unsigned = copy.deepcopy(cand)
            unsigned.pop("confirmation", None)
            f_uns = drawing.amend_file(_write_candidate(root, unsigned), reason="align", of=1, root=root, today=FIXED_DAY)
            self.assertIn("E_CONFIRMATION_MISSING", _codes(f_uns))
            self.assertNotIn("E_ALIGNMENT_REQUIRED", _codes(f_uns))

            bad_arch = copy.deepcopy(cand)
            bad_arch["architecture"]["arch"] = {"arch_id": "ARCH-0001", "revision": 99, "hash": "0" * 64}
            f_bad = drawing.amend_file(_write_candidate(root, _resign(bad_arch)), reason="align", of=1, root=root, today=FIXED_DAY)
            self.assertIn("E_ARCH_PIN_UNKNOWN", _codes(f_bad))

            # 注册合法 align rev2：派工 T02(kind:align) 放行，常规 T01(build) 仍冻结；受理 T02 后解除
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(cand))
            f_ok = drawing.amend_file(_write_candidate(root, cand), reason="align", of=1, root=root, today=FIXED_DAY)
            self.assertEqual([i for i in f_ok if i["severity"] == "block"], [], f_ok)
            dispatch.impact_gate(root, _spec(root, "DRW-0001/T02"), now=NOW)
            with self.assertRaises(dispatch.DispatchError) as exc_t1:
                dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", exc_t1.exception.detail)
            _accept_task(root, "DRW-0001", "T02")
            self.assertEqual(alignment.pending(cone, support.events(root), {})["drawings"], ["DRW-0001"])
            self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": cand}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], [])
            dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)

    def test_c2(self) -> None:
        """c2：记录后新 drawing_id 认领被改 REQ 可注册、依赖待对齐图被拒；既有图新版本改锥内条款被拒、只加锥外新 REQ 放行。"""
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(clock, "utc_now", return_value=AMEND_MOMENT),
        ):
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            self.assertEqual(cone["status"], "complete")
            self.assertEqual(cone["first_order"]["drawings"], ["DRW-0001"])
            self.assertEqual(cone["first_order"]["reqs"], ["REQ-01"])

            # 1) 新 drawing_id (DRW-0003) 认领被改 REQ-01 且无跨图依赖待对齐图 → 真走 drawing.check_file 注册通过！
            d3 = _compliant_v7_drawing(
                env["p2"], "DRW-0003", 1, "M1", env["pin_a5"],
                module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py",
            )
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0003", revision=1, digest=drawing_hash(d3))
            f3 = drawing.check_file(_write_candidate(root, d3), root=root, now=NOW)
            self.assertEqual([i for i in f3 if i["severity"] == "block"], [], f3)

            # 2) 新 drawing_id 跨图 depends_on / ref 指向待对齐图 DRW-0001 → E_ALIGNMENT_REQUIRED
            d4_dep = copy.deepcopy(d3)
            d4_dep["drawing_id"] = "DRW-0004"
            d4_dep["tasks"][0]["depends_on"] = ["DRW-0001/T01"]
            d4_dep = _resign(d4_dep)
            h4_dep = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0004", modules=["gamma"], block=d4_dep, now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h4_dep))

            d5_ref = copy.deepcopy(d3)
            d5_ref["drawing_id"] = "DRW-0005"
            d5_ref["architecture"]["entrypoints"] = [{"id": "EP-01", "kind": "api", "ref": {"drawing_id": "DRW-0001", "revision": 1, "entrypoint": "EP-01"}, "auth": "none", "limits": {"timeout_s": 30}}]
            d5_ref = _resign(d5_ref)
            h5_ref = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0005", modules=["gamma"], block=d5_ref, now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h5_ref))

            # 3) 既有图纸 DRW-0002 新版本：新增锥覆盖 REQ-01（非 --reason align）→ E_ALIGNMENT_REQUIRED
            d2_bad = _add_task_to_drawing(
                env["d2"], env["p2"], env["pin_a5"],
                task_id="T02", kind="build", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="beta", symbol="run_bad",
                new_scope={"req_refs": ["REQ-02", "REQ-01"], "ac_refs": ["AC-02", "AC-01"]},
            )
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0002", revision=2, digest=drawing_hash(d2_bad))
            f2_bad = drawing.amend_file(_write_candidate(root, d2_bad), reason="scope", of=1, root=root, today=FIXED_DAY)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(f2_bad), f2_bad)

            # 4) 既有图纸 DRW-0002 新版本：只新增锥外新 REQ-03/AC-03 → 正常 scope amend 放行！
            d2_ok = _add_task_to_drawing(
                env["d2"], env["p2"], env["pin_a5"],
                task_id="T02", kind="build", req_refs=["REQ-03"], ac_refs=["AC-03"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="beta", symbol="run_req3",
                new_scope={"req_refs": ["REQ-02", "REQ-03"], "ac_refs": ["AC-02", "AC-03"]},
            )
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0002", revision=2, digest=drawing_hash(d2_ok))
            f2_ok = drawing.amend_file(_write_candidate(root, d2_ok), reason="scope", of=1, root=root, today=FIXED_DAY)
            self.assertEqual([i for i in f2_ok if i["severity"] == "block"], [], f2_ok)

            # 5) 锥内图 DRW-0001 沿用旧钉普通升版被拒；经 align amend 并受理后，DRW-0004 依赖解除放行
            d1_normal = copy.deepcopy(env["d1"])
            d1_normal["revision"] = 2
            h1_norm = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0001", modules=["alpha"], block=_resign(d1_normal), now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h1_norm))

            cand_d1 = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            _register_drawing(root, cand_d1)
            _accept_task(root, "DRW-0001", "T02")
            self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0004", modules=["gamma"], block=d4_dep, now=NOW), [])

    def test_c3(self) -> None:
        """c3：kind:align 的 retires[] 四谓词校验、伪造 additive_only 被拒、注册期仅豁免 align 认领 AC 可达。"""
        base_task = {"task_id": "T02", "kind": "align", "declarations": {}}
        self.assertEqual(_codes(alignment.validate_retires(base_task)), ["E_ALIGN_RETIRE_REQUIRED"])
        self.assertEqual(_codes(alignment.validate_retires({**base_task, "declarations": {"retires": []}})), ["E_ALIGN_RETIRE_REQUIRED"])
        for bad_item in (
            {"kind": "unknown_pred"},
            {"kind": "absent_symbol", "path": "../escape.py", "symbol": "foo"},
            {"kind": "absent_symbol", "path": "src/codist/a.py", "symbol": "123bad"},
            {"kind": "absent_literal", "path": "src/codist/a.py", "literal": "ab"},
            {"kind": "absent_literal", "path": "src/codist/a.py", "literal": "   "},
            {"kind": "absent_file", "path": "/abs/path.py"},
            {"kind": "additive_only", "extra": 1},
        ):
            with self.subTest(bad=bad_item):
                self.assertEqual(_codes(alignment.validate_retires({**base_task, "declarations": {"retires": [bad_item]}})), ["E_ALIGN_RETIRE_REQUIRED"])
        for good_item in (
            {"kind": "absent_symbol", "path": "src/codist/a.py", "symbol": "old_fn"},
            {"kind": "absent_symbol", "path": "src/codist/a.py", "symbol": "Cls.old_method"},
            {"kind": "absent_literal", "path": "src/codist/a.py", "literal": "OLD_VAL"},
            {"kind": "absent_file", "path": "src/codist/legacy.py"},
            {"kind": "additive_only"},
        ):
            with self.subTest(good=good_item):
                self.assertEqual(alignment.validate_retires({**base_task, "declarations": {"retires": [good_item]}}), [])

        # declarations.check：@7 接受 retires，@6 仍拒 E_DECL_UNKNOWN
        f_v7: list[dict[str, str]] = []
        declarations.check({"schema": "codist/drawing@7", "tasks": [{"task_id": "T01", "declarations": {"retires": [{"kind": "additive_only"}]}}]}, f_v7)
        self.assertEqual(f_v7, [])
        f_v6: list[dict[str, str]] = []
        declarations.check({"schema": "codist/drawing@6", "tasks": [{"task_id": "T01", "declarations": {"retires": [{"kind": "additive_only"}]}}]}, f_v6)
        self.assertIn("E_DECL_UNKNOWN", _codes(f_v6))

        # 伪造 additive_only 被拒 vs 真纯增量（新增 REQ/AC 或 cases 末尾追加）放行
        p_old = _prd_doc(
            1,
            [{"req_id": "REQ-01", "statement": "旧条款", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [{"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "cases", "cases": [{"id": "c1", "cmd": "{python} -m unittest tests.t1", "expect_exit": 0}]}}],
        )
        p_mod_req = copy.deepcopy(p_old)
        p_mod_req["revision"] = 2
        p_mod_req["requirements"][0]["statement"] = "改写后的条款"
        self.assertFalse(alignment.is_additive_only(p_old, p_mod_req, ["REQ-01"], ["AC-01"])[0])

        p_mod_case = copy.deepcopy(p_old)
        p_mod_case["revision"] = 2
        p_mod_case["acceptance"][0]["verify"]["cases"][0]["expect_exit"] = 2
        self.assertFalse(alignment.is_additive_only(p_old, p_mod_case, ["REQ-01"], ["AC-01"])[0])

        p_append = copy.deepcopy(p_old)
        p_append["revision"] = 2
        p_append["acceptance"][0]["verify"]["cases"].append({"id": "c2", "cmd": "{python} -m unittest tests.t2", "expect_exit": 0})
        self.assertTrue(alignment.is_additive_only(p_old, p_append, ["REQ-01"], ["AC-01"])[0])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=False)
            cand_fake = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd="{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new",
                test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
            )
            f_cons: list[dict[str, str]] = []
            drawing_prd.check_prd_consistency(cand_fake, env["p2"], support.events(root), root / "prd", None, f_cons)
            self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_cons), f_cons)

        # 注册期 AC 可达豁免：仅豁免 align 认领的目标 AC，同图其他非 align 任务认领的不可达 AC 仍报 E_AC_UNREACHABLE
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "codist").mkdir(parents=True, exist_ok=True)
            prd = _prd_doc(
                2,
                [
                    {"req_id": "REQ-01", "statement": "s1", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]},
                    {"req_id": "REQ-02", "statement": "s2", "origin": "user", "acceptance": ["AC-02"], "source_refs": ["codist/d#02"]},
                ],
                [
                    {"ac_id": "AC-01", "criterion": "align 目标", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_missing_align.Case.test_x", "expect_exit": 0}},
                    {"ac_id": "AC-02", "criterion": "普通任务目标", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_missing_build.Case.test_y", "expect_exit": 0}},
                ],
            )
            blk = {
                "scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]},
                "tasks": [
                    {"task_id": "T01", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
                    {"task_id": "T02", "kind": "build", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}},
                ],
            }
            unreach = drawing_prd._unreachable_ac_findings(blk, prd, root)
            self.assertEqual(_codes(unreach), ["E_AC_UNREACHABLE"])
            self.assertIn("AC-02", unreach[0]["message"])
            self.assertNotIn("AC-01", unreach[0]["message"])

    def test_c4(self) -> None:
        """c4：align 任务从注册时新 AC 未通过到删旧符号/字面量/文件、改实现后收口通过的全闭环。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
            env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
            legacy_file = root / "src" / "codist" / "legacy_drop.py"
            legacy_file.write_text("OLD = 1\n", encoding="utf-8")
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor", milestones_aff=["M1"])
            self.assertEqual(cone["status"], "complete")

            # 1) 此时 tests/test_alpha_v2.py 尚未落盘（新 AC 不可达且未通过）；
            #    走 drawing amend --reason align 在默认严格模式下直接注册成功（无需 --no-strict）！
            retires = [
                {"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"},
                {"kind": "absent_literal", "path": "src/codist/alpha.py", "literal": "LEGACY_TOKEN_OLD"},
                {"kind": "absent_file", "path": "src/codist/legacy_drop.py"},
            ]
            cand = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
                retires=retires, t1_ac_refs=["AC-04"],
            )
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(cand))
            p_cand = _write_candidate(root, cand)
            out, err = io.StringIO(), io.StringIO()
            with (
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(err),
            ):
                rc = drawing.main(["amend", str(p_cand), "--reason", "align", "--of", "1", "--root", str(root)])
            self.assertEqual(rc, 0, out.getvalue() + err.getvalue())

            # 2) 写新测试（实现未改，新 AC 失败，旧符号/字面量/文件仍在）
            (root / "tests" / "test_alpha_v2.py").write_text(
                "import unittest\nfrom codist import alpha\nclass AlphaV2(unittest.TestCase):\n"
                "    def test_new(self):\n        self.assertEqual(alpha.run(), 'NEW_V2')\n",
                encoding="utf-8",
            )
            gaps_pre = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
            self.assertIn("E_ALIGN_RETIRE_REQUIRED", {g["code"] for g in gaps_pre})
            self.assertIn("E_ALIGNMENT_REQUIRED", {g["code"] for g in gaps_pre})
            self.assertEqual(len([g for g in gaps_pre if g["code"] == "E_ALIGN_RETIRE_REQUIRED"]), 3)

            # 3) 只改实现让新 AC 通过、故意留着 old_fn 与 legacy_drop.py，并受理 T02：
            #    impact hold 已清，但 closure.check_align_retires 仍因 retires[] 未满足拒收口！
            (root / "src" / "codist" / "alpha.py").write_text(
                "def old_fn():\n    return 'still_here'\n\ndef run():\n    return 'NEW_V2'\n",
                encoding="utf-8",
            )
            _accept_task(root, "DRW-0001", "T02")
            self.assertEqual(closure._impact_hold_findings(root, "M1", now=NOW), [])
            gaps_mid = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
            self.assertEqual({g["code"] for g in gaps_mid}, {"E_ALIGN_RETIRE_REQUIRED"})
            self.assertTrue(any("old_fn" in g["detail"] for g in gaps_mid))
            self.assertTrue(any("legacy_drop.py" in g["detail"] for g in gaps_mid))

            # 4) 彻底删掉旧符号、旧字面量、旧文件：check_align_retires 清零，真跑 closure.main check 退出 0！
            (root / "src" / "codist" / "alpha.py").write_text("def run():\n    return 'NEW_V2'\n", encoding="utf-8")
            legacy_file.unlink()
            self.assertEqual(closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY), [])

            (root / "arch" / "layers-allowlist.json").write_text("[]\n", encoding="utf-8")
            (root / "arch" / "clock-allowlist.json").write_text("[]\n", encoding="utf-8")
            (root / "arch" / "ratchet.json").write_text("{}\n", encoding="utf-8")
            cl_out, cl_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(cl_out), contextlib.redirect_stderr(cl_err):
                cl_rc = closure.main(["check", "--milestone", "M1", "--root", str(root), "--now", NOW])
            self.assertEqual(cl_rc, 0, cl_out.getvalue() + cl_err.getvalue())


class PinnedHeadAlignmentTest(unittest.TestCase):
    drawing_id = "DRW-0001"

    def setUp(self) -> None:
        self.head = {
            "drawing_id": self.drawing_id, "revision": 2,
            "prd": {"id": "PRD-0001", "rev": 37},
            "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 29},
                             "modules": [{"id": "alpha"}]},
        }
        self.old = copy.deepcopy(self.head)
        self.old["prd"]["rev"] = 36
        self.old["architecture"]["arch"]["revision"] = 28
        self.prior = {**self.head, "revision": 1}
        self.events = [{"type": "drawing.validated", "payload": {
            "drawing_id": self.drawing_id, "revision": 1, "prd": self.prior["prd"],
        }}]
        self.record = {
            "schema": SCHEMA_V2,
            "pair": {"prd_id": "PRD-0001", "prd_rev": 37, "arch_id": "ARCH-0001", "arch_rev": 29},
            "affected": {"drawings": [self.drawing_id], "modules": ["alpha"]},
            "cone": {"status": "complete", "first_order": {"modules": ["alpha"]}},
        }
        self.decision = {"state": {"level": "minor", "record": self.record}, "channels": [], "grants": []}

    def gate(self, point, *, block=None, pinned=None):
        return alignment_gate(
            self.decision, point, self.events, drawing_id=self.drawing_id, modules=["alpha"],
            task=f"{self.drawing_id}/T01" if point == "dispatch_request" else None,
            reason="repair" if point == "drawing_register" else None,
            block=block, prior_block=self.prior,
            pinned_drawings={self.drawing_id: pinned} if pinned is not None else None,
        )

    def test_amend_repair_allowed_when_drawing_pinned_at_head(self) -> None:
        verdict = self.gate("drawing_register", block=self.head, pinned=self.old)
        self.assertIsNotNone(verdict)
        self.assertEqual(verdict[0], [])

    def test_amend_repair_still_held_when_drawing_pins_old_head(self) -> None:
        findings, _ = self.gate("drawing_register", block=self.old, pinned=self.head)
        self.assertEqual(_codes(findings), ["E_IMPACT_HOLD", alignment.CODE_ALIGN_REQUIRED])
        self.assertIn("涉及待对齐模块", findings[1]["message"])

    def test_dispatch_request_allowed_only_for_pinned_head(self) -> None:
        self.record["cone"]["first_order"].update(
            drawings=[self.drawing_id], tasks=[f"{self.drawing_id}/T01"],
        )
        findings, _ = self.gate("dispatch_request", pinned=self.old)
        self.assertEqual(_codes(findings), ["E_IMPACT_HOLD", alignment.CODE_ALIGN_REQUIRED])
        findings, _ = self.gate("dispatch_request", pinned=self.head)
        self.assertEqual(findings, [])

    def test_pinned_judgement_ignores_missing_arch_pin(self) -> None:
        for arch_pin in ({}, {"arch": {"arch_id": "ARCH-0001"}}, {"arch": None}):
            with self.subTest(arch_pin=arch_pin):
                block = {**self.head, "architecture": arch_pin}
                findings, _ = self.gate("drawing_register", block=block, pinned=self.head)
                self.assertEqual(_codes(findings), ["E_IMPACT_HOLD", alignment.CODE_ALIGN_REQUIRED])

    def test_each_pin_field_requires_an_exact_match(self) -> None:
        for section, key, value in (
            ("prd", "id", "PRD-0002"), ("prd", "rev", 36),
            ("arch", "arch_id", "ARCH-0002"), ("arch", "revision", 28),
            ("arch", "revision", "29"),
        ):
            with self.subTest(section=section, key=key, value=value):
                block = copy.deepcopy(self.head)
                pin = block["prd"] if section == "prd" else block["architecture"]["arch"]
                pin[key] = value
                findings, _ = self.gate("drawing_register", block=block)
                self.assertEqual(_codes(findings), ["E_IMPACT_HOLD", alignment.CODE_ALIGN_REQUIRED])

    def test_pinned_head_cannot_bypass_invalid_v2(self) -> None:
        for state_update, code in (
            ({"v2_blocked": True}, "E_IMPACT_HOLD"),
            ({"problems": [mk_finding(CODE_MISMATCH, "/cone", "冲击锥不匹配")]}, CODE_MISMATCH),
        ):
            with self.subTest(state_update=state_update):
                with mock.patch.dict(self.decision["state"], state_update):
                    for point in ("drawing_register", "dispatch_request"):
                        findings, _ = self.gate(point, block=self.head)
                        self.assertEqual(_codes(findings), [code, alignment.CODE_ALIGN_REQUIRED])

    def test_minor_v1_affected_hold_exempts_current_candidate_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.append_prd(root, 19)
            support.append_arch(root, support.arch_block(revision=4))
            support.write_impact(root, level="minor", arch_rev=4, affected={
                "components": [], "modules": ["alpha"], "drawings": [self.drawing_id], "milestones": [],
            })
            events = support.events(root)
            for arch_rev, expected in ((3, ["E_IMPACT_HOLD"]), (4, [])):
                with self.subTest(arch_rev=arch_rev):
                    block = copy.deepcopy(self.head)
                    block["prd"]["rev"] = 19
                    block["architecture"]["arch"]["revision"] = arch_rev
                    findings = arch_impact.check_hold(
                        root, "drawing_register", events=events, drawing_id=self.drawing_id,
                        modules=["alpha"], block=block, reason="repair", now=NOW,
                    )
                    self.assertEqual(_codes(findings), expected, findings)

    def test_minor_v1_public_dispatch_requires_verified_current_pin(self) -> None:
        for case, arch_rev in (("current", 4), ("stale", 3), ("unverifiable", 4)):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                support.append_prd(root, 19)
                arch = support.append_arch(root, support.arch_block(revision=4))
                block = _compliant_v7_drawing(
                    _prd_doc(19, [], []), self.drawing_id, 1, "M1",
                    {"arch_id": "ARCH-0001", "revision": arch_rev, "hash": arch["digest"]},
                    module="alpha", req_refs=["REQ-01"], ac_refs=["AC-01"],
                    ac_cmd="{python} -m unittest tests.test_alpha", test_file="tests/test_alpha.py",
                )
                _register_drawing(root, block)
                support.write_impact(root, level="minor", arch_rev=4, affected={
                    "components": [], "modules": ["alpha"], "drawings": [self.drawing_id], "milestones": [],
                })
                if case == "unverifiable":
                    (root / "drawings" / f"{self.drawing_id}.rev1.json").unlink()
                    (root / "drawings" / "archive" / f"{self.drawing_id}.rev1.md").unlink()
                    c_support.write_block(root, {**block, "title": "未注册的修改"})
                spec = _spec(root, f"{self.drawing_id}/T01")
                if case == "current":
                    dispatch.impact_gate(root, spec, now=NOW)
                else:
                    with self.assertRaises(dispatch.DispatchError) as held:
                        dispatch.impact_gate(root, spec, now=NOW)
                    self.assertIn("E_IMPACT_HOLD /dispatch_request", held.exception.detail)


class AlignmentUnitTest(unittest.TestCase):
    """纯 domain 单元覆盖：pending 排序与多任务语义、ast_has_symbol 覆盖函数/类/赋值/导入与嵌套块。"""

    def test_pending_requires_all_align_tasks_accepted_and_ignores_regular_accept(self) -> None:
        cone = {
            "ledger_seq": 5,
            "status": "complete",
            "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
            "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["m1"]},
            "second_order": {"drawings": ["DRW-0002"], "tasks": ["DRW-0002/T01"], "modules": ["m2"], "adrs": []},
        }
        drw1_rev1 = {
            "drawing_id": "DRW-0001", "revision": 1,
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "m1"}]},
            "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
        }
        drw1_rev2 = {
            "drawing_id": "DRW-0001", "revision": 2,
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "m1"}]},
            "tasks": [
                {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
                {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
                {"task_id": "T03", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
            ],
        }
        drw2_rev1 = {
            "drawing_id": "DRW-0002", "revision": 1,
            "scope": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
            "architecture": {"modules": [{"id": "m2"}]},
            "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}}],
        }
        events = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
            {"seq": 6, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T01"}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "reason": "scope", "task_ids": ["T01", "T02", "T03"]}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
        ]
        docs = {"DRW-0001": drw1_rev2, "DRW-0002": drw2_rev1}
        pdocs = {"DRW-0001": drw1_rev1}
        p1 = alignment.pending(cone, events, docs, pinned_drawings=pdocs)
        self.assertEqual(p1["drawings"], ["DRW-0001", "DRW-0002"])
        self.assertEqual(p1["tasks"], ["DRW-0001/T01", "DRW-0002/T01"])
        self.assertEqual(p1["modules"], ["m1", "m2"])
        events.append({"seq": 9, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T03"}})
        # 空 drawings 或缺失 pinned_drawings 必须 fail-closed
        self.assertEqual(alignment.pending(cone, events, {}, pinned_drawings=pdocs)["drawings"], ["DRW-0001", "DRW-0002"])
        self.assertEqual(alignment.pending(cone, events, docs)["drawings"], ["DRW-0001", "DRW-0002"])
        p2 = alignment.pending(cone, events, docs, pinned_drawings=pdocs)
        self.assertEqual(p2["drawings"], ["DRW-0002"])
        self.assertEqual(p2["tasks"], ["DRW-0002/T01"])
        self.assertEqual(p2["aligned_drawings"], ["DRW-0001"])
        # P2-1：DRW-0001 已对齐，只剩 DRW-0002 pending 时不应继续冻结 m1
        self.assertEqual(p2["modules"], ["m2"])
        self.assertEqual(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m1"]), [])
        self.assertTrue(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m2"]))
        # r1 P1-8：若仍 pending 的 DRW-0002 文档缺失，不得错误释放 m1（回退保守全锥模块）
        p2_miss = alignment.pending(cone, events, {"DRW-0001": drw1_rev2}, pinned_drawings=pdocs)
        self.assertEqual(p2_miss["modules"], ["m1", "m2"])
        self.assertTrue(alignment.dispatch_conflicts(p2_miss, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m1"]))

    def test_ast_has_symbol_covers_defs_classes_assigns_reexports_and_nested_scopes(self) -> None:
        src = (
            "from .other import reexported as alias_sym\n"
            "CONST = 1\n"
            "TYPED: int = 2\n"
            "def top_fn():\n    pass\n"
            "for loop_fn in (top_fn,):\n    pass\n"
            "with ctx() as with_sym:\n    pass\n"
            "try:\n    pass\nexcept Exception as exc_sym:\n    pass\n"
            "if (walrus_sym := 1):\n"
            "    def nested_fn():\n        return 1\n"
            "    class NestedBox:\n"
            "        if True:\n"
            "            def nested_meth(self):\n                pass\n"
            "def helper():\n    def local_only():\n        return 1\n"
            "class Other:\n    def other_only(self):\n        return 1\n"
            "class Box:\n    def meth(self):\n        pass\n"
        )
        for sym in ("alias_sym", "CONST", "TYPED", "top_fn", "loop_fn", "with_sym", "exc_sym", "walrus_sym", "Box", "Box.meth", "nested_fn", "NestedBox", "NestedBox.nested_meth", "Other.other_only"):
            self.assertTrue(alignment.ast_has_symbol(src, sym), sym)
        # r1 P2-1：词法作用域隔离——函数内局部函数与无关类成员不得误判为模块顶层符号
        for missing in ("reexported", "gone_fn", "Box.gone", "Box.Box", "local_only", "other_only"):
            self.assertFalse(alignment.ast_has_symbol(src, missing), missing)
        with self.assertRaises(SyntaxError):
            alignment.ast_has_symbol("def broken(:", "broken")


class AlignmentRegressionR2Test(unittest.TestCase):
    """M7B T4-FIX1：逐条覆盖 astra r2 与 r1 的全部 P1/P2 回归。"""

    def test_p1_1_and_p1_2_pending_kind_and_coverage(self) -> None:
        """P1-1 & P1-2 & r1 P2-6：普通 build 升版不清图；混合修订分两支（仅 build 仍冻 / 仅 align 即解冻）；锥外 align 不清锥内项。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")

            # (1a) 锥内图 DRW-0001 普通 scope 升版只新增 build 任务并受理 → 不得清掉 DRW-0001
            d1_build_only = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="build", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                t1_ac_refs=["AC-04"],
            )
            _register_drawing(root, d1_build_only, reason="scope")
            _accept_task(root, "DRW-0001", "T02")
            ev = support.events(root)
            self.assertEqual(alignment.pending(cone, ev, {})["drawings"], ["DRW-0001"])
            self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": d1_build_only}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
            with self.assertRaises(dispatch.DispatchError) as exc_b:
                dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", exc_b.exception.detail)

        # (1b) r1 P2-6：从同一未受理混合修订分两独立支：支 A 仅受理 build → 仍 pending；支 B 仅受理 align（build 未受理）→ 即解冻
        for branch_accept in ("build_only", "align_only"):
            with self.subTest(branch=branch_accept), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
                env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
                _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
                d1_mixed = _add_task_to_drawing(
                    env["d1"], env["p2"], env["pin_a5"],
                    task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                    ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                    retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                    new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
                    t1_ac_refs=["AC-04"],
                )
                t3_build = copy.deepcopy(d1_mixed["tasks"][0])
                t3_build.update({"task_id": "T03", "kind": "build", "traces": {"prd": env["pin_p2"], "req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
                d1_mixed["tasks"].append(t3_build)
                d1_mixed = _resign(d1_mixed)
                _register_drawing(root, d1_mixed, reason="scope")
                if branch_accept == "build_only":
                    _accept_task(root, "DRW-0001", "T03")
                    self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": d1_mixed}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
                    with self.assertRaises(dispatch.DispatchError) as exc_m:
                        dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
                    self.assertIn("E_ALIGNMENT_REQUIRED", exc_m.exception.detail)
                else:
                    _accept_task(root, "DRW-0001", "T02")
                    self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": d1_mixed}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], [])
                    dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")

            # (2) P1-2：DRW-0001 新增只认领锥外 REQ-03/AC-03 的 align 任务，受理后 REQ-01/DRW-0001 仍必须留在 pending
            d1_wrong_cov = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-03"], ac_refs=["AC-03"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_req3",
                retires=[{"kind": "additive_only"}],
                new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
            )
            _register_drawing(root, d1_wrong_cov, reason="scope")
            _accept_task(root, "DRW-0001", "T02")
            pend = alignment.pending(cone, support.events(root), {"DRW-0001": d1_wrong_cov}, pinned_drawings={"DRW-0001": env["d1"]})
            self.assertEqual(pend["drawings"], ["DRW-0001"])
            self.assertEqual(pend["tasks"], ["DRW-0001/T01"])
            with self.assertRaises(dispatch.DispatchError) as exc_cov:
                dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", exc_cov.exception.detail)

    def test_p1_3_invalid_v2_on_non_mandatory_pair_freezes_all(self) -> None:
        """P1-3：不强制 @2 的版本对（仅新增 REQ）上，缺 rationale 的 complete @2 记录必须全冻结 E_ALIGNMENT_REQUIRED。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True)
            # 再注册仅新增 REQ-04 的 PRD rev3 + ARCH rev6（无修改/删除，v2_required=False）
            p3 = copy.deepcopy(env["p2"])
            p3["revision"] = 3
            p3["requirements"].append({"req_id": "REQ-04", "statement": "纯新增四", "origin": "user", "acceptance": ["AC-04B"], "source_refs": ["codist/d#04"]})
            p3["acceptance"].append({"ac_id": "AC-04B", "criterion": "纯新增验四", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_gamma.Gamma.test_ok", "expect_exit": 0}})
            h3 = _register_prd(root, p3)
            a6 = copy.deepcopy(env["a5"])
            a6["revision"] = 6
            a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
            support.append_arch(root, a6)
            hp3 = {"prd_id": "PRD-0001", "prd_rev": 3, "arch_id": "ARCH-0001", "arch_rev": 6}
            rec, _cone = _write_v2_record(root, env["head_pair"], hp3, env["a5"], a6, level="minor", milestones_aff=["M2"])
            # 删掉 rationale，制造 E_IMPACT_SHAPE（不在 CONE_BLOCK_CODES 且 v2_blocked=False）
            rec_path = root / "arch" / "impacts" / "PRD-0001.rev3__ARCH-0001.rev6.json"
            broken = dict(rec)
            broken["rationale"] = ""
            rec_path.write_text(json.dumps(broken, ensure_ascii=False, indent=2), encoding="utf-8")
            events = support.events(root)
            st = arch_impact.level_state(root, events, hp3)
            self.assertFalse(st["v2_required"])
            self.assertFalse(st["v2_blocked"])
            self.assertIn("E_IMPACT_SHAPE", _codes(st["problems"]))
            for pt, kw in (
                ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"]}),
                ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"]}),
            ):
                got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
                self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))

    def test_p1_4_grant_cannot_skip_pending_alignment_and_major_not_bypassed(self) -> None:
        """P1-4 & r1 P1-1 & r1 P2-7：无 grant 时 minor+complete 确认放行；major+complete 不因无对齐冲突放行；grant 不可跳过 pending。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=False)
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            ev = support.events(root)
            # r1 P2-7：写 grant 前且 pending 非空时，指定里程碑 M1 的 milestone_confirm 在 minor+complete 下放行
            self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
            self.assertEqual(arch_impact.check_hold(root, "milestone_confirm", events=ev, milestone="M1", milestones=["M1"], now=NOW), [])
            # 写入 grant 后，未对齐的 DRW-0001/T01 仍被 E_ALIGNMENT_REQUIRED 挡住
            support.write_grant(root, task="DRW-0001/T01", drawings=["DRW-0001"], milestones=["M1"])
            with self.assertRaises(dispatch.DispatchError) as exc:
                dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", exc.exception.detail)

        # r1 P1-1：major + complete（无 grant、未收口）不得因无对齐冲突放行锥外派工、注册、milestone_confirm 或清空后的 milestone_close
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=cmd_g)
            _rec_m, cone_m = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="major", milestones_aff=["M1"])
            ev = support.events(root)
            self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "milestone_confirm", events=ev, milestone="M1", milestones=["M1"], now=NOW)))
            self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev, drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"], now=NOW)))
            self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0002", modules=["beta"], block=env["d2"], now=NOW)))
            # 即便 DRW-0001 对齐完成清空 pending，major 下的 milestone_close 仍不得放行（先正面断言 is_cleared=True）
            cand = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            _register_drawing(root, cand, reason="scope")
            _accept_task(root, "DRW-0001", "T02")
            ev_cl = support.events(root)
            pend_cl = alignment.pending(cone_m, ev_cl, {"DRW-0001": cand}, pinned_drawings={"DRW-0001": env["d1"]})
            self.assertTrue(alignment.is_cleared(cone_m, pend_cl), pend_cl)
            self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "milestone_close", events=ev_cl, milestone="M1", now=NOW)))

    def test_p1_5_drawing_closed_cannot_bypass_non_complete_or_missing_freeze(self) -> None:
        """P1-5：drawing_closed=True 不得绕过缺记录 / 校验不过 / 非 complete 的全冻结。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=True)
            events = support.events(root)
            # 1) 缺记录 + drawing_closed=True
            for pt, kw in (
                ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
                ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
            ):
                got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
                self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
            # 2) degraded_unknown + drawing_closed=True
            _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            self.assertEqual(cone["status"], "degraded_unknown")
            for pt, kw in (
                ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
                ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
            ):
                got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
                self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))

    def test_p1_7_and_p2_4_closure_nested_symbol_and_dangling_symlink(self) -> None:
        """P1-7 & P2-4：收口 absent_symbol 捕获 if True 嵌套定义；absent_file 对悬空符号链接报 E_ALIGN_RETIRE_REQUIRED。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
            env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
            _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor", milestones_aff=["M1"])
            (root / "tests" / "test_alpha_v2.py").write_text(
                "import unittest\nfrom codist import alpha\nclass AlphaV2(unittest.TestCase):\n"
                "    def test_new(self):\n        self.assertEqual(alpha.run(), 'NEW_V2')\n",
                encoding="utf-8",
            )
            # P1-7：把 old_fn 藏在模块级 if True: 内，收口必须检出 E_ALIGN_RETIRE_REQUIRED
            (root / "src" / "codist" / "alpha.py").write_text(
                "if True:\n    def old_fn():\n        return 'still_bound'\n\ndef run():\n    return 'NEW_V2'\n",
                encoding="utf-8",
            )
            retires = [
                {"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"},
                {"kind": "absent_file", "path": "src/codist/legacy_drop.py"},
            ]
            cand = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
                retires=retires, t1_ac_refs=["AC-04"],
            )
            _register_drawing(root, cand)
            _accept_task(root, "DRW-0001", "T02")
            gaps_sym = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
            self.assertEqual([g["code"] for g in gaps_sym], ["E_ALIGN_RETIRE_REQUIRED"])
            self.assertIn("old_fn", gaps_sym[0]["detail"])

            # P2-4：删除 old_fn 后，在 src/codist/legacy_drop.py 放置指向已删除仓内目标的悬空链接
            (root / "src" / "codist" / "alpha.py").write_text("def run():\n    return 'NEW_V2'\n", encoding="utf-8")
            link_path = root / "src" / "codist" / "legacy_drop.py"
            missing_target = root / "src" / "codist" / "deleted_target.py"
            try:
                os.symlink(missing_target, link_path)
                real_symlink = True
            except OSError:
                real_symlink = False
            if real_symlink:
                gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
            else:
                orig_is_symlink, orig_resolve = Path.is_symlink, Path.resolve
                raw_norm = (root.resolve() / "src" / "codist" / "legacy_drop.py")
                tgt_norm = (root.resolve() / "src" / "codist" / "deleted_target.py")
                with (
                    mock.patch.object(Path, "is_symlink", lambda self: True if self == raw_norm else orig_is_symlink(self)),
                    mock.patch.object(Path, "resolve", lambda self, *a, **k: tgt_norm if self == raw_norm else orig_resolve(self, *a, **k)),
                ):
                    gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
            self.assertEqual([g["code"] for g in gaps_link], ["E_ALIGN_RETIRE_REQUIRED"])
            self.assertIn("legacy_drop.py", gaps_link[0]["detail"])

    def test_p2_2_existing_drawing_keeps_historical_claim_and_adds_outside_req(self) -> None:
        """P2-2：记录后新建 DRW-0003 认领 REQ-01，其 rev2 原样保留 REQ-01 仅新增锥外 REQ-03 必须放行；修改旧任务仍拒。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _seed_plan(root, {"REQ-01": "M1", "REQ-02": "M2", "REQ-03": "M1"}, [{"id": "M1", "after": []}, {"id": "M2", "after": []}])
            _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            d3 = _compliant_v7_drawing(
                env["p2"], "DRW-0003", 1, "M1", env["pin_a5"],
                module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py",
            )
            _register_drawing(root, d3)
            # rev2 原样保留 T01(REQ-01/AC-01)，仅新增锥外 T02(REQ-03/AC-03) → scope amend 必须放行
            d3_v2_ok = _add_task_to_drawing(
                d3, env["p2"], env["pin_a5"],
                task_id="T02", kind="build", req_refs=["REQ-03"], ac_refs=["AC-03"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="gamma", symbol="run_req3",
                new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03"]},
            )
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0003", revision=2, digest=drawing_hash(d3_v2_ok))
            with (
                mock.patch.object(clock, "utc_now", return_value=AMEND_MOMENT),
            ):
                f_ok = drawing.amend_file(_write_candidate(root, d3_v2_ok), reason="scope", of=1, root=root, today=FIXED_DAY)
            self.assertEqual([i for i in f_ok if i["severity"] == "block"], [], f_ok)

            # 反例：若 rev2 改动了涉及 REQ-01 的历史任务 T01，仍必须报 E_ALIGNMENT_REQUIRED
            d3_v2_mod = copy.deepcopy(d3_v2_ok)
            d3_v2_mod["tasks"][0]["title"] = "改写旧 REQ-01 任务"
            d3_v2_mod = _resign(d3_v2_mod)
            h_mod = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0003", modules=["gamma"], block=d3_v2_mod, now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h_mod))

    def test_p2_3_unhashable_retires_kind_returns_error_not_typeerror(self) -> None:
        """P2-3：retires=[{"kind": []}] 等不可哈希 kind 必须返回 E_ALIGN_RETIRE_REQUIRED，不得抛 TypeError。"""
        for bad_kind in ([], {}, None, 123):
            with self.subTest(kind=bad_kind):
                task = {"task_id": "T02", "kind": "align", "declarations": {"retires": [{"kind": bad_kind}]}}
                self.assertEqual(_codes(alignment.validate_retires(task)), ["E_ALIGN_RETIRE_REQUIRED"])

    def test_r1_p1_2_deleted_req_requires_targeted_retirement_not_unrelated_align(self) -> None:
        """r1 P1-2：最新图删掉旧认领 REQ-01 并只挂锥外 align 不得清图；只有命中旧模块退役路径的 align 才清图。"""
        cone = {
            "ledger_seq": 5, "status": "complete",
            "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
            "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["alpha"]},
            "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
        }
        pdoc = {
            "drawing_id": "DRW-0001", "revision": 1,
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
            "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
        }
        events = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T02"]}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
        ]
        # 1) 丢掉旧 REQ-01，只加锥外 REQ-03 + additive_only 的 align → 不得清图
        fake_doc = {
            "drawing_id": "DRW-0001", "revision": 2,
            "scope": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
            "tasks": [{"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}, "declarations": {"retires": [{"kind": "additive_only"}]}}],
        }
        self.assertEqual(alignment.pending(cone, events, {"DRW-0001": fake_doc}, pinned_drawings={"DRW-0001": pdoc})["drawings"], ["DRW-0001"])
        # 2) 无 pdoc 且最新版丢失全部一阶引用 → fail-closed 不得清图
        self.assertEqual(alignment.pending(cone, events, {"DRW-0001": fake_doc})["drawings"], ["DRW-0001"])
        # 3) 真实针对旧模块 src/codist/alpha.py 声明退役并受理 → 清图
        retire_doc = copy.deepcopy(fake_doc)
        retire_doc["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}]
        self.assertEqual(alignment.pending(cone, events, {"DRW-0001": retire_doc}, pinned_drawings={"DRW-0001": pdoc})["drawings"], [])

    def test_r1_p1_3_p1_4_p1_7_p1_9_gate_and_doc_hardening(self) -> None:
        """r1 P1-3/4/7/9：派工不信调用方 task_kind/跨图前缀；--reason align 禁复用旧 align 与夹带 build；无 json_hash 禁信篡改 JSON；缺前版文档拒既有图。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            ev = support.events(root)
            # P1-3: 显式传 task_kind="align" 给普通 build 任务或跨图前缀不匹配均不得放行
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev, drawing_id="DRW-0001", task="DRW-0001/T01", task_kind="align", modules=["alpha"], now=NOW)))
            cand_d1 = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            _register_drawing(root, cand_d1, reason="scope")
            ev2 = support.events(root)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev2, drawing_id="DRW-0001", task="DRW-0002/T02", task_kind="align", modules=["alpha"], now=NOW)))
            # P1-4: 携带旧 T02(align) 原样不动、仅新增普通 build T03 的 rev3 走 --reason align 必拒
            rev3_carry = copy.deepcopy(cand_d1)
            rev3_carry["revision"] = 3
            t3_b = copy.deepcopy(rev3_carry["tasks"][0])
            t3_b.update({"task_id": "T03", "kind": "build", "traces": {"prd": env["pin_p2"], "req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
            rev3_carry["tasks"].append(t3_b)
            rev3_carry = _resign(rev3_carry)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev2, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=rev3_carry, now=NOW)))
            # P1-7: 事件无 json_hash 时，篡改 .rev2.json 保留自报 drawing_hash 不得被 _registered_drawing_doc 信任
            tampered_path = root / "drawings" / "DRW-0001.rev2.json"
            tampered = json.loads(tampered_path.read_text(encoding="utf-8"))
            tampered["tasks"][0]["kind"] = "align"
            tampered_path.write_text(json.dumps(tampered, ensure_ascii=False), encoding="utf-8")
            (root / "drawings" / "DRW-0001.md").unlink()
            (root / "drawings" / "archive" / "DRW-0001.rev2.md").unlink()
            ev_no_jhash = copy.deepcopy(ev2)
            for item in ev_no_jhash:
                if item.get("type") == "drawing.validated" and item["payload"].get("drawing_id") == "DRW-0001" and item["payload"].get("revision") == 2:
                    item["payload"].pop("json_hash", None)
            self.assertIsNone(arch_impact._registered_drawing_doc(root, ev_no_jhash, "DRW-0001"))
            # P1-9: 既有图前版注册文档不可读时，删掉锥内认领的候选 rev2 必报 E_ALIGNMENT_REQUIRED
            d3 = _compliant_v7_drawing(env["p2"], "DRW-0003", 1, "M1", env["pin_a5"], module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
            _register_drawing(root, d3)
            for p in (root / "drawings" / "DRW-0003.rev1.json", root / "drawings" / "DRW-0003.md", root / "drawings" / "archive" / "DRW-0003.rev1.md"):
                p.unlink(missing_ok=True)
            d3_drop = _compliant_v7_drawing(env["p2"], "DRW-0003", 2, "M2", env["pin_a5"], module="gamma", req_refs=["REQ-03"], ac_refs=["AC-03"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0003", modules=["gamma"], block=d3_drop, now=NOW)))

    def test_r1_p1_6_p2_2_p2_3_p2_4_additive_malformed_nul_and_shared_baseline(self) -> None:
        """r1 P1-6/P2-2/P2-3/P2-4：additive_only 禁挂既有 AC/改 source_refs；畸形锥不抛异常；NUL 路径拒且收口不崩；注册与收口共用跳版基线。"""
        # P1-6: 既有 REQ.acceptance 尾增已存在 AC 或改 source_refs 均非纯增量；尾增全新 AC 为纯增量
        p1 = _prd_doc(
            1,
            [{"req_id": "REQ-01", "statement": "s1", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [
                {"ac_id": "AC-01", "criterion": "c1", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
                {"ac_id": "AC-02", "criterion": "c2", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
            ],
        )
        p_link_old_ac = copy.deepcopy(p1)
        p_link_old_ac["revision"] = 2
        p_link_old_ac["requirements"][0]["acceptance"].append("AC-02")
        self.assertFalse(alignment.is_additive_only(p1, p_link_old_ac, ["REQ-01"], ["AC-01"])[0])
        p_src_add = copy.deepcopy(p1)
        p_src_add["revision"] = 2
        p_src_add["requirements"][0]["source_refs"].append("codist/d#02")
        self.assertFalse(alignment.is_additive_only(p1, p_src_add, ["REQ-01"], ["AC-01"])[0])
        p_new_ac = copy.deepcopy(p1)
        p_new_ac["revision"] = 2
        p_new_ac["acceptance"].append({"ac_id": "AC-03", "criterion": "c3", "verify": {"kind": "command", "cmd": "z", "expect_exit": 0}})
        p_new_ac["requirements"][0]["acceptance"].append("AC-03")
        self.assertTrue(alignment.is_additive_only(p1, p_new_ac, ["REQ-01"], ["AC-01"])[0])

        # P2-3: NUL 路径注册拒绝且收口转为 gap（不抛 ValueError）
        nul_task = {"task_id": "T02", "kind": "align", "declarations": {"retires": [{"kind": "absent_file", "path": "src/codist/a\x00.py"}]}}
        self.assertEqual(_codes(alignment.validate_retires(nul_task)), ["E_ALIGN_RETIRE_REQUIRED"])
        with tempfile.TemporaryDirectory() as tmp:
            gap = closure._retire_predicate_gap(Path(tmp).resolve(), "DRW-0001/T02", {}, {"kind": "absent_file", "path": "src/codist/a\x00.py"}, p1, {}, {}, ())
            self.assertIsNotNone(gap)
            self.assertEqual(gap["code"], "E_ALIGN_RETIRE_REQUIRED")

        # P2-2: cone.first_order 为 JSON 数组时，check_hold 不抛 AttributeError 而返回约定拒绝码
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=False)
            rec, _ = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            bad_rec = copy.deepcopy(rec)
            bad_rec["cone"]["first_order"] = ["not-a-dict"]
            (root / "arch" / "impacts" / "PRD-0001.rev2__ARCH-0001.rev5.json").write_text(json.dumps(bad_rec, ensure_ascii=False), encoding="utf-8")
            got = arch_impact.check_hold(root, "dispatch_request", events=support.events(root), drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"], now=NOW)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got))

        # P2-4: 图从 PRD rev1 跳钉 rev3（rev2 曾改条款、rev3 恢复到 rev1）：注册与收口共用 rev1→rev3 基线，均放行 additive_only
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=False)
            p3 = copy.deepcopy(env["p1"])
            p3["revision"] = 3
            h3 = _register_prd(root, p3)
            a6 = copy.deepcopy(env["a5"])
            a6["revision"] = 6
            a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
            inst_a6 = support.append_arch(root, a6)
            pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
            cand_jump = _add_task_to_drawing(
                env["d1"], p3, pin_a6,
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
                module="alpha", symbol="run_v3", retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
            )
            ev3 = support.events(root)
            f_reg: list[dict[str, str]] = []
            drawing_prd.check_align_tasks(cand_jump, p3, ev3, root / "prd", f_reg)
            self.assertEqual(f_reg, [])
            gaps_cl = closure.check_align_retires(root, "M1", p3, [cand_jump], {}, events=ev3, today=FIXED_DAY)
            self.assertEqual(gaps_cl, [])

    def test_r2_a1_a2_a7_b1_pending_fail_closed_retire_scope_modules_and_precone_align(self) -> None:
        """r2 A1/A2/A7/B1：缺 pdoc 不掩盖删项；删除项退役必须命中 pdoc 原模块；共享 pinned 模块不误释放；既有未受理 align 修改后可清图。"""
        cone = {
            "ledger_seq": 5, "status": "complete",
            "inputs": [
                {"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64},
                {"kind": "drawing", "id": "DRW-0002", "rev": 1, "hash": "b" * 64},
            ],
            "first_order": {"reqs": ["REQ-01", "REQ-02"], "acs": ["AC-01", "AC-02"], "components": ["c"], "drawings": ["DRW-0001", "DRW-0002"], "tasks": ["DRW-0001/T01", "DRW-0002/T01"], "modules": ["alpha", "beta"]},
            "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
        }
        pdoc1 = {
            "drawing_id": "DRW-0001", "revision": 1,
            "scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
            "tasks": [
                {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {"authority_of": ["alpha#run"]}},
                {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}, "declarations": {"authority_of": ["beta#run"], "retires": [{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "old_b"}]}},
            ],
        }
        pdoc2 = {
            "drawing_id": "DRW-0002", "revision": 1,
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
            "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
        }
        # A1: doc1 只留 REQ-01（删掉 REQ-02）且 align 只覆 REQ-01；缺 pinned_drawings 时必须 fail-closed 留在 pending
        doc1_drop_r2 = {
            "drawing_id": "DRW-0001", "revision": 2,
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}, {"id": "gamma", "path_prefix": "src/codist/gamma.py"}]},
            "tasks": [{"task_id": "T03", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {"retires": [{"kind": "absent_file", "path": "src/codist/gamma.py"}]}}],
        }
        ev_a = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01", "T02"]}},
            {"seq": 2, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0002", "revision": 1, "task_ids": ["T01"]}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T03"]}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T03"}},
        ]
        # A1 & B3: 两参 pending(cone, events) 兼容设计契约且 fail-closed；doc1 只留 REQ-01（删掉 REQ-02）且 align 只覆 REQ-01，缺 pinned_drawings 时同样 fail-closed
        self.assertEqual(alignment.pending(cone, ev_a)["drawings"], ["DRW-0001", "DRW-0002"])
        self.assertIn("DRW-0001", alignment.pending(cone, ev_a, {"DRW-0001": doc1_drop_r2, "DRW-0002": pdoc2})["drawings"])
        # A2: 即使有 pdoc1，用新版无关模块 gamma.py 退役也不能抵消 pdoc1 里属于 beta.py 的已删 REQ-02/AC-02
        self.assertIn("DRW-0001", alignment.pending(cone, ev_a, {"DRW-0001": doc1_drop_r2, "DRW-0002": pdoc2}, pinned_drawings={"DRW-0001": pdoc1, "DRW-0002": pdoc2})["drawings"])
        # A2 正例 + A7: 真正退役 beta.py 后 DRW-0001 清图；此时 DRW-0002 仍 pending 且最新文档已改为 gamma（离弃 alpha），但 pdoc2 仍钉 alpha，故 alpha 不得被释放！
        doc1_retire_beta = copy.deepcopy(doc1_drop_r2)
        doc1_retire_beta["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "old_b"}]
        doc2_latest_moved = copy.deepcopy(pdoc2)
        doc2_latest_moved["revision"] = 2
        doc2_latest_moved["architecture"]["modules"] = [{"id": "gamma", "path_prefix": "src/codist/gamma.py"}]
        p_a7 = alignment.pending(cone, ev_a, {"DRW-0001": doc1_retire_beta, "DRW-0002": doc2_latest_moved}, pinned_drawings={"DRW-0001": pdoc1, "DRW-0002": pdoc2})
        self.assertEqual(p_a7["drawings"], ["DRW-0002"])
        # r3 P2-2: alpha 归属 pending 的 DRW-0002 须保留，但只属于已对齐图 DRW-0001 旧版的 beta 须释放
        self.assertEqual(p_a7["modules"], ["alpha"])

        # B1: 锥前未受理的既有 align 任务 T02，在锥后 rev2 实质修改覆盖 REQ-01+REQ-02 并于 rev2 之后受理 → 可清图
        doc1_mod_t2 = copy.deepcopy(pdoc1)
        doc1_mod_t2["revision"] = 2
        doc1_mod_t2["tasks"][1]["traces"] = {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]}
        ev_b1 = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01", "T02"]}},
            {"seq": 2, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0002", "revision": 1, "task_ids": ["T01"]}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T01", "T02"]}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
        ]
        p_b1 = alignment.pending(cone, ev_b1, {"DRW-0001": doc1_mod_t2, "DRW-0002": pdoc2}, pinned_drawings={"DRW-0001": pdoc1, "DRW-0002": pdoc2})
        self.assertEqual(p_b1["drawings"], ["DRW-0002"])

    def test_r2_a3_a4_a5_a6_a8_a9_b2_hardening(self) -> None:
        """r2 A3/A4/A5/A6/A8/A9/B2：cosmetic+夹带改旧任务拒；rev1 冒充 align 拒；函数头海象检出；篡改前版 PRD 拒；block=None 拒；cases self_skipped 拒；符号链接环转 gap。"""
        # A5: 函数默认值 / 装饰器 / 类基类里的海象赋值绑定在当前作用域，必须被 ast_has_symbol 检出；函数体内局部仍隔离
        src_hdr = (
            "def f(x=(hdr_default := 1)):\n    inner_only = 2\n    return x\n"
            "lam = lambda y=(hdr_lambda := 2): y\n"
            "@(hdr_deco := (lambda fn: fn))\ndef g():\n    pass\n"
            "class C((hdr_base := object)):\n    pass\n"
        )
        for sym in ("hdr_default", "hdr_lambda", "hdr_deco", "hdr_base"):
            self.assertTrue(alignment.ast_has_symbol(src_hdr, sym), sym)
        self.assertFalse(alignment.ast_has_symbol(src_hdr, "inner_only"))

        # A9: closure._ac_passed 对 cases 顶层或单 case 的 self_skipped 均判 False
        ac_cases = {"ac_id": "AC-01", "verify": {"kind": "cases", "cases": [{"id": "c1", "expect_exit": 0}]}}
        self.assertFalse(closure._ac_passed(ac_cases, {"self_skipped": True, "cases": {"c1": {"actual_exit": 0}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
        self.assertFalse(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": 0, "self_skipped": True}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
        self.assertTrue(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": 0}}}, root=Path("."), milestone="M1", today=FIXED_DAY))

        # B2: 符号链接环（Path.resolve 抛 RuntimeError）转为 E_ALIGN_RETIRE_REQUIRED gap，不崩
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            raw_loop = base / "src" / "codist" / "loop.py"
            raw_loop.parent.mkdir(parents=True, exist_ok=True)
            orig_resolve = Path.resolve
            with mock.patch.object(Path, "resolve", lambda self, *a, **k: (_ for _ in ()).throw(RuntimeError("Symlink loop")) if self == raw_loop else orig_resolve(self, *a, **k)):
                gap = closure._retire_predicate_gap(base, "DRW-0001/T02", {}, {"kind": "absent_symbol", "path": "src/codist/loop.py", "symbol": "x"}, {}, {}, {}, ())
            self.assertIsNotNone(gap)
            self.assertEqual(gap["code"], "E_ALIGN_RETIRE_REQUIRED")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            cand_d1 = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            _register_drawing(root, cand_d1, reason="scope")
            ev = support.events(root)
            # A3: 仅改旧 align 任务 title 且夹带修改旧 build 任务 steps → 走 --reason align 必拒
            sneaky = copy.deepcopy(cand_d1)
            sneaky["revision"] = 3
            sneaky["tasks"][1]["title"] = "只改标题"
            sneaky["tasks"][0]["steps"][0]["do"] = "夹带修改常规 build 步骤"
            sneaky = _resign(sneaky)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=sneaky, now=NOW)))
            # A4: 新 rev1 图带 align 任务与指向待对齐图的 depends_on，传 reason="align" 不得绕过
            d_new_rev1 = _compliant_v7_drawing(env["p2"], "DRW-0009", 1, "M1", env["pin_a5"], module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
            d_new_rev1["tasks"][0]["kind"] = "align"
            d_new_rev1["tasks"][0]["depends_on"] = ["DRW-0001/T01"]
            d_new_rev1 = _resign(d_new_rev1)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0009", modules=["gamma"], reason="align", block=d_new_rev1, now=NOW)))
            # A8: 既有图 DRW-0002 在 pending reqs 非空时传 block=None → 必须报 E_ALIGNMENT_REQUIRED
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0002", modules=["beta"], block=None, now=NOW)))
            # A6: 无注册事件时不得退回未校验的 curr_rev-1；篡改磁盘上 PRD-0001.rev1.json 的 machine → previous_prd_block 验哈希不过返回 None，注册与收口均拒 additive_only
            self.assertIsNone(drawing_prd.previous_prd_block(cand_d1, env["p2"], (), root / "prd"))
            prd1_path = root / "prd" / "PRD-0001.rev1.json"
            tampered_p1 = json.loads(prd1_path.read_text(encoding="utf-8"))
            tampered_p1["machine"]["requirements"] = copy.deepcopy(env["p2"]["requirements"])
            tampered_p1["machine"]["acceptance"] = copy.deepcopy(env["p2"]["acceptance"])
            prd1_path.write_text(json.dumps(tampered_p1, ensure_ascii=False), encoding="utf-8")
            self.assertIsNone(drawing_prd.previous_prd_block(cand_d1, env["p2"], ev, root / "prd"))
            cand_fake_add = copy.deepcopy(cand_d1)
            cand_fake_add["tasks"][1]["declarations"]["retires"] = [{"kind": "additive_only"}]
            f_add: list[dict[str, str]] = []
            drawing_prd.check_align_tasks(cand_fake_add, env["p2"], ev, root / "prd", f_add)
            self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_add))
            gaps_tamp = closure.check_align_retires(root, "M1", env["p2"], [cand_fake_add], {}, events=ev, today=FIXED_DAY)
            self.assertIn("E_ALIGN_RETIRE_REQUIRED", {g["code"] for g in gaps_tamp})

    def test_r3_p1_and_p2_full_regression(self) -> None:
        """r3 全部 10 P1 + 4 P2 回归：多模块归属/文件精确匹配/任务删除与转类/跨图身份与头版本/内容变更受理时间/新图缺块/点分赋值/file跳过/漏传模块/缺摘要PRD/一次性事件迭代器/纯模块锥。"""
        # r3 P1-1 & P1-2: 多模块旧图归属不明不扩全图；显式 path_prefix 不猜默认路径；具体文件不接受子路径；目录前缀接受后代
        cone = {
            "ledger_seq": 5, "status": "complete",
            "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
            "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["alpha", "beta"]},
            "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
        }
        ev_r = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T02"]}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
        ]
        pdoc_ambig = {
            "drawing_id": "DRW-0001", "revision": 1,
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/custom_a.py"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
            "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
        }
        doc_ret_beta = {
            "drawing_id": "DRW-0001", "revision": 2, "scope": {"req_refs": [], "ac_refs": []},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/custom_a.py"}]},
            "tasks": [{"task_id": "T02", "kind": "align", "traces": {"req_refs": [], "ac_refs": []}, "declarations": {"retires": [{"kind": "absent_file", "path": "src/codist/beta.py"}]}}],
        }
        self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": doc_ret_beta}, pinned_drawings={"DRW-0001": pdoc_ambig})["drawings"], ["DRW-0001"])
        # 显式 path_prefix=custom_a.py 时，退役猜测路径 src/codist/alpha.py 不清图；具体文件子路径 custom_a.py/unused 不清图；精确匹配清图
        pdoc_custom = copy.deepcopy(pdoc_ambig)
        pdoc_custom["tasks"][0]["declarations"] = {"authority_of": ["alpha#run"]}
        for bad_path in ("src/codist/alpha.py", "src/codist/custom_a.py/unused"):
            d_bad = copy.deepcopy(doc_ret_beta)
            d_bad["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_file", "path": bad_path}]
            self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": d_bad}, pinned_drawings={"DRW-0001": pdoc_custom})["drawings"], ["DRW-0001"], bad_path)
        d_exact = copy.deepcopy(doc_ret_beta)
        d_exact["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_file", "path": "src/codist/custom_a.py"}]
        self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": d_exact}, pinned_drawings={"DRW-0001": pdoc_custom})["drawings"], [])
        # 目录前缀允许后代路径
        pdoc_dir = copy.deepcopy(pdoc_custom)
        pdoc_dir["architecture"]["modules"][0]["path_prefix"] = "src/codist/pkg/"
        d_dir = copy.deepcopy(doc_ret_beta)
        d_dir["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_file", "path": "src/codist/pkg/old.py"}]
        self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": d_dir}, pinned_drawings={"DRW-0001": pdoc_dir})["drawings"], [])

        # r3 P1-5 & P2-1: rev2 加入/修改 T02 并受理后，rev3 若改 T02 须重新受理（P1-5）；rev3 原样携带 T02 加无关 T03 仍保持已清（P2-1）
        cone_12 = copy.deepcopy(cone)
        cone_12["first_order"]["reqs"], cone_12["first_order"]["acs"] = ["REQ-01", "REQ-02"], ["AC-01", "AC-02"]
        pdoc_pre = {
            "drawing_id": "DRW-0001", "revision": 1,
            "scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]},
            "architecture": {"modules": [{"id": "alpha"}]},
            "tasks": [
                {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
                {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}},
            ],
        }
        rev2_mod = copy.deepcopy(pdoc_pre)
        rev2_mod["revision"] = 2
        rev2_mod["tasks"][1]["traces"] = {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]}
        rev3_same = copy.deepcopy(rev2_mod)
        rev3_same["revision"] = 3
        rev3_same["tasks"].append({"task_id": "T03", "kind": "build", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
        rev3_changed = copy.deepcopy(rev2_mod)
        rev3_changed["revision"] = 3
        rev3_changed["tasks"][1]["declarations"] = {"retires": [{"kind": "absent_file", "path": "src/codist/legacy.py"}]}
        ev_hist = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01", "T02"]}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T01", "T02"]}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
            {"seq": 9, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 3, "task_ids": ["T01", "T02", "T03"]}},
        ]
        # P2-1: rev3 未改 T02，凭 rev2 受理应仍已清
        self.assertEqual(alignment.pending(cone_12, ev_hist, {"DRW-0001": rev3_same}, pinned_drawings={"DRW-0001": pdoc_pre}, drawing_revs={("DRW-0001", 2): rev2_mod, ("DRW-0001", 3): rev3_same})["drawings"], [])
        # P1-5: rev3 改了 T02（且 rev2 受理在其前），不得凭旧受理清图
        self.assertEqual(alignment.pending(cone_12, ev_hist, {"DRW-0001": rev3_changed}, pinned_drawings={"DRW-0001": pdoc_pre}, drawing_revs={("DRW-0001", 2): rev2_mod, ("DRW-0001", 3): rev3_changed})["drawings"], ["DRW-0001"])

        # r3 P1-7: 显式点分赋值 Box.old_fn = replacement 必须被 ast_has_symbol 检出
        src_dot = "class Box:\n    pass\nBox.old_fn = lambda: 1\n"
        self.assertTrue(alignment.ast_has_symbol(src_dot, "Box.old_fn"))
        self.assertFalse(alignment.ast_has_symbol(src_dot, "Box.gone"))

        # r3 P1-8: file 收据带 self_skipped=True 必须判 False
        ac_file = {"ac_id": "AC-F", "verify": {"kind": "file", "path": "docs/a.md"}}
        self.assertFalse(closure._ac_passed(ac_file, {"actual": True, "self_skipped": True}, root=Path("."), milestone="M1", today=FIXED_DAY))
        self.assertTrue(closure._ac_passed(ac_file, {"actual": True}, root=Path("."), milestone="M1", today=FIXED_DAY))

        # r3 P2-4: 纯模块锥（无图无任务只有模块）两参 pending 保留模块且 is_cleared 为 False
        mod_cone = {"status": "complete", "first_order": {"reqs": [], "acs": [], "drawings": [], "tasks": [], "modules": ["m1"]}, "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []}}
        mp = alignment.pending(mod_cone, [])
        self.assertEqual(mp["modules"], ["m1"])
        self.assertFalse(alignment.is_cleared(mod_cone, mp))

        # r3 P1-3 / P1-4 / P1-6 / P1-9 / P1-10 / P2-3
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            cand_d1 = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            _register_drawing(root, cand_d1, reason="scope")
            ev = support.events(root)
            # P1-3a: 删除旧普通任务 T01 并新增 align T03 → 拒
            del_old = copy.deepcopy(cand_d1)
            del_old["revision"] = 3
            del_old["tasks"] = [del_old["tasks"][1], {**copy.deepcopy(del_old["tasks"][1]), "task_id": "T03"}]
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(del_old), now=NOW)))
            # P1-3b: 旧 align T02 改为 build 并新增 align T03 → 拒
            flip_old = copy.deepcopy(cand_d1)
            flip_old["revision"] = 3
            flip_old["tasks"][1]["kind"] = "build"
            flip_old["tasks"].append({**copy.deepcopy(cand_d1["tasks"][1]), "task_id": "T03"})
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(flip_old), now=NOW)))
            # P1-4a: 用已注册 DRW-0001 的参数身份提交 drawing_id="DRW-0099" 的候选 → 拒
            spoof_id = copy.deepcopy(cand_d1)
            spoof_id["drawing_id"], spoof_id["revision"] = "DRW-0099", 3
            spoof_id["tasks"].append({**copy.deepcopy(cand_d1["tasks"][1]), "task_id": "T03"})
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(spoof_id), now=NOW)))
            # P1-4b / Q3: 同一候选带实质新增 align（T03），仅改 revision，成对断言「当前头 revision=2 拒 / 当前头+1 revision=3 放行」
            cand_same_rev = copy.deepcopy(cand_d1)
            cand_same_rev["tasks"].append({**copy.deepcopy(cand_d1["tasks"][1]), "task_id": "T03"})
            cand_next_rev = copy.deepcopy(cand_same_rev)
            cand_next_rev["revision"] = 3
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(cand_same_rev), now=NOW)))
            self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(cand_next_rev), now=NOW), [])
            # P1-6: 新图 DRW-0099 缺候选块 block=None 且存在 pending 图 → 拒
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0099", modules=["gamma"], block=None, now=NOW)))
            # P1-9: 派工漏传 modules 时从注册图恢复模块（DRW-0003 用 pending 模块 alpha → 拒；未注册图漏传 → None 同样拒）
            d3_alpha = _compliant_v7_drawing(env["p2"], "DRW-0003", 1, "M1", env["pin_a5"], module="alpha", req_refs=["REQ-03"], ac_refs=["AC-03"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
            _register_drawing(root, d3_alpha)
            ev3 = support.events(root)
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev3, drawing_id="DRW-0003", task="DRW-0003/T01", now=NOW)))
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev3, drawing_id="DRW-0098", task="DRW-0098/T01", now=NOW)))
            # P1-10: rev2 注册事件缺 prd_hash 时，rev3 不得静默回退到 rev1；P2-3: 传一次性生成器不耗尽
            p3_rev = copy.deepcopy(env["p1"])
            p3_rev["revision"] = 3
            _register_prd(root, p3_rev)
            ev_bad_r2 = copy.deepcopy(support.events(root))
            for item in ev_bad_r2:
                if item.get("type") == "prd.registered" and item["payload"].get("revision") == 2:
                    item["payload"]["prd_hash"] = ""
            # 无前图 pin（rev1 新图视角）时，选到 rev2 但缺摘要必须返回 None
            self.assertIsNone(drawing_prd.previous_prd_block({"drawing_id": "DRW-NEW", "revision": 1}, p3_rev, ev_bad_r2, root / "prd"))
            # P2-3: 一次性事件生成器传给 check_prd_consistency，既有合法 additive_only 不应因耗尽误报
            a6 = copy.deepcopy(env["a5"])
            a6["revision"] = 6
            a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": prd_hash(p3_rev)}
            inst_a6 = support.append_arch(root, a6)
            cand_gen = _add_task_to_drawing(
                env["d1"], p3_rev, {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]},
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
                module="alpha", symbol="run_v3", retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
            )
            ev_good = support.events(root)
            f_gen: list[dict[str, str]] = []
            drawing_prd.check_prd_consistency(cand_gen, p3_rev, (e for e in ev_good), root / "prd", None, f_gen)
            self.assertEqual(f_gen, [])

    def test_r4_f1_f2_q1_f5_retire_target_precision(self) -> None:
        """r4 F1/F2/Q1/F5：未知模块不猜测路径、无扩展名具体文件不接受子路径、目录前缀接受自身与后代、旧侧具体目标必须精确绑定。"""
        cone = {
            "ledger_seq": 5, "status": "complete",
            "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
            "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["alpha", "beta"]},
            "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
        }
        ev = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T02"]}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
        ]
        def _doc(retires: list[dict[str, Any]], mods: list[dict[str, Any]] | None = None) -> dict[str, Any]:
            return {
                "drawing_id": "DRW-0001", "revision": 2, "scope": {"req_refs": [], "ac_refs": []},
                "architecture": {"modules": mods if mods is not None else [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
                "tasks": [{"task_id": "T02", "kind": "align", "traces": {"req_refs": [], "ac_refs": []}, "declarations": {"retires": retires}}],
            }
        # F1: 旧任务唯一线索为未在旧图声明的模块名 ghost#run → 不得回退构造 src/codist/ghost.py 清账
        pdoc_ghost = {
            "drawing_id": "DRW-0001", "revision": 1, "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
            "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {"authority_of": ["ghost#run"]}}],
        }
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "src/codist/ghost.py"}])}, pinned_drawings={"DRW-0001": pdoc_ghost})["drawings"], ["DRW-0001"])
        # F1 正例：旧任务直接给出了具体交付文件 custom/worker_mod.py → 可清账
        pdoc_concrete = copy.deepcopy(pdoc_ghost)
        pdoc_concrete["tasks"][0] = {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "deliverables": [{"name": "custom/worker_mod.py"}]}
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "custom/worker_mod.py"}])}, pinned_drawings={"DRW-0001": pdoc_concrete})["drawings"], [])

        # F2: 无扩展名具体文件 bin/worker 不得按无 "." 当目录而接受 bin/worker/unused；精确 bin/worker 才放行
        pdoc_bin = {
            "drawing_id": "DRW-0001", "revision": 1, "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "bin/worker"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
            "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {"authority_of": ["alpha#main"]}}],
        }
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "bin/worker/unused"}])}, pinned_drawings={"DRW-0001": pdoc_bin})["drawings"], ["DRW-0001"])
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "bin/worker"}])}, pinned_drawings={"DRW-0001": pdoc_bin})["drawings"], [])

        # Q1: 显式目录前缀 src/codist/pkg/ 同时接受目录本身 src/codist/pkg 与边界内后代 src/codist/pkg/old.py，拒绝越界兄弟 pkg2
        pdoc_pkg = copy.deepcopy(pdoc_bin)
        pdoc_pkg["architecture"]["modules"][0]["path_prefix"] = "src/codist/pkg/"
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "src/codist/pkg"}])}, pinned_drawings={"DRW-0001": pdoc_pkg})["drawings"], [])
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "src/codist/pkg/old.py"}])}, pinned_drawings={"DRW-0001": pdoc_pkg})["drawings"], [])
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "src/codist/pkg2/old.py"}])}, pinned_drawings={"DRW-0001": pdoc_pkg})["drawings"], ["DRW-0001"])

        # F5: 旧侧已有具体符号/字面量/文件目标证据时，同文件无关不存在名字不得清账
        pdoc_sym = {
            "drawing_id": "DRW-0001", "revision": 1, "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
            "tasks": [{"task_id": "T01", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {"authority_of": ["beta#run"], "retires": [{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "old_b"}]}}],
        }
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "never_existed"}])}, pinned_drawings={"DRW-0001": pdoc_sym})["drawings"], ["DRW-0001"])
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_literal", "path": "src/codist/beta.py", "literal": "NEVER_EXISTED"}])}, pinned_drawings={"DRW-0001": pdoc_sym})["drawings"], ["DRW-0001"])
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "old_b"}])}, pinned_drawings={"DRW-0001": pdoc_sym})["drawings"], [])
        pdoc_file = copy.deepcopy(pdoc_sym)
        pdoc_file["tasks"][0]["declarations"] = {"retires": [{"kind": "absent_file", "path": "src/codist/beta.py"}]}
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "never_existed"}])}, pinned_drawings={"DRW-0001": pdoc_file})["drawings"], ["DRW-0001"])
        self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": _doc([{"kind": "absent_file", "path": "src/codist/beta.py"}])}, pinned_drawings={"DRW-0001": pdoc_file})["drawings"], [])

    def test_r4_f3_non_align_shrink_requires_takeover_or_verified_retire(self) -> None:
        """r4 F3：普通任务撤掉仍有效的 AC-04 且无人接手 → 拒；交给 align 或已删条款带退役证据 → 放行。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
            env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
            _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
            ev = support.events(root)
            # 1) 反例：T01 原认领 AC-01+AC-04（在 PRD rev2 均有效），rev2 撤掉 AC-04 仅加只认领 AC-01 的 align T02 → 拒
            cand_drop_ac4 = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "run"}],
                t1_ac_refs=[],
            )
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=cand_drop_ac4, now=NOW)))
            # 即使同时把仍有效的 AC-04 从 scope 删掉，也因 PRD rev2 中 AC-04 仍有效而被拒
            cand_drop_scope = copy.deepcopy(cand_drop_ac4)
            cand_drop_scope["scope"]["ac_refs"] = ["AC-01"]
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(cand_drop_scope), now=NOW)))
            # 2) 正例：T01 保留 AC-04、仅把 AC-01 移交 T02(align) → 放行
            cand_handover = _add_task_to_drawing(
                env["d1"], env["p2"], env["pin_a5"],
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
                t1_ac_refs=["AC-04"],
            )
            self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=cand_handover, now=NOW), [])
            # 3) 正例（已删条款带退役证据）：PRD rev3 真删除 AC-04 → scope 删 AC-04 + align 声明针对旧目标 run 的退役谓词 → 放行；只写 additive_only → 拒
            p3_del = copy.deepcopy(env["p2"])
            p3_del["revision"] = 3
            p3_del["requirements"][0]["acceptance"] = ["AC-01"]
            p3_del["acceptance"] = [a for a in p3_del["acceptance"] if a["ac_id"] != "AC-04"]
            h3 = _register_prd(root, p3_del)
            a6 = copy.deepcopy(env["a5"])
            a6["revision"] = 6
            a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
            inst_a6 = support.append_arch(root, a6)
            pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
            cand_ret_ok = _add_task_to_drawing(
                env["d1"], p3_del, pin_a6,
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
                retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "run"}],
                t1_ac_refs=[], new_scope={"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            )
            ev3 = support.events(root)
            self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=ev3, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=cand_ret_ok, now=NOW), [])
            cand_ret_bad = copy.deepcopy(cand_ret_ok)
            cand_ret_bad["tasks"][1]["declarations"]["retires"] = [{"kind": "additive_only"}]
            self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev3, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(cand_ret_bad), now=NOW)))

    def test_r4_f4_f7_f8_recreated_align_mixed_cone_and_bool_exit(self) -> None:
        """r4 F4/F7/F8：消失后原样重建 align 不得继承旧受理；混合锥保留无归属模块；布尔 actual_exit 不得冒充 0。"""
        # F4: rev2 新增 T02 → 受理(seq=8) → rev3 无 T02(seq=9) → rev4 原样重建 T02(seq=10)，四版快照齐全仍不得清图
        cone = {
            "ledger_seq": 5, "status": "complete",
            "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
            "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["alpha"]},
            "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
        }
        p1 = {"drawing_id": "DRW-0001", "revision": 1, "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "architecture": {"modules": [{"id": "alpha"}]}, "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}]}
        t2 = {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}
        r2 = {**copy.deepcopy(p1), "revision": 2, "tasks": [copy.deepcopy(p1["tasks"][0]), copy.deepcopy(t2)]}
        r3_gone = {**copy.deepcopy(p1), "revision": 3}
        r3_build = {**copy.deepcopy(p1), "revision": 3, "tasks": [copy.deepcopy(p1["tasks"][0]), {**copy.deepcopy(t2), "kind": "build"}]}
        r4 = {**copy.deepcopy(p1), "revision": 4, "tasks": [copy.deepcopy(p1["tasks"][0]), copy.deepcopy(t2)]}
        ev_recreate = [
            {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1}},
            {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2}},
            {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
            {"seq": 9, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 3}},
            {"seq": 10, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 4}},
        ]
        for label, r3_doc in (("disappeared", r3_gone), ("non_align", r3_build)):
            revs = {("DRW-0001", 2): r2, ("DRW-0001", 3): r3_doc, ("DRW-0001", 4): r4}
            self.assertEqual(alignment.pending(cone, ev_recreate, {"DRW-0001": r4}, pinned_drawings={"DRW-0001": p1}, drawing_revs=revs)["drawings"], ["DRW-0001"], label)
        # 在 rev4 之后重新受理(seq=11)才清图
        ev_reacc = [*ev_recreate, {"seq": 11, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}}]
        self.assertEqual(alignment.pending(cone, ev_reacc, {"DRW-0001": r4}, pinned_drawings={"DRW-0001": p1}, drawing_revs={("DRW-0001", 2): r2, ("DRW-0001", 3): r3_gone, ("DRW-0001", 4): r4})["drawings"], [])

        # F7: 混合锥唯一图 DRW-0001 只声明 alpha 且已对齐，锥另含无任何图归属的 beta → beta 不得清零、is_cleared 为 False
        mixed_cone = copy.deepcopy(cone)
        mixed_cone["first_order"]["modules"] = ["alpha", "beta"]
        ev_ok = ev_recreate[:3]
        p_mix = alignment.pending(mixed_cone, ev_ok, {"DRW-0001": r2}, pinned_drawings={"DRW-0001": p1})
        self.assertEqual(p_mix["drawings"], [])
        self.assertEqual(p_mix["modules"], ["beta"])
        self.assertFalse(alignment.is_cleared(mixed_cone, p_mix))

        # F8: command 与 cases 的 actual_exit=False/True 不得冒充 0/1
        ac_cmd = {"ac_id": "AC-C", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}
        ac_cmd1 = {"ac_id": "AC-C1", "verify": {"kind": "command", "cmd": "x", "expect_exit": 1}}
        ac_cases = {"ac_id": "AC-CS", "verify": {"kind": "cases", "cases": [{"id": "c1", "expect_exit": 0}]}}
        self.assertFalse(closure._ac_passed(ac_cmd, {"actual_exit": False}, root=Path("."), milestone="M1", today=FIXED_DAY))
        self.assertFalse(closure._ac_passed(ac_cmd1, {"actual_exit": True}, root=Path("."), milestone="M1", today=FIXED_DAY))
        self.assertTrue(closure._ac_passed(ac_cmd, {"actual_exit": 0}, root=Path("."), milestone="M1", today=FIXED_DAY))
        self.assertFalse(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": False}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
        self.assertTrue(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": 0}}}, root=Path("."), milestone="M1", today=FIXED_DAY))

    def test_r4_f6_prior_drawing_without_pin_does_not_skip_to_older_rev(self) -> None:
        """r4 F6：图 rev1 有 PRD rev1 pin、图 rev2 已注册但无可用 pin、当前图 rev3 对 PRD rev3（恢复为 rev1 内容）不得跳过 rev2 选 rev1。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = _seed_two_pair_repo(root, unclaimed_change=False)
            p3 = copy.deepcopy(env["p1"])
            p3["revision"] = 3
            h3 = _register_prd(root, p3)
            a6 = copy.deepcopy(env["a5"])
            a6["revision"] = 6
            a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
            inst_a6 = support.append_arch(root, a6)
            pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
            cand_r3 = _add_task_to_drawing(
                env["d1"], p3, pin_a6,
                task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
                ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
                module="alpha", symbol="run_v3", retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
            )
            cand_r3["revision"] = 3
            cand_r3 = _resign(cand_r3)
            base_ev = support.events(root)
            # 1) rev2 已注册但 payload 无 prd pin → 走注册 PRD 回退选中 rev2（实质不同于 rev3），拒绝 additive_only
            ev_no_pin = [*base_ev, {"seq": 99, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2}}]
            prev_fb = drawing_prd.previous_prd_block(cand_r3, p3, ev_no_pin, root / "prd")
            self.assertIsNotNone(prev_fb)
            self.assertEqual(prev_fb["revision"], 2)
            f_no_pin: list[dict[str, str]] = []
            drawing_prd.check_align_tasks(cand_r3, p3, ev_no_pin, root / "prd", f_no_pin)
            self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_no_pin))
            # 2) rev2 的 prd pin 畸形/异 ID/显式提供非法 hash（如整数 7、空串、None）→ 直接拒绝（返回 None），不得跳过 rev2 选 rev1
            for bad_prd in ({"id": "PRD-OTHER", "rev": 1}, {"id": "PRD-0001", "rev": 1, "hash": 7}, {"id": "PRD-0001", "rev": 1, "hash": ""}, {"id": "PRD-0001", "rev": 1, "hash": None}):
                ev_bad_pin = [*base_ev, {"seq": 99, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "prd": bad_prd}}]
                self.assertIsNone(drawing_prd.previous_prd_block(cand_r3, p3, ev_bad_pin, root / "prd"), bad_prd)
                f_bad_pin: list[dict[str, str]] = []
                drawing_prd.check_align_tasks(cand_r3, p3, ev_bad_pin, root / "prd", f_bad_pin)
                self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_bad_pin), bad_prd)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
