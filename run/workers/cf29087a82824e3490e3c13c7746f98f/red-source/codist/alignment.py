"""冲击锥对齐流纯领域判定（M7B T4 / REQ-155 / AC-181）。纯 domain：零 I/O、零时钟、全排序（R22）。"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from . import drawing_schema, slice_digest
from .canonical import canonical_bytes
from .drawing_codes import drawing_finding

CODE_ALIGN_REQUIRED, CODE_RETIRE_REQUIRED = "E_ALIGNMENT_REQUIRED", "E_ALIGN_RETIRE_REQUIRED"
RETIRE_KINDS = frozenset({"absent_symbol", "absent_literal", "absent_file", "additive_only"})
_SYMBOL_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\Z")
_COSMETIC_TASK_KEYS = frozenset({"title", "order_reason"})

def _str_list(items: Any) -> list[str]:
    return sorted({x for x in (items or ()) if isinstance(x, str) and x.strip()})
def _is_rev(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1

def pinned_at_head(block: Mapping[str, Any] | None, pair: Any) -> bool:
    if not isinstance(block, Mapping) or not isinstance(pair, Mapping):
        return False
    prd, architecture = block.get("prd"), block.get("architecture")
    if not isinstance(prd, Mapping) or not isinstance(architecture, Mapping) or not isinstance(arch := architecture.get("arch"), Mapping):
        return False
    return all(
        isinstance(actual, str) and bool(actual.strip()) and actual == pair.get(key)
        for key, actual in (("prd_id", prd.get("id")), ("arch_id", arch.get("arch_id")))
    ) and all(
        _is_rev(actual) and _is_rev(expected := pair.get(key)) and actual == expected
        for key, actual in (("prd_rev", prd.get("rev")), ("arch_rev", arch.get("revision")))
    )

def affected_drawing_hold(point: str, affected: Mapping[str, Any], *, drawing_id: str | None, modules: Iterable[str] | None) -> str | None:
    has_aff = bool(affected.get("drawings") or affected.get("modules"))
    if point == "dispatch_request" and drawing_id is None and has_aff:
        return "派工目标定位不到受影响集合（target 请写 DRW-xxxx 或 DRW-xxxx/Txx），无法证明它不受影响"
    if modules is None and has_aff:
        return "读不到本图声明的模块集合（drawings/<id>.md 缺失或机器块不合法），无法证明它不受影响"
    touched = sorted(set(modules or ()) & set(affected.get("modules") or []))
    if drawing_id is not None and drawing_id in (affected.get("drawings") or []):
        return f"图纸 {drawing_id} 受影响，必须升版重钉"
    return f"这些模块受影响：{touched}（本图引用了它们）" if touched else None

def is_safe_rel_path(value: Any) -> bool:
    return isinstance(value, str) and bool(t := value.strip()) and t == value and not (t.startswith(("/", "\\")) or ":" in t or "\\" in t or any(ord(c) < 32 for c in t)) and all(p and p not in (".", "..") for p in t.split("/"))
def _task_refs(task: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    tr = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
    return ({r for r in (tr.get("req_refs") or ()) if isinstance(r, str) and r}, {a for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a})
def _drawing_refs(doc: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    sc = doc.get("scope") if isinstance(doc.get("scope"), Mapping) else {}
    trs = [_task_refs(t) for t in (doc.get("tasks") or ()) if isinstance(t, Mapping)]
    return ({r for r in (sc.get("req_refs") or ()) if isinstance(r, str) and r}.union(*(r for r, _ in trs)), {a for a in (sc.get("ac_refs") or ()) if isinstance(a, str) and a}.union(*(a for _, a in trs)))
def _subst(task: Mapping[str, Any]) -> bytes:
    return canonical_bytes({k: v for k, v in task.items() if k not in _COSMETIC_TASK_KEYS})
def has_align_task(block: Mapping[str, Any] | None) -> bool:
    return isinstance(block, Mapping) and any(isinstance(t, Mapping) and t.get("kind") == "align" for t in (block.get("tasks") or ()))

def _non_align_edit_ok(old_t: Mapping[str, Any], new_t: Mapping[str, Any]) -> bool:
    (or_, oa), (nr, na) = _task_refs(old_t), _task_refs(new_t)
    ot, nt = (t.get("traces") if isinstance(t.get("traces"), Mapping) else {} for t in (old_t, new_t))
    return canonical_bytes({k: v for k, v in old_t.items() if k != "traces"}) == canonical_bytes({k: v for k, v in new_t.items() if k != "traces"}) and nr <= or_ and na <= oa and canonical_bytes({k: v for k, v in ot.items() if k not in ("prd", "req_refs", "ac_refs")}) == canonical_bytes({k: v for k, v in nt.items() if k not in ("prd", "req_refs", "ac_refs")})

def has_new_align_work(block: Mapping[str, Any] | None, prior_block: Mapping[str, Any] | None, *, is_existing: bool = False, drawing_id: str | None = None, prd_block: Mapping[str, Any] | None = None) -> bool:
    """校验 ``--reason align`` 必绑定同一已注册图当前注册头、为合法后继版本、引入实质 align 变更且不夹带普通任务增删改或无承接撤认领。"""
    if not (is_existing and isinstance(block, Mapping) and isinstance(prior_block, Mapping)):
        return False
    bid, pid, brev, prev = block.get("drawing_id"), prior_block.get("drawing_id"), block.get("revision"), prior_block.get("revision")
    if not (isinstance(bid, str) and bid and bid == pid and (drawing_id is None or bid == drawing_id) and _is_rev(prev) and _is_rev(brev) and int(brev) == int(prev) + 1):
        return False
    pt = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
    ct = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
    new_aligns, drop_r, drop_a = [], set(), set()
    for ot, nt in ((pt.get(tid), ct.get(tid)) for tid in set(pt) | set(ct)):
        if nt is None or (ot is None and nt.get("kind") != "align") or (ot is not None and ot.get("kind") == "align" and nt.get("kind") != "align") or (ot is not None and ot.get("kind") != "align" and not _non_align_edit_ok(ot, nt)):
            return False
        if ot is None or (ot.get("kind") == "align" and _subst(ot) != _subst(nt)):
            new_aligns.append(nt)
        elif ot.get("kind") != "align":
            (or_, oa), (nr, na) = _task_refs(ot), _task_refs(nt)
            drop_r, drop_a = drop_r | (or_ - nr), drop_a | (oa - na)
    cand_a = [t for t in ct.values() if t.get("kind") == "align"]
    rem_r, rem_a = drop_r - (set().union(*(_task_refs(t)[0] for t in cand_a)) if cand_a else set()), drop_a - (set().union(*(_task_refs(t)[1] for t in cand_a)) if cand_a else set())
    if not new_aligns or not (rem_r or rem_a):
        return bool(new_aligns)
    bp = block.get("prd") if isinstance(block.get("prd"), Mapping) else None
    if not isinstance(prd_block, Mapping) or (bp is not None and (prd_block.get("prd_id") != bp.get("id") or prd_block.get("revision") != bp.get("rev"))):
        return False
    vr, va = {r["req_id"] for r in (prd_block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)}, {a["ac_id"] for a in (prd_block.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
    doc_r, doc_a, ret_ok = *_drawing_refs(block), [t for t in new_aligns if not validate_retires(t)]
    return not ((rem_r & (vr | doc_r)) or (rem_a & (va | doc_a))) and all(any(_task_retires_target(t, _pdoc_retire_targets(prior_block, {r}, set())) for t in ret_ok) for r in rem_r) and all(any(_task_retires_target(t, _pdoc_retire_targets(prior_block, set(), {a})) for t in ret_ok) for a in rem_a)

def align_claimed_acs(block: Mapping[str, Any] | None) -> set[str]:
    return {a for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(tr := t.get("traces"), Mapping) for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a.strip()} if isinstance(block, Mapping) else set()
def is_existing_drawing(drawing_id: Any, events: Iterable[Mapping[str, Any]] | None) -> bool:
    return bool(isinstance(drawing_id, str) and drawing_id and any(isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id for ev in (events or ())))
def drawing_cross_targets(block: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
    if not isinstance(block, Mapping):
        return set(), set()
    sid, arch = (block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else None), (block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {})
    ref_d = {tid for ep in (arch.get("entrypoints") or ()) if isinstance(ep, Mapping) and isinstance(ref := ep.get("ref"), Mapping) and isinstance(tid := ref.get("drawing_id"), str) and tid and tid != sid}
    deps = [p for t in (block.get("tasks") or ()) if isinstance(t, Mapping) for d in (t.get("depends_on") or ()) if (p := drawing_schema.dependency_ref(d)) is not None and p[0] is not None and p[0] != sid]
    return ref_d | {p[0] for p in deps}, {f"{p[0]}/{p[1]}" for p in deps}

def _doc_modules(doc: Mapping[str, Any] | None) -> set[str] | None:
    return {m["id"] for m in mods if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"]} if isinstance(doc, Mapping) and isinstance(arch := doc.get("architecture"), Mapping) and isinstance(mods := arch.get("modules"), list) else None
def _mod_path_map(doc: Mapping[str, Any] | None) -> dict[str, set[str]]:
    mods = doc["architecture"].get("modules") if isinstance(doc, Mapping) and isinstance(doc.get("architecture"), Mapping) else ()
    out: dict[str, set[str]] = {}
    for m in (m for m in (mods or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"].strip()):
        mid, pp = m["id"].strip(), m.get("path_prefix")
        out.setdefault(mid, set()).update({f"src/codist/{mid}.py"} if pp is None else ({pp} if (is_safe_rel_path(pp) or (isinstance(pp, str) and pp.endswith("/") and is_safe_rel_path(pp[:-1]))) else ()))
    return out
def _task_retire_targets(task: Mapping[str, Any], pmap: Mapping[str, set[str]]) -> tuple[set[tuple[str, str, str | None]], bool]:
    decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
    dls = [dl for dl in (task.get("deliverables") or ()) if isinstance(dl, Mapping)]
    spec = {("symbol", p, s) if it.get("kind") == "absent_symbol" and isinstance(s := it.get("symbol"), str) and s else (("literal", p, l) if it.get("kind") == "absent_literal" and isinstance(l := it.get("literal"), str) and l else ("file", p, None)) for it in (decl.get("retires") if isinstance(decl.get("retires"), list) else ()) if isinstance(it, Mapping) and is_safe_rel_path(p := it.get("path")) and ((it.get("kind") == "absent_symbol" and isinstance(it.get("symbol"), str) and it["symbol"]) or (it.get("kind") == "absent_literal" and isinstance(it.get("literal"), str) and it["literal"]) or it.get("kind") == "absent_file")}
    refs = [i for i in (decl.get("authority_of") or ()) if isinstance(i, str) and "#" in i] + [p["ref"] for dl in dls for p in (dl.get("produces") or ()) if isinstance(p, Mapping) and isinstance(p.get("ref"), str) and "#" in p["ref"]]
    spec |= {("symbol", tp, sym) if sym else ("any", tp, None) for mod, sym in (r.split("#", 1) for r in refs) if mod in pmap for tp in pmap[mod]}
    files = {("any", p, None) for p in (*(dl.get("name") for dl in dls), *(x.get("path") if isinstance(x, Mapping) else x for k in ("created", "modified") for x in (decl.get(k) or ()))) if is_safe_rel_path(p)}
    return (spec or files), any(r.split("#", 1)[0] not in pmap for r in refs)
def _pdoc_retire_targets(pdoc: Mapping[str, Any] | None, ref_r: set[str], ref_a: set[str]) -> set[tuple[str, str, str | None]]:
    pmap = _mod_path_map(pdoc) if isinstance(pdoc, Mapping) else {}
    res = [_task_retire_targets(t, pmap) for t in (pdoc.get("tasks") or ()) if isinstance(t, Mapping) and ((_task_refs(t)[0] & ref_r) or (_task_refs(t)[1] & ref_a))] if isinstance(pdoc, Mapping) else []
    tgts = set().union(*(t for t, _ in res)) if res else set()
    return tgts if tgts else ({("any", tp, None) for tp in next(iter(pmap.values()))} if len(pmap) == 1 and not any(u for _, u in res) else set())
def _path_matches_target(p: str, tp: str) -> bool:
    return (p == tp[:-1] or p.startswith(tp)) if tp.endswith("/") else (p == tp)
def _retire_matches_target(item: Mapping[str, Any], tgt: tuple[str, str, str | None]) -> bool:
    k, p, (tk, tp, tv) = item.get("kind"), item.get("path"), tgt
    return isinstance(p, str) and _path_matches_target(p, tp) and (k == "absent_file" or (tk == "any" and k in ("absent_symbol", "absent_literal")) or (tk == "symbol" and k == "absent_symbol" and item.get("symbol") == tv) or (tk == "literal" and k == "absent_literal" and item.get("literal") == tv))
def _task_retires_target(task: Mapping[str, Any], targets: set[tuple[str, str, str | None]]) -> bool:
    decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
    return bool(targets) and any(isinstance(i, Mapping) and any(_retire_matches_target(i, tgt) for tgt in targets) for i in (decl.get("retires") if isinstance(decl.get("retires"), list) else ()))
def _changed_drawing_refs(block: Mapping[str, Any], prior_block: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    (cr, ca), (pr, pa) = _drawing_refs(block), _drawing_refs(prior_block)
    pt, ct = ({t["task_id"]: t for t in (d.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)} for d in (prior_block, block))
    changed = [t for tid in set(pt) | set(ct) if pt.get(tid) is None or ct.get(tid) is None or canonical_bytes(pt[tid]) != canonical_bytes(ct[tid]) for t in (pt.get(tid), ct.get(tid)) if isinstance(t, Mapping)]
    return (cr ^ pr).union(*(_task_refs(t)[0] for t in changed)), (ca ^ pa).union(*(_task_refs(t)[1] for t in changed))

def pending(cone: Mapping[str, Any], events: Iterable[Mapping[str, Any]] | None, drawings: Mapping[str, Mapping[str, Any]] | None = None, *, pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, drawing_revs: Mapping[tuple[str, int], Mapping[str, Any]] | None = None) -> dict[str, list[str]]:
    """计算锥内待对齐集合；支持两参设计契约（无快照或任一快照缺失均 fail-closed），受理门槛绑定任务实质内容最后变更时间。"""
    docs, pdocs, rev_docs = (drawings or {}), (pinned_drawings or {}), (drawing_revs or {})
    fo, so = (cone.get(k) if isinstance(cone.get(k), Mapping) else {} for k in ("first_order", "second_order"))
    fo_d, so_d, fo_t, so_t = (set(_str_list(d.get(k))) for d, k in ((fo, "drawings"), (so, "drawings"), (fo, "tasks"), (so, "tasks")))
    fo_m, so_m, fo_r, fo_a = (set(_str_list(d.get(k))) for d, k in ((fo, "modules"), (so, "modules"), (fo, "reqs"), (fo, "acs")))
    cone_d, cone_t, cone_m = fo_d | so_d, fo_t | so_t, fo_m | so_m
    cone_seq = cone.get("ledger_seq") if _is_rev(cone.get("ledger_seq")) else None
    pinned_revs: dict[str, int] = {}
    for e in (e for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "drawing" and isinstance(e.get("id"), str) and _is_rev(e.get("rev"))):
        pinned_revs[e["id"]] = max(pinned_revs.get(e["id"], 0), int(e["rev"]))
    head_prd_rev = max((int(e["rev"]) for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "prd" and _is_rev(e.get("rev"))), default=0)
    post_revs, latest_post_rev, accepted = {}, {}, {}
    for idx, ev in enumerate(ev for ev in (events or ()) if isinstance(ev, Mapping) and isinstance(ev.get("payload"), Mapping)):
        etype, p, order = ev.get("type"), ev["payload"], (int(ev["seq"]) if _is_rev(ev.get("seq")) else idx)
        if etype == "drawing.validated" and isinstance(did := p.get("drawing_id"), str) and _is_rev(rev := p.get("revision")):
            after = (order > cone_seq) if cone_seq is not None else (int(rev) > pinned_revs.get(did, 0))
            prd_rev = p.get("prd").get("rev") if isinstance(p.get("prd"), Mapping) else None
            if after and not (head_prd_rev > 0 and (not _is_rev(prd_rev) or int(prd_rev) < head_prd_rev)):
                latest_post_rev[did] = max(latest_post_rev.get(did, 0), int(rev))
                post_revs.setdefault(did, []).append((order, int(rev)))
        elif etype == "task.accepted" and isinstance(tid := p.get("task_id"), str) and tid.strip():
            did = p.get("drawing_id") if isinstance(p.get("drawing_id"), str) and p.get("drawing_id") else None
            if did is None and "/" in tid:
                did, tid = tid.split("/", 1)
            if did is not None:
                accepted.setdefault(did, set()).add((order, tid))
    aligned_d: set[str] = set()
    for did in sorted(cone_d):
        doc, pdoc = docs.get(did), pdocs.get(did)
        d_prd = doc.get("prd").get("rev") if isinstance(doc, Mapping) and isinstance(doc.get("prd"), Mapping) else None
        if not isinstance(doc, Mapping) or doc.get("revision") != latest_post_rev.get(did) or (did in pinned_revs and not isinstance(pdoc, Mapping)) or (head_prd_rev > 0 and (not _is_rev(d_prd) or int(d_prd) < head_prd_rev)):
            continue
        base_t = {t["task_id"]: t for t in (pdoc.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)} if isinstance(pdoc, Mapping) else {}
        prev_sub, changed_at, missing_hist, revs_seq = {tid: _subst(t) for tid, t in base_t.items() if t.get("kind") == "align"}, {}, False, sorted(post_revs.get(did, ()))
        for ord_k, rev_k in revs_seq:
            rdoc = doc if rev_k == doc.get("revision") else rev_docs.get((did, rev_k))
            if not isinstance(rdoc, Mapping):
                missing_hist = True
                continue
            cur_sub = {t["task_id"]: _subst(t) for t in (rdoc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(t.get("task_id"), str)}
            for tid, s in cur_sub.items():
                if not (tid in base_t and base_t[tid].get("kind") != "align") and prev_sub.get(tid) != s:
                    changed_at[tid] = ord_k
            prev_sub = cur_sub
        if missing_hist and revs_seq:
            changed_at = {tid: revs_seq[-1][0] for tid in changed_at}
        align_tasks = [t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and t.get("task_id") in changed_at]
        doc_r, doc_a = _drawing_refs(doc)
        if did in fo_d:
            pr, pa = _drawing_refs(pdoc) if isinstance(pdoc, Mapping) else (set(), set())
            need_r, need_a = (doc_r | pr) & fo_r, (doc_a | pa) & fo_a
            if (fo_r or fo_a) and not (need_r or need_a):
                continue
        else:
            so_tids = {t.split("/", 1)[1] for t in so_t if t.startswith(f"{did}/")}
            so_ts = [t for src in (doc, pdoc) if isinstance(src, Mapping) for t in (src.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") in so_tids]
            if so_tids and not so_ts:
                continue
            need_r, need_a = (set().union(*(_task_refs(t)[0] for t in so_ts)) if so_ts else set()), (set().union(*(_task_refs(t)[1] for t in so_ts)) if so_ts else set())
        del_tgts = _pdoc_retire_targets(pdoc, need_r - doc_r, need_a - doc_a) if ((need_r - doc_r) or (need_a - doc_a)) else set()
        rel = [t for t in align_tasks if (_task_refs(t)[0] & need_r) or (_task_refs(t)[1] & need_a) or (del_tgts and _task_retires_target(t, del_tgts))] if (need_r or need_a) else align_tasks
        acc = accepted.get(did, set())
        if not (rel and all(any(o >= changed_at[t["task_id"]] and (cone_seq is None or o > cone_seq) for o, at in acc if at == t["task_id"]) for t in rel)):
            continue
        miss_r, miss_a = need_r - set().union(*(_task_refs(t)[0] for t in rel)), need_a - set().union(*(_task_refs(t)[1] for t in rel))
        if not (miss_r or miss_a) or (not ((miss_r & doc_r) or (miss_a & doc_a)) and all(any(_task_retires_target(t, _pdoc_retire_targets(pdoc, {r}, set())) for t in rel) for r in miss_r) and all(any(_task_retires_target(t, _pdoc_retire_targets(pdoc, set(), {a})) for t in rel) for a in miss_a)):
            aligned_d.add(did)
    rem_d, rem_t = cone_d - aligned_d, {t for t in cone_t if t.split("/", 1)[0] not in aligned_d}
    al_m = set().union(*(m for d in aligned_d for m in (_doc_modules(docs.get(d)), _doc_modules(pdocs.get(d))) if m is not None)) if aligned_d else set()
    rem_pairs = [(_doc_modules(docs.get(d)), _doc_modules(pdocs.get(d)) if d in pinned_revs else set()) for d in rem_d]
    rem_m = set(cone_m) if ((rem_d or rem_t) and (not all(lm is not None and pm is not None for lm, pm in rem_pairs) or (not rem_d and rem_t))) else ((cone_m - al_m) | (cone_m & (set().union(*(lm | pm for lm, pm in rem_pairs if lm is not None and pm is not None)) if rem_pairs else set())))
    return {"drawings": sorted(rem_d), "tasks": sorted(rem_t), "modules": sorted(rem_m), "reqs": sorted(fo_r), "acs": sorted(fo_a), "aligned_drawings": sorted(cone_d & aligned_d)}

def is_cleared(cone: Mapping[str, Any], pend: Mapping[str, Any]) -> bool:
    return isinstance(cone, Mapping) and cone.get("status") == "complete" and not (pend.get("drawings") or ()) and not (pend.get("tasks") or ()) and not (pend.get("modules") or ())
def dispatch_conflicts(pend: Mapping[str, Any], *, drawing_id: str | None = None, task: str | None = None, modules: Iterable[str] | None = (), pin_block: Mapping[str, Any] | None = None, head_pair: Any = None) -> list[str]:
    p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
    if not (p_d or p_t or p_m):
        return []
    if drawing_id is None:
        return ["派工目标无法定位图纸，且存在待对齐集合（fail-closed）"]
    if pinned_at_head(pin_block, head_pair):
        return [f"任务 {task} 仍在待对齐集合中"] if task is not None and task in p_t and not task.startswith(f"{drawing_id}/") else []
    reasons = ([f"图纸 {drawing_id} 仍在待对齐集合中，请先完成 kind:align 任务"] if drawing_id in p_d else []) + ([f"任务 {task} 仍在待对齐集合中"] if (task is not None and task in p_t) else [])
    if modules is None:
        reasons.append(f"读不到 {drawing_id} 声明的模块集合，无法证明与待对齐模块无交集")
    elif touched := sorted(set(modules) & p_m):
        reasons.append(f"目标引用了待对齐模块 {touched}")
    return reasons

def check_drawing_policy(block: Mapping[str, Any] | None, cone: Mapping[str, Any], pend: Mapping[str, Any], *, reason: str | None = None, is_existing: bool = False, drawing_id: str | None = None, modules: Iterable[str] | None = (), prior_block: Mapping[str, Any] | None = None, prd_block: Mapping[str, Any] | None = None, pin_block: Mapping[str, Any] | None = None, head_pair: Any = None) -> list[dict[str, str]]:
    """记录后图纸注册策略（设计 §3 T4 第 3 条）：区分锥内图 / 新 drawing_id / 既有图新版本。"""
    del cone
    did = block.get("drawing_id") if isinstance(block, Mapping) and isinstance(block.get("drawing_id"), str) else drawing_id
    if reason == "align":
        return [] if has_new_align_work(block, prior_block, is_existing=is_existing, drawing_id=drawing_id, prd_block=prd_block) else [drawing_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 必绑定同一已注册图当前注册头、引入实质 align 变更且不夹带普通任务增删改")]
    p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
    if did is not None and pinned_at_head(block if block is not None else pin_block, head_pair):
        p_d.discard(did)
        p_t = {target for target in p_t if not target.startswith(f"{did}/")}
        p_m.clear()
    if did is not None and did in p_d:
        return [drawing_finding(CODE_ALIGN_REQUIRED, "/drawing_id", f"锥内图纸 {did} 的新版本只能经 drawing amend --reason align 注册")]
    if block is None and (p_d or p_t):
        return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture", f"缺少候选图纸 {did or ''} 内容，无法证明不跨图依赖或引用待对齐集合")]
    ref_d, ref_t = drawing_cross_targets(block)
    if dep_hits := sorted((ref_d & p_d) | (ref_t & p_t)):
        return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture", f"跨图依赖或入口引用指向待对齐集合 {dep_hits}，须待被依赖方对齐完成后再注册")]
    if not (is_existing or (isinstance(block, Mapping) and _is_rev(block.get("revision")) and int(block["revision"]) >= 2)):
        return []
    if pend.get("reqs") or pend.get("acs"):
        if block is None or prior_block is None:
            return [drawing_finding(CODE_ALIGN_REQUIRED, "/revision" if block is not None else "/scope", f"缺少既有图纸 {did or ''} 候选块或可信上一版注册文档，无法证明未增改或删除锥覆盖条款")]
        cand_r, cand_a = _changed_drawing_refs(block, prior_block)
        if touched := sorted((cand_r & set(pend.get("reqs") or ())) | (cand_a & set(pend.get("acs") or ()))):
            return [drawing_finding(CODE_ALIGN_REQUIRED, "/scope", f"既有图纸 {did or ''} 新版本涉及锥覆盖条款 {touched}，必须走 drawing amend --reason align 并落 impact@2")]
    if p_m and (modules is None or (hit_m := sorted(set(modules) & p_m))):
        return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture/modules", "读不到模块集合，无法证明与待对齐模块无交集" if modules is None else f"既有图纸 {did or ''} 涉及待对齐模块 {hit_m}，必须走 drawing amend --reason align")]
    return []

def validate_retires(task: Mapping[str, Any], path: str = "/declarations/retires") -> list[dict[str, str]]:
    """校验 ``kind: "align"`` 的 ``declarations.retires[]`` 四谓词闭集与形状。"""
    decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
    if "retires" not in decl:
        return [drawing_finding(CODE_RETIRE_REQUIRED, path, "kind:\"align\" 任务必须声明非空 declarations.retires[]")] if task.get("kind") == "align" else []
    raw = decl.get("retires")
    if not isinstance(raw, list) or not raw:
        return [drawing_finding(CODE_RETIRE_REQUIRED, path, "declarations.retires 必须是非空对象数组")]
    out: list[dict[str, str]] = []
    for idx, it in enumerate(raw):
        sub = f"{path}/{idx}"
        if not isinstance(it, Mapping):
            out.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "retires 条目必须是对象"))
        elif not isinstance(k := it.get("kind"), str) or k not in RETIRE_KINDS:
            out.append(drawing_finding(CODE_RETIRE_REQUIRED, f"{sub}/kind", f"retires 谓词只允许 {sorted(RETIRE_KINDS)}，实际 {it.get('kind')!r}"))
        elif (k == "absent_symbol" and not (set(it) == {"kind", "path", "symbol"} and is_safe_rel_path(it.get("path")) and isinstance(it.get("symbol"), str) and _SYMBOL_RE.fullmatch(it["symbol"]) is not None)) or (k == "absent_literal" and not (set(it) == {"kind", "path", "literal"} and is_safe_rel_path(it.get("path")) and isinstance(lit := it.get("literal"), str) and len(lit) >= 3 and lit.strip())) or (k == "absent_file" and not (set(it) == {"kind", "path"} and is_safe_rel_path(it.get("path")))) or (k == "additive_only" and set(it) != {"kind"}):
            out.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, f"{k} 谓词字段缺失、多余或格式非法"))
    return out

def has_additive_only(task: Mapping[str, Any]) -> bool:
    decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
    return isinstance(raw := decl.get("retires"), list) and any(isinstance(i, Mapping) and i.get("kind") == "additive_only" for i in raw)
def _is_cases_append_only(old_ac: Mapping[str, Any], new_ac: Mapping[str, Any]) -> bool:
    ov, nv = old_ac.get("verify"), new_ac.get("verify")
    if canonical_bytes({k: v for k, v in old_ac.items() if k != "verify"}) != canonical_bytes({k: v for k, v in new_ac.items() if k != "verify"}) or not (isinstance(ov, Mapping) and isinstance(nv, Mapping) and ov.get("kind") == "cases" and nv.get("kind") == "cases") or canonical_bytes({k: v for k, v in ov.items() if k != "cases"}) != canonical_bytes({k: v for k, v in nv.items() if k != "cases"}):
        return False
    oc, nc = ov.get("cases"), nv.get("cases")
    return isinstance(oc, list) and isinstance(nc, list) and len(nc) >= len(oc) and canonical_bytes(nc[:len(oc)]) == canonical_bytes(oc)

def is_additive_only(prev_prd: Mapping[str, Any], curr_prd: Mapping[str, Any], req_refs: Iterable[str], ac_refs: Iterable[str]) -> tuple[bool, list[str]]:
    r_list, a_list = _str_list(req_refs), _str_list(ac_refs)
    if not r_list and not a_list:
        return False, ["align 任务未认领任何 REQ/AC，无法证明 additive_only"]
    if slice_digest.verify_upstream_pin("prd", prev_prd, curr_prd, {"req_refs": r_list, "ac_refs": a_list}).equivalent:
        return True, []
    old_r, new_r = slice_digest._keyed(prev_prd.get("requirements"), "req_id"), slice_digest._keyed(curr_prd.get("requirements"), "req_id")
    old_a, new_a = slice_digest._keyed(prev_prd.get("acceptance"), "ac_id"), slice_digest._keyed(curr_prd.get("acceptance"), "ac_id")
    old_g, new_g = slice_digest._glossary_terms(prev_prd.get("glossary")), slice_digest._glossary_terms(curr_prd.get("glossary"))
    reasons, check_acs = [], set(a_list)
    for rid in (r for r in r_list if r in old_r):
        if rid not in new_r:
            reasons.append(f"既有需求 {rid} 被删除")
            continue
        o_req, n_req = old_r[rid], new_r[rid]
        ov, nv = o_req.get("acceptance") or [], n_req.get("acceptance") or []
        if canonical_bytes({k: v for k, v in o_req.items() if k != "acceptance"}) != canonical_bytes({k: v for k, v in n_req.items() if k != "acceptance"}):
            reasons.append(f"既有需求 {rid} 正文或元信息被修改")
        if not (isinstance(ov, list) and isinstance(nv, list) and len(nv) >= len(ov) and canonical_bytes(nv[:len(ov)]) == canonical_bytes(ov) and all(isinstance(x, str) and x not in old_a and x in new_a for x in nv[len(ov):])):
            reasons.append(f"既有需求 {rid} 的 acceptance 修改/删除了既有项或关联了已存在的 AC")
        stmt = o_req.get("statement") if isinstance(o_req.get("statement"), str) else ""
        reasons.extend(f"既有需求 {rid} 引用的术语 {term} 被修改或删除" for term, o_val in sorted(old_g.items()) if term in stmt and new_g.get(term) != o_val)
        check_acs.update(a for a in ov if isinstance(a, str))
    for aid in (a for a in sorted(check_acs) if a in old_a):
        if aid not in new_a:
            reasons.append(f"既有验收 {aid} 被删除")
        elif canonical_bytes(old_a[aid]) != canonical_bytes(new_a[aid]) and not _is_cases_append_only(old_a[aid], new_a[aid]):
            reasons.append(f"既有验收 {aid} 被修改（非 cases 末尾纯追加）")
    return not reasons, reasons

def _attr_chain(node: ast.AST | None) -> tuple[str, ...] | None:
    return (node.id,) if isinstance(node, ast.Name) else ((*base, node.attr) if isinstance(node, ast.Attribute) and (base := _attr_chain(node.value)) is not None else None)
def _target_binds(node: ast.AST | None, parts: tuple[str, ...]) -> bool:
    return _attr_chain(node) == parts or (isinstance(node, (ast.Tuple, ast.List)) and any(_target_binds(e, parts) for e in node.elts)) or (isinstance(node, ast.Starred) and _target_binds(node.value, parts))
def _header_exprs(node: ast.AST) -> list[ast.AST]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        a = node.args
        ann = [x.annotation for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, *((a.vararg,) if a.vararg else ()), *((a.kwarg,) if a.kwarg else ())) if x.annotation is not None]
        return [*node.decorator_list, *a.defaults, *(d for d in a.kw_defaults if d is not None), *ann, *((node.returns,) if node.returns is not None else ()), *getattr(node, "type_params", ())]
    return [*node.args.defaults, *(d for d in node.args.kw_defaults if d is not None)] if isinstance(node, ast.Lambda) else ([*node.decorator_list, *node.bases, *node.keywords, *getattr(node, "type_params", ())] if isinstance(node, ast.ClassDef) else [])

def _same_scope_walrus(nodes: Sequence[ast.AST], name: str) -> bool:
    stack = list(nodes)
    while stack:
        cur = stack.pop()
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            stack.extend(_header_exprs(cur))
        elif isinstance(cur, ast.NamedExpr) and isinstance(cur.target, ast.Name) and cur.target.id == name:
            return True
        else:
            stack.extend(ast.iter_child_nodes(cur))
    return False

def _body_has_parts(stmts: Sequence[ast.stmt], parts: tuple[str, ...]) -> bool:
    head, rest, queue = parts[0], parts[1:], list(stmts)
    while queue:
        n = queue.pop(0)
        if isinstance(n, ast.ClassDef) and n.name == head and (not rest or _body_has_parts(n.body, rest)):
            return True
        queue.extend((*n.body, *n.orelse) if isinstance(n, (ast.If, ast.While, ast.For, ast.AsyncFor)) else n.body if isinstance(n, (ast.With, ast.AsyncWith)) else (*n.body, *n.orelse, *n.finalbody, *(s for h in n.handlers for s in h.body)) if isinstance(n, (ast.Try, ast.TryStar)) else [s for c in n.cases for s in c.body] if isinstance(n, ast.Match) else ())
        if (isinstance(n, (ast.For, ast.AsyncFor)) and _target_binds(n.target, parts)) or (isinstance(n, (ast.With, ast.AsyncWith)) and any(_target_binds(it.optional_vars, parts) for it in n.items)) or (isinstance(n, ast.Assign) and any(_target_binds(t, parts) for t in n.targets)) or (isinstance(n, (ast.AnnAssign, ast.AugAssign)) and _target_binds(n.target, parts)):
            return True
        if not rest and ((isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == head) or (isinstance(n, ast.TypeAlias) and n.name.id == head) or (isinstance(n, (ast.Try, ast.TryStar)) and any(h.name == head for h in n.handlers)) or (isinstance(n, ast.Match) and any((isinstance(p, (ast.MatchAs, ast.MatchStar)) and p.name == head) or (isinstance(p, ast.MatchMapping) and p.rest == head) for c in n.cases for p in ast.walk(c.pattern))) or (isinstance(n, (ast.Import, ast.ImportFrom)) and any((a.asname or a.name.split(".", 1)[0]) == head for a in n.names)) or _same_scope_walrus(_header_exprs(n) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else [n], head)):
            return True
    return False

def ast_has_symbol(source_text: str, symbol: str) -> bool:
    """用 AST 检查源码中是否仍存在指定顶层或点分符号（语法错直接上抛以 fail-closed）。"""
    return _body_has_parts(ast.parse(source_text).body, tuple(symbol.split(".")))

__all__ = ["CODE_ALIGN_REQUIRED", "CODE_RETIRE_REQUIRED", "RETIRE_KINDS", "affected_drawing_hold", "align_claimed_acs", "ast_has_symbol", "check_drawing_policy", "dispatch_conflicts", "drawing_cross_targets", "has_additive_only", "has_align_task", "has_new_align_work", "is_additive_only", "is_cleared", "is_existing_drawing", "is_safe_rel_path", "pending", "pinned_at_head", "validate_retires"]
