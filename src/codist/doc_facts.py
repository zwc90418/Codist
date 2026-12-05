"""无 I/O 的文档评审机器事实派生（DRW-0056/T02 R33）。

本模块只消费**已经核验过**的输入：已验机器块、已验事件序列、已读覆盖判定、计划首读结果。
它不持有 ``Path``、不接收 ``root``/会话/裸 reader，也不读账本；取数权在
:mod:`codist.doc_snapshot` 的操作会话，判定权留在调用方的编排层。
"""
from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from . import closure_model, drawing_registry, review_rubric, review_schema, slice_digest
from .canonical import canonical_bytes
from .plan_model import PLAN_SCHEMA as PLAN_SCHEMA

#: 里程碑草案的机器块 schema / 围栏（``milestones`` 保留同名公开别名）。
MILESTONES_SCHEMA = "codist/milestones@2"
MILESTONE_FENCE = "codist-milestones"
#: 只有解析三码需要自带 fix 文案；其余里程碑码的 fix 仍由 ``milestones.CODES`` 给。
MILESTONE_PARSE_FIX = {
    "E_MS_BLOCK_MISSING": "在正文后加恰好一个 ```codist-milestones 围栏，围栏内放 JSON 对象",
    "E_MS_BLOCK_DUPLICATE": "删掉多余围栏，只保留一个",
    "E_MS_NOT_JSON": "按 JSON 语法修正：去掉注释与尾逗号，检查引号配对",
}


def milestone_finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message, "fix": MILESTONE_PARSE_FIX[code]}


def parse_milestones(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """解析 ``codist-milestones`` 围栏里的草案对象（唯一实现，``milestones`` 复用）。"""
    fences = text.count("```" + MILESTONE_FENCE)
    if fences == 0:
        return None, [milestone_finding("E_MS_BLOCK_MISSING", "/", "没有 codist-milestones 机器块")]
    if fences > 1:
        return None, [milestone_finding("E_MS_BLOCK_DUPLICATE", "/", "机器块出现了不止一次")]
    body = text.split("```" + MILESTONE_FENCE, 1)[1]
    raw = body.split("```", 1)[0]
    try:
        block = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, [milestone_finding("E_MS_NOT_JSON", "/", f"机器块不是合法 JSON：{exc.msg}")]
    if not isinstance(block, dict):
        return None, [milestone_finding("E_MS_NOT_JSON", "/", "机器块必须是 JSON 对象")]
    return block, []


def plan_projection(block: Mapping[str, Any]) -> dict[str, Any]:
    """草案 -> 已确认计划投影（纯函数；``milestones.plan_document`` 复用）。"""
    milestone_map: dict[str, str] = {}
    milestones: list[dict[str, Any]] = []
    for item in block["milestones"]:
        for req in item.get("req_refs") or []:
            milestone_map[req] = item["id"]
        milestones.append({"id": item["id"], "scope": item.get("title", ""), "after": item.get("after", []), "from_state": item.get("from_state", ""), "to_state": item.get("to_state", "")})
    document: dict[str, Any] = {"schema": PLAN_SCHEMA, "prd": block["prd"], "milestones": milestones, "requirement_milestone": dict(sorted(milestone_map.items()))}
    if isinstance(block.get("arch"), dict):
        document["arch"] = block["arch"]
    if isinstance(block.get("scale_hint"), dict):
        document["scale_hint"] = block["scale_hint"]
    return document


def milestone_review_scope(block: Mapping[str, Any]) -> dict[str, list[str]]:
    """计划覆盖的 REQ 全集（所有里程碑 ``req_refs`` 的并集）。"""
    req_refs = {req for item in block.get("milestones") or [] if isinstance(item, Mapping) for req in item.get("req_refs") or [] if isinstance(req, str)}
    return {"anchors": [], "req_refs": sorted(req_refs), "ac_refs": [], "tasks": []}


def milestone_upstream_pins(block: Mapping[str, Any]) -> list[dict[str, Any]]:
    """本版计划声明的必需上游 pin（``prd`` 与 ``arch``），形状坏也照样交门判缺失。"""
    pins: list[dict[str, Any]] = []
    for key, kind in (("prd", "prd"), ("arch", "arch")):
        value = block.get(key)
        if isinstance(value, Mapping):
            pins.append({"kind": kind, "id": value.get("id"), "rev": value.get("rev"), "hash": value.get("hash")})
    return pins


def facts_problem(path: str, message: str) -> dict[str, str]:
    """机器事实不可核的统一拒绝（fail-closed，不把读取失败当成空集合）。"""
    return review_rubric.finding("E_RUBRIC_FACTS_UNREADABLE", path, message)


def plan_pin(plan: Mapping[str, Any], key: str) -> tuple[str, int] | None:
    value = plan.get(key)
    if not isinstance(value, Mapping):
        return None
    identifier, revision = value.get("id"), value.get("rev")
    if isinstance(identifier, str) and isinstance(revision, int) and not isinstance(revision, bool):
        return identifier, revision
    return None


# --------------------------------------------------------------------------- #
# PRD：遗漏候选与 delta 影响面
# --------------------------------------------------------------------------- #


def prd_omissions(machine: Mapping[str, Any], coverage_documents: Mapping[str, Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """锚点判 prd 但注册 PRD 里没有对应 REQ：覆盖判定由会话读好，本函数只做归并。"""
    existing = {item.get("req_id") for item in machine.get("requirements") or [] if isinstance(item, Mapping) and isinstance(item.get("req_id"), str)}
    candidates: list[dict[str, Any]] = []
    problems: list[dict[str, str]] = []
    for rel, data in sorted(coverage_documents.items()):
        anchors = data.get("anchors")
        if not isinstance(anchors, Mapping):
            problems.append(facts_problem(rel, "锚点判定文件缺 anchors 对象：候选集不可核"))
            continue
        for anchor, entry in sorted(anchors.items()):
            target = entry.get("target") if isinstance(entry, Mapping) and entry.get("verdict") == "prd" else None
            if not isinstance(target, str) or not review_rubric.is_req_id(target) or target in existing:
                continue
            candidates.append({"kind": "prd_anchor_without_req", "anchor": anchor, "req": target, "detail": f"锚点判为 prd ⇒ {target}，但注册 PRD 里没有这条 REQ"})
    return candidates, problems


def prd_delta_impact(verified_inputs: Mapping[str, Any], changed: Sequence[str], removed: Sequence[str], level: str) -> dict[str, Any]:
    """delta 影响面：图纸 / 里程碑 / ARCH 组件与已实现代码，全部基于已验输入。"""
    targets = {item for item in (*changed, *removed) if isinstance(item, str) and item}
    problems: list[dict[str, str]] = [dict(item) for item in verified_inputs.get("problems") or () if isinstance(item, Mapping)]
    drawing_for_req: dict[str, list[str]] = {}
    for block in verified_inputs.get("drawings") or ():
        if not isinstance(block, Mapping):
            continue
        drawing_id = block.get("drawing_id")
        if isinstance(drawing_id, str) and "scope" not in block:
            block = {**block, "scope": drawing_registry._scope_from_tasks(block.get("tasks") or ())}
        scope = block.get("scope")
        refs = scope.get("req_refs") if isinstance(scope, Mapping) else None
        if not isinstance(drawing_id, str) or not isinstance(refs, list):
            problems.append(facts_problem("drawings/", f"图纸快照缺 drawing_id 或 scope.req_refs：{block!r} 的影响面不可核"))
            continue
        for req in sorted(targets & {item for item in refs if isinstance(item, str)}):
            drawing_for_req.setdefault(req, []).append(drawing_id)
    drawings = sorted({item for values in drawing_for_req.values() for item in values})
    plan = verified_inputs.get("plan") or {}
    if not plan:
        problems.append(facts_problem("docs/plan.milestones.json", "计划读不了：里程碑影响面与 ARCH pin 算不出"))
    else:
        problems.extend(facts_problem("docs/plan.milestones.json", f"计划缺 {key} pin（或形状坏）：下游影响面不完整，不能按无影响判") for key in ("prd", "arch") if plan_pin(plan, key) is None)
        if not isinstance(plan.get("milestones"), list):
            problems.append(facts_problem("docs/plan.milestones.json", "计划缺 milestones 数组：里程碑影响面不可核"))
    mapping = plan.get("requirement_milestone")
    if plan and not isinstance(mapping, Mapping):
        problems.append(facts_problem("docs/plan.milestones.json", "计划缺 requirement_milestone 对象：里程碑影响面算不出"))
        mapping = {}
    milestone_rows = sorted({value for req in targets for value in [mapping.get(req) if isinstance(mapping, Mapping) else None] if isinstance(value, str)})
    components: list[str] = []
    block = verified_inputs.get("arch")
    for component in (block or {}).get("components") or []:
        if not isinstance(component, Mapping):
            continue
        refs = component.get("req_refs")
        if isinstance(refs, list) and targets & {item for item in refs if isinstance(item, str)} and isinstance(identifier := component.get("id"), str):
            components.append(identifier)
    impact = {"milestones": milestone_rows, "drawings": drawings, "implemented_code": bool(drawings) and level == "已完工", "drawing_for_req": {req: sorted(set(ids)) for req, ids in sorted(drawing_for_req.items())}, "problems": problems}
    if isinstance(block, Mapping):
        impact["arch"] = sorted(set(components))
    return impact


# --------------------------------------------------------------------------- #
# ARCH：四类遗漏候选
# --------------------------------------------------------------------------- #


def _entry_module(invoke: Any) -> str | None:
    """入口 ``invoke`` 里的 ``codist.<module>`` 模块名；不是这种命令返回 ``None``。"""
    if not isinstance(invoke, str):
        return None
    tokens = invoke.split()
    if len(tokens) < 3 or tokens[0] != "{python}" or tokens[1] != "-m" or not tokens[2].startswith("codist."):
        return None
    return tokens[2].rsplit(".", 1)[-1]


def _produced(block: Mapping[str, Any], module: str) -> bool:
    """图纸里是否有任务声明生产 ``src/codist/<module>.py``（入口生产者）。"""
    target = f"src/codist/{module}.py"
    for task in block.get("tasks") or []:
        if not isinstance(task, Mapping):
            continue
        declarations = task.get("declarations")
        created = declarations.get("created") if isinstance(declarations, Mapping) else None
        for item in list(created or []) + list(task.get("deliverables") or []):
            path = item.get("path", item.get("name")) if isinstance(item, Mapping) else None
            if isinstance(path, str) and path.replace("\\", "/") == target:
                return True
    return False


def arch_omission_candidates(prd_block: Any, arch_block: Any, drawings: Sequence[Any] = ()) -> list[dict[str, Any]]:
    """ARCH 的四类遗漏候选：REQ 无组件 / 组件无层 / 技术项缺决定 / 入口无生产者。"""
    candidates: list[dict[str, Any]] = []
    prd_block = prd_block if isinstance(prd_block, Mapping) else {}
    arch_block = arch_block if isinstance(arch_block, Mapping) else {}
    req_ids = sorted({item.get("req_id") for item in prd_block.get("requirements") or [] if isinstance(item, Mapping) and isinstance(item.get("req_id"), str)})
    components = [item for item in arch_block.get("components") or [] if isinstance(item, Mapping)]
    covered = {req for c in components for req in (c.get("req_refs") or []) if isinstance(req, str)}
    candidates.extend({"kind": "req_without_component", "subject": req, "detail": f"{req} 没有被任何 ARCH 组件承载"} for req in req_ids if req not in covered)
    served = {m.get("component") for m in arch_block.get("modules") or [] if isinstance(m, Mapping)}
    candidates.extend({"kind": "component_without_layer", "subject": identifier, "detail": f"组件 {identifier} 没有任何模块落层（无层归属）"} for component in components if isinstance(identifier := component.get("id"), str) and identifier not in served)
    for item in arch_block.get("technology") or []:
        if not isinstance(item, Mapping) or item.get("na") is True:
            continue
        point, decision = item.get("point"), item.get("decision")
        if isinstance(point, str) and (not isinstance(decision, str) or not decision.strip()):
            candidates.append({"kind": "tech_without_decision", "subject": point, "detail": f"技术项 {point} 既没有 decision 也没有 na:true"})
    for block in drawings or ():
        if not isinstance(block, Mapping):
            continue
        drawing_id, architecture = block.get("drawing_id"), block.get("architecture")
        entrypoints = architecture.get("entrypoints") if isinstance(architecture, Mapping) else None
        for entry in entrypoints or []:
            if not isinstance(entry, Mapping) or entry.get("kind") not in (None, "cli"):
                continue
            module = _entry_module(entry.get("invoke"))
            if module is None or _produced(block, module):
                continue
            identifier = entry.get("id") if isinstance(entry.get("id"), str) else "?"
            candidates.append({"kind": "entrypoint_without_producer", "subject": f"{identifier}@{drawing_id}", "detail": f"入口 {identifier} 的模块 codist.{module} 没有任务生产"})
    return sorted(candidates, key=lambda item: (item["kind"], item["subject"]))


# --------------------------------------------------------------------------- #
# 里程碑：to_state 可证性
# --------------------------------------------------------------------------- #


def _unprovable(detail: str, milestone: Any) -> dict[str, Any]:
    gap = {"gap": True, "detail": detail}
    return {"provable": False, "milestone": milestone, "problems": [], "gaps": [gap], "blocking": [gap]}


def unprovable(problems: Sequence[Mapping[str, Any]], milestone: str | None) -> dict[str, Any]:
    items = [dict(item) for item in problems if isinstance(item, Mapping)]
    gaps = [{"gap": True, "detail": str(item.get("message", ""))} for item in items]
    return {"provable": False, "milestone": milestone, "gaps": gaps, "blocking": gaps, "problems": items}


def milestone_to_state(plan: Mapping[str, Any], prd: Any, drawings: Sequence[Any], milestone: str | None = None, deferred: Any = None) -> dict[str, Any]:
    """``to_state`` 可证性：用 :func:`codist.closure_model.l0_closure` 只读算 gap。"""
    value = milestone if isinstance(milestone, str) and milestone else plan.get("milestone")
    mapping = plan.get("requirement_milestone")
    if not isinstance(value, str) or not value:
        return _unprovable("计划里没有 milestone：to_state 无从证明", value)
    if not isinstance(mapping, Mapping):
        return _unprovable("计划缺 requirement_milestone", value)
    try:
        gaps = closure_model.l0_closure({"milestone": value, "requirement_milestone": mapping}, prd if isinstance(prd, Mapping) else {}, [item for item in drawings or () if isinstance(item, Mapping)], deferred if isinstance(deferred, Mapping) else {})
    except (ValueError, TypeError) as exc:
        return _unprovable(f"覆盖评估失败：{exc}", value)
    blocking = [item for item in gaps if item.get("gap")]
    return {"provable": not blocking, "milestone": value, "gaps": gaps, "blocking": blocking, "problems": []}


def milestone_delta_facts(candidate_block: Mapping[str, Any], baseline_block: Mapping[str, Any] | None, prd_block: Mapping[str, Any] | None, baseline_prd_block: Mapping[str, Any] | None, drawings: Sequence[Mapping[str, Any]], findings: list[dict[str, str]]) -> dict[str, Any]:
    """里程碑 delta 的 ``to_state`` 与受影响下游图纸（输入全部已验）。"""
    cand_plan = plan_projection(dict(candidate_block))
    cand_s, base_s = _milestone_signature(cand_plan), (_milestone_signature(baseline_block) if isinstance(baseline_block, Mapping) else {})
    rmap = cand_plan.get("requirement_milestone") or {}
    old_rm = (baseline_block.get("requirement_milestone") or {}) if isinstance(baseline_block, Mapping) else {}
    prd_chg = {req for req in rmap if prd_block is not None and baseline_prd_block is not None and slice_digest.req_slice_digest(prd_block, [req]) != slice_digest.req_slice_digest(baseline_prd_block, [req])}
    removed = set(base_s) - set(cand_s)
    changed = sorted({mid for mid, sig in cand_s.items() if base_s.get(mid) != sig} | {rmap[req] for req in prd_chg if req in rmap})
    target_mids = changed if (changed or removed) else sorted(cand_s)
    label = ",".join(target_mids) if target_mids else None
    norm_d = [{**d, "scope": drawing_registry._scope_from_tasks(d.get("tasks") or ())} if "scope" not in d else d for d in drawings]
    ts = _milestone_delta_to_state(cand_plan, cand_s, old_rm, removed, target_mids, label, prd_block, rmap, norm_d)
    findings.extend(ts["problems"])
    affected = set(target_mids) | removed
    while added := {m["id"] for m in (cand_plan.get("milestones") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"] not in affected and bool(set(m.get("after") or ()) & affected)}:
        affected |= added
    aff_reqs = {r for r, mid in rmap.items() if mid in affected}
    aff_reqs |= {r for r, mid in old_rm.items() if mid in affected}
    downstream = sorted({d["drawing_id"] for d in norm_d if isinstance(d.get("drawing_id"), str) and (d.get("milestone") in affected or bool(set((d.get("scope") or {}).get("req_refs") or ()) & aff_reqs))})
    return {"to_state": ts, "downstream_drawings": downstream}


def _milestone_signature(plan: Mapping[str, Any]) -> dict[str, tuple[Any, ...]]:
    mapping = plan.get("requirement_milestone") or {}
    out: dict[str, tuple[Any, ...]] = {}
    for item in plan.get("milestones") or ():
        if not isinstance(item, Mapping) or not isinstance(item.get("id"), str):
            continue
        out[item["id"]] = (item.get("scope", item.get("title", "")), tuple(item.get("after") or ()), item.get("from_state", ""), item.get("to_state", ""), tuple(sorted(r for r, mid in mapping.items() if mid == item["id"])))
    return out


def _milestone_delta_to_state(cand_plan: Mapping[str, Any], cand_s: Mapping[str, Any], old_rm: Mapping[str, str], removed: set[str], target_mids: Sequence[str], label: str | None, prd_block: Mapping[str, Any] | None, rmap: Mapping[str, Any], norm_d: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    if not cand_s:
        return unprovable([facts_problem("/milestones", "里程碑计划为空：至少需要一个里程碑")], label)
    if prd_block is None:
        return unprovable([facts_problem("prd/", "已注册 PRD 读不到：里程碑 to_state 无从证明")], label)
    prd_reqs = {r["req_id"] for r in (prd_block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)}
    raw_ms = [m for m in (cand_plan.get("milestones") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str)]
    extra: list[dict[str, Any]] = []
    if removed:
        removed_reqs = {req for req, mid in old_rm.items() if mid in removed}
        orphaned_reqs = (removed_reqs & prd_reqs) - rmap.keys()
        extra.extend({"gap": True, "detail": f"已删里程碑的 {req} 仍在候选 PRD 中且未重新归属里程碑"} for req in sorted(orphaned_reqs))
    extra.extend({"gap": True, "detail": f"里程碑 {m['id']} 的 after 引用了不存在或已删除的里程碑 {dep}"} for m in raw_ms for dep in (m.get("after") or ()) if dep not in cand_s)
    if len(raw_ms) != len(cand_s):
        extra.append({"gap": True, "detail": "候选计划存在重复里程碑 id"})
    ts_rows = [milestone_to_state(cand_plan, prd_block, norm_d, mid) for mid in target_mids]
    if not target_mids and not removed:
        ts_rows = [milestone_to_state(cand_plan, prd_block, norm_d)]
    return {"provable": all(r["provable"] for r in ts_rows) and not extra, "milestone": label, "gaps": [g for r in ts_rows for g in r["gaps"]] + extra, "blocking": [b for r in ts_rows for b in r["blocking"]] + extra, "problems": [p for r in ts_rows for p in r["problems"]]}


# --------------------------------------------------------------------------- #
# scope / pins 与历史截点的跨图 pin
# --------------------------------------------------------------------------- #

REQUIRED_PIN_KINDS = {"prd": (), "arch": ("prd",), "drawing": ("prd", "arch"), "milestones": ("prd",)}

def missing_pin_kinds(kind: str, pins: Sequence[Mapping[str, Any]]) -> tuple[str, ...]:
    present = {pin.get("kind") for pin in pins if isinstance(pin, Mapping)}
    return tuple(req for req in REQUIRED_PIN_KINDS[kind] if req not in present)

def _arch_scope_reqs(block: Mapping[str, Any]) -> set[str]:
    return {r for c in (block.get("components") if isinstance(block.get("components"), list) else ()) if isinstance(c, Mapping) for r in (c.get("req_refs") if isinstance(c.get("req_refs"), list) else ()) if isinstance(r, str)}


def _valid_prd_pin(pin: Any) -> bool:
    if not isinstance(pin, Mapping) or set(pin) != {"id", "rev", "hash"}:
        return False
    rev = pin.get("rev")
    return isinstance(pin.get("id"), str) and isinstance(pin.get("hash"), str) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 1


def doc_scope(kind: str, block: Mapping[str, Any], prev_block: Mapping[str, Any] | None, cross_pins: Sequence[Mapping[str, Any]] | None, cross_ok: bool, prd_block: Mapping[str, Any] | None, findings: list[dict[str, str]]) -> tuple[dict[str, list[str]], list[dict[str, Any]]]:
    """从已验机器块派生 scope 与必需上游 pin；跨图 pin 由外层先按已验注册事实解析。"""
    if kind == "prd":
        return {"anchors": [], "req_refs": sorted({r["req_id"] for r in (block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)}), "ac_refs": sorted({a["ac_id"] for a in (block.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}), "tasks": []}, []
    if kind == "milestones":
        return milestone_review_scope(block), milestone_upstream_pins(block)
    if kind == "arch":
        pins: list[dict[str, Any]] = []
        pinned = block.get("prd")
        if isinstance(pinned, Mapping):
            pins.append({"kind": "prd", "id": pinned.get("id"), "rev": pinned.get("rev"), "hash": pinned.get("hash")})
        refs = _arch_scope_reqs(block) ^ (_arch_scope_reqs(prev_block) if isinstance(prev_block, Mapping) else set())
        structure_changed = isinstance(prev_block, Mapping) and any(canonical_bytes(block.get(f)) != canonical_bytes(prev_block.get(f)) for f in ("layers", "modules"))
        requirements = (prd_block or {}).get("requirements") if isinstance(prd_block, Mapping) else None
        if structure_changed and any(isinstance(r, Mapping) and r.get("req_id") == "REQ-94" for r in requirements or ()):
            refs.add("REQ-94")
        return {"anchors": [], "req_refs": sorted(refs), "ac_refs": [], "tasks": []}, pins
    tasks = [t for t in (block.get("tasks") or ()) if isinstance(t, Mapping)]
    top_prd = block.get("prd")
    if isinstance(top_prd, Mapping):
        findings.extend(review_schema.finding("E_REVIEW_RECORD_STALE", f"/tasks/{pos}/traces/prd", "任务 traces.prd 类型非法或与顶层 prd 不一致") for pos, t in enumerate(tasks) if not (_valid_prd_pin(tprd := (t.get("traces", {}).get("prd") if isinstance(t.get("traces"), Mapping) else None)) and _valid_prd_pin(top_prd) and dict(tprd) == dict(top_prd)))
    scope = {"anchors": [], "tasks": sorted({t["task_id"] for t in tasks if isinstance(t.get("task_id"), str)}), "req_refs": sorted({r for t in tasks if isinstance(t.get("traces"), Mapping) for r in (t["traces"].get("req_refs") or ()) if isinstance(r, str)}), "ac_refs": sorted({a for t in tasks if isinstance(t.get("traces"), Mapping) for a in (t["traces"].get("ac_refs") or ()) if isinstance(a, str)})}
    pins = []
    if isinstance(top_prd, Mapping):
        pins.append({"kind": "prd", "id": top_prd.get("id"), "rev": top_prd.get("rev"), "hash": top_prd.get("hash")})
    architecture = block.get("architecture")
    arch = architecture.get("arch") if isinstance(architecture, Mapping) else None
    if isinstance(arch, Mapping):
        pins.append({"kind": "arch", "id": arch.get("arch_id", arch.get("id")), "rev": arch.get("revision", arch.get("rev")), "hash": arch.get("hash")})
    if not cross_ok:
        findings.append(review_schema.finding("E_FIELD_MISSING", "/input/pins", "图纸跨图依赖字段缺失、形状非法或目标版本冲突：必需上游 pin 不可核"))
    else:
        pins.extend(dict(pin) for pin in cross_pins or ())
    return scope, pins


def historical_cross_pins(events: Sequence[Mapping[str, Any]], registered_versions: Mapping[tuple[str, str], Mapping[int, str]], aid: str, rev: int, targets: Sequence[tuple[str, int | None]]) -> list[dict[str, Any]] | None:
    """历史截点的跨图 pin：选版依据是已验 ``drawing.validated``，哈希来自已验注册事实。"""
    if not any(er is None for _, er in targets):
        return []
    seen_rev: dict[str, int] = {}
    found = False
    for event in events:
        payload = event.get("payload")
        if event.get("type") != "drawing.validated" or not isinstance(payload, Mapping):
            continue
        did, drev = payload.get("drawing_id"), payload.get("revision")
        if not isinstance(did, str) or not isinstance(drev, int) or isinstance(drev, bool):
            continue
        if (did, drev) == (aid, rev):
            found = True
            break
        seen_rev[did] = max(seen_rev.get(did, 0), drev)
    if not found:
        return None
    pins: list[dict[str, Any]] = []
    for tid, explicit_rev in targets:
        trev = explicit_rev if explicit_rev is not None else seen_rev.get(tid)
        hashes = registered_versions.get(("drawing", tid)) or {}
        if trev is None or trev not in hashes:
            return None
        pins.append({"kind": "drawing", "id": tid, "rev": trev, "hash": hashes[trev]})
    return pins
