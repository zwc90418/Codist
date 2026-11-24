"""冲击锥 IO 装载：钉死输入清单、权威基线核验与 AST 反向导入提示（M7B T3，io 层）。"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from . import arch_layers, arch_snapshot
from .arch_schema import content_digest as arch_digest, parse as parse_arch
from .canonical import prd_hash, sha256_hex
from .drawing_parse import parse_document as parse_drawing
from .drawing_schema import drawing_hash
from .impact_points import SCHEMA_V1, SCHEMA_V2, has_scope, is_rev, mk_finding, registered_arch, sort_inputs
from .ledger_store import Ledger
from .prd_parse import parse_document as parse_prd

def _ledger_index(events: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str, int], dict[str, Any]]:
    idx: dict[tuple[str, str, int], dict[str, Any]] = {}
    for ev in events:
        if not isinstance(ev, Mapping) or not isinstance(p := ev.get("payload"), Mapping):
            continue
        et, seq, pin = ev.get("type"), ev.get("seq"), (p.get("prd") if isinstance(p.get("prd"), Mapping) else {})
        if et == "prd.registered" and isinstance(p.get("prd_id"), str) and is_rev(p.get("revision")):
            idx[("prd", p["prd_id"], int(p["revision"]))] = {"hash": p.get("prd_hash"), "seq": seq, "req_count": p.get("req_count", 0)}
        elif et == "arch.registered" and isinstance(p.get("arch_id"), str) and is_rev(p.get("revision")):
            idx[("arch", p["arch_id"], int(p["revision"]))] = {"hash": p.get("arch_hash"), "seq": seq, "prd_rev": pin.get("rev")}
        elif et == "drawing.validated" and isinstance(p.get("drawing_id"), str) and is_rev(p.get("revision")):
            idx[("drawing", p["drawing_id"], int(p["revision"]))] = {"hash": p.get("drawing_hash"), "json_hash": p.get("json_hash"), "seq": seq, "prd_rev": pin.get("rev")}
    return idx

def _scope_from_traces(doc: Mapping[str, Any]) -> dict[str, list[str]] | None:
    tasks = doc.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        return None
    reqs: set[str] = set()
    acs: set[str] = set()
    for t in tasks:
        if not isinstance(t, dict) or not isinstance(tr := t.get("traces"), dict):
            return None
        rr, ar = tr.get("req_refs"), tr.get("ac_refs")
        if not (isinstance(rr, list) and isinstance(ar, list) and all(isinstance(x, str) and x.strip() for x in rr) and all(isinstance(x, str) and x.strip() for x in ar)):
            return None
        reqs.update(rr)
        acs.update(ar)
    return {"req_refs": sorted(reqs), "ac_refs": sorted(acs)} if (reqs and acs) else None

def _load_one(root: Path, kind: str, oid: str, rev: int, exp: str | None = None, jhash: str | None = None, working: bool = False) -> tuple[dict[str, Any] | None, str | None]:
    if kind == "prd":
        for path, is_json in ((root / "prd" / f"{oid}.rev{rev}.json", True), *((root / "prd" / f"{oid}.md", False),) * int(working or exp is not None)):
            try:
                blk, fnd = (json.loads(path.read_text(encoding="utf-8")).get("machine"), []) if is_json else parse_prd(path.read_text(encoding="utf-8"))
                if isinstance(blk, dict) and not fnd and blk.get("prd_id") == oid and blk.get("revision") == rev and ((h := prd_hash(blk)) == exp or exp is None):
                    return blk, h
            except (OSError, ValueError, UnicodeError, AttributeError):
                continue
        return None, None
    if kind == "arch":
        blk, fnd = parse_arch(text) if (text := arch_snapshot.body_for(root, oid, rev)) is not None else (None, [{}])
        return (blk, h) if (isinstance(blk, dict) and not fnd and blk.get("arch_id") == oid and blk.get("revision") == rev and ((h := arch_digest(blk)) == exp or exp is None)) else (None, None)
    for p in (root / "drawings" / f"{oid}.md", root / "drawings" / "archive" / f"{oid}.rev{rev}.md", root / "drawings" / f"{oid}.rev{rev}.md"):
        try:
            blk, fnd = parse_drawing(p.read_text(encoding="utf-8"))
            if isinstance(blk, dict) and not fnd and blk.get("drawing_id") == oid and blk.get("revision") == rev and has_scope(blk) and ((h := drawing_hash(blk)) == exp or exp is None):
                return blk, h
        except (OSError, UnicodeError):
            continue
    try:
        raw = (root / "drawings" / f"{oid}.rev{rev}.json").read_bytes()
        d = json.loads(raw.decode("utf-8"))
        if isinstance(d, dict):
            view = d if has_scope(d) else ({**d, "scope": sc} if (sc := _scope_from_traces(d)) is not None else d)
            if view.get("drawing_id") == oid and view.get("revision") == rev and has_scope(view) and isinstance(h := view.get("drawing_hash"), str) and (exp is None or h == exp) and (jhash is None or sha256_hex(raw) == jhash):
                return view, h
    except (OSError, ValueError, UnicodeError):
        pass
    return None, None

def read_events(root: str | Path) -> tuple[list[dict[str, Any]] | None, str | None]:
    try:
        return list(Ledger(root).verified_events()), None
    except Exception as exc:  # noqa: BLE001 - 账本不可读时 fail-closed
        return None, f"账本不可读或哈希链校验失败：{exc}"

def authoritative_base_pair(events: Iterable[Mapping[str, Any]], head_pair: Mapping[str, Any]) -> dict[str, Any] | None:
    pid, aid, hp, ha, lidx = str(head_pair.get("prd_id") or ""), str(head_pair.get("arch_id") or ""), head_pair.get("prd_rev"), head_pair.get("arch_rev"), _ledger_index(events)
    if not (pid and aid and is_rev(hp) and is_rev(ha) and ("prd", pid, hp) in lidx and ("arch", aid, ha) in lidx):
        return None
    prev_p = max((r for (k, o, r) in lidx if k == "prd" and o == pid and r < hp), default=None)
    prev_a = max((r for (k, o, r) in lidx if k == "arch" and o == aid and r < ha), default=None)
    ppin = lidx[("arch", aid, prev_a)].get("prd_rev") if prev_a is not None else None
    bp_p, bp_a = ((ppin if (is_rev(ppin) and ("prd", pid, ppin) in lidx and ppin <= hp) else (prev_p or hp)), prev_a) if (lidx[("arch", aid, ha)].get("prd_rev") == hp and prev_a is not None) else ((prev_p or hp), ha)
    return None if (bp_p, bp_a) == (hp, ha) else {"prd_id": pid, "prd_rev": bp_p, "arch_id": aid, "arch_rev": bp_a}

def _drawing_revs(lidx: Mapping[tuple[str, str, int], dict[str, Any]], base_prd: int, hp_seq: int | None) -> list[tuple[str, int, dict[str, Any]]]:
    by_did: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for (k, did, rev), meta in lidx.items():
        if k == "drawing":
            by_did.setdefault(did, []).append((rev, meta))
    picked: list[tuple[str, int, dict[str, Any]]] = []
    for did in sorted(by_did):
        revs = sorted(by_did[did], key=lambda x: x[0])
        old = [(r, m) for r, m in revs if (hp_seq is None or (isinstance(m.get("seq"), int) and m["seq"] < hp_seq)) and (not is_rev(m.get("prd_rev")) or int(m["prd_rev"]) <= base_prd)]
        picked.extend(([(did, old[-1][0], old[-1][1])] if old and old[-1][0] != revs[-1][0] else []) + [(did, revs[-1][0], revs[-1][1])])
    return picked

def expected_inputs_at(events: Sequence[Mapping[str, Any]], head_pair: Mapping[str, Any], *, ledger_seq: int | None = None, min_ledger_seq: int | None = None, require_head: bool = False) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None, int | None, list[str]]:
    pid, aid, hp, ha, fidx = str(head_pair.get("prd_id") or ""), str(head_pair.get("arch_id") or ""), head_pair.get("prd_rev"), head_pair.get("arch_rev"), _ledger_index(events)
    hp_m, ha_m = fidx.get(("prd", pid, hp)), fidx.get(("arch", aid, ha))
    if not (hp_m and ha_m and isinstance(hp_m.get("seq"), int) and isinstance(ha_m.get("seq"), int)):
        return None, None, None, [f"{pid}.rev{hp}__{aid}.rev{ha} 未在账本注册"]
    pair_seq, max_seq = max(int(hp_m["seq"]), int(ha_m["seq"])), max((int(ev["seq"]) for ev in events if isinstance(ev, Mapping) and isinstance(ev.get("seq"), int)), default=0)
    low_seq = max(pair_seq, min_ledger_seq) if is_rev(min_ledger_seq) else pair_seq
    if not is_rev(ledger_seq) or ledger_seq < low_seq or ledger_seq > max_seq or (require_head and ledger_seq != max_seq):
        return None, None, None, [f"cone.ledger_seq={ledger_seq!r} 缺失或超出有效范围 [{max_seq if require_head else low_seq}, {max_seq}]"]
    anchor = int(ledger_seq)
    ev_at = [ev for ev in events if isinstance(ev, Mapping) and isinstance(ev.get("seq"), int) and ev["seq"] <= anchor]
    if (bp := authoritative_base_pair(ev_at, head_pair)) is None:
        return None, None, anchor, [f"{pid}.rev{hp}__{aid}.rev{ha} 在 seq={anchor} 无权威上一对基线"]
    lidx, entries = _ledger_index(ev_at), []
    for k, oid, r in dict.fromkeys([("prd", bp["prd_id"], bp["prd_rev"]), ("prd", pid, hp), ("arch", bp["arch_id"], bp["arch_rev"]), ("arch", aid, ha)]):
        if not (m := lidx.get((k, oid, r))) or not isinstance(m.get("hash"), str):
            return None, bp, anchor, [f"{k}:{oid}.rev{r} 缺注册哈希"]
        entries.append({"kind": k, "id": oid, "rev": r, "hash": m["hash"]})
    entries.extend({"kind": "drawing", "id": d, "rev": r, "hash": m["hash"]} for d, r, m in _drawing_revs(lidx, int(bp["prd_rev"]), int(hp_m["seq"])) if isinstance(m.get("hash"), str))
    return sort_inputs(entries), bp, anchor, []

def load_prd_pair_for_gate(root: str | Path, events: Iterable[Mapping[str, Any]], value: Mapping[str, Any]) -> tuple[str, dict[str, Any] | None, dict[str, Any] | None]:
    ev_list = list(events or ())
    lidx, pid, hp, bp = _ledger_index(ev_list), str(value.get("prd_id") or ""), value.get("prd_rev"), authoritative_base_pair(ev_list, value)
    if bp is not None and bp["prd_rev"] != hp:
        r1, r2 = int(bp["prd_rev"]), int(hp)
    elif pid and is_rev(hp) and ("prd", pid, hp) in lidx and ("arch", str(value.get("arch_id") or ""), value.get("arch_rev")) not in lidx and (prev_p := max((r for (k, o, r) in lidx if k == "prd" and o == pid and r < hp), default=None)) is not None:
        r1, r2 = int(prev_p), int(hp)
    else:
        return "no_change", None, None
    base, m1, m2 = Path(root), lidx.get(("prd", pid, r1), {}), lidx.get(("prd", pid, r2), {})
    b1, b2 = _load_one(base, "prd", pid, r1, m1.get("hash"))[0], _load_one(base, "prd", pid, r2, m2.get("hash"))[0]
    return ("ok", b1, b2) if (b1 is not None and b2 is not None) else ("corrupt" if (any((base / "prd" / f"{pid}.rev{r}.json").is_file() for r in (r1, r2)) or any(int(m.get("req_count") or 0) > 0 for m in (m1, m2))) else "synthetic", None, None)

def load_cone_inputs(root: str | Path, *, base_pair: Mapping[str, Any], head_pair: Mapping[str, Any], events: Iterable[Mapping[str, Any]] | None = None, allow_working_head: bool = False) -> dict[str, Any]:
    base, (events, err) = Path(root), ((events, None) if events is not None else read_events(root))
    ev_list = list(events or ())
    lidx, entries, missing, lerrs = _ledger_index(ev_list), [], [], ([err] if err else [])
    buckets: dict[str, dict[tuple[str, int], dict[str, Any]]] = {"prd": {}, "arch": {}, "drawing": {}}
    specs = list(dict.fromkeys([("prd", base_pair["prd_id"], int(base_pair["prd_rev"]), False), ("prd", head_pair["prd_id"], int(head_pair["prd_rev"]), allow_working_head), ("arch", base_pair["arch_id"], int(base_pair["arch_rev"]), False), ("arch", head_pair["arch_id"], int(head_pair["arch_rev"]), allow_working_head)]))
    hp_m = lidx.get(("prd", str(head_pair["prd_id"]), int(head_pair["prd_rev"])))
    specs.extend(("drawing", d, r, False) for d, r, _m in _drawing_revs(lidx, int(base_pair["prd_rev"]), int(hp_m["seq"]) if hp_m and isinstance(hp_m.get("seq"), int) else None))
    for k, oid, rev, working in specs:
        reg = lidx.get((k, oid, rev))
        if reg is None and not working:
            lerrs.append(f"{k}:{oid}.rev{rev} 未在账本注册")
        blk, h = _load_one(base, k, oid, rev, reg.get("hash") if isinstance(reg, dict) else None, reg.get("json_hash") if isinstance(reg, dict) else None, working)
        missing.append(f"{k}:{oid}.rev{rev}") if (blk is None or h is None) else (buckets[k].__setitem__((oid, rev), blk), entries.append({"kind": k, "id": oid, "rev": rev, "hash": h}))
    max_seq = max((int(ev["seq"]) for ev in ev_list if isinstance(ev, Mapping) and isinstance(ev.get("seq"), int)), default=None)
    return {"inputs": sort_inputs(entries), "base_pair": dict(base_pair), "head_pair": dict(head_pair), "pin_base_pair": True, "ledger_seq": max_seq, "prd": buckets["prd"], "arch": buckets["arch"], "drawings": buckets["drawing"], "missing": sorted(set(missing)), "ledger_errors": sorted(set(lerrs))}

def load_pinned_inputs(root: str | Path, inputs: Sequence[Mapping[str, Any]], *, events: Iterable[Mapping[str, Any]] | None = None, head_pair: Mapping[str, Any] | None = None, base_pair: Mapping[str, Any] | None = None, ledger_seq: int | None = None, pin_base_pair: bool = False) -> dict[str, Any]:
    base, (events, err) = Path(root), ((events, None) if events is not None else read_events(root))
    lidx, ordered, missing, lerrs = _ledger_index(events or ()), sort_inputs(inputs), [], ([err] if err else [])
    buckets: dict[str, dict[tuple[str, int], dict[str, Any]]] = {"prd": {}, "arch": {}, "drawing": {}}
    for row in ordered:
        k, oid, rev, h = row["kind"], row["id"], row["rev"], row["hash"]
        if (reg := lidx.get((k, oid, rev))) is None or reg.get("hash") != h:
            lerrs.append(f"{k}:{oid}.rev{rev}({h[:12]}) 在账本无匹配注册事件")
            continue
        blk, got = _load_one(base, k, oid, rev, h, reg.get("json_hash"))
        missing.append(f"{k}:{oid}.rev{rev}") if (blk is None or got != h) else buckets[k].__setitem__((oid, rev), blk)
    return {**({"ledger_seq": ledger_seq} if ledger_seq is not None else {}), "pin_base_pair": pin_base_pair, "inputs": ordered, "head_pair": dict(head_pair) if head_pair else None, "base_pair": dict(base_pair) if base_pair else None, "prd": buckets["prd"], "arch": buckets["arch"], "drawings": buckets["drawing"], "missing": sorted(set(missing)), "ledger_errors": sorted(set(lerrs))}

def scan_impacts(base: Path) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    records, findings = [], []
    for path in sorted((base / "arch" / "impacts").glob("*.json")) if (base / "arch" / "impacts").is_dir() else ():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError) as exc:
            findings.append(mk_finding("E_IMPACT_SHAPE", path.name, f"读不动：{exc}"))
            continue
        if isinstance(data, dict) and data.get("schema") in (SCHEMA_V1, SCHEMA_V2):
            records.append(data)
        elif not (isinstance(data, dict) and data.get("schema") == "codist/reverify-debt@1"):
            findings.append(mk_finding("E_IMPACT_SHAPE", path.name, f"非法记录或未知 schema={data.get('schema') if isinstance(data, dict) else type(data).__name__!r}"))
    return records, findings

def previous_arch_rev(root: str | Path, events: Iterable[Mapping[str, Any]] | None, arch_id: str, arch_rev: int) -> int | None:
    if events is not None:
        return max((r for r in registered_arch(events, arch_id) if r < arch_rev), default=None)
    d = Path(root) / "arch"
    cands = [int(s) for p in d.glob(f"{arch_id}.rev*.md") if (s := p.name[len(arch_id) + 4:-3]).isdigit()] if d.is_dir() else []
    try:
        blk, fnd = parse_arch((d / f"{arch_id}.md").read_text(encoding="utf-8"))
        cands.extend([int(blk["revision"])] if (blk is not None and not fnd and is_rev(blk.get("revision"))) else [])
    except (OSError, UnicodeError):
        pass
    return max((r for r in cands if r < arch_rev), default=None)

def evidence_exists(root: str | Path, rel_path: Any) -> bool:
    return isinstance(rel_path, str) and bool(t := rel_path.strip()) and not t.startswith(("/", "\\")) and ":" not in t and "\\" not in t and ".." not in Path(t).parts and (target := (Path(root).resolve() / t).resolve()).is_relative_to(Path(root).resolve()) and target.is_file()

def source_callers_hint(root: str | Path, modules: Iterable[str]) -> list[dict[str, Any]]:
    if not (targets := {m for m in modules if isinstance(m, str) and m}) or not (Path(root) / "src/codist").is_dir():
        return []
    try:
        return sorted([{"caller": s, "target": d, "locations": [f"{p}:{ln}" for p, ln in locs]} for (s, d), locs in arch_layers.scan_imports(Path(root)).items() if d in targets and s not in targets], key=lambda r: (r["target"], r["caller"]))
    except Exception:  # noqa: BLE001 - 提示失败不阻断判定
        return []

def write_json_atomic(path: Path, data: Mapping[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return path

__all__ = ["authoritative_base_pair", "evidence_exists", "expected_inputs_at", "has_scope", "load_cone_inputs", "load_pinned_inputs", "load_prd_pair_for_gate", "previous_arch_rev", "read_events", "scan_impacts", "sort_inputs", "source_callers_hint", "write_json_atomic"]
