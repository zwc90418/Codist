"""影响面四点位纯判定与 impact@2 冲击锥纯域规则（M7B T3 / REQ-153）。

纯领域层（``domain``）：零 I/O、零时钟、全集合显式排序（R22）。
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Callable, Iterable, Mapping

from . import alignment, impact_prd, slice_digest
from .arch_schema import content_digest as arch_digest
from .canonical import content_hash

POINTS: tuple[str, ...] = ("milestone_confirm", "drawing_register", "dispatch_request", "milestone_close")
SCHEMA_V1, SCHEMA_V2 = "codist/impact@1", "codist/impact@2"
INPUT_KINDS, INPUT_KEYS = frozenset({"prd", "arch", "drawing"}), frozenset({"kind", "id", "rev", "hash"})
CONE_STATUSES, VERDICTS = frozenset({"complete", "degraded_unknown"}), frozenset({"no_break", "align_required", "mitigated"})
TARGET_KINDS: tuple[str, ...] = ("drawing", "task", "module", "adr")
CODE_MISMATCH, CODE_UNANSWERED = "E_IMPACT_CONE_MISMATCH", "E_IMPACT_CONE_UNANSWERED"
CODE_ALIGN_REQUIRED = alignment.CODE_ALIGN_REQUIRED
CONE_BLOCK_CODES = frozenset({CODE_MISMATCH, CODE_UNANSWERED})
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def mk_finding(code: str, path: str, msg: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": msg}


def is_rev(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def has_scope(doc: Any) -> bool:
    return isinstance(doc, Mapping) and isinstance(sc := doc.get("scope"), Mapping) and isinstance(sc.get("req_refs"), list) and isinstance(sc.get("ac_refs"), list)


def valid_input_entry(item: Any) -> bool:
    return (isinstance(item, Mapping) and set(item) == INPUT_KEYS and item.get("kind") in INPUT_KINDS
            and isinstance(item.get("id"), str) and bool(item["id"].strip()) and is_rev(item.get("rev"))
            and isinstance(item.get("hash"), str) and _HEX64.fullmatch(item["hash"]) is not None)


def sort_inputs(items: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    uniq = {(str(i["kind"]), str(i["id"]), int(i["rev"]), str(i["hash"])) for i in items}
    return [{"kind": k, "id": o, "rev": r, "hash": h} for k, o, r, h in sorted(uniq)]


def cone_digest(cone: Mapping[str, Any]) -> str:
    """对排序后的 ``inputs[]`` 与计算结果算确定性 sha256（不含 ``source_callers_hint``）。"""
    payload: dict[str, Any] = {
        "inputs": sort_inputs(cone.get("inputs") or ()), "status": cone.get("status"),
        "first_order": cone.get("first_order"), "second_order": cone.get("second_order"),
        **{k: cone[k] for k in ("ledger_seq", "base_pair") if k in cone},
    }
    return content_hash(payload)


def second_order_targets(cone: Mapping[str, Any]) -> list[tuple[str, str]]:
    so = cone.get("second_order") if isinstance(cone.get("second_order"), Mapping) else {}
    return [(k, x) for k in TARGET_KINDS for x in sorted({i for i in (so.get(f"{k}s") or ()) if isinstance(i, str) and i})]


def validate_v2_fields(record: Mapping[str, Any]) -> list[dict[str, str]]:
    """纯形状校验 ``impact@2`` 扩展字段（``cone`` / ``three_defenses`` / ``source_callers_hint``）。"""
    out: list[dict[str, str]] = []
    cone, req, opt = record.get("cone"), {"inputs", "sha256", "status", "first_order", "second_order", "ledger_seq"}, {"base_pair"}
    if not isinstance(cone, Mapping) or not (req <= set(cone) <= (req | opt)):
        out.append(mk_finding("E_IMPACT_SHAPE", "/cone", f"cone 必须包含 {sorted(req)}（可选 {sorted(opt)}）"))
    else:
        if not isinstance(cone.get("inputs"), list) or not cone["inputs"] or any(not valid_input_entry(i) for i in cone["inputs"]):
            out.append(mk_finding("E_IMPACT_SHAPE", "/cone/inputs", "cone.inputs 必须是非空 {kind,id,rev,hash} 数组"))
        if cone.get("status") not in CONE_STATUSES:
            out.append(mk_finding("E_IMPACT_SHAPE", "/cone/status", f"cone.status 必须是 {sorted(CONE_STATUSES)} 之一"))
        if not isinstance(cone.get("sha256"), str) or _HEX64.fullmatch(cone["sha256"]) is None:
            out.append(mk_finding("E_IMPACT_SHAPE", "/cone/sha256", "cone.sha256 必须是 64 位小写十六进制"))
        if not isinstance(cone.get("first_order"), Mapping) or not isinstance(cone.get("second_order"), Mapping):
            out.append(mk_finding("E_IMPACT_SHAPE", "/cone", "first_order / second_order 必须是对象"))
        if not is_rev(cone.get("ledger_seq")):
            out.append(mk_finding("E_IMPACT_SHAPE", "/cone/ledger_seq", "cone.ledger_seq 必须是正整数"))
        if "base_pair" in cone and not (isinstance(bp := cone.get("base_pair"), Mapping) and set(bp) == {"prd_id", "prd_rev", "arch_id", "arch_rev"} and isinstance(bp.get("prd_id"), str) and bp["prd_id"].strip() and isinstance(bp.get("arch_id"), str) and bp["arch_id"].strip() and is_rev(bp.get("prd_rev")) and is_rev(bp.get("arch_rev"))):
            out.append(mk_finding("E_IMPACT_SHAPE", "/cone/base_pair", "cone.base_pair 必须是合法 (prd_id,prd_rev,arch_id,arch_rev)"))
    td = record.get("three_defenses")
    if not isinstance(td, Mapping) or not isinstance(td.get("contract_break"), list):
        out.append(mk_finding(CODE_UNANSWERED, "/three_defenses", "three_defenses 必须包含 contract_break 数组"))
    else:
        for key in ("scope_drift", "silent_degrade"):
            if not isinstance(td.get(key), str) or not td[key].strip():
                out.append(mk_finding(CODE_UNANSWERED, f"/three_defenses/{key}", f"three_defenses.{key} 必须是非空字符串"))
    if "source_callers_hint" in record and not isinstance(record["source_callers_hint"], list):
        out.append(mk_finding("E_IMPACT_SHAPE", "/source_callers_hint", "source_callers_hint 必须是数组"))
    return out


def validate_v2_record_common(record: Mapping[str, Any]) -> list[dict[str, str]]:
    """与消费方一致的写前记录/证据/候选集纯校验（供 impact_cone 写前自检）。"""
    out: list[dict[str, str]] = []
    if record.get("level") not in ("none", "minor", "major"):
        out.append(mk_finding("E_IMPACT_LEVEL", "/level", f"level 非法：{record.get('level')!r}"))
    if record.get("decided_by") not in ("operator", "supervisor"):
        out.append(mk_finding("E_IMPACT_SHAPE", "/decided_by", "decided_by 必须是 operator / supervisor"))
    elif record.get("decided_by") == "supervisor" and (not isinstance(record.get("capability_ref"), str) or not record["capability_ref"].strip()):
        out.append(mk_finding("E_IMPACT_SHAPE", "/capability_ref", "supervisor 判定必须写 capability_ref"))
    at = record.get("at")
    try:
        if not isinstance(at, str) or not at.strip() or datetime.fromisoformat(at[:-1] + "+00:00" if at.endswith("Z") else at).tzinfo is None:
            raise ValueError
    except ValueError:
        out.append(mk_finding("E_IMPACT_SHAPE", "/at", "at 必须是带时区的 ISO-8601 时间串"))
    if not isinstance(record.get("rationale"), str) or not record["rationale"].strip():
        out.append(mk_finding("E_IMPACT_SHAPE", "/rationale", "rationale 必须是非空字符串"))
    if not is_rev(record.get("revision")):
        out.append(mk_finding("E_IMPACT_SHAPE", "/revision", "revision 必须是正整数"))
    aff = record.get("affected") if isinstance(record.get("affected"), Mapping) else {}
    ev = record.get("evidence") if isinstance(record.get("evidence"), Mapping) else {}
    diff = ev.get("diff") if isinstance(ev.get("diff"), Mapping) else None
    if not isinstance(ev.get("summary"), str) or not ev["summary"].strip():
        out.append(mk_finding("E_IMPACT_SHAPE", "/evidence/summary", "summary 必须是非空字符串"))
    if "verified_content" in ev and not isinstance(ev["verified_content"], bool):
        out.append(mk_finding("E_IMPACT_SHAPE", "/evidence/verified_content", "verified_content 必须是布尔值"))
    if diff is None or ev.get("diff_sha256") != content_hash(dict(diff)):
        return out + [mk_finding("E_IMPACT_EVIDENCE", "/evidence/diff_sha256", "diff_sha256 与 diff 重算值不符")]
    cands = {
        "components": set((diff.get("components") or {}).get("added") or ()) | set((diff.get("components") or {}).get("removed") or ()),
        "modules": set((diff.get("modules") or {}).get("added") or ()) | set((diff.get("modules") or {}).get("removed") or ()) | {str(i.get("id")) for i in ((diff.get("modules") or {}).get("relayered") or ()) if isinstance(i, Mapping)},
        "drawings": set((diff.get("drawings") or {}).get("affected") or ()),
        "milestones": set(),
    }
    for k in ("components", "modules", "drawings", "milestones"):
        vals = aff.get(k)
        if not isinstance(vals, list) or any(not isinstance(x, str) or not x for x in vals) or vals != sorted(set(vals)):
            out.append(mk_finding("E_IMPACT_AFFECTED_UNSORTED", f"/affected/{k}", f"affected.{k} 必须是非空字符串且排序去重"))
        elif miss := sorted(cands[k] - set(vals)):
            out.append(mk_finding("E_IMPACT_AFFECTED_NARROW", f"/affected/{k}", f"候选集里的 {miss} 缺失"))
        elif k == "milestones" and diff.get("flags") and not vals:
            out.append(mk_finding("E_IMPACT_AFFECTED_NARROW", "/affected/milestones", f"diff 段落级变化 {diff.get('flags')} 必须点名受影响里程碑"))
    return out


def milestone_context(milestone: str | None, milestones: Iterable[str] | None) -> list[str]:
    return sorted(({milestone} if milestone is not None else set()) | {i for i in (milestones or ()) if i is not None})


def grant_allows(grants: Iterable[Mapping[str, Any]], *, task: str | None = None, drawing_id: str | None = None, milestone: str | None = None, milestones: Iterable[str] | None = None) -> dict[str, Any] | None:
    wanted = set(milestone_context(milestone, milestones))
    for grant in grants:
        scope = grant.get("scope") if isinstance(grant.get("scope"), dict) else {}
        s_drw, s_ms = scope.get("drawings") or [], scope.get("milestones") or []
        if task is not None:
            if grant.get("task") != task or (drawing_id is not None and s_drw and drawing_id not in s_drw) or (wanted and s_ms and not (wanted & set(s_ms))):
                continue
            return dict(grant)
        if (drawing_id is not None and drawing_id in s_drw) or (wanted and (wanted & set(s_ms))):
            return dict(grant)
    return None


def channel_available(decision: Mapping[str, Any], *ids: str) -> bool:
    return any(item.get("available") for item in decision["channels"] if item.get("id") in ids)


def cone_block_findings(state: Mapping[str, Any], point: str) -> list[dict[str, str]]:
    raw = state.get("problems") or state.get("findings") or ()
    return [mk_finding(str(i["code"]), str(i.get("path") or f"/{point}"), str(i.get("message") or ""))
            for i in raw if isinstance(i, Mapping) and i.get("code") in CONE_BLOCK_CODES]


def point_hold(decision: Mapping[str, Any], point: str, *, modules: Iterable[str] | None = (), drawing_id: str | None = None, drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = (), task: str | None = None, grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows, pin_block: Mapping[str, Any] | None = None) -> str | None:
    state = decision["state"]
    if state.get("bootstrap") or state["level"] == "none" or channel_available(decision, "②", "③"):
        return None
    if point == "milestone_confirm" and channel_available(decision, "①"):
        return None
    if grant_lookup(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=milestones) is not None:
        return None
    record = state.get("record") if isinstance(state.get("record"), dict) else {}
    affected = record.get("affected") if isinstance(record.get("affected"), dict) else {}
    if state["level"] == "minor":
        if point == "milestone_confirm":
            return None
        if point == "milestone_close":
            return f"里程碑 {milestone} 受影响，先重新确认再收口" if (milestone is not None and milestone in (affected.get("milestones") or [])) else None
        if point in ("drawing_register", "dispatch_request"):
            return None if drawing_id is not None and alignment.pinned_at_head(pin_block, record.get("pair")) else alignment.affected_drawing_hold(point, affected, drawing_id=drawing_id, modules=modules)
        return None
    return None if (point in ("drawing_register", "dispatch_request") and drawing_closed) else "major 判定：未完工制品必须重钉/重确认，阻塞点一律不放行"


def gate_of(decision: Mapping[str, Any], point: str, allowed: bool, *, grant: Mapping[str, Any] | None, drawing_closed: bool, wanted: Iterable[str]) -> dict[str, Any] | None:
    state = decision["state"]
    if state.get("bootstrap"):
        return {"kind": "bootstrap"}
    level = state["level"]
    if level == "none":
        return {"kind": "none", "impact": "none"}
    if not allowed:
        return None
    for ch in ("②", "③"):
        if channel_available(decision, ch):
            return {"kind": "channel", "channel": ch, "impact": level}
    if point == "milestone_confirm" and channel_available(decision, "①"):
        return {"kind": "channel", "channel": "①", "impact": level}
    if grant is not None:
        scope = grant.get("scope") if isinstance(grant.get("scope"), dict) else {}
        return {"kind": "grant", "impact": level, "grant_id": grant.get("grant_id"), "task": grant.get("task"),
                "owner": grant.get("owner"), "source": grant.get("capability_ref"), "expires_at": grant.get("expires_at"),
                "milestones": sorted(set(wanted) & set(scope.get("milestones") or []))}
    return {"kind": "closed", "impact": level} if (point in ("drawing_register", "dispatch_request") and drawing_closed) else {"kind": "impact", "impact": level}


def drawing_refs(doc: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    sc = doc.get("scope") if isinstance(doc.get("scope"), Mapping) else {}
    reqs = {r for r in (sc.get("req_refs") or ()) if isinstance(r, str) and r}
    acs = {a for a in (sc.get("ac_refs") or ()) if isinstance(a, str) and a}
    for t in doc.get("tasks") or ():
        if isinstance(t, Mapping) and isinstance(tr := t.get("traces"), Mapping):
            reqs.update(r for r in (tr.get("req_refs") or ()) if isinstance(r, str) and r)
            acs.update(a for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a)
    return reqs, acs


def task_modules(task: Mapping[str, Any], declared: set[str]) -> set[str]:
    decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
    found = {i.split("#", 1)[0] for i in (decl.get("authority_of") or ()) if isinstance(i, str) and "#" in i}
    for item in task.get("deliverables") or ():
        if isinstance(item, Mapping):
            if (name := str(item.get("name") or "")).startswith("src/codist/") and name.endswith(".py"):
                found.add(name[11:-3])
            found.update(p["ref"].split("#", 1)[0] for p in (item.get("produces") or ())
                         if isinstance(p, Mapping) and isinstance(p.get("ref"), str) and "#" in p["ref"])
    return (found & declared) or found


def _io_refs(task: Mapping[str, Any], key: str) -> set[str]:
    refs = {r["ref"] for r in (task.get(key) or ()) if isinstance(r, Mapping) and isinstance(r.get("ref"), str) and r["ref"]}
    for dl in task.get("deliverables") or ():
        if isinstance(dl, Mapping):
            refs.update(r["ref"] for r in (dl.get(key) or ()) if isinstance(r, Mapping) and isinstance(r.get("ref"), str) and r["ref"])
    if key == "produces" and isinstance(decl := task.get("declarations"), Mapping):
        refs.update(i for i in (decl.get("authority_of") or ()) if isinstance(i, str) and i)
    return refs


def reverse_closure(drawings_docs: Mapping[str, Any], fo_d: set[str], fo_t: set[str], fo_m: set[str], *, same_comp_mods: Iterable[str] = ()) -> tuple[set[str], set[str], set[str]]:
    ad, at = set(fo_d), set(fo_t)
    am, aep = set(fo_m) | {m for m in same_comp_mods if isinstance(m, str) and m}, set()
    docs_list = [(did, doc) for did, item in sorted(drawings_docs.items()) for doc in ((item,) if isinstance(item, Mapping) else item)]
    while True:
        before = (len(ad), len(at), len(am), len(aep))
        prods = {ref for did, doc in docs_list for t in (doc.get("tasks") or ())
                 if isinstance(t, Mapping) and f"{did}/{t.get('task_id')}" in at for ref in _io_refs(t, "produces")}
        for did, doc in docs_list:
            arch = doc.get("architecture") if isinstance(doc.get("architecture"), Mapping) else {}
            eps = {ep["id"]: ep for ep in (arch.get("entrypoints") or ()) if isinstance(ep, Mapping) and isinstance(ep.get("id"), str)}
            for e in arch.get("wiring") or ():
                if isinstance(e, Mapping) and str(e.get("to") or "").split("#", 1)[0] in am:
                    ad.add(did)
                    fr = str(e.get("from") or "")
                    aep.add((did, fr.split(":", 1)[1])) if fr.startswith("entrypoint:") else (am.add(fr.split("#", 1)[0]) if fr else None)
            for eid, ep in eps.items():
                if isinstance(ref := ep.get("ref"), Mapping) and ((ref.get("drawing_id"), ref.get("entrypoint")) in aep or ref.get("drawing_id") in ad):
                    ad.add(did)
                    aep.add((did, eid))
            for t in doc.get("tasks") or ():
                if isinstance(t, Mapping) and isinstance(t.get("task_id"), str) and (
                    any(isinstance(dep, str) and "/" in dep and dep in at for dep in (t.get("depends_on") or ()))
                    or any(c in prods or c.split("#", 1)[0] in am for c in _io_refs(t, "consumes"))
                ):
                    ad.add(did)
                    at.add(f"{did}/{t['task_id']}")
        if (len(ad), len(at), len(am), len(aep)) == before:
            return ad, at, am


def diff_blocks(b: Mapping[str, Any], h: Mapping[str, Any], *, drawings: Mapping[str, Iterable[str]] | None = None) -> dict[str, Any]:
    bm = {str(m["id"]): m for m in (b.get("modules") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str)}
    hm = {str(m["id"]): m for m in (h.get("modules") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str)}
    bc = {str(c["id"]) for c in (b.get("components") or ()) if isinstance(c, Mapping) and isinstance(c.get("id"), str)}
    hc = {str(c["id"]) for c in (h.get("components") or ()) if isinstance(c, Mapping) and isinstance(c.get("id"), str)}
    rel = sorted(({"id": m, "from": {"component": bm[m].get("component"), "layer": bm[m].get("layer")}, "to": {"component": hm[m].get("component"), "layer": hm[m].get("layer")}} for m in set(bm) & set(hm) if bm[m].get("layer") != hm[m].get("layer") or bm[m].get("component") != hm[m].get("component")), key=lambda x: x["id"])
    add, rem = sorted(set(hm) - set(bm)), sorted(set(bm) - set(hm))
    touched = set(rem) | {i["id"] for i in rel}
    flags = [n for n in ("layers", "technology", "build_buy", "drivers") if b.get(n) != h.get(n)] + (["components"] if bc != hc else []) + (["modules"] if (add or rem or rel) else [])
    return {"base": {"arch_id": b.get("arch_id"), "revision": b.get("revision"), "hash": arch_digest(dict(b))}, "head": {"arch_id": h.get("arch_id"), "revision": h.get("revision"), "hash": arch_digest(dict(h))}, "components": {"added": sorted(hc - bc), "removed": sorted(bc - hc)}, "modules": {"added": add, "removed": rem, "relayered": rel}, "drawings": {"affected": sorted(did for did, mods in (drawings or {}).items() if touched & set(mods))}, "flags": sorted(flags)}


def registered_arch(events: Iterable[Mapping[str, Any]], arch_id: str) -> dict[int, dict[str, Any]]:
    return {int(p["revision"]): dict(p) for ev in events if isinstance(ev, Mapping) and ev.get("type") == "arch.registered" and isinstance(p := ev.get("payload"), Mapping) and p.get("arch_id") == arch_id and is_rev(p.get("revision"))}


def pair_blocks(bundle: Mapping[str, Any], kind: str, in_keys: set[tuple[str, str, int]]) -> tuple[Any, Any, bool]:
    table = bundle.get(kind) if isinstance(bundle.get(kind), Mapping) else {}
    bp, hp = bundle.get("base_pair"), bundle.get("head_pair")
    if isinstance(bp, Mapping) and isinstance(hp, Mapping):
        bk, hk = (bp.get(f"{kind}_id"), bp.get(f"{kind}_rev")), (hp.get(f"{kind}_id"), hp.get(f"{kind}_rev"))
        if bp == hp or not (is_rev(bk[1]) and is_rev(hk[1]) and bk[1] <= hk[1]) or (kind, bk[0], bk[1]) not in in_keys or (kind, hk[0], hk[1]) not in in_keys:
            return None, None, False
        return table.get(bk), table.get(hk), True
    keys = [k for k in sorted(table, key=lambda x: (str(x[0]), int(x[1]))) if (kind, k[0], k[1]) in in_keys and (not isinstance(hp, Mapping) or k[0] == hp.get(f"{kind}_id"))]
    return (table.get(keys[0]), table.get(keys[1]), True) if len(keys) == 2 else (None, None, False)


def mod_refs(base_prd: Mapping[str, Any], head_prd: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    old_r = {r["req_id"] for r in (base_prd.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)}
    old_a = {a["ac_id"] for a in (base_prd.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
    diff, rep = impact_prd.diff_blocks(base_prd, head_prd), slice_digest.impact_report(dict(base_prd), dict(head_prd))
    return (sorted((set(diff["requirements"]["removed"]) | {r["id"] for r in diff["requirements"]["changed"]} | set(rep["req_refs"])) & old_r),
            sorted((set(diff["acceptance"]["removed"]) | {a["id"] for a in diff["acceptance"]["changed"]} | set(rep["ac_refs"])) & old_a))


def drawings_modules_index(drawings: Mapping[tuple[str, int], Mapping[str, Any]]) -> dict[str, list[str]]:
    latest = {did: doc for (did, _rev), doc in sorted(drawings.items())}
    return {did: sorted({str(m["id"]) for m in ((doc.get("architecture") or {}).get("modules") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str)}) for did, doc in sorted(latest.items())}


def verify_contract_break(record: Mapping[str, Any], recomputed: Mapping[str, Any], evidence_ok: Callable[[Any], bool]) -> list[dict[str, str]]:
    findings, answered = [], {}
    for idx, item in enumerate(record["three_defenses"]["contract_break"]):
        if not isinstance(item, Mapping):
            findings.append(mk_finding(CODE_UNANSWERED, f"/three_defenses/contract_break/{idx}", "条目必须是对象"))
        elif (k := item.get("kind")) not in TARGET_KINDS or not isinstance(t := item.get("target"), str) or not t.strip() or item.get("verdict") not in VERDICTS or not isinstance(rat := item.get("rationale"), str) or not rat.strip():
            findings.append(mk_finding(CODE_UNANSWERED, f"/three_defenses/contract_break/{idx}", "条目须写全 kind/target/verdict/rationale/evidence"))
        elif not evidence_ok(evp := item.get("evidence")):
            findings.append(mk_finding(CODE_UNANSWERED, f"/three_defenses/contract_break/{idx}/evidence", f"证据路径不存在或越界：{evp!r}"))
        else:
            answered[(k, t)] = item
    return findings + [mk_finding(CODE_UNANSWERED, "/three_defenses/contract_break", f"second_order.{k}s 里的 {t} 未作答") for k, t in second_order_targets(recomputed) if (k, t) not in answered]


def is_converging_action(point: str, *, reason: str | None = None, task_kind: str | None = None) -> bool:
    return (point == "drawing_register" and reason == "align") or (point == "dispatch_request" and task_kind == "align")


def alignment_gate(
    decision: Mapping[str, Any], point: str, events: Iterable[Mapping[str, Any]] | None, *,
    modules: Iterable[str] | None = (), drawing_id: str | None = None, drawing_closed: bool = False,
    milestone: str | None = None, milestones: Iterable[str] | None = (), task: str | None = None,
    reason: str | None = None, task_kind: str | None = None, block: Mapping[str, Any] | None = None,
    prior_block: Mapping[str, Any] | None = None, cone_drawings: Mapping[str, Mapping[str, Any]] | None = None,
    pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, drawing_revs: Mapping[tuple[str, int], Mapping[str, Any]] | None = None, prd_block: Mapping[str, Any] | None = None, grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows,
) -> tuple[list[dict[str, str]], dict[str, Any] | None] | None:
    """M7B T4 对齐流局部隔离与收敛动作放行（纯领域判定，返回 None 表示沿用旧 @1 路径）。"""
    state, wanted = decision["state"], milestone_context(milestone, milestones)
    if state.get("bootstrap"):
        return None
    if is_converging_action(point, reason=reason, task_kind=task_kind):
        if point == "drawing_register" and not alignment.has_new_align_work(block, prior_block, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id, prd_block=prd_block):
            return [mk_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 须绑定同一已注册图当前注册头、引入实质 align 变更且不夹带普通任务增删改")], None
        return [], {"kind": "align", "impact": state["level"]}
    if cone_blocks := cone_block_findings(state, point):
        return cone_blocks + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面 impact@2 校验未通过：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
    rec, problems = (state.get("record") if isinstance(state.get("record"), Mapping) else {}), (state.get("problems") or ())
    if state.get("v2_blocked") or (point in ("drawing_register", "dispatch_request") and (state.get("missing") or problems)):
        detail = ((problems or state.get("findings") or [{}])[0]).get("message") or f"缺少合规 {SCHEMA_V2} 记录"
        msg = f"必须先落合规 {SCHEMA_V2} 记录（通道与 grant 均不可放行）：{detail}" if state.get("v2_blocked") else detail
        hold = [mk_finding("E_IMPACT_HOLD", f"/{point}", msg)]
        return hold + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面记录缺失或不合规：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
    pin_block = block if block is not None else (pinned_drawings or {}).get(drawing_id)
    if rec.get("schema") != SCHEMA_V2:
        if rec.get("schema") == SCHEMA_V1 and point in ("drawing_register", "dispatch_request") and state["level"] == "minor" and drawing_id is not None and alignment.pinned_at_head(pin_block, rec.get("pair")):
            grant = grant_lookup(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted)
            return [], gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
        return None
    cone = rec.get("cone") if isinstance(rec.get("cone"), Mapping) else {}
    if cone.get("status") != "complete":
        if point in ("drawing_register", "dispatch_request"):
            msg = f"冲击锥状态为 {cone.get('status')!r}（非 complete）：常规 build/fix 一律冻结"
            return [mk_finding("E_IMPACT_HOLD", f"/{point}", msg), mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", msg)], None
        return None
    pend = alignment.pending(cone, events, cone_drawings or {}, pinned_drawings=pinned_drawings, drawing_revs=drawing_revs)
    grant = grant_lookup(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted)
    if channel_available(decision, "②"):
        return [], gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
    if point == "milestone_close":
        return ([], {"kind": "align", "impact": state["level"]}) if (state["level"] != "major" and alignment.is_cleared(cone, pend)) else None
    if point not in ("dispatch_request", "drawing_register"):
        return None
    if point == "drawing_register" and drawing_closed:
        return [], {"kind": "closed", "impact": state["level"]}
    pol = ([mk_finding(CODE_ALIGN_REQUIRED, "/dispatch_request", "；".join(rs))] if (rs := alignment.dispatch_conflicts(pend, drawing_id=drawing_id, task=task, modules=modules, pin_block=pin_block, head_pair=rec.get("pair"))) else []) if point == "dispatch_request" else alignment.check_drawing_policy(block, cone, pend, reason=reason, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id, modules=modules, prior_block=prior_block, prd_block=prd_block, pin_block=pin_block, head_pair=rec.get("pair"))
    if not pol:
        return None if state["level"] == "major" else ([], (gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted) if grant is not None else {"kind": "impact", "impact": state["level"]}))
    why = point_hold(decision, point, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_lookup, pin_block=pin_block)
    return ([mk_finding("E_IMPACT_HOLD", f"/{point}", why)] if why else []) + pol, None


__all__ = [
    "CODE_ALIGN_REQUIRED", "CODE_MISMATCH", "CODE_UNANSWERED", "CONE_BLOCK_CODES", "CONE_STATUSES", "INPUT_KEYS",
    "INPUT_KINDS", "POINTS", "SCHEMA_V1", "SCHEMA_V2", "TARGET_KINDS", "VERDICTS", "alignment_gate",
    "channel_available", "cone_block_findings", "cone_digest", "diff_blocks", "drawing_refs",
    "drawings_modules_index", "gate_of", "grant_allows", "has_scope", "is_converging_action", "is_rev",
    "milestone_context", "mk_finding", "mod_refs", "pair_blocks", "point_hold", "registered_arch",
    "reverse_closure", "second_order_targets", "sort_inputs", "task_modules", "valid_input_entry",
    "validate_v2_fields", "validate_v2_record_common", "verify_contract_break",
]
