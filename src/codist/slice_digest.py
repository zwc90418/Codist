"""上游 pin 切片摘要、写死订阅集与唯一 PRD diff 实现（M7B T2 / REQ-154）。

纯领域层（``domain``）：零 I/O、零时钟、全集合显式排序（R22）。
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from . import arch_schema, drawing_schema, prd_schema
from .canonical import canonical_bytes, content_hash, prd_hash
from .declarations import schema_version

KINDS = frozenset({"prd", "arch", "milestones", "drawing"})
PLAN_ID = "PLAN"
_HEX64, _PARENS = re.compile(r"[0-9a-f]{64}\Z"), re.compile(r"（[^）]*）|\([^)]*\)")
_CLAUSE_SPLIT, _GROUP_SPLIT = re.compile(r"[;；。\n]+"), re.compile(r"[,，、+]+|\s+\band\b\s+|[与和]")
_TAIL_CUT = re.compile(r"(?:[,，\s]*(?:(?<![a-z0-9_.-])(?:do\s+not|don't|cannot|can't|not|no|without|instead\s+of|rather\s+than|over|vs\.?|versus|replacing|avoiding|except|excluding|never|for|to|with|because|since|due\s+to|in\s+order\s+to|so\s+that|when|where|which|that|by|as)(?![a-z0-9_.-])|不用|不引入|不采用|不使用|禁止|而非|而不是|替代|取代|避免|排除|弃用|用于|以便|为了|因为|由于|以实现|以保证|以支持|用来)|[:：]\s+|\s+-\s+|[—–]).*")
_NEG_POST = re.compile(r"\b(?:rejected|banned|forbidden|deprecated|avoided|excluded)\b|被否|已否决|禁用|废弃")
_LEAD_VERB, _TECH_TOK, _TECH_VER = re.compile(r"^(?:only|prefer|preferring|use|using|adopt|choose|chosen|select|selected|via)\s+"), re.compile(r"[a-z][a-z0-9_.-]*"), re.compile(r"[a-z][a-z0-9_.-]*(?:\s+[0-9][0-9a-z.-]*)?\Z")
_ORIGINS, _MOD_STATUS, _LAYER_ROLES = frozenset({"user", "inferred"}), frozenset({"existing", "planned"}), frozenset({"domain", "service", "io", "delivery", "other"})
_GLOSS_STR, _BB_STR = ("term", "definition", "writer", "when", "fields", "empty_state"), ("need", "license", "maintenance", "exit_cost", "rejected_reason")
_EP_KEYS = ("id", "kind", "invoke", "ref", "created_by", "resolution_by", "auth", "limits", "e2e")
_TASK_KEYS = ("task_id", "kind", "traces", "expected", "done_when", "deliverables", "produces", "declarations")
_DRAWING_PROJECTION = "codist/drawing-json@1"

@dataclass(frozen=True, slots=True)
class PinVerdict:
    kind: str; equivalent: bool; reason: str
    pinned_digest: str | None = None; latest_digest: str | None = None; changed: tuple[str, ...] = ()

def _is_str(v: Any) -> bool: return isinstance(v, str) and bool(v.strip())
def _is_rev(v: Any) -> bool: return isinstance(v, int) and not isinstance(v, bool) and v >= 1
def _is_hex64(v: Any) -> bool: return isinstance(v, str) and _HEX64.fullmatch(v) is not None
def _in_enum(value: Any, allowed: frozenset[str]) -> bool: return isinstance(value, str) and value in allowed
def _str_list(v: Any, *, nonempty: bool = False) -> bool: return isinstance(v, list) and (not nonempty or bool(v)) and all(_is_str(x) for x in v)
def _keyed(items: Any, key: str) -> dict[str, dict[str, Any]]: return {i[key]: i for i in (items if isinstance(items, list) else ()) if isinstance(i, dict) and isinstance(i.get(key), str)}
def _glossary_terms(value: Any) -> dict[str, str]: return {i["term"]: canonical_bytes(i).decode("utf-8") for i in (value if isinstance(value, list) else ()) if isinstance(i, dict) and isinstance(i.get("term"), str)}
def _mentions_term(req: Mapping[str, Any] | None, term: str) -> bool: return isinstance(req, Mapping) and isinstance(req.get("statement"), str) and term in req["statement"]

def _str_set(value: Any) -> tuple[set[str] | None, bool]:
    if value is None: return set(), True
    return ({i.strip() for i in value}, True) if isinstance(value, (list, tuple, set, frozenset)) and all(_is_str(i) for i in value) else (None, False)

def _sub_set(sub: Mapping[str, Any], key: str) -> tuple[set[str] | None, bool]: return (set(), True) if key not in sub else ((None, False) if sub[key] is None else _str_set(sub[key]))

def _out_of_scope_items(value: Any) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in value if isinstance(value, list) else ():
        enc = canonical_bytes(item).decode("utf-8")
        out[item["item"].strip() if isinstance(item, dict) and _is_str(item.get("item")) else enc] = enc
    return out

def _changed_keys(old: dict[str, Any], new: dict[str, Any]) -> dict[str, list[str]]:
    """REQ-66 七类影响的逐类明细；``out_of_scope`` 与未引用术语只计自身条目。"""
    old_r, new_r = _keyed(old.get("requirements"), "req_id"), _keyed(new.get("requirements"), "req_id")
    common, old_a, new_a = set(old_r) & set(new_r), _keyed(old.get("acceptance"), "ac_id"), _keyed(new.get("acceptance"), "ac_id")
    rdiff = lambda f: {r for r in common if canonical_bytes(old_r[r].get(f)) != canonical_bytes(new_r[r].get(f))}
    cats: dict[str, set[str]] = {
        "statement": (set(old_r) ^ set(new_r)) | rdiff("statement"), "acceptance": rdiff("acceptance"),
        "source_refs": rdiff("source_refs"), "criterion": set(old_a) ^ set(new_a),
        "verify": set(), "glossary": set(), "out_of_scope": set(),
    }
    for ref in set(old_a) & set(new_a):
        for f in ("criterion", "verify"):
            if canonical_bytes(old_a[ref].get(f)) != canonical_bytes(new_a[ref].get(f)): cats[f].add(ref)
    old_t, new_t, all_r = _glossary_terms(old.get("glossary")), _glossary_terms(new.get("glossary")), set(old_r) | set(new_r)
    for term in sorted(set(old_t) | set(new_t)):
        if old_t.get(term) != new_t.get(term):
            hit = {r for r in all_r if _mentions_term(old_r.get(r), term) or _mentions_term(new_r.get(r), term)}
            cats["glossary"].update(hit if hit else {f"glossary:{term}"})
    old_o, new_o = _out_of_scope_items(old.get("out_of_scope")), _out_of_scope_items(new.get("out_of_scope"))
    changed_o = {k for k in set(old_o) | set(new_o) if old_o.get(k) != new_o.get(k)}
    if changed_o: cats["out_of_scope"] = {f"out_of_scope:{k}" for k in changed_o}
    elif canonical_bytes(old.get("out_of_scope")) != canonical_bytes(new.get("out_of_scope")): cats["out_of_scope"] = {"out_of_scope:*"}
    return {name: sorted(refs) for name, refs in cats.items()}

def impact_report(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(old, dict) or not isinstance(new, dict): raise TypeError("impact_report 只接受 PRD 机器块（dict）")
    cats = _changed_keys(old, new)
    all_r = set(_keyed(old.get("requirements"), "req_id")) | set(_keyed(new.get("requirements"), "req_id"))
    return {
        "categories": cats,
        "req_refs": sorted({r for n in ("statement", "acceptance", "source_refs", "glossary", "out_of_scope") for r in cats[n] if r in all_r}),
        "ac_refs": sorted({a for n in ("criterion", "verify") for a in cats[n]}),
    }

def changed_refs(old: dict[str, Any], new: dict[str, Any]) -> dict[str, list[str]]:
    rep = impact_report(old, new)
    return {"req_refs": rep["req_refs"], "ac_refs": rep["ac_refs"]}

def _drawing_scope_refs(block: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    if isinstance(scope := block.get("scope"), Mapping):
        return sorted({r for r in (scope.get("req_refs") or ()) if _is_str(r)}), sorted({a for a in (scope.get("ac_refs") or ()) if _is_str(a)})
    reqs, acs = set(), set()
    for task in block.get("tasks") or ():
        if isinstance(task, Mapping) and isinstance(traces := task.get("traces"), Mapping):
            reqs.update(r for r in (traces.get("req_refs") or ()) if _is_str(r))
            acs.update(a for a in (traces.get("ac_refs") or ()) if _is_str(a))
    return sorted(reqs), sorted(acs)

def drawing_prd_subscription(block: Mapping[str, Any]) -> dict[str, Any]:
    reqs, acs = _drawing_scope_refs(block)
    return {"req_refs": reqs, "ac_refs": acs}

def drawing_arch_subscription(block: Mapping[str, Any]) -> dict[str, Any]:
    if block.get("schema") == _DRAWING_PROJECTION: return {"modules": None, "req_refs": None, "adrs": None, "tech": None}
    arch = block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {}
    modules = sorted({m["id"] for m in (arch.get("modules") or ()) if isinstance(m, Mapping) and _is_str(m.get("id"))})
    adrs = sorted({a["id"] for a in (arch.get("adr") or ()) if isinstance(a, Mapping) and _is_str(a.get("id"))})
    tech = {t.strip() for t in (block.get("tech") or ()) if _is_str(t)} | {
        t.strip() for task in (block.get("tasks") or ()) if isinstance(task, Mapping) for t in (task.get("tech") or ()) if _is_str(t)
    }
    return {"modules": modules, "req_refs": _drawing_scope_refs(block)[0], "adrs": adrs, "tech": sorted(tech)}

def drawing_ref_subscription(block: Mapping[str, Any], target_id: str) -> dict[str, Any]:
    if block.get("drawing_id") == target_id: return {"self_review": True}
    arch = block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {}
    eps = {ep["ref"]["entrypoint"].strip() for ep in (arch.get("entrypoints") or ())
           if isinstance(ep, Mapping) and isinstance(ep.get("ref"), Mapping)
           and ep["ref"].get("drawing_id") == target_id and _is_str(ep["ref"].get("entrypoint"))}
    tasks = {parsed[1] for task in (block.get("tasks") or ()) if isinstance(task, Mapping)
             for dep in (task.get("depends_on") or ()) if (parsed := drawing_schema.dependency_ref(dep)) and parsed[0] == target_id}
    return {"entrypoints": sorted(eps), "tasks": sorted(tasks)}

def _drawing_entry_version(block: Any) -> int | None:
    """投影不保留原图版本；按 @5 起兼容历史入口（包括单跳字符串）的结构验行。"""
    if not isinstance(block, Mapping) or not _is_str(block.get("drawing_id")) or not isinstance(block.get("architecture"), Mapping) or not isinstance(block.get("tasks"), list): return None
    return 5 if (schema := block.get("schema")) == _DRAWING_PROJECTION else schema_version(schema)

def _entrypoint_ok(entry: Any, version: int) -> bool:
    findings: list[dict[str, str]] = []
    drawing_schema._check_items([entry], "/architecture/entrypoints", "entrypoints", findings, version)
    if findings or not all(_is_str(entry.get(key)) for key in ("id", "kind", "auth")): return False
    if (ref := entry.get("ref")) is None: return _is_str(entry["created_by"]) and _is_str(entry["invoke"])
    return ("created_by" not in entry and "invoke" not in entry and _is_rev(ref["revision"])
            and re.fullmatch(drawing_schema.DRAWING_ID_PATTERN, ref["drawing_id"]) is not None
            and re.fullmatch(drawing_schema.ENTRYPOINT_ID_PATTERN, ref["entrypoint"]) is not None)

def drawing_cross_refs(block: Mapping[str, Any]) -> tuple[list[tuple[str, int | None]], bool]:
    """从图纸 ``ref`` 与跨图 ``depends_on`` 提取必需上游图纸及显式版本；缺依赖字段、坏形状或冲突返回 False。"""
    if (version := _drawing_entry_version(block)) is None or not isinstance(eps := block["architecture"].get("entrypoints"), list): return [], False
    self_id, revs = block["drawing_id"], {}
    for ep in eps:
        if not _entrypoint_ok(ep, version): return [], False
        if (ref := ep.get("ref")) is not None and (tid := ref["drawing_id"]) != self_id:
            if revs.setdefault(tid, ref["revision"]) != ref["revision"]: return [], False
    for task in block["tasks"]:
        if not isinstance(task, Mapping) or not isinstance(deps := task.get("depends_on"), list): return [], False
        for dep in deps:
            if (parsed := drawing_schema.dependency_ref(dep)) is None: return [], False
            if (tid := parsed[0]) is not None and tid != self_id: revs.setdefault(tid, None)
    return sorted(revs.items()), True

def arch_prd_subscription(block: Mapping[str, Any]) -> dict[str, Any]:
    return {"req_refs": sorted({r for c in (block.get("components") or ()) if isinstance(c, Mapping) for r in (c.get("req_refs") or ()) if _is_str(r)}), "ac_refs": []}

def consumer_subscription(
    consumer_kind: Any, consumer_block: Any, pin_kind: str, pin_id: str | None = None, *, pin_only: bool = False
) -> dict[str, Any]:
    """按写死来源派生消费方订阅集（绝不使用评审报告 ``coverage``）。"""
    if pin_only: return {"pin_only": True}
    if consumer_kind in ("prd", "milestones"): return {"full": True}
    if not isinstance(consumer_block, Mapping): return {}
    if consumer_kind == "drawing":
        if pin_kind == "prd": return drawing_prd_subscription(consumer_block)
        if pin_kind == "arch": return drawing_arch_subscription(consumer_block)
        if pin_kind == "drawing" and _is_str(pin_id): return drawing_ref_subscription(consumer_block, pin_id)
    return arch_prd_subscription(consumer_block) if consumer_kind == "arch" and pin_kind == "prd" else {}

def latest_milestone_event(events: Iterable[Any]) -> dict[str, Any] | None:
    """从账本事件派生最新 ``milestones.confirmed``；残缺/冲突较新版不得回退旧版。"""
    by_rev: dict[int, set[str | None]] = {}
    corrupt = False
    for ev in events or ():
        if not isinstance(ev, Mapping) or ev.get("type") != "milestones.confirmed": continue
        obj, payload = ev.get("object"), ev.get("payload")
        if not isinstance(obj, Mapping) or obj.get("kind") != "milestone" or obj.get("id") != PLAN_ID or not _is_rev(obj.get("rev")):
            corrupt = True
            continue
        digest = payload.get("plan_digest") if isinstance(payload, Mapping) and _is_hex64(payload.get("plan_digest")) else None
        by_rev.setdefault(obj["rev"], set()).add(digest)
    if corrupt: return {"id": PLAN_ID, "revision": None, "plan_digest": None}
    if not by_rev: return None
    latest = max(by_rev)
    digests = by_rev[latest]
    return {"id": PLAN_ID, "revision": latest, "plan_digest": next(iter(digests)) if len(digests) == 1 else None}

def _valid_prd(b: Any) -> bool: return isinstance(b, Mapping) and b.get("schema") in ("codist/prd@1", prd_schema.SCHEMA) and isinstance(b.get("requirements"), list) and isinstance(b.get("acceptance"), list)
def _valid_arch(b: Any) -> bool:
    return (isinstance(b, Mapping) and ((schema := b.get("schema")) == arch_schema.SCHEMA or _in_enum(schema, arch_schema.LEGACY_SCHEMAS))
            and isinstance(b.get("modules"), list) and isinstance(b.get("components"), list) and isinstance(b.get("layers"), list) and isinstance(b.get("adrs"), list)
            and (schema not in arch_schema.DECLARED_SCHEMAS or (isinstance(b.get("technology"), list) and isinstance(b.get("build_buy"), list)))
            and (schema != arch_schema.SCHEMA or isinstance(b.get("target_state"), list)))

def _prd_slice(block: Mapping[str, Any], req_refs: set[str], ac_refs: set[str]) -> dict[str, Any] | None:
    reqs_by_id, acs_by_id = _keyed(block.get("requirements"), "req_id"), _keyed(block.get("acceptance"), "ac_id")
    v2 = block["schema"] == prd_schema.SCHEMA
    eff_acs, sub_reqs, sub_acs, glossary = set(ac_refs), {}, {}, {}
    for rid in sorted(req_refs):
        req = reqs_by_id.get(rid)
        if not isinstance(req, Mapping) or not _is_str(req.get("statement")) or not _str_list(req.get("acceptance"), nonempty=v2) or not _str_list(req.get("source_refs"), nonempty=v2) or (v2 and not _in_enum(req.get("origin"), _ORIGINS)): return None
        sub_reqs[rid] = req
        eff_acs.update(a.strip() for a in req["acceptance"])
    for aid in sorted(eff_acs):
        ac = acs_by_id.get(aid)
        v = ac.get("verify") if isinstance(ac, Mapping) else None
        if not isinstance(ac, Mapping) or not _is_str(ac.get("criterion")) or not ((isinstance(v, Mapping) and bool(v)) if v2 else ((isinstance(v, Mapping) and bool(v)) or _is_str(v))): return None
        sub_acs[aid] = ac
    raw_g = block.get("glossary")
    if raw_g is not None and not isinstance(raw_g, list): return None
    for item in raw_g or ():
        if isinstance(item, Mapping) and _is_str(item.get("term")) and any(_mentions_term(sub_reqs.get(r), item["term"]) for r in sub_reqs):
            if not (all(_is_str(item.get(k)) for k in _GLOSS_STR) and _str_list(item.get("source_refs"), nonempty=True) if v2 else _is_str(item.get("definition"))): return None
            glossary[item["term"]] = item
    return {"schema": block["schema"], "requirements": sub_reqs, "acceptance": sub_acs, "glossary": [glossary[t] for t in sorted(glossary)]}

def _chosen_names(text: str) -> set[str]:
    names: set[str] = set()
    for clause in _CLAUSE_SPLIT.split(_PARENS.sub(" ", text.strip().lower())):
        if not (pos := _TAIL_CUT.sub("", clause.strip()).strip()): continue
        chosen_groups = (group for group in _GROUP_SPLIT.split(pos) if not _NEG_POST.search(group))
        for part in (part for group in chosen_groups for part in group.split("/")):
            if not (part := _LEAD_VERB.sub("", part.strip()).strip()): continue
            if m := _TECH_TOK.search(part):
                names.add(m.group(0))
                if _TECH_VER.fullmatch(part): names.add(part)
            else: names.add(part)
    return names

_ADR_NUM = re.compile(r"ADR-([0-9]+)\Z")
def _norm_adr(aid: str) -> str: return f"ADR-{m.group(1).lstrip('0') or '0'}" if (m := _ADR_NUM.fullmatch(aid)) else aid
def _resolve_adrs(adrs: set[str], by_id: Mapping[str, Mapping[str, Any]]) -> set[str] | None:
    by_norm: dict[str, list[str]] = {}
    for k in by_id: by_norm.setdefault(_norm_adr(k), []).append(k)
    resolved: set[str] = set()
    for aid in adrs:
        if aid in by_id: resolved.add(aid)
        elif len(hits := by_norm.get(_norm_adr(aid), ())) == 1: resolved.add(hits[0])
        else: return None
    return resolved

def _arch_slice(block: Mapping[str, Any], mods: set[str], reqs: set[str], adrs: set[str], tech: set[str]) -> dict[str, Any] | None:
    mods_by_id, comps_by_id, adrs_by_id = _keyed(block.get("modules"), "id"), _keyed(block.get("components"), "id"), _keyed(block.get("adrs"), "id")
    v3, v4, raw_layers = block["schema"] in arch_schema.DECLARED_SCHEMAS, block["schema"] == arch_schema.SCHEMA, block.get("layers") or ()
    if not raw_layers or not all(isinstance(i, Mapping) and _is_str(i.get("id")) and (not v3 or (_in_enum(i.get("role"), _LAYER_ROLES) and _is_str(i.get("definition")) and _str_list(i.get("depends_on")) and _str_list(i.get("rejects"), nonempty=True))) for i in raw_layers): return None
    layer_ids = {i["id"] for i in raw_layers}
    if (resolved_adrs := _resolve_adrs(adrs, adrs_by_id)) is None or any(not _is_str(adrs_by_id[aid].get("decision")) or not _is_str(adrs_by_id[aid].get("gap")) for aid in resolved_adrs): return None
    sub_mods, owned, sub_comps = {}, set(), {}
    for mid in sorted(mods):
        mod = mods_by_id.get(mid)
        if not isinstance(mod, Mapping) or not _is_str(mod.get("layer")) or mod["layer"] not in layer_ids or not _is_str(mod.get("component")) or (v4 and not _in_enum(mod.get("status"), _MOD_STATUS)): return None
        sub_mods[mid] = mod; owned.add(mod["component"].strip())
    for cid in sorted(owned):
        comp = comps_by_id.get(cid)
        if not isinstance(comp, Mapping) or (v4 and not (_str_list(comp.get("req_refs"), nonempty=True) and _str_list(comp.get("rejects"), nonempty=True))) or (not v4 and comp.get("req_refs") is not None and not _str_list(comp.get("req_refs"))): return None
        row = {k: v for k, v in comp.items() if k != "req_refs"}
        if reqs: row["req_refs"] = sorted(r for r in (comp.get("req_refs") or ()) if isinstance(r, str) and r in reqs)
        sub_comps[cid] = row
    layers = sorted(raw_layers, key=lambda i: str(i.get("id", "")))
    rel_adrs = sorted((a for a in (block.get("adrs") or ()) if isinstance(a, Mapping) and (a.get("id") in resolved_adrs or bool(set(a.get("modules") or ()) & mods) or bool(set(a.get("components") or ()) & owned) or bool(set(a.get("req_refs") or ()) & reqs))), key=lambda i: str(i.get("id", "")))
    if any(not (_is_str(a.get("id")) and _is_str(a.get("gap")) and _is_str(a.get("decision"))) for a in rel_adrs): return None
    rel_ts = sorted((r for r in (block.get("target_state") or ()) if isinstance(r, Mapping) and (bool(set(r.get("modules") or ()) & mods) or bool(set(r.get("req_refs") or ()) & reqs))), key=lambda i: (str(i.get("id", "")), canonical_bytes(i)))
    if v4 and any(not (_is_str(r.get("id")) and _is_str(r.get("statement")) and _str_list(r.get("modules"), nonempty=True) and _str_list(r.get("req_refs"), nonempty=True)) for r in rel_ts): return None
    raw_tech, raw_bb = block.get("technology") or (), block.get("build_buy") or ()
    if v3 and (any(not isinstance(r, Mapping) for r in raw_tech) or any(not isinstance(r, Mapping) for r in raw_bb)): return None
    tech_rows, bb_rows = [r for r in raw_tech if isinstance(r, Mapping)], [r for r in raw_bb if isinstance(r, Mapping)]
    if tech:
        targets = {t.lower() for t in tech}
        tech_rows = [r for r in tech_rows if str(r.get("point", "")).strip().lower() in targets or (isinstance(r.get("decision"), str) and bool(_chosen_names(r["decision"]) & targets))]
        bb_rows = [r for r in bb_rows if bool(_chosen_names(r["chosen"]["id"] if isinstance(r.get("chosen"), Mapping) and isinstance(r["chosen"].get("id"), str) else (r["chosen"] if isinstance(r.get("chosen"), str) else "")) & targets)]
    if v3 and (any(not (_is_str(r.get("point")) and _is_str(r.get("reason")) and ((r.get("na") is True and "decision" not in r) or (r.get("na") is None and _is_str(r.get("decision"))))) for r in tech_rows) or any(not (_str_list(r.get("options"), nonempty=True) and (_is_str(r.get("chosen")) or (isinstance(r.get("chosen"), Mapping) and _is_str(r["chosen"].get("id")))) and all(_is_str(r.get(k)) for k in _BB_STR)) for r in bb_rows)): return None
    return {"schema": block["schema"], "modules": sub_mods, "components": sub_comps, "layers": layers, "adrs": rel_adrs, "target_state": rel_ts, "technology": sorted(tech_rows, key=lambda r: (str(r.get("point", "")), canonical_bytes(r))), "build_buy": sorted(bb_rows, key=lambda r: (str(r.get("need", "")), canonical_bytes(r)))}

def _reachable_wiring(wiring: list[Mapping[str, Any]], eid: str) -> list[Mapping[str, Any]]:
    frontier, seen_nodes, reached, seen_edges = {f"entrypoint:{eid}"}, {f"entrypoint:{eid}"}, [], set()
    while frontier:
        nxt: set[str] = set()
        for idx, edge in enumerate(wiring):
            if idx not in seen_edges and isinstance(edge.get("from"), str) and edge["from"] in frontier:
                seen_edges.add(idx); reached.append(edge)
                if isinstance(dst := edge.get("to"), str) and dst and dst not in seen_nodes: seen_nodes.add(dst); nxt.add(dst)
        frontier = nxt
    return sorted(reached, key=lambda w: (str(w.get("id", "")), canonical_bytes(w)))

def _drawing_slice(block: Mapping[str, Any], version: int, eps: set[str], tasks: set[str]) -> dict[str, Any] | None:
    arch = block["architecture"]
    eps_by_id, tasks_by_id, wiring, sub_eps, sub_tasks = _keyed(arch.get("entrypoints"), "id"), _keyed(block.get("tasks"), "task_id"), [w for w in (arch.get("wiring") or ()) if isinstance(w, Mapping)], {}, {}
    for eid in sorted(eps):
        if not _entrypoint_ok(ep := eps_by_id.get(eid), version): return None
        sub_eps[eid] = {"entry": {k: ep[k] for k in _EP_KEYS if k in ep}, "wiring": _reachable_wiring(wiring, eid)}
    for tid in sorted(tasks):
        if not isinstance(tk := tasks_by_id.get(tid), Mapping): return None
        sub_tasks[tid] = {k: tk[k] for k in _TASK_KEYS if k in tk}
    return {"schema": block.get("schema"), "entrypoints": sub_eps, "tasks": sub_tasks}

def req_slice_digest(prd_block: Mapping[str, Any], req_refs: Iterable[str], ac_refs: Iterable[str] = ()) -> str | None:
    (r_set, ok_r), (a_set, ok_a) = _str_set(list(req_refs)), _str_set(list(ac_refs))
    return content_hash(sl) if (sl := _prd_slice(prd_block, r_set or set(), a_set or set()) if (_valid_prd(prd_block) and ok_r and ok_a and (r_set or a_set)) else None) is not None else None

def arch_consumer_digest(arch_block: Mapping[str, Any], subscription: Mapping[str, Any]) -> str | None:
    if not _valid_arch(arch_block) or not isinstance(subscription, Mapping): return None
    (mods, ok_m), (reqs, ok_r), (adrs, ok_a), (tech, ok_t) = (_sub_set(subscription, k) for k in ("modules", "req_refs", "adrs", "tech"))
    return content_hash(sl) if (sl := _arch_slice(arch_block, mods, reqs or set(), adrs or set(), tech or set()) if (ok_m and ok_r and ok_a and ok_t and mods) else None) is not None else None

def drawing_export_digest(block: Mapping[str, Any], entrypoints: Iterable[str] = (), tasks: Iterable[str] = ()) -> str | None:
    (eps, ok_e), (tks, ok_t) = _str_set(list(entrypoints)), _str_set(list(tasks))
    return content_hash(sl) if (sl := _drawing_slice(block, version, eps or set(), tks or set()) if ((version := _drawing_entry_version(block)) is not None and ok_e and ok_t and (eps or tks)) else None) is not None else None

def _strict(kind: str, p_d: str, l_d: str, eq: bool | None = None) -> PinVerdict:
    same = (p_d == l_d) if eq is None else eq
    return PinVerdict(kind, same, "strict_equal" if same else "strict_mismatch", p_d, l_d, () if same else (kind,))

def _slice_verdict(kind: str, left: Mapping[str, Any] | None, right: Mapping[str, Any] | None) -> PinVerdict:
    if left is None or right is None: return PinVerdict(kind, False, "missing_subscribed_item")
    p_d, l_d = content_hash(left), content_hash(right)
    return PinVerdict(kind, p_d == l_d, "slice_equal" if p_d == l_d else "slice_changed", p_d, l_d, () if p_d == l_d else tuple(sorted(k for k in set(left) | set(right) if canonical_bytes(left.get(k)) != canonical_bytes(right.get(k)))))

def verify_upstream_pin(kind: Any, pinned_block: Any, latest_block: Any, subscription: Any) -> PinVerdict:
    """全仓上游 pin 等价判定唯一入口；未知 kind、残缺快照/切片、非 pin_only 空订阅一律 fail-closed。"""
    if not isinstance(kind, str) or kind not in KINDS: return PinVerdict(str(kind), False, "unknown_kind")
    if not isinstance(pinned_block, Mapping) or not isinstance(latest_block, Mapping): return PinVerdict(kind, False, "invalid_snapshot")
    if not isinstance(subscription, Mapping): return PinVerdict(kind, False, "invalid_subscription")
    full, pin_only = bool(subscription.get("full")), bool(subscription.get("pin_only"))
    if kind == "milestones":
        p_rev, p_hash = pinned_block.get("rev"), pinned_block.get("hash")
        l_rev, l_hash = latest_block.get("revision", latest_block.get("rev")), latest_block.get("plan_digest")
        if pinned_block.get("id") != PLAN_ID or latest_block.get("id") != PLAN_ID or not (_is_rev(p_rev) and _is_hex64(p_hash) and _is_rev(l_rev) and _is_hex64(l_hash)):
            return PinVerdict(kind, False, "incomplete_snapshot")
        return _strict(kind, p_hash, l_hash, p_rev == l_rev and p_hash == l_hash) if (full or pin_only) else PinVerdict(kind, False, "empty_subscription")
    if kind == "prd":
        if not (_valid_prd(pinned_block) and _valid_prd(latest_block)): return PinVerdict(kind, False, "incomplete_snapshot")
        if full or pin_only: return _strict(kind, prd_hash(dict(pinned_block)), prd_hash(dict(latest_block)))
        (reqs, ok_r), (acs, ok_a) = _sub_set(subscription, "req_refs"), _sub_set(subscription, "ac_refs")
        if not (ok_r and ok_a) or reqs is None or acs is None: return PinVerdict(kind, False, "invalid_subscription")
        return PinVerdict(kind, False, "empty_subscription") if (not reqs and not acs) else _slice_verdict(kind, _prd_slice(pinned_block, reqs, acs), _prd_slice(latest_block, reqs, acs))
    if kind == "arch":
        if not (_valid_arch(pinned_block) and _valid_arch(latest_block)): return PinVerdict(kind, False, "incomplete_snapshot")
        if full or pin_only:
            body = lambda b: content_hash({k: v for k, v in b.items() if k != "confirmation"})
            return _strict(kind, body(pinned_block), body(latest_block))
        (mods, ok_m), (reqs, ok_r), (adrs, ok_a), (tech, ok_t) = (_sub_set(subscription, k) for k in ("modules", "req_refs", "adrs", "tech"))
        if not (ok_m and ok_r and ok_a and ok_t) or mods is None: return PinVerdict(kind, False, "invalid_subscription")
        return PinVerdict(kind, False, "empty_subscription") if not mods else _slice_verdict(kind, _arch_slice(pinned_block, mods, reqs or set(), adrs or set(), tech or set()), _arch_slice(latest_block, mods, reqs or set(), adrs or set(), tech or set()))
    p_ver, l_ver = _drawing_entry_version(pinned_block), _drawing_entry_version(latest_block)
    if p_ver is None or l_ver is None: return PinVerdict(kind, False, "incomplete_snapshot")
    if full or pin_only or bool(subscription.get("self_review")):
        whole = lambda b: str(b["drawing_hash"]) if _is_hex64(b.get("drawing_hash")) else content_hash({k: v for k, v in b.items() if k != "confirmation"})
        return _strict(kind, whole(pinned_block), whole(latest_block))
    (eps, ok_e), (tks, ok_t) = _sub_set(subscription, "entrypoints"), _sub_set(subscription, "tasks")
    if not (ok_e and ok_t) or eps is None or tks is None: return PinVerdict(kind, False, "invalid_subscription")
    return PinVerdict(kind, False, "empty_subscription") if (not eps and not tks) else _slice_verdict(kind, _drawing_slice(pinned_block, p_ver, eps, tks), _drawing_slice(latest_block, l_ver, eps, tks))

__all__ = [
    "KINDS", "PLAN_ID", "PinVerdict", "_changed_keys", "_glossary_terms", "_keyed",
    "arch_consumer_digest", "arch_prd_subscription", "changed_refs", "consumer_subscription",
    "drawing_arch_subscription", "drawing_cross_refs", "drawing_export_digest", "drawing_prd_subscription",
    "drawing_ref_subscription", "impact_report", "latest_milestone_event", "req_slice_digest", "verify_upstream_pin",
]
