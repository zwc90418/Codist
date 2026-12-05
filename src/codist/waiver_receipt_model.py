"""Pure input declarations, content identities and AC-211 rerun receipts."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from . import gate_pairing_core, waiver_snapshot
from .canonical import canonical_bytes, sha256_hex
from .evidence_waiver import RERUN_SCHEMA, _AUTH_RE, _HEX64, _counts_p0_p1, _unique_dict, find_review_event, latest_registrations, parse_review_original

_WITNESS = object()


@dataclass(frozen=True)
class HostRun:
    """Internal handoff from the runner; never populated by a payload or proof file."""
    snapshot_digest: str
    source_map: tuple[tuple[str, str], ...]
    receipt: bytes
    eval_day: str = ""
    _witness: object = None
    def verified_origin(self) -> bool:
        return self._witness is _WITNESS and waiver_snapshot.same_snapshot(self.snapshot_digest, self.snapshot_digest)
    def matches(self, live_files: Mapping[str, str], source_map: Mapping[str, str] | None = None) -> bool:
        expected_map = dict(self.source_map)
        return (source_map is None or dict(source_map) == expected_map) and waiver_snapshot.same_snapshot(waiver_snapshot.identity_digest(live_files, expected_map), self.snapshot_digest)

def mint_host_run(manifest: Mapping[str, Any], receipt: bytes, *, eval_day: str = "") -> HostRun:
    return HostRun(str(manifest.get("snapshot_digest") or ""), tuple(sorted((manifest.get("source_map") or {}).items())), receipt, eval_day=eval_day, _witness=_WITNESS)


def rerun_spec(block: Mapping[str, Any] | None, prd_block: Mapping[str, Any] | None, payload: Mapping[str, Any]) -> dict[str, Any]:
    commands, file_checks, workspace = [], [], set()
    case_groups, manual_acs, complete = {}, [], block is not None and prd_block is not None
    if isinstance(block, Mapping):
        did = str(block.get("drawing_id") or "")
        for task in block.get("tasks") or ():
            if not isinstance(task, Mapping): continue
            tid = str(task.get("task_id") or "")
            for step in task.get("steps") or ():
                if isinstance(step, Mapping) and isinstance(run := step.get("run"), Mapping) and isinstance(run.get("cmd"), str):
                    commands.append({"id": f"{did}/{tid}/{run.get('id')}", "cmd": run["cmd"], "expect_exit": run.get("expect_exit"), "expect_code": run.get("expect_code"), "intent": step.get("intent")})
    if isinstance(prd_block, Mapping):
        scoped = set((block.get("scope") or {}).get("ac_refs") or ()) if isinstance(block, Mapping) else None
        complete = complete and scoped <= {ac.get("ac_id") for ac in prd_block.get("acceptance") or ()}
        for ac in prd_block.get("acceptance") or ():
            if not isinstance(ac, Mapping) or (scoped is not None and ac.get("ac_id") not in scoped): continue
            ac_id, v = str(ac["ac_id"]), (ac.get("verify") if isinstance(ac.get("verify"), Mapping) else {})
            if v.get("kind") == "command" and isinstance(v.get("cmd"), str):
                commands.append({"id": ac_id, "cmd": v["cmd"], "expect_exit": v.get("expect_exit"), "expect_code": v.get("expect_code"), "intent": "green" if v.get("expect_exit") == 0 and not v.get("expect_code") else "red"})
            elif v.get("kind") == "cases":
                case_groups[ac_id] = v
                complete &= bool(v.get("cases"))
                for ws in v.get("workspace") or ():
                    if isinstance(ws, str): workspace.add(ws)
                for idx, scmd in enumerate(v.get("setup") or (), start=1):
                    if isinstance(scmd, str): commands.append({"id": f"{ac_id}/setup#{idx}", "cmd": scmd, "expect_exit": 0, "expect_code": None, "intent": "green"})
                for case in v.get("cases") or ():
                    if isinstance(case, Mapping) and isinstance(case.get("cmd"), str):
                        commands.append({"id": f"{ac_id}/{case.get('id')}", "cmd": case["cmd"], "expect_exit": case.get("expect_exit"), "expect_code": case.get("expect_code"),
                                         "intent": "green" if case.get("expect_exit") == 0 and not case.get("expect_code") else "red"})
            elif v.get("kind") == "file" and isinstance(v.get("path"), str) and isinstance(v.get("contains"), str):
                file_checks.append({"id": ac_id, "path": v["path"], "contains": v["contains"]})
            elif v.get("kind") == "manual": manual_acs.append(ac_id)
            else: complete = False
    return {"commands": commands, "file_checks": file_checks,
            "workspace": sorted(workspace), "case_groups": case_groups, "manual_acs": manual_acs, "complete": complete}


def successor_refs(block: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> list[tuple[Mapping[str, Any], str, str]]:
    did = block["drawing_id"]
    return [(ev, *parts) for ev in events if ev.get("type") == "task.skipped"
            for pay in (ev.get("payload") or {},) if pay.get("kind") == "superseded" and pay.get("drawing_id") == did
            for ref in (pay.get("superseded_by"),) for parts in
            ((tuple(ref.split("/")) if "/" in ref else (did, ref)) if isinstance(ref, str) else (),)
            if len(parts) == 2 and all(parts)]


def _supersession_checks(block: Mapping[str, Any] | None, events: Sequence[Mapping[str, Any]],
                         successors: Mapping[str, Any]) -> tuple[bool, bool]:
    if not isinstance(block, Mapping): return True, True
    did, tasks_by_id = str(block.get("drawing_id") or ""), {t.get("task_id"): t for t in block.get("tasks") or () if isinstance(t, Mapping)}
    accepted = {(p.get("drawing_id"), p.get("task_id"), (ev.get("object") or {}).get("rev")) for ev in events
                if ev.get("type") == "task.accepted" and (ev.get("actor") or {}).get("role") == "supervisor"
                for p in (ev.get("payload") or {},)}
    sup_ok, succ_ok = True, True
    for ev in events:
        if ev.get("type") != "task.skipped": continue
        p = ev.get("payload") or {}
        if p.get("drawing_id") != did or p.get("task_id") not in tasks_by_id or p.get("kind") != "superseded": continue
        if (ev.get("object") or {}).get("rev") != block["revision"]: continue
        cap, succ = p.get("capability_ref"), p.get("superseded_by")
        if (ev.get("actor") or {}).get("role") != "supervisor" or not isinstance(cap, str) or not _AUTH_RE.fullmatch(cap) or not isinstance(succ, str) or not succ.strip():
            sup_ok = False; continue
        parts = succ.split("/")
        if len(parts) > 2 or any(not part.strip() for part in parts): sup_ok = False; continue
        succ_did, succ_tid = (parts[0], parts[1]) if len(parts) == 2 else (did, parts[0])
        target, target_hash = successors.get(succ_did, (None, None))
        if target is None or latest_registrations(events).get(("drawing", succ_did)) != (target["revision"], target_hash) or target.get("prd") != block.get("prd"):
            succ_ok = False; continue
        successor = next((task for task in target["tasks"] if task.get("task_id") == succ_tid), None)
        if successor is None or (succ_did, succ_tid, target["revision"]) not in accepted or not covers(tasks_by_id[p["task_id"]], successor, original_drawing=did, successor_drawing=succ_did):
            succ_ok = False
    return sup_ok, succ_ok


def _norm_deps(task: Mapping[str, Any], drawing_id: str) -> set[tuple[str, str]] | None:
    out: set[tuple[str, str]] = set()
    for dep in task.get("depends_on") or ():
        if not isinstance(dep, str) or not dep.strip(): return None
        parts = dep.split("/")
        if len(parts) > 2 or any(not part.strip() for part in parts): return None
        out.add((parts[0], parts[1]) if len(parts) == 2 else (drawing_id, dep))
    return out


def covers(original: Mapping[str, Any], successor: Mapping[str, Any], *, original_drawing: str = "", successor_drawing: str = "") -> bool:
    old_trace, new_trace = original.get("traces") or {}, successor.get("traces") or {}
    old_deps, new_deps = _norm_deps(original, original_drawing), _norm_deps(successor, successor_drawing)
    return (old_deps is not None and new_deps is not None and old_deps <= new_deps
            and isinstance(old_trace.get("prd"), Mapping) and old_trace.get("prd") == new_trace.get("prd")
            and all(set(old_trace.get(key) or ()) <= set(new_trace.get(key) or ()) for key in ("req_refs", "ac_refs"))
            and all(row in (successor.get(key) or ()) for key in ("prerequisite", "steps", "expected", "deliverables", "must_not") for row in original.get(key) or ())
            and all(set((original.get("done_when") or {}).get(key) or ()) <= set((successor.get("done_when") or {}).get(key) or ()) for key in ("evidence", "fail")))


def case_receipts(ac_id, commands, group):
    completed = {f"{ac_id}/setup#{idx}": row for idx, row in enumerate(group["setup"], 1)} | {f"{ac_id}/{cid}": row for cid, row in group["cases"].items()}
    return {row["id"]: completed.get(row["id"], {}) for row in commands if row["id"].startswith(ac_id + "/")}
def review_debt_hashes(raw: bytes | None, block: Mapping[str, Any], artifact_hash: str) -> set[str]:
    if raw is None or type(artifact_hash) is not str or _HEX64.fullmatch(artifact_hash) is None: return set()
    try: doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_dict)
    except (UnicodeError, ValueError): return set()
    target = {"kind": "drawing", "id": block.get("drawing_id"), "rev": block.get("revision"), "hash": artifact_hash}
    return {sha256_hex(canonical_bytes(dict(row))) for row in ((doc.get("items") or ()) if isinstance(doc, Mapping) else ())
            if isinstance(row, Mapping) and row.get("artifact") == target}
def build_rerun_receipt(
    payload: Mapping[str, Any], *, block: Mapping[str, Any] | None, events: Sequence[Mapping[str, Any]], commands: Sequence[Mapping[str, Any]],
    cmd_results: Mapping[str, Mapping[str, Any]], before_manifest: Mapping[str, Any], after_snapshot_digest: str, assertions_sha256: str,
    finding_verified: bool, review_raw: bytes | None, p2_debt_raw: bytes | None = None, ledger_ok: bool = True, identity_mutated: bool = False,
    file_checks: Sequence[Mapping[str, Any]] = (), file_results: Mapping[str, bool] | None = None, successors: Mapping[str, Any], inputs_complete: bool, schema: str = RERUN_SCHEMA,
) -> dict[str, Any]:
    green_ok, neg_ok, intact, cmd_rows = inputs_complete and not identity_mutated, True, True, []
    for item in commands:
        res = cmd_results.get(item["id"]) or {}
        exp_exit, exp_code, act_exit, act_code = item.get("expect_exit"), item.get("expect_code"), res.get("actual_exit"), res.get("actual_code")
        iso_viol, narrow_green = bool(res.get("isolation_violation")), (type(exp_exit) is int and exp_exit == 0 and not exp_code and item.get("intent") != "red" and gate_pairing_core.narrow_assertion_key(item.get("cmd")) is not None)
        passed = (not res.get("self_skipped") and not iso_viol and not res.get("timeout")
                  and type(exp_exit) is int and type(act_exit) is int and act_exit == exp_exit and (not exp_code or act_code == exp_code) and (not narrow_green or res.get("runner_passed") is True))
        if res.get("self_skipped") or res.get("assertions_compromised"): intact = False
        if item.get("intent") == "red" or exp_exit != 0 or bool(exp_code): neg_ok = neg_ok and passed
        else: green_ok = green_ok and passed
        cmd_rows.append({"id": item["id"], "cmd": item["cmd"], "expect_exit": exp_exit, "expect_code": exp_code,
                         "actual_exit": act_exit, "actual_code": act_code if exp_code else None,
                         "executed": type(act_exit) is int or res.get("timeout") is True, "isolation_violation": iso_viol})
    if file_checks and not all((file_results or {}).get(fc["id"]) is True for fc in file_checks): green_ok = False
    if isinstance(block, Mapping) and any(isinstance(t, Mapping) and t.get("steps") and not t.get("expected") for t in block.get("tasks") or ()):
        intact = False
    rev_ev = find_review_event(events, payload)
    unresolved = 1 if (p0_p1 := _counts_p0_p1(rev_ev) if rev_ev is not None else None) is None else p0_p1
    if p2_debt_raw is not None:
        try:
            debt_doc = json.loads(p2_debt_raw.decode("utf-8"), object_pairs_hook=_unique_dict)
            unresolved += sum(1 for row in debt_doc.get("items") or () if isinstance(row, Mapping)
                              and str(row.get("severity") or "").lower() in {"p0", "p1"} and row.get("status") not in {"resolved", "closed", "dismissed"})
        except (UnicodeError, ValueError, AttributeError): unresolved += 1
    doc, err = parse_review_original(review_raw, str(payload.get("review_digest") or ""))
    baseline = doc.get("assertions_sha256") if isinstance(doc, Mapping) else None
    if type(baseline) is not str or _HEX64.fullmatch(baseline) is None or baseline != assertions_sha256: intact = False
    authentic = (err is None and doc is not None and bool(finding_verified)
                 and all(doc.get(k) == payload.get(k) for k in ("artifact", "finding_hash", "review_id", "finding_code")))
    sup_ok, succ_ok = _supersession_checks(block, events, successors)
    before_sha = str(before_manifest.get("snapshot_digest") or "")
    integrity = bool(ledger_ok) and not identity_mutated and waiver_snapshot.same_snapshot(before_sha, after_snapshot_digest)
    return {
        "schema": schema, "artifact": payload.get("artifact"), "finding_hash": payload.get("finding_hash"),
        "finding_code": payload.get("finding_code"), "review_id": payload.get("review_id"), "review_digest": payload.get("review_digest"),
        "snapshot_digest": before_sha, "after_snapshot_digest": after_snapshot_digest,
        "assertions_sha256": assertions_sha256, "finding_verified": bool(finding_verified),
        "source_map": dict(before_manifest.get("source_map") or {}), "workspace": list(before_manifest.get("workspace") or ()),
        "commands": cmd_rows, "files": [{**check, "ok": (file_results or {}).get(check["id"]) is True} for check in file_checks],
        "successors": [ev["hash"] for ev, _, _ in successor_refs(block, events)] if block else [],
        "green_gate_ok": green_ok, "negative_controls_ok": neg_ok, "assertions_intact": intact,
        "unresolved_p0_p1": unresolved, "evidence_authentic": authentic,
        "supersession_event_ok": sup_ok, "successor_complete": succ_ok, "integrity_ok": integrity,
    }
