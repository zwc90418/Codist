"""双模督导会话交接纯域模块（domain 层，零 IO、零墙钟、不导入 supervisor_lease）。"""

from __future__ import annotations

import json, re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

from . import codes, ledger_core, ledger_shapes, supervisor_reconcile, ledger_time_view
from .canonical import canonical_bytes, sha256_hex

HANDOVER_EVENT, HANDOVER_MODES, HANDOVER_TZ = "supervisor.handover", ledger_shapes.HANDOVER_MODES, ZoneInfo("Asia/Shanghai")
FIELD_MISSING, FIELD_RANGE, SCOPE_DRIFT = "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE", "E_SCOPE_DRIFT"
CAPABILITY_REF_RE = re.compile(r"^operator@[^:\s]+:\S.*\Z")
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}\Z")
MAX_SNAPSHOT_ITEMS = 12
Category = Literal["business_reject", "input_error", "conflict"]
_DECISION_EVENTS = frozenset({
    "finding.adjudicated", "proposal.decided", "review.waived", "operator.override",
    "grant.recorded", "grant.issued", "task.skipped", "task.blocked",
    "task.unblocked", "task.repairing", "escalation.raised", "note.closed",
})
_DELEGATED_SIGN_EVENTS = frozenset({
    "arch.registered", "milestones.confirmed", "drawing.validated", "prd.registered", "prd.resigned",
})


@dataclass(frozen=True, slots=True)
class DanglingItem:
    kind: str; ref: str; seq: int; detail: str
    def to_dict(self) -> dict[str, Any]: return {"detail": self.detail, "kind": self.kind, "ref": self.ref, "seq": self.seq}
    def compact_dict(self) -> dict[str, Any]: return {"detail": _truncate(self.detail, 96), "kind": self.kind, "ref": self.ref, "seq": self.seq}


@dataclass(frozen=True, slots=True)
class JudgmentRecord:
    seq: int; event_type: str; at: str; target: str | None; reason: str
    def to_dict(self) -> dict[str, Any]: return {"at": self.at, "event_type": self.event_type, "reason": self.reason, "seq": self.seq, "target": self.target}
    def compact_dict(self) -> dict[str, Any]: return {"event_type": self.event_type, "reason": _truncate(self.reason, 96), "seq": self.seq, "target": self.target}


class HandoverError(ValueError):
    """结构化会话交接拒绝错误（business_reject / input_error / conflict）。"""

    def __init__(self, code: str, path: str, detail: str, kind: Category = "business_reject", *, missing: Sequence[str] = (), dangling: Sequence[DanglingItem] = ()) -> None:
        self.code, self.path, self.detail, self.kind = code, path, detail, kind
        self.missing, self.dangling = tuple(sorted(set(missing))), tuple(dangling)
        self.fix = codes.OTHER_CODES[code]["fix"] if code in codes.OTHER_CODES else (codes.CODES[code].fix if code in codes.CODES else "")
        super().__init__(f"{code}: {path}: {detail}")

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "dangling": [item.to_dict() for item in self.dangling], "fix": self.fix, "kind": self.kind, "message": self.detail, "missing": list(self.missing), "ok": False, "path": self.path}


@dataclass(frozen=True, slots=True)
class HandoverCheckResult:
    ok: bool; mode: str; code: str | None; missing: tuple[str, ...]; dangling: tuple[DanglingItem, ...]
    judgments: tuple[JudgmentRecord, ...]; active_drawing: str | None; current_task: str | None
    pending_drawings: tuple[str, ...]; input_hash: str; checked_at: str
    def to_dict(self) -> dict[str, Any]:
        return {"active_drawing": self.active_drawing, "check_only": True, "checked_at": self.checked_at, "code": self.code, "current_task": self.current_task, "dangling": [i.to_dict() for i in self.dangling], "input_hash": self.input_hash, "judgments": [j.to_dict() for j in self.judgments], "missing": list(self.missing), "mode": self.mode, "ok": self.ok, "pending_drawings": list(self.pending_drawings)}

@dataclass(frozen=True, slots=True)
class ReconciliationStatement:
    mode: str; at: str; from_session: str; to_session: str; epoch: int
    active_drawing: str | None; current_task: str | None; pending_drawings: tuple[str, ...]
    dangling: tuple[DanglingItem, ...]; judgments: tuple[JudgmentRecord, ...]; input_hash: str
    def to_dict(self) -> dict[str, Any]:
        return {"active_drawing": self.active_drawing, "at": self.at, "current_task": self.current_task, "dangling": [i.to_dict() for i in self.dangling], "dangling_count": len(self.dangling), "epoch": self.epoch, "from_session": self.from_session, "input_hash": self.input_hash, "judgment_count": len(self.judgments), "judgments": [j.to_dict() for j in self.judgments], "mode": self.mode, "pending_drawings": list(self.pending_drawings), "to_session": self.to_session}

@dataclass(frozen=True, slots=True)
class HandoverPlan:
    mode: str; from_session: str; to_session: str; next_epoch: int; reason: str
    capability_ref: str | None; statement: ReconciliationStatement; payload: dict[str, Any]; at: str
    def cli_result(self, seq: int) -> dict[str, Any]:
        return {"capability_ref": self.capability_ref, "dangling_count": len(self.statement.dangling), "epoch": self.next_epoch, "from_session": self.from_session, "input_hash": self.statement.input_hash, "mode": self.mode, "ok": True, "reason": self.reason, "seq": seq, "to_session": self.to_session}
    def ops_data(self, seq: int) -> dict[str, Any]:
        return {"dangling_count": len(self.statement.dangling), "epoch": self.next_epoch, "from_session": self.from_session, "mode": self.mode, "seq": seq, "to_session": self.to_session}


def _truncate(text: str, limit: int) -> str:
    flat = " ".join(text.replace("\r", "\n").split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def _check_aware(value: object, path: str = "/now") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise HandoverError(FIELD_RANGE, path, "injected timezone-aware clock is required", "input_error")
    return value


def _parse_iso(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip(): return None
    try: parsed = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
    except ValueError: return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def _ordered_events(events: Sequence[Mapping[str, Any]], *, now: datetime | None = None, up_to_seq: int | None = None) -> list[Mapping[str, Any]]:
    cutoff = None if now is None else _check_aware(now)
    ordered = sorted((ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int
                      and ev["seq"] >= 1 and (up_to_seq is None or ev["seq"] <= up_to_seq)), key=lambda ev: ev["seq"])
    return ledger_time_view.visible_prefix(ordered, cutoff, role_filter=ledger_core.event_role_allowed)


def _extract_reason(event: Mapping[str, Any]) -> str:
    payload = event.get("payload") if isinstance(event.get("payload"), Mapping) else {}
    for key in ("reason", "rationale", "summary", "decision", "verdict", "authorization", "capability_ref"):
        if isinstance(val := payload.get(key), str) and val.strip(): return _truncate(val.strip(), 160)
    if isinstance(conf := payload.get("confirmation"), Mapping):
        for key in ("reason", "capability_ref"):
            if isinstance(val := conf.get(key), str) and val.strip(): return _truncate(val.strip(), 160)
    return str(event.get("type") or "decision")


def _is_delegated_sign(event: Mapping[str, Any]) -> bool:
    if event.get("type") not in _DELEGATED_SIGN_EVENTS: return False
    payload = event.get("payload") if isinstance(event.get("payload"), Mapping) else {}
    conf = payload.get("confirmation") if isinstance(payload.get("confirmation"), Mapping) else {}
    return payload.get("confirmed_by") == "supervisor" or conf.get("by") == "supervisor" or bool(payload.get("capability_ref") or conf.get("capability_ref"))


def _derive_work_context(ordered: Sequence[Mapping[str, Any]]) -> tuple[str | None, str | None]:
    active_drawing: str | None = None
    current_task: str | None = None
    for ev in ordered:
        etype = ev.get("type")
        payload = ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}
        obj = ev.get("object") if isinstance(ev.get("object"), Mapping) else {}
        if etype == "drawing.activated" and isinstance(drw := payload.get("drawing"), Mapping) and isinstance(drw.get("id"), str):
            active_drawing, current_task = drw["id"], None
        elif etype == "drawing.closed" and payload.get("drawing_id") == active_drawing:
            active_drawing, current_task = None, None
        elif etype in ("task.activated", "task.repairing") or (etype == "task.unblocked" and payload.get("to") == "current"):
            tid = obj.get("id") if isinstance(obj.get("id"), str) and "/" in obj["id"] else payload.get("task_id")
            if isinstance(tid, str) and tid.strip():
                current_task = f"{active_drawing}/{tid}" if active_drawing and "/" not in tid else tid
        elif etype in ("task.accepted", "task.skipped"):
            tid = obj.get("id") if isinstance(obj.get("id"), str) else payload.get("task_id")
            if current_task and isinstance(tid, str) and (tid == current_task or current_task.endswith(f"/{tid}")):
                current_task = None
    return active_drawing, current_task


def _check_session_value(value: object, field: str, missing: list[str]) -> str | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        missing.append(field); return None
    if not isinstance(value, str) or ".." in value or not SESSION_ID_RE.fullmatch(value.strip()):
        raise HandoverError(FIELD_RANGE, f"/handover/{field}", f"invalid {field}: expected safe non-empty session_id", "input_error")
    return value.strip()


def _check_reason_value(value: object, missing: list[str]) -> str | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        missing.append("reason"); return None
    if not isinstance(value, str) or any(ch in value for ch in ("\r", "\n", "\0")):
        raise HandoverError(FIELD_RANGE, "/handover/reason", "reason must be a single-line non-empty string", "input_error")
    return value.strip()


def _check_epoch(value: object) -> int:
    if type(value) is not int or value < 1:
        raise HandoverError(FIELD_RANGE, "/handover/epoch", "current_epoch must be a positive integer", "input_error")
    return value


def _input_hash(dangling: Sequence[DanglingItem], judgments: Sequence[JudgmentRecord], active_drawing: str | None, current_task: str | None, pending_drawings: Sequence[str]) -> str:
    return sha256_hex(canonical_bytes({
        "active_drawing": active_drawing, "current_task": current_task,
        "dangling": [item.to_dict() for item in dangling],
        "judgments": [item.to_dict() for item in judgments],
        "pending_drawings": list(pending_drawings),
    }))


def _bounded_payload(*, from_session: str, to_session: str, epoch: int, mode: str, reason: str, statement: ReconciliationStatement, capability_ref: str | None = None) -> dict[str, Any]:
    for d_lim, j_lim, p_lim in ((MAX_SNAPSHOT_ITEMS, MAX_SNAPSHOT_ITEMS, 8), (6, 6, 4), (3, 3, 2), (0, 3, 0), (0, 0, 0)):
        d_items = [item.compact_dict() for item in statement.dangling[:d_lim]]
        j_items = [item.compact_dict() for item in statement.judgments[-j_lim:]] if j_lim else []
        p_items = list(statement.pending_drawings[:p_lim])
        truncated = len(d_items) < len(statement.dangling) or len(j_items) < len(statement.judgments) or len(p_items) < len(statement.pending_drawings)
        snapshot: dict[str, Any] = {
            "active_drawing": statement.active_drawing, "at": statement.at, "current_task": statement.current_task,
            "dangling": d_items, "dangling_count": len(statement.dangling), "input_hash": statement.input_hash,
            "judgment_count": len(statement.judgments), "judgments": j_items, "mode": statement.mode,
            "pending_drawings": p_items, "truncated": truncated,
        }
        payload: dict[str, Any] = {"epoch": epoch, "from_session": from_session, "mode": mode, "reason": reason, "snapshot": snapshot, "to_session": to_session}
        if capability_ref is not None: payload["capability_ref"] = capability_ref
        if len(canonical_bytes(payload)) <= ledger_core.MAX_PAYLOAD_BYTES:
            ledger_core.validate_payload(HANDOVER_EVENT, payload)
            return payload
    raise HandoverError(FIELD_RANGE, "/handover/payload", f"supervisor.handover payload exceeds {ledger_core.MAX_PAYLOAD_BYTES} bytes", "input_error")


def _extract_handover_payload(event: Mapping[str, Any]) -> Mapping[str, Any]:
    if not isinstance(event, Mapping) or event.get("type") != HANDOVER_EVENT:
        raise HandoverError(FIELD_RANGE, "/event/type", f"expected a {HANDOVER_EVENT} ledger event", "input_error")
    payload = event.get("payload")
    if not isinstance(payload, Mapping):
        raise HandoverError(FIELD_RANGE, "/event/payload", "handover event payload must be a JSON object", "input_error")
    if problems := ledger_shapes.violations(HANDOVER_EVENT, dict(payload)):
        raise HandoverError(FIELD_RANGE, "/event/payload", "; ".join(problems), "input_error")
    return payload


def _suffix_conflict(row: Mapping[str, Any], *, warm: bool) -> bool:
    if not ledger_core.event_role_allowed(row): return False
    etype, pay = row.get("type"), row.get("payload")
    if etype == HANDOVER_EVENT: return True
    return warm and (etype in ("dispatch.started", "proposal.raised", "finding.disputed")
                     or (etype == "note.recorded" and isinstance(pay, Mapping) and pay.get("kind") == "risk" and pay.get("affects_current") is True))


class HandoverPolicy:
    """双模督导会话交接纯域策略：温交接 --check、冷接管 --takeover 授权对账与新旧读取视图兼容。"""

    @staticmethod
    def validate_capability_ref(capability_ref: object) -> str:
        if not isinstance(capability_ref, str) or not capability_ref.strip() or any(ch in capability_ref for ch in ("\r", "\n", "\0")):
            raise HandoverError(FIELD_MISSING, "/handover/capability_ref", "cold takeover requires valid operator capability_ref (operator@<id>:<reason>)", "business_reject", missing=("capability_ref",))
        cleaned = capability_ref.strip()
        if CAPABILITY_REF_RE.fullmatch(cleaned) is None:
            raise HandoverError(FIELD_MISSING, "/handover/capability_ref", "invalid capability_ref format; expected operator@<id>:<reason>", "business_reject", missing=("capability_ref",))
        return cleaned

    @staticmethod
    def scan_dangling(events: Sequence[Mapping[str, Any]], *, wake_packet: Mapping[str, Any] | None = None, now: datetime | None = None) -> tuple[DanglingItem, ...]:
        ordered = _ordered_events(events, now=now)
        items: list[DanglingItem] = [
            DanglingItem("in_flight_dispatch", o.dispatch_id, o.started_seq, f"in-flight dispatch {o.dispatch_id} ({o.target or 'unknown'})")
            for o in supervisor_reconcile.fold_dispatch_states(ordered).in_flight
        ]
        decided = {ev["payload"].get("proposal_id") for ev in ordered if ev.get("type") == "proposal.decided" and isinstance(ev.get("payload"), Mapping)}
        closed = {ev["payload"].get("note_seq") for ev in ordered if ev.get("type") == "note.closed" and isinstance(ev.get("payload"), Mapping)}
        open_disputes: dict[tuple[str, str], tuple[int, str, str]] = {}
        for ev in ordered:
            etype, seq = ev.get("type"), int(ev["seq"])
            payload = ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}
            if etype == "proposal.raised" and (pid := str(payload.get("proposal_id") or "")) and pid not in decided:
                items.append(DanglingItem("pending_proposal", pid, seq, f"undecided proposal {pid} ({payload.get('kind', '')}): {_truncate(str(payload.get('reason', '')), 80)}"))
            elif etype == "note.recorded" and seq not in closed and payload.get("kind") == "risk" and payload.get("affects_current") is True:
                nid = str(payload.get("note_id") or f"seq-{seq}")
                items.append(DanglingItem("open_risk_note", nid, seq, f"open risk note {nid} (seq={seq}): {_truncate(str(payload.get('text', '')), 80)}"))
            elif etype == "finding.disputed" and (fid := str(payload.get("fid") or "")):
                open_disputes[(str(payload.get("review_id") or "").casefold(), fid.casefold())] = (seq, fid, str(payload.get("reason") or ""))
            elif etype == "finding.adjudicated" and (fid := str(payload.get("fid") or "")):
                open_disputes.pop((str(payload.get("review_id") or "").casefold(), fid.casefold()), None)
        for seq, fid, reason in open_disputes.values():
            items.append(DanglingItem("open_dispute", fid, seq, f"unadjudicated dispute {fid}: {_truncate(reason, 80)}"))
        if wake_packet is not None:
            trig = str(wake_packet.get("trigger") or "unknown") if isinstance(wake_packet, Mapping) else "unknown"
            why = str(wake_packet.get("reason") or "uncleared wake packet") if isinstance(wake_packet, Mapping) else "uncleared wake packet"
            items.append(DanglingItem("uncleared_wake_packet", "run/supervisor/wake_packet.json", 0, f"uncleared wake_packet (trigger={trig}): {_truncate(why, 80)}"))
        items.sort(key=lambda row: (row.kind, row.seq, row.ref))
        return tuple(items)

    @staticmethod
    def extract_judgments(events: Sequence[Mapping[str, Any]], *, up_to_seq: int | None = None, now: datetime | None = None) -> tuple[JudgmentRecord, ...]:
        records: list[JudgmentRecord] = []
        for ev in _ordered_events(events, now=now, up_to_seq=up_to_seq):
            etype = str(ev.get("type") or "")
            if etype in _DECISION_EVENTS or _is_delegated_sign(ev):
                obj = ev.get("object") if isinstance(ev.get("object"), Mapping) else {}
                target = obj.get("id") if isinstance(obj.get("id"), str) and obj["id"].strip() else None
                records.append(JudgmentRecord(int(ev["seq"]), etype, str(ev.get("at") or ""), target, _extract_reason(ev)))
        records.sort(key=lambda item: (item.seq, item.event_type))
        return tuple(records)

    @classmethod
    def check_warm(
        cls, events: Sequence[Mapping[str, Any]], *, from_session: str | None, to_session: str | None,
        reason: str | None, current_epoch: int, now: datetime, wake_packet: Mapping[str, Any] | None = None,
        active_drawing: str | None = None, current_task: str | None = None, pending_drawings: Sequence[str] = (),
    ) -> HandoverCheckResult:
        moment = _check_aware(now).astimezone(HANDOVER_TZ)
        _check_epoch(current_epoch)
        missing: list[str] = []
        src, dst = _check_session_value(from_session, "from_session", missing), _check_session_value(to_session, "to_session", missing)
        _check_reason_value(reason, missing)
        if src is not None and dst is not None and src == dst:
            raise HandoverError(FIELD_RANGE, "/handover/to_session", "to_session must differ from from_session", "input_error")
        ordered = _ordered_events(events, now=moment)
        derived_drw, derived_task = _derive_work_context(ordered)
        drw, task = (derived_drw if active_drawing is None else active_drawing), (derived_task if current_task is None else current_task)
        pending = tuple(str(i).strip() for i in pending_drawings if str(i).strip())
        dangling, judgments = cls.scan_dangling(ordered, wake_packet=wake_packet), cls.extract_judgments(ordered)
        miss_tuple = tuple(sorted(set(missing)))
        ok = not miss_tuple and not dangling
        return HandoverCheckResult(ok, "warm", None if ok else FIELD_MISSING, miss_tuple, dangling, judgments, drw, task, pending, _input_hash(dangling, judgments, drw, task, pending), moment.isoformat())

    @classmethod
    def plan_warm(
        cls, events: Sequence[Mapping[str, Any]], *, from_session: str | None, to_session: str | None,
        reason: str | None, current_epoch: int, now: datetime, wake_packet: Mapping[str, Any] | None = None,
        active_drawing: str | None = None, current_task: str | None = None, pending_drawings: Sequence[str] = (),
    ) -> HandoverPlan:
        checked = cls.check_warm(events, from_session=from_session, to_session=to_session, reason=reason, current_epoch=current_epoch, now=now, wake_packet=wake_packet, active_drawing=active_drawing, current_task=current_task, pending_drawings=pending_drawings)
        if not checked.ok:
            parts = ([f"missing={','.join(checked.missing)}"] if checked.missing else []) + ([f"dangling={len(checked.dangling)}"] if checked.dangling else [])
            raise HandoverError(FIELD_MISSING, "/handover/warm", f"warm handover refused ({'; '.join(parts)})", "business_reject", missing=checked.missing, dangling=checked.dangling)
        assert from_session is not None and to_session is not None and reason is not None
        src, dst, why, next_epoch = from_session.strip(), to_session.strip(), reason.strip(), current_epoch + 1
        stmt = ReconciliationStatement("warm", checked.checked_at, src, dst, next_epoch, checked.active_drawing, checked.current_task, checked.pending_drawings, (), checked.judgments, checked.input_hash)
        return HandoverPlan("warm", src, dst, next_epoch, why, None, stmt, _bounded_payload(from_session=src, to_session=dst, epoch=next_epoch, mode="warm", reason=why, statement=stmt), checked.checked_at)

    @classmethod
    def plan_takeover(
        cls, events: Sequence[Mapping[str, Any]], *, from_session: str | None, to_session: str | None,
        reason: str | None, current_epoch: int, capability_ref: str | None, now: datetime,
        wake_packet: Mapping[str, Any] | None = None, active_drawing: str | None = None,
        current_task: str | None = None, pending_drawings: Sequence[str] = (),
    ) -> HandoverPlan:
        moment, cap = _check_aware(now).astimezone(HANDOVER_TZ), cls.validate_capability_ref(capability_ref)
        _check_epoch(current_epoch)
        missing: list[str] = []
        src, dst, why = _check_session_value(from_session, "from_session", missing), _check_session_value(to_session, "to_session", missing), _check_reason_value(reason, missing)
        if missing:
            raise HandoverError(FIELD_MISSING, "/handover/takeover", f"cold takeover missing required fields: {', '.join(sorted(set(missing)))}", "business_reject", missing=missing)
        assert src is not None and dst is not None and why is not None
        if src == dst:
            raise HandoverError(FIELD_RANGE, "/handover/to_session", "to_session must differ from from_session", "input_error")
        ordered = _ordered_events(events, now=moment)
        derived_drw, derived_task = _derive_work_context(ordered)
        drw, task = (derived_drw if active_drawing is None else active_drawing), (derived_task if current_task is None else current_task)
        pending = tuple(str(i).strip() for i in pending_drawings if str(i).strip())
        dangling, judgments = cls.scan_dangling(ordered, wake_packet=wake_packet), cls.extract_judgments(ordered)
        next_epoch, at_iso = current_epoch + 1, moment.isoformat()
        stmt = ReconciliationStatement("takeover", at_iso, src, dst, next_epoch, drw, task, pending, dangling, judgments, _input_hash(dangling, judgments, drw, task, pending))
        return HandoverPlan("takeover", src, dst, next_epoch, why, cap, stmt, _bounded_payload(from_session=src, to_session=dst, epoch=next_epoch, mode="takeover", reason=why, statement=stmt, capability_ref=cap), at_iso)

    @classmethod
    def check_warm_output(cls, events: Sequence[Mapping[str, Any]], *, as_json: bool = False, **kwargs: Any) -> str:
        res = cls.check_warm(events, **kwargs)
        if not res.ok:
            raise HandoverError(res.code or FIELD_MISSING, "/handover/check", f"warm check refused (missing={len(res.missing)}, dangling={len(res.dangling)})", "business_reject", missing=res.missing, dangling=res.dangling)
        return json.dumps(res.to_dict(), ensure_ascii=False, sort_keys=True) if as_json else f"ok: handover check passed (epoch={kwargs['current_epoch']})"

    @classmethod
    def plan_commit(cls, visible: Sequence[Mapping[str, Any]], physical: Sequence[Mapping[str, Any]], *, takeover: bool, capability_ref: str | None = None, **kwargs: Any) -> HandoverPlan:
        plan = cls.plan_takeover(visible, capability_ref=capability_ref, **kwargs) if takeover else cls.plan_warm(visible, **kwargs)
        state, hit = ledger_time_view.classify_suffix(physical, list(visible), relevant=lambda row: _suffix_conflict(row, warm=not takeover))
        if state != "clear":
            raise HandoverError(SCOPE_DRIFT, "/handover/suffix", f"hidden ledger event seq={hit['seq'] if isinstance(hit, Mapping) else 0} conflicts with handover", "conflict")
        return plan

    @staticmethod
    def build_payload(*, from_session: str, to_session: str, epoch: int, mode: str, reason: str, snapshot: dict[str, Any] | str | None = None, capability_ref: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"epoch": epoch, "from_session": from_session, "mode": mode, "reason": reason, "to_session": to_session}
        if snapshot is not None: payload["snapshot"] = snapshot
        if capability_ref is not None: payload["capability_ref"] = capability_ref
        ledger_core.validate_payload(HANDOVER_EVENT, payload)
        if len(canonical_bytes(payload)) > ledger_core.MAX_PAYLOAD_BYTES:
            raise HandoverError(FIELD_RANGE, "/handover/payload", f"payload exceeds {ledger_core.MAX_PAYLOAD_BYTES} bytes", "input_error")
        return payload

    @classmethod
    def read_view(cls, event: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any]:
        payload = _extract_handover_payload(event)
        snap = payload.get("snapshot") if isinstance(payload.get("snapshot"), Mapping) else {}
        seq = event.get("seq") if type(event.get("seq")) is int else None
        judgments = [j.to_dict() for j in cls.extract_judgments(events, up_to_seq=seq)] if events is not None else list(snap.get("judgments") or ())
        dangling = list(snap.get("dangling") or ())
        derived_drw, derived_task = _derive_work_context(_ordered_events(events, up_to_seq=seq)) if events is not None else (None, None)
        summary = {
            "active_drawing": snap["active_drawing"] if "active_drawing" in snap else derived_drw,
            "current_task": snap["current_task"] if "current_task" in snap else derived_task,
            "dangling_count": snap.get("dangling_count", len(dangling)),
            "judgment_count": len(judgments), "pending_drawings": list(snap.get("pending_drawings") or ()),
        }
        view: dict[str, Any] = {
            "at": event.get("at"), "dangling": dangling, "epoch": payload["epoch"], "from_session": payload["from_session"],
            "judgments": judgments, "mode": payload["mode"], "reason": payload["reason"], "seq": seq,
            "summary": summary, "to_session": payload["to_session"],
        }
        if "snapshot" in payload: view["snapshot"] = payload["snapshot"]
        if "capability_ref" in payload: view["capability_ref"] = payload["capability_ref"]
        return view

    @classmethod
    def read_legacy_view(cls, event: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any]:
        v = cls.read_view(event, events=events)
        return {"at": v["at"], "epoch": v["epoch"], "from": v["from_session"], "judgments": v["judgments"], "mode": v["mode"], "reason": v["reason"], "seq": v["seq"], "summary": v["summary"], "to": v["to_session"]}

    @classmethod
    def read_latest_view(cls, events: Sequence[Mapping[str, Any]], *, legacy: bool = False) -> dict[str, Any] | None:
        ordered = _ordered_events(events)
        latest = next((ev for ev in reversed(ordered) if ev.get("type") == HANDOVER_EVENT), None)
        return None if latest is None else (cls.read_legacy_view(latest, events=ordered) if legacy else cls.read_view(latest, events=ordered))


read_handover_view = HandoverPolicy.read_view
read_legacy_handover_view = HandoverPolicy.read_legacy_view
