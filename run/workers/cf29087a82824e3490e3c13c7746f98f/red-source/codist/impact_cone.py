"""钉死输入的契约冲击锥服务与 CLI（M7B T3 / REQ-153 / codist/impact@2）。

    python -m codist.impact_cone check [--pair PRD-0001.rev35__ARCH-0001.rev26] [--root .] [--json]
    python -m codist.impact_cone record --prd-rev 35 --arch-rev 26 ... [--write] [--root .] [--json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import arch_snapshot, impact_cone_inputs as cone_io
from .arch_schema import content_digest as arch_digest, parse as parse_arch
from .canonical import content_hash
from .impact_points import (
    CODE_MISMATCH, SCHEMA_V1, SCHEMA_V2, cone_digest, diff_blocks, drawing_refs,
    drawings_modules_index, has_scope, is_rev, mk_finding as _finding, mod_refs,
    pair_blocks, registered_arch, reverse_closure, second_order_targets, sort_inputs,
    task_modules, validate_v2_fields, validate_v2_record_common, verify_contract_break,
)

_PAIR_RE = re.compile(r"^([A-Za-z0-9_-]+)\.rev(\d+)__([A-Za-z0-9_-]+)\.rev(\d+)\Z")
_T0_INPLACE_UPGRADE_PAIRS = frozenset({"PRD-0001.rev35__ARCH-0001.rev26", "PRD-0001.rev36__ARCH-0001.rev27"})
_pair_stem = lambda p: f"{p['prd_id']}.rev{p['prd_rev']}__{p['arch_id']}.rev{p['arch_rev']}"
_can_inplace_upgrade = lambda p, old, rev: rev == 1 and old.get("schema") == SCHEMA_V1 and _pair_stem(p) in _T0_INPLACE_UPGRADE_PAIRS

def pair_requires_v2(root: str | Path, events: Iterable[Mapping[str, Any]] | None, value: Mapping[str, Any]) -> bool:
    if not events:
        return False
    status, b1, b2 = cone_io.load_prd_pair_for_gate(root, events, value)
    return True if status == "corrupt" else (False if (status != "ok" or b1 is None or b2 is None) else any(mod_refs(b1, b2)))

def pinned_drawings_index(root: str | Path, record: Mapping[str, Any], *, events: Iterable[Mapping[str, Any]] | None = None) -> dict[str, list[str]] | None:
    cone = record.get("cone") if isinstance(record.get("cone"), Mapping) else {}
    if not isinstance(inputs := cone.get("inputs"), list) or not inputs:
        return None
    bundle = cone_io.load_pinned_inputs(root, inputs, events=events, head_pair=record.get("pair"))
    return None if (bundle["ledger_errors"] or bundle["missing"]) else drawings_modules_index(bundle["drawings"])

def _finish_cone(ordered: list[dict[str, Any]], status: str, fo: dict[str, list[str]], so: dict[str, list[str]], lseq: Any, bp: Mapping[str, Any] | None) -> dict[str, Any]:
    cone: dict[str, Any] = {"inputs": ordered, "status": status, "first_order": fo, "second_order": so, **({"ledger_seq": lseq} if is_rev(lseq) else {}), **({"base_pair": dict(bp)} if bp is not None else {})}
    cone["sha256"] = cone_digest(cone)
    return cone

def compute(inputs_bundle: Mapping[str, Any]) -> dict[str, Any]:
    """只接受显式输入包，计算一阶（旧并新认领）与二阶反向闭包及确定性 sha256。"""
    ordered, lseq = sort_inputs(inputs_bundle.get("inputs") or ()), inputs_bundle.get("ledger_seq")
    in_keys = {(i["kind"], i["id"], i["rev"]) for i in ordered}
    bp = inputs_bundle.get("base_pair") if (inputs_bundle.get("pin_base_pair") and isinstance(inputs_bundle.get("base_pair"), Mapping)) else None
    base_prd, head_prd, ok_p = pair_blocks(inputs_bundle, "prd", in_keys)
    base_arch, head_arch, ok_a = pair_blocks(inputs_bundle, "arch", in_keys)
    if inputs_bundle.get("missing") or not (ok_p and ok_a and isinstance(base_prd, Mapping) and isinstance(head_prd, Mapping) and isinstance(base_arch, Mapping) and isinstance(head_arch, Mapping)):
        return _finish_cone(ordered, "degraded_unknown", {"reqs": [], "acs": [], "components": [], "drawings": [], "tasks": [], "modules": []}, {"drawings": [], "tasks": [], "modules": [], "adrs": []}, lseq, bp)
    mr, ma = mod_refs(base_prd, head_prd)
    req_set, ac_set, ac_parents = set(mr), set(ma), {}
    for pdoc in (base_prd, head_prd):
        for r in (r for r in (pdoc.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)):
            for a in (a for a in (r.get("acceptance") or ()) if isinstance(a, str)):
                ac_parents.setdefault(a, set()).add(r["req_id"])
    ac_parent_reqs = {r for a in ma for r in ac_parents.get(a, ())}
    drw_versions: dict[str, list[Mapping[str, Any]]] = {}
    for (did, _rev), doc in sorted((inputs_bundle.get("drawings") or {}).items()):
        drw_versions.setdefault(str(did), []).append(doc)
    fo_c, fo_d, fo_t, fo_m, cl_r, cl_a = set(), set(), set(), set(), set(), set()
    for adoc in (base_arch, head_arch):
        for comp in (c for c in (adoc.get("components") or ()) if isinstance(c, Mapping) and isinstance(c.get("id"), str)):
            if (creqs := {r for r in (comp.get("req_refs") or ()) if isinstance(r, str)}) & (req_set | ac_parent_reqs):
                fo_c.add(comp["id"])
                cl_r.update(creqs & req_set)
                cl_a.update(a for a in ma if creqs & ac_parents.get(a, set()))
    for did, docs in sorted(drw_versions.items()):
        hit_any, hit_m, all_d_mods = False, set(), set()
        for doc in docs:
            dr, da = drawing_refs(doc)
            if not ((dr & req_set) or (da & ac_set)):
                continue
            hit_any = True
            cl_r.update(dr & req_set)
            cl_a.update(da & ac_set)
            d_mods = {m["id"] for m in ((doc.get("architecture") or {}).get("modules") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str)}
            all_d_mods.update(d_mods)
            for t in (t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str) and isinstance(t.get("traces"), Mapping)):
                if ({r for r in (t["traces"].get("req_refs") or ()) if isinstance(r, str)} & req_set or {a for a in (t["traces"].get("ac_refs") or ()) if isinstance(a, str)} & ac_set):
                    fo_t.add(f"{did}/{t['task_id']}")
                    hit_m.update(task_modules(t, d_mods))
        if hit_any:
            fo_d.add(did)
            fo_m.update(hit_m or all_d_mods)
    status = "degraded_unknown" if (any(not has_scope(doc) for docs in drw_versions.values() for doc in docs) or (req_set - cl_r) or (ac_set - cl_a)) else "complete"
    mod_comps: dict[str, set[str]] = {}
    for adoc in (base_arch, head_arch):
        for m in (m for m in (adoc.get("modules") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str) and isinstance(m.get("component"), str)):
            mod_comps.setdefault(m["id"], set()).add(m["component"])
    ad, at, all_m = reverse_closure(drw_versions, fo_d, fo_t, fo_m, same_comp_mods={m for m, cs in mod_comps.items() if cs & fo_c})
    adrs = {adr["id"] for adoc in (base_arch, head_arch) for adr in (adoc.get("adrs") or ()) if isinstance(adr, Mapping) and isinstance(adr.get("id"), str) and ((set(adr.get("req_refs") or ()) & req_set) or (set(adr.get("components") or ()) & fo_c) or (set(adr.get("modules") or ()) & all_m) or any(re.search(rf"\b{re.escape(r)}\b", " ".join(str(adr.get(k) or "") for k in ("gap", "options", "decision", "revisit"))) for r in req_set | ac_set))}
    return _finish_cone(ordered, status, {"reqs": mr, "acs": ma, "components": sorted(fo_c), "drawings": sorted(fo_d), "tasks": sorted(fo_t), "modules": sorted(fo_m)}, {"drawings": sorted(ad - fo_d), "tasks": sorted(at - fo_t), "modules": sorted(all_m - fo_m), "adrs": sorted(adrs)}, lseq, bp)

def _prior_v2_min_seq(base: Path, rec_pair: Mapping[str, Any], rec_rev: Any, records: Sequence[Mapping[str, Any]] | None) -> tuple[int | None, list[dict[str, str]]]:
    if not is_rev(rec_rev) or rec_rev <= 1:
        return None, []
    pool, scan_errs = (list(records), []) if records is not None else cone_io.scan_impacts(base)
    if scan_errs:
        return None, scan_errs
    priors = [r for r in pool if r.get("pair") == rec_pair and r.get("schema") == SCHEMA_V2 and is_rev(r.get("revision")) and int(r["revision"]) < int(rec_rev)]
    seqs = [c.get("ledger_seq") for r in priors if isinstance(c := r.get("cone"), Mapping)]
    if len(seqs) != len(priors) or any(not is_rev(s) for s in seqs):
        return None, [_finding(CODE_MISMATCH, "/cone/ledger_seq", "同 pair 前一 impact@2 缺少合法 cone.ledger_seq，无法确认序号单调性")]
    return (max(int(s) for s in seqs) if seqs else None), []

def verify_record(root: str | Path, record: Mapping[str, Any], *, events: Iterable[Mapping[str, Any]] | None = None, records: Sequence[Mapping[str, Any]] | None = None, require_head: bool = False) -> list[dict[str, str]]:
    if record.get("schema") != SCHEMA_V2:
        return [_finding("E_IMPACT_SHAPE", "/schema", f"冲击锥校验要求 {SCHEMA_V2}，实际 {record.get('schema')!r}")]
    if shape := validate_v2_fields(record):
        return shape
    cone, rec_pair = record["cone"], (record.get("pair") if isinstance(record.get("pair"), Mapping) else {})
    ordered = sort_inputs(cone["inputs"])
    if len({(r["kind"], r["id"], r["rev"]) for r in ordered}) != len(ordered):
        return [_finding(CODE_MISMATCH, "/cone/inputs", "cone.inputs 对同一对象存在冲突哈希")]
    ev_list, err = (list(events), None) if events is not None else cone_io.read_events(root)
    if err is not None:
        return [_finding(CODE_MISMATCH, "/ledger", err)]
    min_seq, prior_errs = _prior_v2_min_seq(Path(root), rec_pair, record.get("revision"), records)
    if prior_errs:
        return prior_errs
    exp_in, base_pair, anchor, exp_errs = cone_io.expected_inputs_at(ev_list or (), rec_pair, ledger_seq=cone.get("ledger_seq"), min_ledger_seq=min_seq, require_head=require_head)
    if exp_errs or exp_in is None or base_pair is None:
        return [_finding(CODE_MISMATCH, "/cone/ledger_seq" if any("ledger_seq" in e for e in exp_errs) else "/cone/inputs", "；".join(exp_errs) or "无法确定权威输入清单")]
    if "base_pair" in cone and cone["base_pair"] != base_pair:
        return [_finding(CODE_MISMATCH, "/cone/base_pair", f"cone.base_pair 与账本权威上一对 {base_pair} 不一致")]
    if ordered != exp_in:
        return [_finding(CODE_MISMATCH, "/cone/inputs", f"cone.inputs 与账本 seq={anchor} 权威完整输入清单不一致")]
    bundle = cone_io.load_pinned_inputs(root, ordered, events=ev_list, head_pair=rec_pair, base_pair=base_pair, ledger_seq=cone.get("ledger_seq"), pin_base_pair=("base_pair" in cone))
    if bundle["ledger_errors"] or bundle["missing"]:
        return [_finding(CODE_MISMATCH, "/cone/inputs", "；".join(bundle["ledger_errors"]) or f"钉死快照缺失或哈希不符：{bundle['missing']}")]
    recomputed = compute(bundle)
    if any(recomputed[k] != cone[k] for k in ("sha256", "status", "first_order", "second_order")):
        return [_finding(CODE_MISMATCH, "/cone/sha256", f"cone.sha256 与重算值不符（记录 {cone['sha256']}，重算 {recomputed['sha256']}）")]
    return verify_contract_break(record, recomputed, lambda evp: cone_io.evidence_exists(root, evp))

def check_repo(root: str | Path = ".", *, pair_spec: str | None = None, events: Iterable[Mapping[str, Any]] | None = None) -> list[dict[str, str]]:
    base = Path(root)
    ev_list, err = (list(events), None) if events is not None else cone_io.read_events(base)
    if err is not None:
        return [_finding(CODE_MISMATCH, "/ledger", err)]
    records, findings = cone_io.scan_impacts(base)
    if pair_spec is not None:
        if (m := _PAIR_RE.fullmatch(pair_spec.strip())) is None:
            return [_finding("E_IMPACT_SHAPE", "/pair", f"非法 --pair 格式：{pair_spec!r}")]
        want = {"prd_id": m.group(1), "prd_rev": int(m.group(2)), "arch_id": m.group(3), "arch_rev": int(m.group(4))}
        if not (matched := [r for r in records if r.get("pair") == want]):
            return findings + [_finding("E_IMPACT_MISSING", "/pair", f"{pair_spec} 缺少影响面记录")]
        revs = [r.get("revision") for r in matched]
        if any(not is_rev(rv) for rv in revs) or len(set(revs)) != len(revs):
            return findings + [_finding("E_IMPACT_DUP_REVISION", "/revision", f"{pair_spec} 存在重复或非法 revision")]
        best = max(matched, key=lambda r: int(r["revision"]))
        if best.get("schema") != SCHEMA_V2:
            return findings + [_finding("E_IMPACT_SHAPE", "/schema", f"{pair_spec} 仍为只读 {best.get('schema')}，须升 {SCHEMA_V2}")]
        return findings + verify_record(base, best, events=ev_list, records=records)
    return findings + [f for rec in records if rec.get("schema") == SCHEMA_V2 for f in verify_record(base, rec, events=ev_list, records=records)]

def write_record(root: str | Path, record: Mapping[str, Any]) -> Path:
    problems = validate_v2_record_common(record) + verify_record(root, record, require_head=True) + verify_content(root, record)
    if problems:
        raise ValueError(f"{problems[0]['code']}: {problems[0]['message']}")
    return _write_record_unchecked(root, record)


def _write_record_unchecked(root: str | Path, record: Mapping[str, Any]) -> Path:
    if record.get("schema") != SCHEMA_V2:
        raise ValueError(f"{SCHEMA_V1} 仅只读兼容，不得新建；必须使用 {SCHEMA_V2}")
    p, rev = record["pair"], int(record.get("revision", 1))
    target = Path(root) / "arch" / "impacts" / (f"{_pair_stem(p)}.json" if rev == 1 else f"{_pair_stem(p)}.r{rev}.json")
    if target.is_file():
        try:
            old = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError):
            old = None
        if isinstance(old, dict) and old == dict(record):
            return target
        if not (isinstance(old, dict) and _can_inplace_upgrade(p, old, rev)):
            raise FileExistsError(f"{target.as_posix()} 已存在不同内容的影响面记录，禁止覆盖")
    return cone_io.write_json_atomic(target, record)

class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)

def compute_diff(root: str | Path, *, arch_id: str, from_rev: int, to_rev: int, events: Iterable[Mapping[str, Any]] | None = None, candidate: dict[str, Any] | None = None, drawings: Mapping[str, Iterable[str]] | None = None) -> tuple[dict[str, Any] | None, bool]:
    base_text, head_text = arch_snapshot.body_for(root, arch_id, from_rev), (None if candidate is not None else arch_snapshot.body_for(root, arch_id, to_rev))
    if base_text is None or (candidate is None and head_text is None):
        return None, False
    (base_blk, base_fnd), (head_blk, head_fnd) = parse_arch(base_text), ((candidate, []) if candidate is not None else parse_arch(head_text or ""))
    if base_blk is None or base_fnd or head_blk is None or head_fnd:
        return None, False
    if events is not None and any((p := registered_arch(events, arch_id).get(rev)) is None or arch_digest(dict(blk)) != p.get("arch_hash") for rev, blk in ([(from_rev, base_blk)] + ([] if candidate is not None else [(to_rev, head_blk)]))):
        return None, False
    return diff_blocks(base_blk, head_blk, drawings=drawings), True

def verify_content(root: str | Path, record: Mapping[str, Any], events: Iterable[Mapping[str, Any]] | None = None, *, candidate: dict[str, Any] | None = None, drawings_loader: Callable[[str | Path], Mapping[str, Iterable[str]]] | None = None) -> list[dict[str, str]]:
    rp, ev = (record.get("pair") if isinstance(record.get("pair"), Mapping) else {}), (record.get("evidence") if isinstance(record.get("evidence"), Mapping) else {})
    diff, aid, arev = (ev.get("diff") if isinstance(ev.get("diff"), Mapping) else None), rp.get("arch_id"), rp.get("arch_rev")
    if diff is None or not isinstance(aid, str) or not is_rev(arev) or (prev := cone_io.previous_arch_rev(root, events, aid, int(arev))) is None:
        return []
    drw = pinned_drawings_index(root, record, events=events) if record.get("schema") == SCHEMA_V2 else (drawings_loader(root) if drawings_loader is not None else None)
    if record.get("schema") == SCHEMA_V2 and drw is None:
        return [_finding("E_IMPACT_EVIDENCE", "/evidence/diff", "impact@2 钉死图纸快照不可读或账本核验失败，diff 无法复核")]
    recomputed, avail = compute_diff(root, arch_id=aid, from_rev=prev, to_rev=int(arev), events=events, candidate=candidate, drawings=drw)
    if not avail or recomputed is None:
        return [_finding("E_IMPACT_EVIDENCE", "/evidence/diff", f"拿不到（或核不过）{aid} rev{prev}/rev{arev} 的正文，diff 无法按内容复核：按不合规处理（先补快照再判定）")]
    return [] if recomputed == diff else [_finding("E_IMPACT_EVIDENCE", "/evidence/diff", "记录里的 diff 与按内容重算的结果不一致：候选集必须由确定性 diff 得到")]

def _next_revision(root: Path, record: Mapping[str, Any]) -> int:
    if not (matched := [r for r in cone_io.scan_impacts(root)[0] if r.get("pair") == record["pair"]]):
        return 1
    latest = max(matched, key=lambda r: r.get("revision", 0) if isinstance(r.get("revision"), int) else 0)
    lrev = int(latest.get("revision") or 1)
    return 1 if _can_inplace_upgrade(record["pair"], latest, lrev) else (lrev if {k: v for k, v in latest.items() if k != "revision"} == {k: v for k, v in record.items() if k != "revision"} else lrev + 1)

def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(prog="python -m codist.impact_cone", description="钉死输入的契约冲击锥与 impact@2")
    sub = parser.add_subparsers(dest="command", required=True)
    p_chk = sub.add_parser("check", help="按 cone.inputs[] 校验 impact@2 记录")
    p_chk.add_argument("--pair", default=None)
    p_chk.add_argument("--root", default=".")
    p_chk.add_argument("--json", action="store_true")
    p_rec = sub.add_parser("record", help="计算冲击锥并生成 codist/impact@2 记录")
    p_rec.add_argument("--root", default=".")
    p_rec.add_argument("--prd-id", default="PRD-0001")
    p_rec.add_argument("--prd-rev", type=int, required=True)
    p_rec.add_argument("--arch-id", default="ARCH-0001")
    p_rec.add_argument("--arch-rev", type=int, required=True)
    p_rec.add_argument("--base-prd-rev", type=int, default=0)
    p_rec.add_argument("--base-arch-rev", type=int, default=0)
    p_rec.add_argument("--level", required=True, choices=("none", "minor", "major"))
    p_rec.add_argument("--milestones", default="")
    p_rec.add_argument("--summary", required=True)
    p_rec.add_argument("--rationale", required=True)
    p_rec.add_argument("--decided-by", default="supervisor")
    p_rec.add_argument("--capability-ref", default="")
    p_rec.add_argument("--at", required=True)
    p_rec.add_argument("--schema", default=SCHEMA_V2)
    p_rec.add_argument("--defenses", default=None)
    p_rec.add_argument("--write", action="store_true")
    p_rec.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        print(f"E_USAGE: {exc}", file=sys.stderr)
        return 3
    root = Path(args.root)
    if args.command == "check":
        findings = check_repo(root, pair_spec=args.pair)
        print(json.dumps(findings, ensure_ascii=False, indent=2)) if args.json else ([print(f"{i['code']} {i['path']}: {i['message']}") for i in findings] or print(f"impact@2 校验通过（{args.pair or '全仓'}）"))
        return 0 if not findings else 2
    if args.schema != SCHEMA_V2:
        err = [_finding("E_IMPACT_SHAPE", "/schema", f"{SCHEMA_V1} 仅只读兼容，不得新建；必须使用 {SCHEMA_V2}")]
        print(json.dumps(err, ensure_ascii=False, indent=2) if args.json else f"{err[0]['code']} {err[0]['path']}: {err[0]['message']}")
        return 2
    events, lerr = cone_io.read_events(root)
    hp = {"prd_id": args.prd_id, "prd_rev": args.prd_rev, "arch_id": args.arch_id, "arch_rev": args.arch_rev}
    auth_bp = None if lerr else cone_io.authoritative_base_pair(events or (), hp)
    bp = {"prd_id": args.prd_id, "prd_rev": args.base_prd_rev or (auth_bp["prd_rev"] if auth_bp else max(1, args.prd_rev - 1)), "arch_id": args.arch_id, "arch_rev": args.base_arch_rev or (auth_bp["arch_rev"] if auth_bp else max(1, args.arch_rev - 1))}
    bundle = cone_io.load_cone_inputs(root, base_pair=bp, head_pair=hp, events=events)
    cone, drw_idx = compute(bundle), drawings_modules_index(bundle["drawings"])
    prev_a = cone_io.previous_arch_rev(root, events, hp["arch_id"], hp["arch_rev"])
    diff_val, verified = compute_diff(root, arch_id=hp["arch_id"], from_rev=prev_a, to_rev=hp["arch_rev"], events=events, drawings=drw_idx) if prev_a is not None else ((diff_blocks(b_a, h_a, drawings=drw_idx), True) if ((b_a := bundle["arch"].get((bp["arch_id"], bp["arch_rev"]))) and (h_a := bundle["arch"].get((hp["arch_id"], hp["arch_rev"])))) else (None, False))
    diff = diff_val if diff_val is not None else {"components": {"added": [], "removed": []}, "modules": {"added": [], "removed": [], "relayered": []}, "drawings": {"affected": []}, "flags": []}
    td = json.loads(Path(args.defenses).read_text(encoding="utf-8")) if args.defenses else {"contract_break": [], "scope_drift": "", "silent_degrade": ""}
    record: dict[str, Any] = {
        "schema": SCHEMA_V2, "pair": hp, "level": args.level,
        "affected": {"components": sorted(set(cone["first_order"]["components"]) | set(diff["components"]["added"]) | set(diff["components"]["removed"])), "modules": sorted(set(cone["first_order"]["modules"]) | set(diff["modules"]["added"]) | set(diff["modules"]["removed"]) | {i["id"] for i in diff["modules"]["relayered"]}), "milestones": sorted({s.strip() for s in args.milestones.split(",") if s.strip()}), "drawings": sorted(set(cone["first_order"]["drawings"]) | set(diff["drawings"]["affected"]))},
        "evidence": {"diff_sha256": content_hash(diff), "summary": args.summary, "diff": diff, "verified_content": verified},
        "rationale": args.rationale, "decided_by": args.decided_by, "at": args.at, "revision": 1,
        "cone": cone, "three_defenses": td, "source_callers_hint": cone_io.source_callers_hint(root, cone["first_order"]["modules"]),
        **({"capability_ref": args.capability_ref} if args.capability_ref else {}),
    }
    record["revision"] = _next_revision(root, record)
    findings = validate_v2_record_common(record) + verify_record(root, record, events=events, require_head=True) + verify_content(root, record, events=events)
    print(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
    if findings:
        [print(f"{i['code']} {i['path']}: {i['message']}", file=sys.stderr) for i in findings]
        return 2
    if args.write:
        write_record(root, record)
    return 0

if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
