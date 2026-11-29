"""督导代决权纯域策略引擎与 REQ-11 三层落账载荷构造（domain 层，≤400 行，零 IO / 零墙钟）。"""
from __future__ import annotations
import re; from collections.abc import Mapping, Sequence; from dataclasses import dataclass; from datetime import datetime; from typing import Any, Literal; from zoneinfo import ZoneInfo
from . import arch_schema, codes, drawing_codes, drawing_schema, flow_model, ledger_core, review_schema, supervisor_judge; from .canonical import canonical_bytes, sha256_hex
SCHEMA, ADJUDICATION_SCHEMA, AUTHORITY_TZ = "codist/supervisor-authority@1", "codist/supervisor-adjudication@1", ZoneInfo("Asia/Shanghai")
SCOPE_FROZEN, FIELD_RANGE, REVIEW_MISSING, SCOPE_DRIFT, AMEND_OUT_OF_SCOPE = "E_SCOPE_FROZEN", "E_FIELD_OUT_OF_RANGE", "E_REVIEW_FILE_MISSING", "E_SCOPE_DRIFT", "E_AMEND_OUT_OF_SCOPE"; MAX_REASON_CHARS, DEFAULT_AMEND_BUDGET, MAX_EVIDENCE_ITEMS, MAX_EVIDENCE_FILE_BYTES, MAX_REVIEW_REPORT_BYTES = 512, 3, 16, 4 * 1024 * 1024, review_schema.MAX_REPORT_BYTES
PRD_AUTHORIZATION_RE, _TARGET_RE, _TASK_ID_RE, _DRAWING_ID_RE = re.compile(r"^operator@[^:\s]+:\S.*\Z"), re.compile(r"^(DRW-[0-9]+)/(T[0-9]+)\Z"), re.compile(r"^T[0-9]+\Z"), re.compile(r"^DRW-[0-9]+\Z")
_HEX64_RE, _ARCHIVE_SEG_RE, _ARTIFACT_RE, _DRW_TOKEN_RE = re.compile(r"^[0-9a-f]{64}\Z"), re.compile(r"^archive/segment-[0-9]{6,}\.jsonl\Z"), re.compile(r"(?:dispatch/(DRW-\d+)/(?:(T\d+)/[^/]+|dry-run\.md)|drawings/(?:archive/)?(DRW-\d+)(?:\.rev\d+)?\.(?:md|json))"), re.compile(r"DRW-\d+")
ACTION_PRD_SIGN, ACTION_ARCH_CHANGE, ACTION_ADJUDICATE_FINDING, ACTION_WAIVE_P2, ACTION_SHRINK_SCOPE, ACTION_ADJUST_REQ39_BUDGET, ACTION_ACCEPT_REVIEW, ACTION_EDIT_FILE, ACTION_REPAIR_AMEND = "prd_sign", "arch_change", "adjudicate_finding", "waive_p2", "shrink_scope", "adjust_req39_budget", "accept_review", "edit_file", "repair_amend"
OPERATOR_EXCLUSIVE_ACTIONS: dict[str, tuple[str, str]] = {ACTION_WAIVE_P2: ("BLOCK_REVIEW_WAIVER", "review.waived"), ACTION_SHRINK_SCOPE: ("BLOCK_SCOPE_CHANGE", "drawing.validated"), ACTION_ADJUST_REQ39_BUDGET: ("BLOCK_AMEND_BUDGET", "operator.override")}
ACTIONS, ACTOR_ROLES = frozenset({ACTION_PRD_SIGN, ACTION_ARCH_CHANGE, ACTION_ADJUDICATE_FINDING, ACTION_ACCEPT_REVIEW, ACTION_EDIT_FILE, ACTION_REPAIR_AMEND, *OPERATOR_EXCLUSIVE_ACTIONS}), (ledger_core.ROLES | frozenset({"agent"}))
_OVERTURNED_STATUSES, _SUPERSEDE_KEYS, _FROZEN_TASK_EVENTS = frozenset({"superseded", "overturned", "revoked", "rejected", "deprecated"}), ("supersedes", "overturns", "replaces"), frozenset({"task.activated", "task.completed", "task.accepted", "task.repairing", "dispatch.requested"}); _SUPERVISOR_ALIASES, ROLE_ACTORS = frozenset({"supervisor", "codist.supervisor"}), {"validator": "codist.validator", "reviewer": "codist.reviewer", "supervisor": "codist.supervisor"}
_TASK_STATE_BY_EVENT = {"task.activated": flow_model.CURRENT, "task.completed": flow_model.COMPLETED, "task.accepted": flow_model.ACCEPTED, "task.repairing": flow_model.REPAIRING, "task.blocked": flow_model.BLOCKED, "task.skipped": flow_model.SKIPPED, "task.resumed": flow_model.PENDING}; Category = Literal["business_reject", "input_error", "conflict"]
class AuthorityError(ValueError):
    def __init__(self, code: str, path: str, detail: str, kind: Category = "input_error") -> None:
        self.code, self.path, self.detail, self.kind = code, path, detail, kind; self.fix = drawing_codes.DRAWING_CODES[code].fix if code in drawing_codes.DRAWING_CODES else (codes.CODES[code].fix if code in codes.CODES else (codes.OTHER_CODES[code]["fix"] if code in codes.OTHER_CODES else "")); super().__init__(f"{code}: {path}: {detail}")
    def to_dict(self) -> dict[str, Any]: return {"code": self.code, "fix": self.fix, "kind": self.kind, "message": self.detail, "ok": False, "path": self.path}
@dataclass(frozen=True, slots=True)
class AuthorityRequest:
    action: str; actor_role: str; actor_id: str; target: str; reason: str; task_id: str | None = None; drawing_id: str | None = None; authorization: str | None = None; prd_id: str | None = None; prd_revision: int | None = None; arch_id: str | None = None; base_arch: Mapping[str, Any] | None = None; candidate_arch: Mapping[str, Any] | None = None; fid: str | None = None; review_id: str | None = None; still_objecting: bool = False; review_report: Mapping[str, Any] | None = None; review_report_path: str | None = None; edit_paths: tuple[str, ...] = (); base_drawing: Mapping[str, Any] | None = None; candidate_drawing: Mapping[str, Any] | None = None; amend_budget: int | None = None; review_receipt: Mapping[str, Any] | None = None
@dataclass(frozen=True, slots=True)
class AuthorityDecision:
    allowed: bool; zone: str; action: str; actor_role: str; actor_id: str; target: str; reason: str; at: str; input_hash: str; error_code: str | None = None; error_kind: Category | None = None; blocked_code: str | None = None; violations: tuple[str, ...] = (); ledger_events: tuple[supervisor_judge.PlannedEvent, ...] = (); schema: str = SCHEMA
    @property
    def capability_denied(self) -> supervisor_judge.PlannedEvent | None: return next((ev for ev in self.ledger_events if ev.event_type == "capability.denied"), None)
    @property
    def task_blocked(self) -> supervisor_judge.PlannedEvent | None: return next((ev for ev in self.ledger_events if ev.event_type == "task.blocked"), None)
    def to_dict(self) -> dict[str, Any]: return {"action": self.action, "actor_id": self.actor_id, "actor_role": self.actor_role, "allowed": self.allowed, "at": self.at, "blocked_code": self.blocked_code, "error_code": self.error_code, "error_kind": self.error_kind, "input_hash": self.input_hash, "ledger_events": [ev.to_dict() for ev in self.ledger_events], "reason": self.reason, "schema": self.schema, "target": self.target, "violations": list(self.violations), "zone": self.zone}
@dataclass(frozen=True, slots=True)
class EvidenceRef:
    path: str; sha256: str
    def to_dict(self) -> dict[str, str]: return {"path": self.path, "sha256": self.sha256}
@dataclass(frozen=True, slots=True)
class AdjudicationSnapshot:
    ledger_segment: str; ledger_seq: int; drawing_id: str | None; drawing_rev: int | None; task_id: str | None; task_state: str | None
    def to_dict(self) -> dict[str, Any]: return {"drawing_id": self.drawing_id, "drawing_rev": self.drawing_rev, "ledger_segment": self.ledger_segment, "ledger_seq": self.ledger_seq, "task_id": self.task_id, "task_state": self.task_state}
@dataclass(frozen=True, slots=True)
class AdjudicationRecord:
    allowed: bool; action: str; summary: str; snapshot: AdjudicationSnapshot; evidence: tuple[EvidenceRef, ...]; decision: AuthorityDecision; ledger_events: tuple[supervisor_judge.PlannedEvent, ...]; ops_level: str; ops_event: str; ops_data: dict[str, Any]; at: str; input_hash: str; schema: str = ADJUDICATION_SCHEMA
    def ops_payload(self, committed_seqs: Sequence[int] = (), *, idempotency_key: str | None = None) -> dict[str, Any]: return {**self.ops_data, "committed_seqs": [int(s) for s in committed_seqs]} | ({"idempotency_key": idempotency_key} if idempotency_key else {})
    def cli_result(self, committed: Sequence[dict[str, Any]], ops_entry: dict[str, Any], *, replayed: bool = False) -> dict[str, Any]: return {"allowed": self.allowed, "blocked_code": self.decision.blocked_code, "committed_events": list(committed), "decision": self.decision.to_dict(), "error_code": self.decision.error_code, "input_hash": self.input_hash, "ok": self.allowed, "ops_entry": ops_entry, "record": self.to_dict(), "replayed": replayed}
    def to_dict(self) -> dict[str, Any]: return {"action": self.action, "allowed": self.allowed, "at": self.at, "decision": self.decision.to_dict(), "evidence": [e.to_dict() for e in self.evidence], "input_hash": self.input_hash, "ledger_events": [ev.to_dict() for ev in self.ledger_events], "ops_event": self.ops_event, "ops_level": self.ops_level, "schema": self.schema, "snapshot": self.snapshot.to_dict(), "summary": self.summary}
def _check_aware(value: object, path: str = "/now") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None: raise AuthorityError(FIELD_RANGE, path, "injected timezone-aware clock is required", "input_error")
    return value.astimezone(AUTHORITY_TZ)
def _parse_iso_aware(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip(): return None
    try: p = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw); return p if p.tzinfo is not None and p.utcoffset() is not None else None
    except ValueError: return None
def _non_empty_line(value: object, path: str) -> str:
    if type(value) is not str or not value.strip() or any(ch in value for ch in ("\r", "\n", "\0")): raise AuthorityError(FIELD_RANGE, path, "expected a non-empty single-line string", "input_error")
    return value.strip()
def _opt_line(value: object, path: str) -> str | None: return None if value is None else _non_empty_line(value, path)
def _thaw(value: Any) -> Any: return {str(k): _thaw(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))} if isinstance(value, Mapping) else ([_thaw(i) for i in value] if isinstance(value, (list, tuple)) else value)
def _canonical_sha256(value: Any, path: str = "/request") -> str:
    try: return sha256_hex(canonical_bytes(value))
    except (TypeError, ValueError, UnicodeEncodeError) as exc: raise AuthorityError(FIELD_RANGE, path, f"input must be canonical JSON: {exc}", "input_error") from exc
def _clip(text: str) -> str: clean = " ".join(text.split()); return clean if len(clean) <= MAX_REASON_CHARS else clean[: MAX_REASON_CHARS - 3] + "..."
def _is_safe_rel_posix(raw: object) -> bool: return type(raw) is str and bool(raw) and raw == raw.strip() and not any(ch in raw for ch in ("\\", "\r", "\n", "\0", ":")) and not raw.startswith(("/", "~")) and not raw.endswith("/") and all(p not in ("", ".", "..") for p in raw.split("/"))
def validate_rel_posix(raw: object, path: str) -> str:
    if not _is_safe_rel_posix(raw): raise AuthorityError(FIELD_RANGE, path, "expected repo-relative POSIX path without traversal", "input_error")
    return str(raw)
def is_review_report_path(raw: object) -> bool: return _is_safe_rel_posix(raw) and str(raw).startswith("reviews/") and str(raw).endswith(".json") and not str(raw).endswith(".placeholder.json")
def reports_canonical_equal(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    try: return canonical_bytes(_thaw(a)) == canonical_bytes(_thaw(b))
    except (TypeError, ValueError, UnicodeEncodeError): return False
def request_from_mapping(data: Mapping[str, Any], *, actor_role: str = "supervisor", actor_id: str = "codist.supervisor") -> tuple[AuthorityRequest, dict[str, Any]]:
    if not isinstance(data, Mapping): raise AuthorityError(FIELD_RANGE, "/request", "request file must contain a JSON object", "input_error")
    r, ev_paths = (data["request"] if isinstance(data.get("request"), Mapping) else data), data.get("evidence_paths", ()); ep, so = r.get("edit_paths", ()), r.get("still_objecting", False)
    if data.get("at") is not None or r.get("at") is not None: raise AuthorityError(FIELD_RANGE, "/at", "adjudicate write request cannot override trusted clock via 'at'", "input_error")
    if type(so) is not bool or isinstance(ep, (str, bytes)) or not isinstance(ep, Sequence) or isinstance(ev_paths, (str, bytes)) or not isinstance(ev_paths, Sequence) or any(type(p) is not str for p in ev_paths): raise AuthorityError(FIELD_RANGE, "/request/still_objecting" if type(so) is not bool else "/request", "still_objecting must be bool and edit_paths/evidence_paths string sequences", "input_error")
    return AuthorityRequest(str(r.get("action") or ""), actor_role, actor_id, str(r.get("target") or ""), str(r.get("reason") or ""), r.get("task_id"), r.get("drawing_id"), r.get("authorization"), r.get("prd_id"), r.get("prd_revision"), r.get("arch_id"), r.get("base_arch"), r.get("candidate_arch"), r.get("fid"), r.get("review_id"), so, r.get("review_report"), r.get("review_report_path"), tuple(ep), r.get("base_drawing"), r.get("candidate_drawing"), r.get("amend_budget"), r.get("review_receipt") if r.get("review_receipt") is not None else data.get("review_receipt")), {"evidence_paths": tuple(ev_paths), "verdict": data.get("verdict"), "proposal_id": data.get("proposal_id"), "proposal_decision": data.get("proposal_decision"), "capability_ref": data.get("capability_ref"), "idempotency_key": data.get("idempotency_key")}
def adjudication_request_fingerprint(req: AuthorityRequest, ev_refs: Sequence[EvidenceRef], *, verdict: str | None, proposal_id: str | None, proposal_decision: str | None, capability_ref: str | None) -> str: return _canonical_sha256({"action": req.action, "actor_role": req.actor_role, "amend_budget": req.amend_budget, "arch_id": req.arch_id, "authorization": req.authorization, "base_arch": _thaw(req.base_arch), "base_drawing": _thaw(req.base_drawing), "candidate_arch": _thaw(req.candidate_arch), "candidate_drawing": _thaw(req.candidate_drawing), "capability_ref": capability_ref, "drawing_id": req.drawing_id, "edit_paths": list(req.edit_paths), "evidence": [e.to_dict() for e in ev_refs], "fid": req.fid, "prd_id": req.prd_id, "prd_revision": req.prd_revision, "proposal_decision": proposal_decision, "proposal_id": proposal_id, "reason": req.reason, "review_id": req.review_id, "review_receipt": _thaw(req.review_receipt), "review_report": _thaw(req.review_report), "review_report_path": req.review_report_path, "still_objecting": req.still_objecting, "target": req.target, "task_id": req.task_id, "verdict": verdict}, "/idempotency_key")
def adjudication_idempotency_key(req: AuthorityRequest, ev_refs: Sequence[EvidenceRef], *, verdict: str | None, proposal_id: str | None, proposal_decision: str | None, capability_ref: str | None, explicit: str | None = None) -> str: return _non_empty_line(explicit, "/idempotency_key") if explicit is not None else adjudication_request_fingerprint(req, ev_refs, verdict=verdict, proposal_id=proposal_id, proposal_decision=proposal_decision, capability_ref=capability_ref)
def _validate_evidence_refs(items: Sequence[EvidenceRef | Mapping[str, Any]]) -> tuple[EvidenceRef, ...]:
    if len(items) > MAX_EVIDENCE_ITEMS: raise AuthorityError(FIELD_RANGE, "/evidence", f"evidence count {len(items)} exceeds MAX_EVIDENCE_ITEMS ({MAX_EVIDENCE_ITEMS})", "input_error")
    seen: dict[str, str] = {}; out: list[EvidenceRef] = []
    for idx, item in enumerate(items):
        if not isinstance(item, (EvidenceRef, Mapping)): raise AuthorityError(FIELD_RANGE, f"/evidence/{idx}", "expected EvidenceRef or {path, sha256}", "input_error")
        clean_p, h = validate_rel_posix(item.path if isinstance(item, EvidenceRef) else item.get("path"), f"/evidence/{idx}/path"), (item.sha256 if isinstance(item, EvidenceRef) else item.get("sha256"))
        if type(h) is not str or _HEX64_RE.fullmatch(h) is None: raise AuthorityError(FIELD_RANGE, f"/evidence/{idx}/sha256", "expected 64-char lowercase hex sha256", "input_error")
        if clean_p in seen and seen[clean_p] != h: raise AuthorityError(FIELD_RANGE, f"/evidence/{idx}/sha256", f"conflicting sha256 for evidence {clean_p}", "input_error")
        if clean_p not in seen: seen[clean_p] = h; out.append(EvidenceRef(clean_p, h))
    return tuple(out)
def _validate_segment(segment: object) -> str:
    if type(segment) is not str or (segment != "current.jsonl" and _ARCHIVE_SEG_RE.fullmatch(segment) is None): raise AuthorityError(FIELD_RANGE, "/ledger_segment", f"invalid ledger segment {segment!r}", "input_error")
    return segment
def _ordered_events(events: Sequence[Mapping[str, Any]], *, now: datetime) -> list[Mapping[str, Any]]: return sorted([ev for ev in events if isinstance(ev, Mapping) and type(seq := ev.get("seq")) is int and seq >= 1 and (m := _parse_iso_aware(ev.get("at"))) is not None and m <= now and not (isinstance(et := ev.get("type"), str) and et in ledger_core.EVENT_TYPES and (not isinstance(a := ev.get("actor"), Mapping) or type(role := a.get("role")) is not str or role not in ledger_core.allowed_roles(et)))], key=lambda item: int(item["seq"]))
def _events_digest(ordered: Sequence[Mapping[str, Any]]) -> str: return _canonical_sha256([{"actor": _thaw(ev.get("actor")), "at": ev.get("at"), "cause_seq": ev.get("cause_seq"), "object": _thaw(ev.get("object")), "payload": _thaw(ev.get("payload")), "seq": ev.get("seq"), "type": ev.get("type")} for ev in ordered], "/events")
def _task_obj(drw_id: str | None, tid: str) -> str: return f"{drw_id}/{tid}" if drw_id and "/" not in tid else tid
def _planned_event(event_type: str, actor_role: str, obj: dict[str, str], payload: dict[str, Any], *, at: str) -> supervisor_judge.PlannedEvent:
    if event_type not in ledger_core.EVENT_TYPES or actor_role not in ledger_core.allowed_roles(event_type) or obj.get("kind") not in ledger_core.OBJECT_KINDS or not str(obj.get("id") or "").strip(): raise AuthorityError(FIELD_RANGE, f"/event/{event_type}", "event violates ledger capability table or object identity")
    try: ledger_core.validate_payload(event_type, payload)
    except ledger_core.LedgerError as exc: raise AuthorityError(FIELD_RANGE, f"/event/{event_type}/payload", str(exc)) from exc
    if len(canonical_bytes(payload)) > ledger_core.MAX_PAYLOAD_BYTES: raise AuthorityError(FIELD_RANGE, f"/event/{event_type}/payload", "payload exceeds MAX_PAYLOAD_BYTES")
    return supervisor_judge.PlannedEvent(event_type=event_type, actor_role=actor_role, obj=dict(obj), payload=dict(payload), at=at)
def _denied_event(*, attempted_type: str, actor_role: str, actor_id: str, obj_kind: str, obj_id: str, reason: str, at: str) -> supervisor_judge.PlannedEvent: return _planned_event("capability.denied", "validator", {"kind": obj_kind, "id": obj_id}, {"attempted_type": attempted_type, "actor_role": actor_role, "actor_id": actor_id, "reason": _clip(reason)}, at=at)
def _blocked_event(*, task_id: str, drawing_id: str | None, code: str, suggested_action: str, default_if_ignored: str, reason: str, at: str) -> supervisor_judge.PlannedEvent:
    if code not in flow_model.TASK_BLOCKED_CODES: raise AuthorityError(FIELD_RANGE, "/task_blocked/code", f"invalid task blocked code {code!r}")
    return _planned_event("task.blocked", "supervisor", {"kind": "task", "id": _task_obj(drawing_id, task_id)}, {"code": code, "default_if_ignored": _clip(default_if_ignored), "reason": _clip(reason), "suggested_action": _clip(suggested_action), "task_id": task_id} | ({"drawing_id": drawing_id} if drawing_id else {}), at=at)
def _resolve_task_scope(target: str, drawing_id: str | None, task_id: str | None) -> tuple[str | None, str | None]:
    if task_id is not None and (m := _TARGET_RE.fullmatch(task_id)) is not None:
        if drawing_id is not None and drawing_id != m.group(1): raise AuthorityError(FIELD_RANGE, "/request/drawing_id", "drawing_id conflicts with task_id")
        drawing_id, task_id = m.group(1), m.group(2)
    if (m := _TARGET_RE.fullmatch(target)) is not None:
        if (drawing_id is not None and drawing_id != m.group(1)) or (task_id is not None and task_id != m.group(2)): raise AuthorityError(FIELD_RANGE, "/request/task_id", f"scope conflicts with target {target!r}")
        return m.group(1), m.group(2)
    if _TASK_ID_RE.fullmatch(target) is not None:
        if task_id is not None and task_id != target: raise AuthorityError(FIELD_RANGE, "/request/task_id", f"task_id {task_id!r} conflicts with target {target!r}")
        return drawing_id, target
    return (target if _DRAWING_ID_RE.fullmatch(target) and drawing_id is None else drawing_id), task_id
def _index_items(block: Mapping[str, Any], field: str, key: str, prefix: str) -> dict[str, Mapping[str, Any]]:
    if isinstance(raw := block.get(field), (str, bytes)) or not isinstance(raw, Sequence): raise AuthorityError(FIELD_RANGE, f"{prefix}/{field}", f"{field} must be a sequence of objects")
    indexed: dict[str, Mapping[str, Any]] = {}
    for idx, item in enumerate(raw):
        if not isinstance(item, Mapping) or (ident := _non_empty_line(item.get(key), f"{prefix}/{field}/{idx}/{key}")) in indexed: raise AuthorityError(FIELD_RANGE, f"{prefix}/{field}/{idx}", f"invalid or duplicate {field}")
        indexed[ident] = item
    return indexed
def _str_or_empty(value: object, path: str) -> str:
    if value is not None and type(value) is not str: raise AuthorityError(FIELD_RANGE, path, "expected string value")
    return "" if value is None else value.strip()
def _supersede_targets(adr: Mapping[str, Any], path: str) -> frozenset[str]:
    refs: list[str] = []
    for key in _SUPERSEDE_KEYS:
        if (val := adr.get(key)) is None: continue
        if type(val) is str: (refs.append(val.strip()) if val.strip() else None)
        elif isinstance(val, Sequence) and not isinstance(val, (str, bytes)): refs.extend(_non_empty_line(item, f"{path}/{key}/{i}") for i, item in enumerate(val))
        else: raise AuthorityError(FIELD_RANGE, f"{path}/{key}", f"{key} must be string or sequence of strings")
    return frozenset(refs)
def diff_arch_forbidden_changes(base_arch: Mapping[str, Any], candidate_arch: Mapping[str, Any]) -> tuple[str, ...]:
    if not isinstance(base_arch, Mapping) or not isinstance(candidate_arch, Mapping): raise AuthorityError(FIELD_RANGE, "/arch", "base_arch and candidate_arch must be mapping objects")
    b_adrs, h_adrs = _index_items(base_arch, "adrs", "id", "/base_arch"), _index_items(candidate_arch, "adrs", "id", "/candidate_arch")
    violations: list[str] = [f"arch_adr_deleted:{aid}" for aid in sorted(set(b_adrs) - set(h_adrs))]
    for aid in sorted(set(b_adrs) & set(h_adrs)):
        oa, na_ = b_adrs[aid], h_adrs[aid]; ost, nst, osup, nsup = _str_or_empty(oa.get("status"), f"/base_arch/adrs/{aid}/status").casefold(), _str_or_empty(na_.get("status"), f"/candidate_arch/adrs/{aid}/status").casefold(), _str_or_empty(oa.get("superseded_by"), f"/base_arch/adrs/{aid}/superseded_by"), _str_or_empty(na_.get("superseded_by"), f"/candidate_arch/adrs/{aid}/superseded_by")
        if _str_or_empty(oa.get("decision"), f"/base_arch/adrs/{aid}/decision") != _str_or_empty(na_.get("decision"), f"/candidate_arch/adrs/{aid}/decision") or (bool(nsup) and nsup != osup) or (nst in _OVERTURNED_STATUSES and nst != ost): violations.append(f"arch_adr_overturned:{aid}")
        violations.extend(f"arch_adr_overturned:{tid}:by:{aid}" for tid in sorted(_supersede_targets(na_, f"/candidate_arch/adrs/{aid}") - _supersede_targets(oa, f"/base_arch/adrs/{aid}")) if tid in b_adrs)
    for nid in sorted(set(h_adrs) - set(b_adrs)): violations.extend(f"arch_adr_overturned:{tid}:by:{nid}" for tid in sorted(_supersede_targets(h_adrs[nid], f"/candidate_arch/adrs/{nid}")) if tid in b_adrs)
    b_layers, h_layers = _index_items(base_arch, "layers", "id", "/base_arch"), _index_items(candidate_arch, "layers", "id", "/candidate_arch"); violations.extend(f"arch_layer_deleted:{lid}" for lid in sorted(set(b_layers) - set(h_layers)))
    for lid in sorted(set(b_layers) & set(h_layers)):
        if any(isinstance(lyr.get("depends_on"), (str, bytes)) or not isinstance(lyr.get("depends_on"), Sequence) for lyr in (b_layers[lid], h_layers[lid])): raise AuthorityError(FIELD_RANGE, f"/layers/{lid}/depends_on", "depends_on must be a sequence of layer ids")
        violations.extend(f"arch_layer_edge_deleted:{lid}->{dep}" for dep in sorted(frozenset(_non_empty_line(d, f"/base_arch/layers/{lid}/depends_on/{i}") for i, d in enumerate(b_layers[lid]["depends_on"])) - frozenset(_non_empty_line(d, f"/candidate_arch/layers/{lid}/depends_on/{i}") for i, d in enumerate(h_layers[lid]["depends_on"]))))
    b_tech, h_tech = _index_items(base_arch, "technology", "point", "/base_arch"), _index_items(candidate_arch, "technology", "point", "/candidate_arch")
    violations.extend([*(f"arch_technology_added:{pt}" for pt in sorted(set(h_tech) - set(b_tech))), *(f"arch_technology_deleted:{pt}" for pt in sorted(set(b_tech) - set(h_tech)))])
    for pt in sorted(set(b_tech) & set(h_tech)):
        if any(item.get("na") is not None and type(item.get("na")) is not bool for item in (b_tech[pt], h_tech[pt])): raise AuthorityError(FIELD_RANGE, f"/technology/{pt}/na", "technology.na must be bool or omitted")
        ona, odec, nna, ndec = b_tech[pt].get("na") is True, _str_or_empty(b_tech[pt].get("decision"), f"/base_arch/technology/{pt}/decision"), h_tech[pt].get("na") is True, _str_or_empty(h_tech[pt].get("decision"), f"/candidate_arch/technology/{pt}/decision")
        if ona != nna: violations.append(f"arch_technology_{'added' if ona else 'deleted'}:{pt}")
        elif not ona and odec != ndec: violations.append(f"arch_technology_changed:{pt}")
    return tuple(sorted(set(violations)))
def _is_valid_prd_auth(authorization: object) -> bool: return type(authorization) is str and not any(ch in authorization for ch in ("\r", "\n", "\0")) and PRD_AUTHORIZATION_RE.fullmatch(authorization) is not None
def _ledger_grant_state(ordered: Sequence[Mapping[str, Any]], *, include_issued: bool = False) -> tuple[list[tuple[int, str, str, str | None, Mapping[str, Any]]], set[str], dict[tuple[str, int], str | None]]:
    active: list[tuple[int, str, str, str | None, Mapping[str, Any]]] = []; revoked: set[str] = set(); latest_prd: dict[tuple[str, int], str | None] = {}
    for ev in ordered:
        etype, payload = ev.get("type"), ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}
        if etype == ledger_core.GRANT_RECORDED and _is_valid_prd_auth(auth := payload.get("authorization")): active.append((int(ev["seq"]), etype, str(auth), None, payload)); revoked.discard(str(auth))
        elif include_issued and etype == "grant.issued" and _is_valid_prd_auth(cap := payload.get("capability_ref")): active.append((int(ev["seq"]), etype, str(cap), payload.get("grant_id") if type(payload.get("grant_id")) is str else None, payload)); revoked.discard(str(cap))
        elif etype == "grant.revoked":
            cseq, refs = ev.get("cause_seq"), {v.strip() for v in (payload.get("grant_id"), payload.get("capability_ref")) if type(v) is str and v.strip()}; revoked.update(r for r in refs if _is_valid_prd_auth(r)); kept: list[tuple[int, str, str, str | None, Mapping[str, Any]]] = []
            for seq, et, auth, agid, meta in active: (revoked.add(auth) if (seq == cseq or f"{ledger_core.GRANT_RECORDED}#{seq}" in refs or auth in refs or (agid is not None and agid in refs)) else kept.append((seq, et, auth, agid, meta)))
            active = kept
        elif etype in ("prd.registered", ledger_core.PRD_RESIGNED) and type(pid := payload.get("prd_id")) is str and type(rev := payload.get("revision")) is int: latest_prd[(pid, rev)] = payload.get("authorization") if type(payload.get("authorization")) is str else None
    return active, revoked, latest_prd
def _prd_ledger_auth_consistent(ordered: Sequence[Mapping[str, Any]], authorization: str, *, prd_id: str | None, prd_revision: int | None) -> tuple[bool, str]:
    active, revoked, latest_prd = _ledger_grant_state(ordered, include_issued=False)
    if prd_id is not None and prd_revision is not None and (prd_id, prd_revision) in latest_prd and latest_prd[(prd_id, prd_revision)] != authorization: return False, f"PRD authorization mismatches ledger record for {prd_id} rev {prd_revision}"
    if any(auth == authorization for _, _, auth, _, _ in active): return True, "matched active grant.recorded authorization in ledger"
    if authorization in revoked: return False, "PRD authorization has been revoked in ledger"
    return (True, "matched unrevoked registered PRD authorization in ledger") if prd_id is not None and prd_revision is not None and latest_prd.get((prd_id, prd_revision)) == authorization else (False, "PRD authorization string not found in verified ledger grants")
def _repair_grant_matches(ordered: Sequence[Mapping[str, Any]], authorization: object, *, drawing_id: str, base_rev: int, cand_rev: int, moment: datetime) -> bool:
    if not _is_valid_prd_auth(authorization): return False
    active, revoked, _ = _ledger_grant_state(ordered, include_issued=True)
    if str(authorization) in revoked: return False
    for _, etype, auth, _, meta in active:
        if auth != authorization or (exp := _parse_iso_aware(meta.get("expires_at"))) is None or moment >= exp: continue
        if (etype == ledger_core.GRANT_RECORDED and isinstance(obj := meta.get("object"), Mapping) and obj.get("kind") == "drawing" and obj.get("id") == drawing_id and type(rev := obj.get("revision")) is int and rev in (base_rev, cand_rev) and str(meta.get("reason") or "").startswith("repair_amend:")) or (etype == "grant.issued" and isinstance(scope := meta.get("scope"), Mapping) and scope.get("kind") == "repair_amend" and scope.get("drawing_id") == drawing_id and type(rev := scope.get("revision")) is int and rev in (base_rev, cand_rev)): return True
    return False
def effective_amend_budget(ordered: Sequence[Mapping[str, Any]], drawing_id: str, *, now: datetime | None = None) -> int:
    if isinstance(ordered, (str, bytes, bytearray, Mapping)) or not isinstance(ordered, Sequence): raise AuthorityError(FIELD_RANGE, "/events", "events must be a sequence of mappings")
    if _DRAWING_ID_RE.fullmatch(drw := _non_empty_line(drawing_id, "/drawing_id")) is None: raise AuthorityError(FIELD_RANGE, "/drawing_id", f"invalid drawing_id {drw!r}")
    evs = _ordered_events(ordered, now=_check_aware(now)) if now is not None else sorted([ev for ev in ordered if isinstance(ev, Mapping) and type(s := ev.get("seq")) is int and s >= 1 and _parse_iso_aware(ev.get("at")) is not None], key=lambda item: int(item["seq"]))
    return next((int(scope["amend_budget"]) for ev in reversed(evs) if ev.get("type") == "operator.override" and isinstance(a := ev.get("actor"), Mapping) and type(role := a.get("role")) is str and role in ledger_core.allowed_roles("operator.override") and isinstance(p := ev.get("payload"), Mapping) and _is_valid_prd_auth(p.get("capability_ref")) and (scope := p.get("scope") if isinstance(p.get("scope"), Mapping) else {}).get("drawing_id") in (None, "*", drw) and type(scope.get("amend_budget")) is int and scope["amend_budget"] >= 1), DEFAULT_AMEND_BUDGET)
_effective_amend_budget = effective_amend_budget
def _review_id_matches(ev_rid: str | None, req_rid: str | None, req_path: str | None) -> bool:
    if ev_rid is None or not (reqs := [x.strip().replace("\\", "/") for x in (req_rid, req_path) if type(x) is str and x.strip()]): return True
    ev_c = ev_rid.strip().replace("\\", "/").casefold()
    if "/" in ev_c and any("/" in r for r in reqs): return any(ev_c == r.casefold() for r in reqs if "/" in r)
    ev_a = {ev_c, (en := ev_c.rsplit("/", 1)[-1]), en[:-5] if en.endswith(".json") else en}
    req_a = {a for r in reqs for n in (r.rsplit("/", 1)[-1],) for a in (r.casefold(), n.casefold(), (n[:-5] if n.casefold().endswith(".json") else n).casefold())}
    return ev_c in req_a or any(r.casefold() in ev_a for r in reqs)
def _count_finding_argue_history(ordered: Sequence[Mapping[str, Any]], *, fid: str, review_id: str | None, review_report_path: str | None = None) -> tuple[int, int, int]:
    wfid, disputes, adjudications, post_adj = fid.casefold(), 0, 0, 0
    for ev in ordered:
        if (etype := ev.get("type")) not in ("finding.disputed", "finding.adjudicated"): continue
        p, obj = (ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}), (ev.get("object") if isinstance(ev.get("object"), Mapping) else {})
        if type(ev_fid := p.get("fid")) is not str or ev_fid.strip().casefold() != wfid or not _review_id_matches(_s(p, "review_id") or (_s(obj, "id") if obj.get("kind") == "review" else None), review_id, review_report_path): continue
        disputes, adjudications, post_adj = (disputes + 1, adjudications, post_adj + int(adjudications >= 1)) if etype == "finding.disputed" else (disputes, adjudications + 1, post_adj)
    return disputes, adjudications, post_adj
def _s(m: Mapping[str, Any], k: str) -> str | None: return v.strip() if type(v := m.get(k)) is str and v.strip() else None
def _parse_obj_coords(obj: Mapping[str, Any]) -> tuple[bool, str | None, str | None, int | None]:
    okind, oid, raw_r = obj.get("kind"), (obj.get("id").strip() if type(obj.get("id")) is str else ""), (obj.get("rev", obj.get("revision")) if obj.get("kind") in ("task", "drawing") else None)
    if raw_r is not None and type(raw_r) is not int: return False, None, None, None
    return ((True, m.group(1), m.group(2), raw_r) if (m := _TARGET_RE.fullmatch(oid)) else ((True, None, oid, raw_r) if _TASK_ID_RE.fullmatch(oid) else (False, None, None, None))) if okind == "task" else (((True, oid, None, raw_r) if _DRAWING_ID_RE.fullmatch(oid) else (False, None, None, None)) if okind == "drawing" else (True, None, None, None))
def _artifact_coord(p: Mapping[str, Any]) -> tuple[str | None, str | None]:
    pkg = p.get("package") if isinstance(p.get("package"), Mapping) else {}; art = pkg.get("artifact") if "artifact" in pkg else pkg; raw = art.get("path") if isinstance(art, Mapping) else art
    return (None, None) if (not isinstance(raw, str) or (m := _ARTIFACT_RE.fullmatch(norm := raw.replace("\\", "/"))) is None or any(seg in ("", ".", "..") for seg in norm.split("/"))) else ((drw, m.group(2)) if set(_DRW_TOKEN_RE.findall(norm)) == {(drw := m.group(1) or m.group(3))} else (None, None))
def _is_formal_code_review(ev: Mapping[str, Any]) -> bool:
    actor, obj, p = ev.get("actor"), ev.get("object"), ev.get("payload")
    return isinstance(actor, Mapping) and actor.get("role") == "supervisor" and isinstance(obj, Mapping) and isinstance(p, Mapping) and type(did := p.get("dispatch_id")) is str and bool(did) and did == did.strip() and p.get("review_id") == (rid := f"code:{did}") and obj.get("kind") == "review" and obj.get("id") == rid and isinstance(art := (p.get("package", {}).get("artifact") if isinstance(p.get("package"), Mapping) else None), Mapping) and type(art.get("path")) is str and bool(art["path"].strip()) and type(art.get("sha256")) is str and _HEX64_RE.fullmatch(art["sha256"]) is not None
def _drawing_work_facts(ordered: Sequence[Mapping[str, Any]], drawing_id: str) -> tuple[set[str], int]:
    frozen: set[str] = set(); start_seq = first_rev = active_drw = None; latest_rev = reopens = 0; repair_revs: set[int] = set()
    for ev in ordered:
        etype, p, obj, seq = ev.get("type"), ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}, ev.get("object") if isinstance(ev.get("object"), Mapping) else {}, int(ev["seq"])
        if etype == "drawing.activated" and isinstance(drw := p.get("drawing"), Mapping) and type(drw.get("id")) is str: active_drw = drw["id"]
        elif etype == "drawing.closed" and p.get("drawing_id") == active_drw: active_drw = None
        elif etype == "drawing.validated" and p.get("drawing_id") == drawing_id and type(rev := p.get("revision")) is int: latest_rev = max(latest_rev, rev); (repair_revs.add(rev) if p.get("reason") == "repair" or (start_seq is not None and seq > start_seq and first_rev is not None and rev > first_rev) else None)
        elif etype == "drawing.reopened" and p.get("drawing_id") == drawing_id: reopens += 1; start_seq, first_rev = (seq, max(latest_rev, 1)) if start_seq is None else (start_seq, first_rev)
        elif etype in _FROZEN_TASK_EVENTS:
            owner, tid = p.get("drawing_id"), p.get("task_id")
            if etype == "dispatch.requested" and type(t := p.get("target")) is str and (m := _TARGET_RE.fullmatch(t.strip())): owner, tid = owner or m.group(1), tid or m.group(2)
            elif obj.get("kind") == "task" and type(oid := obj.get("id")) is str and (m := _TARGET_RE.fullmatch(oid.strip())): owner, tid = owner or m.group(1), tid or m.group(2)
            if (owner or active_drw) in (None, drawing_id) and type(tid) is str and tid.strip(): frozen.add(tid.strip()); start_seq, first_rev = (seq, max(latest_rev, 1)) if start_seq is None else (start_seq, first_rev)
    return frozen, max(len(repair_revs), reopens)
def _fold_state(ordered: Sequence[Mapping[str, Any]], *, ledger_segment: str, drawing_id: str | None, task_id: str | None) -> tuple[AdjudicationSnapshot, dict[tuple[str | None, int | None, str], Mapping[str, Any]], dict[str, tuple[set[str], set[str], int | None, bool, bool]], set[str], dict[tuple[str | None, int | None, str], str], dict[tuple[str | None, int | None, str], str | None]]:
    head_seq, active_drw, active_rev, latest_revs, revs, task_states, last_task, disp_info, returned, active_reviews, latest_disp, comp_disp = (int(ordered[-1]["seq"]) if ordered else 0), None, None, {}, {}, {}, None, {}, set(), {}, {}, {}
    cur_rev_of = lambda d: active_rev if d is not None and d == active_drw else (revs[d] if d in revs else (latest_revs.get(d) if d is not None else None))
    for ev in ordered:
        etype, p, obj = ev.get("type"), ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}, ev.get("object") if isinstance(ev.get("object"), Mapping) else {}
        if etype == "drawing.validated" and type(d := p.get("drawing_id")) is str and type(r := p.get("revision")) is int: latest_revs[d] = max(latest_revs.get(d, 0), r)
        elif etype == "drawing.activated" and isinstance(drw := p.get("drawing"), Mapping) and type(drw.get("id")) is str: active_drw, active_rev = drw["id"], (drw["rev"] if type(drw.get("rev")) is int else latest_revs.get(drw["id"])); (revs.__setitem__(active_drw, active_rev) if active_rev is not None else None)
        elif etype == "drawing.closed" and p.get("drawing_id") == active_drw: active_drw, active_rev = None, None
        elif etype == ledger_core.DISPATCH_REQUESTED and (did := _s(p, "dispatch_id")) is not None:
            tg = _s(p, "target") or ""; tg_drw, tg_tid = ((m.group(1), m.group(2)) if (m := _TARGET_RE.fullmatch(tg)) else ((None, tg) if _TASK_ID_RE.fullmatch(tg) else (None, None)))
            o_drws, o_tids, _, _, o_ht = disp_info.get(did, (set(), set(), None, False, False)); p_drw, p_tid = _s(p, "drawing_id"), _s(p, "task_id")
            drws, tids = o_drws | {d for d in (p_drw, tg_drw) if d}, o_tids | {t for t in (p_tid, tg_tid) if t}; eff_drw = next(iter(drws)) if len(drws) == 1 else (active_drw if not drws else None); d_rev = p["drawing_revision"] if type(p.get("drawing_revision")) is int else cur_rev_of(eff_drw); disp_info[did] = (drws, tids, d_rev, True, o_ht or p_tid is not None)
            if p.get("kind", "worker") == "worker" and eff_drw is not None and len(drws) <= 1 and len(tids) == 1: latest_disp[(eff_drw, d_rev, next(iter(tids)))] = did
        elif etype == ledger_core.DISPATCH_ENDED and (did := _s(p, "dispatch_id")) is not None:
            (returned.add(did) if p.get("outcome") == "returned" else None); (disp_info.__setitem__(did, (d[0], d[1] | {etid}, d[2], d[3], True)) if (etid := _s(p, "task_id")) is not None and (d := disp_info.get(did, (set(), set(), None, False, False))) else None)
        elif etype == "review.requested":
            ok, o_drw, o_tid, raw_or = _parse_obj_coords(obj); raw_pr, did = p.get("drawing_revision", p.get("revision")), (_s(p, "dispatch_id") or "")
            d_drws, d_tids, d_rev, d_req, d_ht = disp_info.get(did, (set(), set(), None, False, False)) if did else (set(), set(), None, False, False)
            if not ok or (raw_pr is not None and type(raw_pr) is not int) or (obj.get("kind") != "task" and not (d_req and d_ht and len(d_tids) == 1)): continue
            art_drw, art_tid = _artifact_coord(p); owners, tids = {d for d in (o_drw or (active_drw if obj.get("kind") == "task" and o_tid else None), _s(p, "drawing_id"), art_drw, *d_drws) if d}, {t for t in (o_tid, _s(p, "task_id"), art_tid, *d_tids) if t}
            if len(tids) != 1 or len(owners) > 1 or (t_drw := (next(iter(owners)) if owners else active_drw)) is None: continue
            cur_rev, exp_revs = cur_rev_of(t_drw), {r for r in (raw_or, raw_pr, d_rev if d_req else None) if r is not None}
            if len(exp_revs) > 1 or (t_rev := (next(iter(exp_revs)) if exp_revs else cur_rev)) != cur_rev: continue
            if task_states.get(key := (t_drw, t_rev, next(iter(tids)))) == flow_model.COMPLETED: task_states[key] = flow_model.REVIEWING; last_task = key
            if task_states.get(key) == flow_model.REVIEWING and key not in active_reviews and _is_formal_code_review(ev) and latest_disp.get(key) == did and comp_disp.get(key) in (None, did): active_reviews[key] = ev
        elif etype in _TASK_STATE_BY_EVENT or etype == "task.unblocked":
            ok, o_drw, o_tid, raw_r = _parse_obj_coords(obj); p_drw, p_tid = _s(p, "drawing_id"), _s(p, "task_id")
            if not ok or (o_drw and p_drw and p_drw != o_drw) or (o_tid and p_tid and p_tid != o_tid) or not (t_tid := p_tid or o_tid) or (etype == "task.unblocked" and (type(new_st := p.get("to")) is not str or new_st not in flow_model.next_states(flow_model.BLOCKED, "task.unblocked"))): continue
            t_drw = p_drw or o_drw or active_drw; cur_rev = cur_rev_of(t_drw); t_rev = raw_r if raw_r is not None else cur_rev; key = (t_drw, t_rev, t_tid)
            task_states[key] = str(p["to"]) if etype == "task.unblocked" else _TASK_STATE_BY_EVENT[str(etype)]; active_reviews.pop(key, None); (latest_disp.pop(key, None) if etype in ("task.activated", "task.repairing", "task.resumed") else None); (comp_disp.__setitem__(key, _s(p, "dispatch_id")) if etype == "task.completed" else comp_disp.pop(key, None)); last_task = key if t_rev == cur_rev else last_task
    snap_drw = drawing_id or active_drw or (last_task[0] if last_task else None); snap_rev = cur_rev_of(snap_drw); snap_tid = task_id or (last_task[2] if last_task and (snap_drw is None or (last_task[0], last_task[1]) == (snap_drw, snap_rev)) else None)
    return AdjudicationSnapshot(ledger_segment, head_seq, snap_drw, snap_rev, snap_tid, task_states.get((snap_drw, snap_rev, snap_tid)) if snap_tid is not None else None), active_reviews, disp_info, returned, latest_disp, comp_disp
def _derive_snapshot(ordered: Sequence[Mapping[str, Any]], *, ledger_segment: str, drawing_id: str | None, task_id: str | None) -> AdjudicationSnapshot: return _fold_state(ordered, ledger_segment=ledger_segment, drawing_id=drawing_id, task_id=task_id)[0]
def _allow(req: AuthorityRequest, actor_id: str, target: str, reason: str, at_iso: str, in_hash: str) -> AuthorityDecision: return AuthorityDecision(True, "authorized", req.action, req.actor_role, actor_id, target, reason, at_iso, in_hash)
def _deny(zone: str, req: AuthorityRequest, actor_id: str, target: str, detail: str, at_iso: str, in_hash: str, code: str, kind: Category, blocked: str | None, violations: Sequence[str], events: Sequence[supervisor_judge.PlannedEvent]) -> AuthorityDecision: return AuthorityDecision(False, zone, req.action, req.actor_role, actor_id, target, detail, at_iso, in_hash, code, kind, blocked, tuple(violations), tuple(events))
class AuthorityPolicy:
    """REQ-178 督导代决权策略引擎（四禁区、禁自签评审、禁直改代码与合法例外放行）。"""
    def evaluate(self, request: AuthorityRequest, *, events: Sequence[Mapping[str, Any]], now: datetime) -> AuthorityDecision:
        if not isinstance(request, AuthorityRequest): raise AuthorityError(FIELD_RANGE, "/request", "expected AuthorityRequest")
        moment = _check_aware(now); at_iso = moment.isoformat()
        if request.action not in ACTIONS or request.actor_role not in ACTOR_ROLES: raise AuthorityError(FIELD_RANGE, "/request/action" if request.action not in ACTIONS else "/request/actor_role", "unknown action or actor_role")
        actor_id, target, reason = _non_empty_line(request.actor_id, "/request/actor_id"), _non_empty_line(request.target, "/request/target"), _non_empty_line(request.reason, "/request/reason")
        drw_id, tid = _resolve_task_scope(target, _opt_line(request.drawing_id, "/request/drawing_id"), _opt_line(request.task_id, "/request/task_id"))
        prd_id, arch_id, review_id = _opt_line(request.prd_id, "/request/prd_id"), _opt_line(request.arch_id, "/request/arch_id"), _opt_line(request.review_id, "/request/review_id")
        if (request.prd_revision is not None and (type(request.prd_revision) is not int or request.prd_revision < 1)) or type(request.still_objecting) is not bool or (request.amend_budget is not None and (type(request.amend_budget) is not int or request.amend_budget < 1)): raise AuthorityError(FIELD_RANGE, "/request", "invalid prd_revision, still_objecting or amend_budget")
        ordered = _ordered_events(events, now=moment); in_hash = _canonical_sha256({"action": request.action, "actor_id": actor_id, "actor_role": request.actor_role, "amend_budget": request.amend_budget, "arch_id": arch_id, "at": at_iso, "authorization": request.authorization, "base_arch": _thaw(request.base_arch), "base_drawing": _thaw(request.base_drawing), "candidate_arch": _thaw(request.candidate_arch), "candidate_drawing": _thaw(request.candidate_drawing), "drawing_id": drw_id, "edit_paths": list(request.edit_paths), "events_digest": _events_digest(ordered), "fid": request.fid, "prd_id": prd_id, "prd_revision": request.prd_revision, "reason": reason, "review_id": review_id, "review_receipt": _thaw(request.review_receipt), "review_report": _thaw(request.review_report), "review_report_path": request.review_report_path, "still_objecting": request.still_objecting, "target": target, "task_id": tid})
        if request.action == ACTION_PRD_SIGN: return self._eval_prd_sign(request, ordered, actor_id, target, reason, prd_id or target, at_iso, in_hash)
        if request.action == ACTION_ARCH_CHANGE: return self._eval_arch_change(request, ordered, actor_id, target, reason, arch_id or target, drw_id, tid, at_iso, in_hash)
        if request.action in OPERATOR_EXCLUSIVE_ACTIONS: return self._eval_operator_exclusive(request, actor_id, target, reason, drw_id, tid, at_iso, in_hash)
        if request.action == ACTION_ADJUDICATE_FINDING: return self._eval_second_argue(request, ordered, actor_id, target, reason, drw_id, tid, review_id, at_iso, in_hash)
        if request.action == ACTION_ACCEPT_REVIEW: return self._eval_accept_review(request, ordered, actor_id, target, reason, drw_id, tid, review_id, at_iso, in_hash)
        return self._eval_edit_file(request, actor_id, target, reason, drw_id, tid, at_iso, in_hash) if request.action == ACTION_EDIT_FILE else self._eval_repair_amend(request, ordered, moment, actor_id, target, reason, drw_id, tid, at_iso, in_hash)
    def _eval_prd_sign(self, req: AuthorityRequest, ordered: Sequence[Mapping[str, Any]], actor_id: str, target: str, reason: str, prd_id: str, at_iso: str, in_hash: str) -> AuthorityDecision:
        if req.actor_role == "operator":
            if req.authorization is not None and not _is_valid_prd_auth(req.authorization): raise AuthorityError(FIELD_RANGE, "/request/authorization", "operator PRD authorization format invalid")
            return _allow(req, actor_id, target, reason, at_iso, in_hash)
        if _is_valid_prd_auth(req.authorization):
            ok, detail = _prd_ledger_auth_consistent(ordered, str(req.authorization), prd_id=prd_id, prd_revision=req.prd_revision)
            if ok: return _allow(req, actor_id, target, detail, at_iso, in_hash)
            tag = "prd_authorization_ledger_mismatch"
        else: detail, tag = "PRD delegated signing rejected: authorization must match ^operator@[^:\\s]+:\\S.*$", "prd_authorization_invalid_format"
        return _deny("prd_sign", req, actor_id, target, detail, at_iso, in_hash, SCOPE_FROZEN, "business_reject", None, (tag,), (_denied_event(attempted_type="prd.registered", actor_role=req.actor_role, actor_id=actor_id, obj_kind="prd", obj_id=prd_id, reason=detail, at=at_iso),))
    def _eval_arch_change(self, req: AuthorityRequest, ordered: Sequence[Mapping[str, Any]], actor_id: str, target: str, reason: str, arch_id: str, drw_id: str | None, tid: str | None, at_iso: str, in_hash: str) -> AuthorityDecision:
        if req.base_arch is None or req.candidate_arch is None: raise AuthorityError(FIELD_RANGE, "/request/arch", "arch_change requires both base_arch and candidate_arch")
        base_d = _thaw(req.base_arch); violations = list(diff_arch_forbidden_changes(base_d, req.candidate_arch))
        if req.actor_role != "operator" and ((reg := max(((int(p["revision"]), str(p["arch_hash"])) for ev in ordered if ev.get("type") == "arch.registered" and isinstance(p := ev.get("payload"), Mapping) and p.get("arch_id") == arch_id and type(p.get("revision")) is int and type(p.get("arch_hash")) is str), default=None)) is None or arch_schema.content_digest(base_d) != reg[1] or (type(base_d.get("revision")) is int and base_d["revision"] != reg[0])): violations.append("arch_base_unregistered_or_hash_mismatch")
        if req.actor_role == "operator" or not violations: return _allow(req, actor_id, target, reason, at_iso, in_hash)
        detail = f"ARCH forbidden zone hit ({', '.join(violations[:6])})"
        return _deny("arch_change", req, actor_id, target, detail, at_iso, in_hash, SCOPE_FROZEN, "business_reject", "BLOCK_CONFIRM_REQUIRED", sorted(set(violations)), [_denied_event(attempted_type="arch.registered", actor_role=req.actor_role, actor_id=actor_id, obj_kind="arch", obj_id=arch_id, reason=detail, at=at_iso)] + ([_blocked_event(task_id=tid, drawing_id=drw_id, code="BLOCK_CONFIRM_REQUIRED", suggested_action="escalate forbidden ARCH change to operator for explicit confirmation", default_if_ignored="keep task blocked until operator confirms ARCH change", reason=detail, at=at_iso)] if tid is not None else []))
    def _eval_operator_exclusive(self, req: AuthorityRequest, actor_id: str, target: str, reason: str, drw_id: str | None, tid: str | None, at_iso: str, in_hash: str) -> AuthorityDecision:
        if req.actor_role == "operator": return _allow(req, actor_id, target, reason, at_iso, in_hash)
        block_code, attempted = OPERATOR_EXCLUSIVE_ACTIONS[req.action]; detail, obj_id = f"operator-exclusive action {req.action!r} cannot be self-signed by {req.actor_role!r}", (_task_obj(drw_id, tid) if tid else target)
        return _deny("operator_exclusive", req, actor_id, target, detail, at_iso, in_hash, SCOPE_FROZEN, "business_reject", block_code, (f"operator_only:{req.action}",), [_denied_event(attempted_type=attempted, actor_role=req.actor_role, actor_id=actor_id, obj_kind="task" if tid else "system", obj_id=obj_id, reason=detail, at=at_iso)] + ([_blocked_event(task_id=tid, drawing_id=drw_id, code=block_code, suggested_action=f"request operator decision for {req.action}", default_if_ignored=f"keep task blocked ({block_code}) awaiting operator sign-off", reason=detail, at=at_iso)] if tid is not None else []))
    def _eval_second_argue(self, req: AuthorityRequest, ordered: Sequence[Mapping[str, Any]], actor_id: str, target: str, reason: str, drw_id: str | None, tid: str | None, review_id: str | None, at_iso: str, in_hash: str) -> AuthorityDecision:
        fid = _non_empty_line(req.fid, "/request/fid"); disputes, adjudications, post_adj = _count_finding_argue_history(ordered, fid=fid, review_id=review_id, review_report_path=req.review_report_path)
        if req.actor_role == "operator" or not (disputes >= 2 or post_adj >= 1 or (adjudications >= 1 and req.still_objecting)): return _allow(req, actor_id, target, reason, at_iso, in_hash)
        detail, (obj_kind, obj_id) = f"second argue on finding {fid} forbids supervisor self-adjudication (disputes={disputes}, adjudications={adjudications}, post_adj={post_adj})", (("review", review_id) if review_id else (("task", _task_obj(drw_id, tid)) if tid else ("review", target)))
        return _deny("second_argue", req, actor_id, target, detail, at_iso, in_hash, SCOPE_FROZEN, "conflict", "BLOCK_VERDICT_CONFLICT", (f"second_argue:{fid}",), [_denied_event(attempted_type="finding.adjudicated", actor_role=req.actor_role, actor_id=actor_id, obj_kind=obj_kind, obj_id=obj_id, reason=detail, at=at_iso)] + ([_blocked_event(task_id=tid, drawing_id=drw_id, code="BLOCK_VERDICT_CONFLICT", suggested_action=f"escalate disputed finding {fid} to human operator for final verdict", default_if_ignored="keep task blocked on BLOCK_VERDICT_CONFLICT until human resolves dispute", reason=detail, at=at_iso)] if tid is not None else []))
    def _eval_accept_review(self, req: AuthorityRequest, ordered: Sequence[Mapping[str, Any]], actor_id: str, target: str, reason: str, drw_id: str | None, tid: str | None, review_id: str | None, at_iso: str, in_hash: str) -> AuthorityDecision:
        violations: list[str] = ([f"review_accept_role_forbidden:{req.actor_role}"] if req.actor_role not in ("supervisor", "operator") else []) + ([] if is_review_report_path(req.review_report_path) else ["review_report_path_invalid_or_missing"])
        if not isinstance(req.review_report, Mapping): violations.append("review_report_missing")
        else:
            report = _thaw(req.review_report)
            if report.get("schema") != review_schema.SCHEMA: violations.append(f"review_schema_not_v2:{report.get('schema')}")
            else:
                violations.extend(f"review_basis:{p['code']}:{p['path']}" for p in review_schema.check_release_basis(report)[:4]); rev = report.get("reviewer") if isinstance(report.get("reviewer"), Mapping) else {}
                if rev.get("role") != "reviewer": violations.append(f"review_self_signed_role:{rev.get('role')}")
                if rev.get("independence_declared") is not True: violations.append("review_independence_not_declared")
                if not (by := str(rev.get("by") or "").strip()) or by.casefold() == actor_id.casefold() or by.casefold() in _SUPERVISOR_ALIASES: violations.append(f"review_self_signed_by:{by or 'empty'}")
                if isinstance(fnds := report.get("findings"), Sequence) and any(isinstance(f, Mapping) and f.get("severity") in ("P0", "P1") and f.get("status") != "resolved" for f in fnds): violations.append("review_unresolved_blocking_finding")
                art = (report.get("input") or {}).get("artifact") if isinstance(report.get("input"), Mapping) else {}
                if tid is None: violations.extend(["review_code_requires_task_scope"] if (report.get("type") == "code" or (isinstance(art, Mapping) and (art.get("kind") == "code" or str(art.get("path") or "").endswith("code-bundle.json")))) else (["review_artifact_mismatch"] if (not isinstance(art, Mapping) or not (art_id := str(art.get("id") or "").strip()) or art_id != target or any(x is not None and x != art_id for x in (drw_id, _opt_line(req.prd_id, "/request/prd_id"), _opt_line(req.arch_id, "/request/arch_id")))) else []))
                else:
                    if report.get("type") != "code" or not isinstance(art, Mapping) or art.get("kind") != "code" or str(art.get("id") or "").strip() not in ({_task_obj(drw_id, tid), tid} if drw_id else {tid}): violations.append("review_artifact_mismatch")
                    snap, active_revs, disp_info, returned, latest_disp, comp_disp = _fold_state(ordered, ledger_segment="current.jsonl", drawing_id=drw_id, task_id=tid)
                    if (cur_st := snap.task_state) not in flow_model.STATES or flow_model.ACCEPTED not in flow_model.next_states(cur_st, "task.accepted"): violations.append(f"task_state_not_reviewing:{cur_st}")
                    key = (snap.drawing_id, snap.drawing_rev, tid); req_ev = active_revs.get(key); req_p = req_ev["payload"] if req_ev is not None and _is_formal_code_review(req_ev) else None; did = req_p["dispatch_id"] if req_p is not None else None
                    disp_ok = did is not None and did in disp_info and disp_info[did][3] and len(disp_info[did][1]) == 1 and did in returned and latest_disp.get(key) == did and comp_disp.get(key) in (None, did) and (review_id is None or req_p["review_id"] == review_id)
                    if req_p is None or not disp_ok: violations.append("review_request_or_dispatch_missing")
                    elif isinstance(art, Mapping):
                        pkg_art, rep_did, rcpt = req_p["package"]["artifact"], (((report.get("rubric") or {}).get("lenses") or {}).get("dispatch_id") if isinstance(report.get("rubric"), Mapping) else None), (req.review_receipt if isinstance(req.review_receipt, Mapping) else None)
                        if art.get("path") != str(pkg_art.get("path") or "").replace("\\", "/") or art.get("sha256") != pkg_art.get("sha256"): violations.append("review_artifact_binding_mismatch")
                        if type(rep_did) is not str or rep_did != did: violations.append("review_dispatch_id_mismatch")
                        if rcpt is None or not isinstance(r_art := rcpt.get("artifact"), Mapping) or not isinstance(r_rev := rcpt.get("review"), Mapping) or r_art.get("hash") != art.get("sha256") or type(r_rev.get("report_sha256")) is not str or _HEX64_RE.fullmatch(r_rev["report_sha256"]) is None: violations.append("review_receipt_missing_or_mismatch")
        if not violations: return _allow(req, actor_id, target, reason, at_iso, in_hash)
        detail, (obj_kind, obj_id) = f"independent codist/review@2 report required for acceptance ({', '.join(violations[:4])})", (("task", _task_obj(drw_id, tid)) if tid else ("review", review_id or target))
        return _deny("self_signed_review", req, actor_id, target, detail, at_iso, in_hash, REVIEW_MISSING, "business_reject", None, sorted(set(violations)), (_denied_event(attempted_type="task.accepted", actor_role=req.actor_role, actor_id=actor_id, obj_kind=obj_kind, obj_id=obj_id, reason=detail, at=at_iso),))
    def _eval_edit_file(self, req: AuthorityRequest, actor_id: str, target: str, reason: str, drw_id: str | None, tid: str | None, at_iso: str, in_hash: str) -> AuthorityDecision:
        if isinstance(req.edit_paths, (str, bytes)) or not isinstance(req.edit_paths, Sequence) or not req.edit_paths or any(type(p) is not str or not p.strip() for p in req.edit_paths): raise AuthorityError(FIELD_RANGE, "/request/edit_paths", "edit_file requires non-empty string edit_paths")
        if req.actor_role == "worker": return _allow(req, actor_id, target, reason, at_iso, in_hash)
        norm_paths = [p.strip() for p in req.edit_paths]; detail = f"supervisor direct edit of code/tests/artifacts is forbidden ({', '.join(norm_paths[:4])}); only authorized REQ-38 repair_amend is allowed"
        return _deny("direct_code_edit", req, actor_id, target, detail, at_iso, in_hash, SCOPE_DRIFT, "business_reject", None, sorted(f"supervisor_direct_edit_forbidden:{p}" for p in norm_paths), (_denied_event(attempted_type="drawing.validated" if any(p.startswith("drawings/") for p in norm_paths) else "task.completed", actor_role=req.actor_role, actor_id=actor_id, obj_kind="task" if tid else ("drawing" if drw_id else "system"), obj_id=_task_obj(drw_id, tid) if tid else (drw_id or target), reason=detail, at=at_iso),))
    def _eval_repair_amend(self, req: AuthorityRequest, ordered: Sequence[Mapping[str, Any]], moment: datetime, actor_id: str, target: str, reason: str, drw_id: str | None, tid: str | None, at_iso: str, in_hash: str) -> AuthorityDecision:
        if not isinstance(req.base_drawing, Mapping) or not isinstance(req.candidate_drawing, Mapping): raise AuthorityError(FIELD_RANGE, "/request/drawing", "repair_amend requires both base_drawing and candidate_drawing")
        base_d, cand_d = _thaw(req.base_drawing), _thaw(req.candidate_drawing); b_id, c_id, b_rev, c_rev = _non_empty_line(base_d.get("drawing_id"), "/request/base_drawing/drawing_id"), _non_empty_line(cand_d.get("drawing_id"), "/request/candidate_drawing/drawing_id"), base_d.get("revision"), cand_d.get("revision")
        if b_id != c_id or (drw_id is not None and drw_id != b_id) or type(b_rev) is not int or b_rev < 1 or type(c_rev) is not int or c_rev != b_rev + 1: raise AuthorityError(FIELD_RANGE, "/request/drawing", "repair_amend requires matching drawing_id and revision == base + 1")
        drw_id, expected_path = b_id, f"drawings/{b_id}.md"
        if req.edit_paths and (bad := sorted(str(p) for p in req.edit_paths if not _is_safe_rel_posix(p) or str(p) != expected_path)): return _deny("direct_code_edit", req, actor_id, target, (detail := f"repair_amend may only write {expected_path}, got {', '.join(bad[:4])}"), at_iso, in_hash, SCOPE_DRIFT, "business_reject", None, [f"repair_amend_path_forbidden:{p}" for p in bad], (_denied_event(attempted_type="drawing.validated", actor_role=req.actor_role, actor_id=actor_id, obj_kind="drawing", obj_id=drw_id, reason=detail, at=at_iso),))
        if req.actor_role != "operator" and not _repair_grant_matches(ordered, req.authorization, drawing_id=drw_id, base_rev=b_rev, cand_rev=c_rev, moment=moment): return _deny("repair_amend_auth", req, actor_id, target, (detail := f"REQ-38 repair_amend requires active unrevoked unexpired repair grant targeting {drw_id} in ledger"), at_iso, in_hash, SCOPE_FROZEN, "business_reject", None, ("repair_capability_ref_invalid",), (_denied_event(attempted_type="drawing.validated", actor_role=req.actor_role, actor_id=actor_id, obj_kind="drawing", obj_id=drw_id, reason=detail, at=at_iso),))
        reg_drw = max(((int(p["revision"]), str(p["drawing_hash"])) for ev in ordered if ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drw_id and type(p.get("revision")) is int and type(p.get("drawing_hash")) is str), default=None)
        if req.actor_role != "operator" and (reg_drw is None or reg_drw[0] != b_rev or drawing_schema.drawing_hash(base_d) != reg_drw[1]): return _deny("repair_amend_frozen", req, actor_id, target, (detail := f"REQ-38 repair_amend base_drawing rev/hash does not match latest registered {drw_id}"), at_iso, in_hash, SCOPE_FROZEN, "business_reject", None, ("repair_base_drawing_hash_mismatch",), (_denied_event(attempted_type="drawing.validated", actor_role=req.actor_role, actor_id=actor_id, obj_kind="drawing", obj_id=drw_id, reason=detail, at=at_iso),))
        frozen, used_amends, trusted_budget = *_drawing_work_facts(ordered, drw_id), effective_amend_budget(ordered, drw_id)
        if req.actor_role != "operator" and ((req.amend_budget is not None and req.amend_budget > trusted_budget) or used_amends >= trusted_budget):
            detail = f"REQ-39 amend budget rejected for {drw_id} (used={used_amends}, requested={req.amend_budget}, trusted={trusted_budget})"
            return _deny("repair_amend_budget", req, actor_id, target, detail, at_iso, in_hash, SCOPE_FROZEN, "business_reject", "BLOCK_AMEND_BUDGET", (f"amend_budget_exhausted:{used_amends}/{trusted_budget}",), [_denied_event(attempted_type="drawing.validated", actor_role=req.actor_role, actor_id=actor_id, obj_kind="drawing", obj_id=drw_id, reason=detail, at=at_iso)] + ([_blocked_event(task_id=tid, drawing_id=drw_id, code="BLOCK_AMEND_BUDGET", suggested_action=f"escalate {drw_id} amend budget exhaustion to operator", default_if_ignored="keep task blocked on BLOCK_AMEND_BUDGET", reason=detail, at=at_iso)] if tid is not None else []))
        findings: list[dict[str, str]] = []; drawing_schema.amend_delta(base_d, cand_d, sorted(frozen), findings); b_tasks, c_tasks = {t["task_id"]: t for t in drawing_schema.tasks_of(base_d) if type(t.get("task_id")) is str}, {t["task_id"]: t for t in drawing_schema.tasks_of(cand_d) if type(t.get("task_id")) is str}
        findings.extend({"code": SCOPE_FROZEN, "path": f"/tasks/{ftid}", "message": f"dispatched/frozen task {ftid} modified during repair_amend"} for ftid in sorted(frozen & b_tasks.keys() & c_tasks.keys()) if canonical_bytes(b_tasks[ftid]) != canonical_bytes(c_tasks[ftid]) and not any(ftid in f["message"] for f in findings))
        if findings: violations = sorted({f"{f['code']}:{f['path']}" for f in findings}); detail = f"REQ-38 repair_amend violated frozen drawing rules ({', '.join(violations[:4])})"; return _deny("repair_amend_frozen", req, actor_id, target, detail, at_iso, in_hash, SCOPE_FROZEN if any(f["code"] in (SCOPE_FROZEN, "E_REVISION_DROPS_ACCEPTED") for f in findings) else AMEND_OUT_OF_SCOPE, "business_reject", None, violations, (_denied_event(attempted_type="drawing.validated", actor_role=req.actor_role, actor_id=actor_id, obj_kind="drawing", obj_id=drw_id, reason=detail, at=at_iso),))
        return _allow(req, actor_id, target, reason, at_iso, in_hash)
    def evaluate_judge_action(self, action: supervisor_judge.JudgeAction, *, events: Sequence[Mapping[str, Any]], now: datetime, actor_role: str = "supervisor", actor_id: str = "codist.supervisor", context: supervisor_judge.JudgeContext | None = None) -> AuthorityDecision:
        if (checked := supervisor_judge.validate_judge_action(action)) is None or actor_role not in ACTOR_ROLES: raise AuthorityError(FIELD_RANGE, "/judge/action" if checked is None else "/actor_role", "invalid judge action or actor_role")
        clean_actor, moment = _non_empty_line(actor_id, "/actor_id"), _check_aware(now)
        if checked.kind == "adjudicate_finding":
            p = checked.payload
            if "still_objecting" in p and type(p["still_objecting"]) is not bool: raise AuthorityError(FIELD_RANGE, "/judge/action/payload/still_objecting", "still_objecting must be a bool")
            drw_id, tid = _resolve_task_scope(checked.target, _opt_line(p.get("drawing_id"), "/judge/action/payload/drawing_id"), _opt_line(p.get("task_id"), "/judge/action/payload/task_id"))
            if context is not None:
                ctx_drw, ctx_tid = _resolve_task_scope(context.current_task.strip(), _opt_line(context.active_drawing, "/context/active_drawing"), None) if isinstance(context.current_task, str) and context.current_task.strip() else (_opt_line(context.active_drawing, "/context/active_drawing"), None)
                if (drw_id is not None and ctx_drw is not None and drw_id != ctx_drw) or (tid is not None and ctx_tid is not None and tid != ctx_tid): raise AuthorityError(FIELD_RANGE, "/judge/action/payload/task_id", "action scope conflicts with JudgeContext")
                drw_id, tid = drw_id or ctx_drw, tid or ctx_tid
            return self.evaluate(AuthorityRequest(ACTION_ADJUDICATE_FINDING, actor_role, clean_actor, checked.target, checked.reason, tid, drw_id, fid=str(p["fid"]), review_id=_opt_line(p.get("review_id"), "/judge/action/payload/review_id") or (_opt_line(checked.target.removeprefix("review:"), "/judge/action/target") if checked.target.startswith("review:") else None), still_objecting=bool(p.get("still_objecting", False))), events=events, now=moment)
        return AuthorityDecision(True, "authorized", checked.kind, actor_role, clean_actor, checked.target, checked.reason, moment.isoformat(), _canonical_sha256({"action": checked.to_dict(), "actor_id": clean_actor, "actor_role": actor_role, "at": moment.isoformat(), "events_digest": _events_digest(_ordered_events(events, now=moment))}))
    def decide_with_policy(self, judge: supervisor_judge.SupervisorJudge, context: supervisor_judge.JudgeContext, *, events: Sequence[Mapping[str, Any]], now: datetime, actor_role: str = "supervisor", actor_id: str = "codist.supervisor") -> tuple[supervisor_judge.JudgeAction | None, AuthorityDecision | None]: supervisor_judge.validate_judge_instance(judge); action = supervisor_judge.validate_judge_action(judge.decide(context)); return (None, None) if action is None else (action, self.evaluate_judge_action(action, events=events, now=now, actor_role=actor_role, actor_id=actor_id, context=context))
class AdjudicationRecorder:
    """REQ-11 授权裁决三层落账与 ops.jsonl 载荷纯域构造器（domain 层，零 IO）。"""
    def __init__(self, policy: AuthorityPolicy | None = None) -> None: self.policy = policy if policy is not None else AuthorityPolicy()
    def snapshot_from_events(self, events: Sequence[Mapping[str, Any]], *, now: datetime, ledger_segment: str = "current.jsonl", drawing_id: str | None = None, task_id: str | None = None) -> AdjudicationSnapshot: return _derive_snapshot(_ordered_events(events, now=_check_aware(now)), ledger_segment=_validate_segment(ledger_segment), drawing_id=drawing_id, task_id=task_id)
    def plan(self, request: AuthorityRequest, *, events: Sequence[Mapping[str, Any]], now: datetime, evidence: Sequence[EvidenceRef | Mapping[str, Any]] = (), ledger_segment: str = "current.jsonl", verdict: str | None = None, proposal_id: str | None = None, proposal_decision: str | None = None, capability_ref: str | None = None, idempotency_key: str | None = None) -> AdjudicationRecord:
        moment = _check_aware(now); at_iso, segment = moment.isoformat(), _validate_segment(ledger_segment); decision, ordered = self.policy.evaluate(request, events=events, now=moment), _ordered_events(events, now=moment)
        drw_id, tid = _resolve_task_scope(decision.target, _opt_line(request.drawing_id, "/request/drawing_id"), _opt_line(request.task_id, "/request/task_id")); snapshot, ev_refs, planned = _derive_snapshot(ordered, ledger_segment=segment, drawing_id=drw_id, task_id=tid), _validate_evidence_refs(evidence), list(decision.ledger_events)
        if decision.allowed:
            if not ev_refs: raise AuthorityError(FIELD_RANGE, "/evidence", "REQ-11 adjudication requires at least one external evidence {path, sha256}", "input_error")
            summary = _clip(f"{request.action}({_opt_line(verdict, '/verdict') or _opt_line(proposal_decision, '/proposal_decision') or 'allowed'}): {decision.reason}")
            if request.action == ACTION_ADJUDICATE_FINDING:
                if not is_review_report_path(request.review_report_path) or (rep_ref := next((r for r in ev_refs if r.path == request.review_report_path), None)) is None: raise AuthorityError(FIELD_RANGE, "/request/review_report_path", "adjudicate_finding requires review_report_path in reviews/*.json with matching evidence sha256", "input_error")
                fid_s, rep_doc, rid, rname = _non_empty_line(request.fid, "/request/fid"), (_thaw(request.review_report) if isinstance(request.review_report, Mapping) else None), (_opt_line(request.review_id, "/request/review_id") or decision.target), str(request.review_report_path).rsplit("/", 1)[-1]
                if not isinstance(rep_doc, dict) or review_schema.validate_report(rep_doc)[0] or (isinstance(rr := (rep_doc.get("input") or {}).get("run_report") if isinstance(rep_doc.get("input"), Mapping) else None, str) and rr != request.review_report_path) or rid.casefold() not in {str(request.review_report_path).casefold(), rname.casefold(), rname.removesuffix(".json").casefold()} or not (isinstance(fnds := rep_doc.get("findings"), Sequence) and any(isinstance(f, Mapping) and f.get("id") == fid_s for f in fnds)): raise AuthorityError(FIELD_RANGE, "/request/fid", f"finding {fid_s!r} or review_id {rid!r} does not match verified @2 report {request.review_report_path}", "input_error")
                planned = [_planned_event("finding.adjudicated", "reviewer", {"kind": "review", "id": rid}, {"adjudicator": "supervisor", "fid": fid_s, "reason": summary, "report_sha256": rep_ref.sha256, "review_id": rid, "verdict": _non_empty_line(verdict, "/verdict")}, at=at_iso)]
            elif request.action == ACTION_ACCEPT_REVIEW and tid is not None:
                if not request.review_report_path or (rep_ref := next((r for r in ev_refs if r.path == request.review_report_path), None)) is None: raise AuthorityError(FIELD_RANGE, "/evidence", "accept_review evidence must include review_report_path", "input_error")
                if not isinstance(rcpt := request.review_receipt, Mapping) or not isinstance(r_rev := rcpt.get("review"), Mapping) or r_rev.get("report_sha256") != rep_ref.sha256: raise AuthorityError(FIELD_RANGE, "/request/review_receipt", "review_receipt.review.report_sha256 must match review_report_path sha256", "input_error")
                planned = [_planned_event("task.accepted", "supervisor", {"kind": "task", "id": _task_obj(drw_id, tid)}, {"reason": summary, "task_id": tid} | ({"drawing_id": drw_id} if drw_id else {}) | ({"review_id": rid} if (rid := _opt_line(request.review_id, "/request/review_id")) else {}) | ({"capability_ref": cref} if (cref := _opt_line(capability_ref, "/capability_ref")) else {}), at=at_iso)]
            else: pid, pdec, cref = (_opt_line(proposal_id, "/proposal_id") or f"adj:{request.action}:{decision.input_hash[:16]}"), (_opt_line(proposal_decision, "/proposal_decision") or _opt_line(verdict, "/verdict") or "approved"), (_opt_line(capability_ref, "/capability_ref") or _opt_line(request.authorization, "/request/authorization")); planned = [_planned_event("proposal.decided", "supervisor", {"kind": "proposal", "id": pid}, {"decision": pdec, "proposal_id": pid, "reason": summary} | ({"capability_ref": cref} if cref else {}), at=at_iso)]
            ops_level, ops_event = "info", "supervisor.adjudication.recorded"
        else: summary, ops_level, ops_event = _clip(f"{request.action}({decision.error_code or 'DENIED'}): {decision.reason}"), "warn", "supervisor.authority.denied"
        if idempotency_key is not None: tag = f"[op:{sha256_hex(_non_empty_line(idempotency_key, '/idempotency_key').encode('utf-8'))[:16]}] "; planned = [_planned_event(ev.event_type, ev.actor_role, dict(ev.obj), {**ev.payload, "reason": _clip(f"{tag}{ev.payload['reason']}")}, at=ev.at) for ev in planned]
        rec_hash = _canonical_sha256({"decision_hash": decision.input_hash, "evidence": [e.to_dict() for e in ev_refs], "ledger_events": [ev.to_dict() for ev in planned], "snapshot": snapshot.to_dict(), "summary": summary}, "/adjudication")
        return AdjudicationRecord(decision.allowed, request.action, summary, snapshot, ev_refs, decision, tuple(planned), ops_level, ops_event, {"action": request.action, "actor_id": decision.actor_id, "actor_role": decision.actor_role, "allowed": decision.allowed, "blocked_code": decision.blocked_code, "error_code": decision.error_code, "evidence": [e.to_dict() for e in ev_refs], "input_hash": rec_hash, "snapshot": snapshot.to_dict(), "summary": summary, "target": decision.target, "zone": decision.zone}, at_iso, rec_hash)
def verify_journal_entry(ent: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]], head_seq: int, idempotency_key: str | None = None) -> tuple[Mapping[str, Any], list[dict[str, Any]], Mapping[str, Any], datetime]:
    if not isinstance(rb := ent.get("result_base"), Mapping) or not isinstance(rec := rb.get("record"), Mapping) or not isinstance(dec := rb.get("decision"), Mapping) or rec.get("decision") != dec or not isinstance(pld := ent.get("planned"), list) or not pld or rec.get("ledger_events") != pld or type(allowed := rec.get("allowed")) is not bool or dec.get("allowed") is not allowed or allowed != (not any(isinstance(pl, Mapping) and pl.get("event_type") == "capability.denied" for pl in pld)) or (allowed and (dec.get("ledger_events") != [] or dec.get("error_code") is not None or dec.get("blocked_code") is not None)) or rb != {"allowed": allowed, "blocked_code": dec.get("blocked_code"), "committed_events": [], "decision": dec, "error_code": dec.get("error_code"), "input_hash": rec.get("input_hash"), "ok": allowed, "ops_entry": {}, "record": rec, "replayed": False} or not isinstance(snap := rec.get("snapshot"), Mapping) or type(snap_seq := snap.get("ledger_seq")) is not int or snap_seq < 0 or not isinstance(rec.get("summary"), str) or not rec["summary"].strip() or not isinstance(rec.get("evidence"), list) or (allowed and not rec["evidence"]) or rec.get("input_hash") != _canonical_sha256({"decision_hash": dec.get("input_hash"), "evidence": rec.get("evidence"), "ledger_events": pld, "snapshot": snap, "summary": rec.get("summary")}, "/journal") or (od := ent.get("ops_data")) != {"action": rec.get("action"), "actor_id": dec.get("actor_id"), "actor_role": dec.get("actor_role"), "allowed": allowed, "blocked_code": dec.get("blocked_code"), "error_code": dec.get("error_code"), "evidence": rec.get("evidence"), "input_hash": rec.get("input_hash"), "snapshot": snap, "summary": rec.get("summary"), "target": dec.get("target"), "zone": dec.get("zone")} or (ol := ent.get("ops_level")) != rec.get("ops_level") or ol != ("info" if allowed else "warn") or (oev := ent.get("ops_event")) != rec.get("ops_event") or oev != ("supervisor.adjudication.recorded" if allowed else "supervisor.authority.denied") or (rec_at := _parse_iso_aware(ent.get("at"))) is None or (r_at := _parse_iso_aware(rec.get("at"))) is None or (d_at := _parse_iso_aware(dec.get("at"))) is None or rec_at != r_at or rec_at != d_at or type(bseq := ent.get("base_seq")) is not int or not (snap_seq <= bseq <= head_seq) or any((m := _parse_iso_aware(ev.get("at"))) is None or m <= rec_at for ev in events if snap_seq < int(ev["seq"]) <= bseq) or any(not isinstance(pl, Mapping) or any(k not in pl for k in ("event_type", "actor_role", "object", "payload", "at")) or not isinstance(pl.get("payload"), Mapping) for pl in pld): raise AuthorityError(FIELD_RANGE, "/journal", "adjudication journal diverges from verified record", "conflict")
    tag = f"[op:{sha256_hex(idempotency_key.encode('utf-8'))[:16]}] " if idempotency_key is not None else None; has_tag = tag is not None and all(isinstance(r := pl["payload"].get("reason"), str) and r.startswith(tag) for pl in pld); eff_tag = tag if (tag is None or has_tag) else None
    if not allowed and (not isinstance(dev := dec.get("ledger_events"), list) or len(dev) != len(pld) or any(not isinstance(d, Mapping) or not isinstance(dp := d.get("payload"), Mapping) or any(d.get(k) != p.get(k) for k in ("event_type", "actor_role", "object", "at")) or p["payload"] != (dp if eff_tag is None else ({**dp, "reason": _clip(f"{eff_tag}{dp['reason']}")} if isinstance(dp.get("reason"), str) else None)) for d, p in zip(dev, pld))): raise AuthorityError(FIELD_RANGE, "/journal", "adjudication journal diverges from verified record", "conflict")
    if tag is not None and not has_tag:
        if any(isinstance(r := pl["payload"].get("reason"), str) and r.startswith("[op:") for pl in pld): raise AuthorityError(FIELD_RANGE, "/journal", "adjudication journal diverges from verified record", "conflict")
        if ent.get("state") == "pending": raise AuthorityError(FIELD_RANGE, "/journal", "legacy untagged pending adjudication journal requires explicit migration or manual resolution", "conflict")
        if ent.get("state") != "committed" or not isinstance(cs := ent.get("committed_seqs"), list) or len(cs) != len(pld) or any(type(s) is not int or not (bseq < s <= head_seq) for s in cs) or len(set(cs)) != len(cs) or (by_seq := {int(ev["seq"]): ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int}) is None or any((ev := by_seq.get(s)) is None or ev.get("type") != pl["event_type"] or (ev.get("actor") or {}).get("role") != pl["actor_role"] or ev.get("object") != pl["object"] or ev.get("payload") != pl["payload"] or ev.get("at") != pl["at"] for s, pl in zip(cs, pld)): raise AuthorityError(FIELD_RANGE, "/journal", "adjudication journal diverges from verified record", "conflict")
    return rb, pld, od, rec_at
