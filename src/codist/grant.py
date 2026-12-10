"""Supervisor authorization commands; list is also the read-only inbox seam."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from . import clock, evidence_waiver, ledger_core, ledger_shapes, ledger_store, ledger_time_view, waiver_snapshot
from .ledger_core import GRANT_RECORDED, PRD_AUTHORIZATION, CapabilityError, LedgerBusy, LedgerError, allowed_roles, resolve_revocation, revocation_refs
from .ledger_store import Ledger

GRANT_REVOKED = "grant.revoked"
_GRANT_ID = re.compile(r"[1-9][0-9]*")
_STATUSES = ("active", "expired", "revoked")


class GrantError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code


def _require_writer(event_type: str, actor: dict[str, str], capability_ref: str | None) -> str:
    if actor.get("role") not in allowed_roles(event_type):
        raise CapabilityError(f"only supervisor may write {event_type}")
    if set(actor) != {"role", "id"} or not isinstance(actor["id"], str) or not actor["id"].strip():
        raise CapabilityError("writer requires a nonempty supervisor actor id")
    if not isinstance(capability_ref, str) or not PRD_AUTHORIZATION.fullmatch(capability_ref):
        raise GrantError("E_FIELD_OUT_OF_RANGE", "provide --capability-ref 'operator@<decision>:<reason>'")
    return capability_ref


def _envelope_object(identity: dict) -> dict:
    return {"kind": identity["kind"], "id": identity["id"], "rev": identity["revision"]}


def _revoke_fix(target: str) -> str:
    return (f'python -m codist.grant revoke --grant-id "<{target}>" --actor-id "<supervisor-id>" '
            '--capability-ref "<operator-ref>" --reason "<reason>"')


def _revoke_target(
    event: dict, recorded: dict[str, dict], authorizations: dict[str, list[str]],
) -> tuple[str | None, list[str] | None]:
    """Return one target, or the original candidates for an unresolved legacy reference."""
    payload = event["payload"]
    target = payload["grant_id"]
    decimal = target.isascii() and target.isdecimal()
    if decimal:
        if not PRD_AUTHORIZATION.fullmatch(payload["capability_ref"]):
            raise GrantError("E_GRANT_HISTORY", f"invalid revocation capability at seq {event['seq']}")
    sequences, refs = revocation_refs(event)
    targets = sequences | {target for ref in refs for target in authorizations.get(ref, ())}
    records = (
        recorded[seq] for seq in targets
        if seq in recorded
    )
    matched, candidates = resolve_revocation(event, records)
    return matched, None if matched is not None or decimal else candidates


def _recorded_at(event: dict) -> datetime:
    try:
        moment = datetime.fromisoformat(event["at"])
        if moment.utcoffset() is not None:
            return moment
    except ValueError:
        pass
    raise GrantError("E_GRANT_HISTORY", f"grant event {event['seq']} requires a timestamp with a UTC offset")


def project_grants(events: Iterable[dict], now: datetime | None) -> tuple[dict[str, dict], dict[str, dict], list[dict]]:
    """Project verified grants as of now, binding legacy candidates at each revocation's own time."""
    recorded: dict[str, dict] = {}
    revoked: dict[str, dict] = {}
    authorizations: dict[str, list[str]] = defaultdict(list)
    ambiguous: list[dict] = []
    for event in ledger_time_view.visible_prefix(events, now):
        event_type = event["type"]
        if event_type not in {GRANT_RECORDED, GRANT_REVOKED}:
            continue
        _recorded_at(event)
        if event["actor"]["role"] not in allowed_roles(event_type):
            raise GrantError("E_GRANT_HISTORY", f"unauthorized {event_type} at seq {event['seq']}")
        if event_type == GRANT_RECORDED:
            grant_id = str(event["seq"])
            recorded[grant_id] = event
            authorizations[event["payload"]["authorization"]].append(grant_id)
        else:
            target, candidates = _revoke_target(event, recorded, authorizations)
            if candidates is not None:
                ambiguous.append({"revocation_seq": event["seq"], "grant_ids": candidates})
            if target is not None:
                revoked.setdefault(target, event)
    return recorded, revoked, ambiguous


def _matches(row: dict, kind: str | None, status: str | None, target: dict[str, Any]) -> bool:
    if kind is not None and row["kind"] != kind:
        return False
    if status == "active" and (row["expired"] or row["revoked"]):
        return False
    if status in {"expired", "revoked"} and not row[status]:
        return False
    return all(row["object"][key] == value for key, value in target.items() if value is not None)


class GrantCli:
    """Thin service around the verified ledger and an injectable clock."""

    def __init__(self, root: str | Path = ".", *, now: Callable[[], datetime] | None = None) -> None:
        self.now = clock.utc_now if now is None else now
        self.ledger = Ledger(root, clock_source=self._moment)

    def record(self, *, actor: dict[str, str], capability_ref: str | None = None,
               object_kind: str, object_id: str, revision: int, reason: str, expires_at: str,
               scope: dict) -> dict:
        authorization = _require_writer(GRANT_RECORDED, actor, capability_ref)
        identity = {"kind": object_kind, "id": object_id, "revision": revision}
        payload = {"object": identity, "reason": reason, "expires_at": expires_at, "authorization": authorization, "scope": scope}
        with self.ledger.write_tx("ledger.record_grant", decide=_grant_record_plan(actor, _envelope_object(identity), payload)) as session:
            assert session.outcome is not None
            return _unwrap_grant_record(session.outcome)

    def _moment(self) -> datetime:
        # Keep the injected clock read at the location tracked by the ARCH clock gate.
        # The ledger receives this validated callable as its clock source.
        # Central write transactions consume the same validated clock callable.
        moment = self.now()
        if moment.utcoffset() is None:
            raise GrantError("E_GRANT_TIME", "clock must include a UTC offset")
        return moment

    def list(self, *, kind: str | None = None, status: str | None = None,
             object_kind: str | None = None, object_id: str | None = None, revision: int | None = None) -> dict:
        if kind is not None and kind not in ledger_shapes.GRANT_SCOPE_FIELDS:
            raise GrantError("E_GRANT_FILTER", f"unknown grant scope kind: {kind}")
        if status is not None and status not in _STATUSES:
            raise GrantError("E_GRANT_FILTER", f"unknown grant status: {status}")
        now = self._moment()
        recorded, revoked, ambiguous = project_grants(self.ledger.verified_events(), now)
        groups: dict[tuple, list[str]] = defaultdict(list)
        visible: dict[str, dict] = {}
        target = {"kind": object_kind, "id": object_id, "revision": revision}
        for grant_id, event in recorded.items():
            payload = event["payload"]
            identity = payload["object"]
            revocation = revoked.get(grant_id)
            row = {"grant_id": grant_id, **payload, "kind": payload.get("scope", {}).get("kind"),
                   "expired": not ledger_time_view.is_unexpired(payload["expires_at"], at=now),
                   "revoked": revocation is not None, "revoked_by_seq": revocation["seq"] if revocation else None}
            if revocation is None:
                groups[(identity["kind"], identity["id"], identity["revision"])].append(grant_id)
            if _matches(row, kind, status, target):
                visible[grant_id] = row
        conflicts = [
            {"code": "E_GRANT_CONFLICT", "object": recorded[ids[0]]["payload"]["object"], "grant_ids": ids,
              "fix": _revoke_fix("unwanted-seq")}
            for _, ids in sorted(groups.items()) if len(ids) > 1 and any(grant_id in visible for grant_id in ids)
        ]
        for history in ambiguous:
            pending = [grant_id for grant_id in history["grant_ids"] if grant_id not in revoked]
            if pending:
                conflicts.append({"code": "E_GRANT_REVOKE_AMBIGUOUS", "revocation_seq": history["revocation_seq"],
                                  "grant_ids": pending, "fix": _revoke_fix("intended-seq")})
        result = {"grants": list(visible.values()), "conflicts": conflicts}
        if ambiguous:
            result["historical_ambiguities"] = ambiguous
        return result

    def revoke(self, *, actor: dict[str, str], capability_ref: str | None = None,
               grant_id: str, reason: str, expected_head: str | None = None,
               at: str | None = None) -> dict:
        authorization = _require_writer(GRANT_REVOKED, actor, capability_ref)
        if not isinstance(grant_id, str) or not _GRANT_ID.fullmatch(grant_id):
            raise GrantError("E_GRANT_ID", "grant_id must be a grant.recorded event seq in decimal")
        if not isinstance(reason, str) or not reason.strip():
            raise GrantError("E_GRANT_REASON", "revoke requires a nonempty reason")

        def decide(view: ledger_time_view.WriteView) -> ledger_time_view.WritePlan:
            recorded, revoked, _ = project_grants(view.visible, view.gate_at)
            if grant_id not in recorded:
                return ledger_time_view.WritePlan.reject(
                    "E_GRANT_NOT_FOUND", f"no visible grant.recorded event at seq {grant_id}",
                )
            target_event = recorded[grant_id]
            obj = _envelope_object(target_event["payload"]["object"])
            payload = {"grant_id": grant_id, "reason": reason, "capability_ref": authorization}
            target_auth = target_event["payload"]["authorization"]
            frozen_actor = ledger_time_view.freeze_value(actor)
            frozen_obj = ledger_time_view.freeze_value(obj)
            frozen_payload = ledger_time_view.freeze_value(payload)
            if grant_id in revoked:
                existing = revoked[grant_id]
                same_sem = (
                    existing["actor"] == frozen_actor
                    and existing["object"] == frozen_obj
                    and existing["payload"] == frozen_payload
                    and existing.get("cause_seq") is None
                )
                if not same_sem:
                    return ledger_time_view.WritePlan.reject(
                        "E_GRANT_REVOKED", f"grant {grant_id} is already revoked",
                    )

            def same_key(event: Any) -> bool:
                if event.get("type") != GRANT_REVOKED:
                    return False
                sequences, _ = revocation_refs(event)
                return event["payload"].get("grant_id") == grant_id or grant_id in sequences

            def same_semantics(event: Any) -> bool:
                return (
                    same_key(event)
                    and event["actor"] == frozen_actor
                    and event["object"] == frozen_obj
                    and event["payload"] == frozen_payload
                    and event.get("cause_seq") is None
                )

            def is_relevant(event: Any) -> bool:
                if event.get("type") != GRANT_REVOKED:
                    return False
                sequences, refs = revocation_refs(event)
                return (
                    event["payload"].get("grant_id") == grant_id
                    or grant_id in sequences
                    or target_auth in refs
                )

            return ledger_time_view.WritePlan.append(
                GRANT_REVOKED, actor, obj, payload,
                key_match=same_key, semantic_match=same_semantics, relevant=is_relevant,
            )

        with self.ledger.write_tx(
            entrypoint_id="grant.revoke",
            policy=ledger_time_view.SuffixPolicy.IDEMPOTENT_RETURN,
            explicit_at=at,
            expected_head=expected_head,
            decide=decide,
        ) as tx:
            outcome = tx.outcome
        assert outcome is not None
        if outcome.status == ledger_time_view.WriteStatus.APPENDED_VISIBLE:
            return outcome.event_dict()
        if outcome.status == ledger_time_view.WriteStatus.REPLAYED_VISIBLE:
            raise GrantError("E_GRANT_REVOKED", f"grant {grant_id} is already revoked")
        if outcome.status in (ledger_time_view.WriteStatus.DEFERRED_HIDDEN, ledger_time_view.WriteStatus.APPENDED_HIDDEN):
            detail = (
                f"grant {grant_id} revocation is hidden behind a later barrier and not yet visible"
                if outcome.status == ledger_time_view.WriteStatus.APPENDED_HIDDEN
                else f"grant {grant_id} has a hidden same-key revocation not yet visible"
            )
            raise GrantError("E_GRANT_DEFERRED", detail)
        if outcome.status == ledger_time_view.WriteStatus.CONFLICT:
            if outcome.error_code == "E_HEAD_MISMATCH":
                raise LedgerError(outcome.error_detail or "ledger predecessor changed", code="E_HEAD_MISMATCH")
            raise GrantError("E_GRANT_CONFLICT", outcome.error_detail or f"grant {grant_id} revocation conflicts with pending ledger suffix")
        raise GrantError(outcome.error_code or "E_GRANT_REJECTED", outcome.error_detail or f"grant {grant_id} revocation rejected")


def _object_args(parser: argparse.ArgumentParser, *, required: bool = False) -> None:
    parser.add_argument("--object-kind", required=required)
    parser.add_argument("--object-id", required=required)
    parser.add_argument("--revision", type=int, required=required)


def _write_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--role", default="supervisor")
    parser.add_argument("--actor-id", required=True)
    parser.add_argument("--capability-ref", help="required operator authorization")
    parser.add_argument("--reason", required=True)


def main(argv: list[str] | None = None, *, now: Callable[[], datetime] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.grant", description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    commands = parser.add_subparsers(dest="command", required=True)
    recorder = commands.add_parser("record")
    _write_args(recorder)
    _object_args(recorder, required=True)
    recorder.add_argument("--expires-at", required=True)
    recorder.add_argument("--scope", type=json.loads, required=True, help="a JSON object with a versioned kind")
    listing = commands.add_parser("list")
    _object_args(listing)
    listing.add_argument("--kind", choices=sorted(ledger_shapes.GRANT_SCOPE_FIELDS))
    listing.add_argument("--status", choices=_STATUSES)
    revoker = commands.add_parser("revoke")
    _write_args(revoker)
    revoker.add_argument("--grant-id", required=True)
    args = vars(parser.parse_args(argv))
    service = GrantCli(args.pop("root"), now=now)
    command = args.pop("command")
    if command != "list":
        args["actor"] = {"role": args.pop("role"), "id": args.pop("actor_id")}
    try:
        result = getattr(service, command)(**args)
    except ledger_time_view.EventTimeError as exc:
        print(f"{exc.code}: {exc.path}: {exc.message}", file=sys.stderr)
        print("fix: 核对原始账本事件的带时区时刻，并交督导处理账本恢复。", file=sys.stderr)
        return 1
    except (GrantError, LedgerError) as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"E_GRANT_IO: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return int(command == "list" and bool(result["conflicts"]))


def record_evidence_waiver(root: str | Path, payload: dict[str, Any], *, actor: dict[str, str], ledger: Ledger,
                           block: dict[str, Any] | None = None, expected_artifact: Mapping[str, Any] | None = None,
                           expected_finding_hash: str | None = None, at: str | None = None, source: Path | None = None,
                           waiver_check_at: Callable[[Sequence[dict[str, Any]]], str], waiver_head: Callable[[Sequence[dict[str, Any]]], str],
                           waiver_run: Callable[..., tuple[Any, ...]], verify_manual: Callable[..., None]) -> dict[str, Any]:
    root_p = Path(root).resolve()
    ep = "drawing.record_evidence_waiver"
    if not isinstance(actor, Mapping) or actor.get("role") not in ledger_core.allowed_roles(ledger_core.EVIDENCE_WAIVED):
        with ledger.write_tx(ep, explicit_at=at, decide=lambda _v: ledger_time_view.WritePlan.append(ledger_core.EVIDENCE_WAIVED, dict(actor or {}), {"kind": "drawing"}, payload)): pass
    if problems := evidence_waiver.payload_violations(payload): raise LedgerError("；".join(problems), code="E_LEDGER_SCHEMA")
    obj = evidence_waiver.envelope_for_artifact(payload["artifact"]); events = ledger.verified_events(); ledger_core.validate_append_at(at)
    if at is not None and ledger_time_view.foundation_activated_seq(events) is not None: raise LedgerError("explicit event at is forbidden after DRW-0064 activation", code="E_FIELD_OUT_OF_RANGE")
    check_at, prepared_head = waiver_check_at(events), waiver_head(events)
    prepared_visible = ledger_time_view.visible_prefix(events, evidence_waiver._iso_moment(check_at)); prepared_ids = [(ev["seq"], ev["hash"]) for ev in prepared_visible]
    def same_key(ev): return ev.get("type") == ledger_core.EVIDENCE_WAIVED and ev.get("object") == obj and ev.get("actor") == actor and ev.get("payload") == payload and ev.get("cause_seq") is None
    def same_sem(ev): return same_key(ev)
    def relevant(ev):
        typ, pay = ev.get("type"), ev.get("payload") or {}
        if typ == ledger_core.EVIDENCE_WAIVED: return same_key(ev)
        if typ in (ledger_core.GRANT_RECORDED, "grant.revoked", "review.received"): return ev.get("object") == obj
        return typ == "drawing.validated" and pay.get("drawing_id") == obj["id"] and pay.get("revision") == obj["rev"]
    cur_art, rev_raw, host, manual = waiver_run(root_p, payload["artifact"], block, prepared_visible, payload, source, check_at=check_at)
    if expected_artifact is not None and dict(expected_artifact) != cur_art: raise LedgerError("豁免绑定的制品哈希或版本已漂移", code="E_LEDGER_SCHEMA")
    token = None
    def decide(view):
        nonlocal token
        if [(ev.get("seq"), ev.get("hash")) for ev in view.visible] != prepared_ids: return ledger_time_view.WritePlan.reject("E_HEAD_MISMATCH", "visible ledger prefix changed while preparing evidence waiver")
        gate_at = ledger_time_view.format_effective_at(view.gate_at)
        if view.monotonic: verify_manual(root_p, manual, gate_at)
        try: receipt = json.loads(host.receipt)
        except (UnicodeError, ValueError) as exc: raise ledger_core.PayloadSchemaError("evidence.waived: 宿主收据损坏", code="E_LEDGER_SCHEMA") from exc
        smap = receipt.get("source_map") if isinstance(receipt, dict) and isinstance(receipt.get("source_map"), dict) else {}
        rev_path = evidence_waiver.review_report_path(view.visible, payload); live_rev = ledger_store._waiver_input_bytes(root_p, rev_path) if rev_path else rev_raw
        if issue := evidence_waiver.decide(view.visible, payload, at=view.stamp_at, check_at=gate_at, actor_id=actor.get("id"), envelope_object=obj, expected_artifact=cur_art, expected_finding_hash=expected_finding_hash, review_raw=live_rev, rerun=receipt, require_rerun=True, require_registered=False): raise LedgerError(issue[1], code=issue[0])
        try: live_files = ledger_store._waiver_tree(root_p, view.visible, waiver=True)
        except OSError as exc: raise ledger_core.PayloadSchemaError(f"evidence.waived: 无法完整遍历工作树：{exc}", code="E_LEDGER_SCHEMA") from exc
        final_day = evidence_waiver._iso_moment(gate_at).date().isoformat()
        if (not host.verified_origin() or not isinstance(receipt, dict) or receipt.get("schema") != evidence_waiver.RERUN_SCHEMA or not host.matches(live_files, smap) or any(src not in live_files for src in smap.values()) or (host.eval_day and host.eval_day != final_day) or not waiver_snapshot.same_snapshot(waiver_snapshot.identity_digest(live_files, smap), receipt.get("snapshot_digest"))): raise ledger_core.PayloadSchemaError("evidence.waived: 提交输入已漂移或快照摘要与收据不符", code="E_LEDGER_SCHEMA")
        token = ledger_store._host_waiver.set((root_p, prepared_head, host))
        return ledger_time_view.WritePlan.append(ledger_core.EVIDENCE_WAIVED, actor, obj, payload, key_match=same_key, semantic_match=same_sem, relevant=relevant)
    try:
        with ledger.write_tx(ep, explicit_at=at, expected_head=prepared_head, decide=decide) as session: outcome = session.outcome
    finally:
        if token is not None: ledger_store._host_waiver.reset(token)
    assert outcome is not None
    if outcome.status in (ledger_time_view.WriteStatus.APPENDED_VISIBLE, ledger_time_view.WriteStatus.REPLAYED_VISIBLE) and outcome.event is not None: return outcome.event_dict()
    if outcome.status in (ledger_time_view.WriteStatus.APPENDED_HIDDEN, ledger_time_view.WriteStatus.DEFERRED_HIDDEN):
        hidden = outcome.event or next((ev for ev in events if ev["seq"] > (prepared_ids[-1][0] if prepared_ids else 0) and same_key(ev)), None)
        detail = outcome.error_detail or "evidence waiver hidden by later ledger time"
        if hidden is not None: detail += f" (seq={hidden['seq']} hash={hidden['hash']})"
        raise LedgerBusy(detail)
    if outcome.status == ledger_time_view.WriteStatus.CONFLICT and outcome.error_code == "E_HEAD_MISMATCH" and outcome.expected_head != outcome.observed_head: raise ledger_core.PayloadSchemaError("evidence.waived: 提交前账本头已漂移", code="E_HEAD_MISMATCH")
    raise LedgerError(outcome.error_detail or "evidence waiver conflict", code=outcome.error_code or "E_HEAD_MISMATCH")


def _unwrap_grant_record(outcome: ledger_time_view.WriteOutcome) -> dict[str, Any]:
    if outcome.status in (ledger_time_view.WriteStatus.APPENDED_VISIBLE, ledger_time_view.WriteStatus.APPENDED_HIDDEN, ledger_time_view.WriteStatus.REPLAYED_VISIBLE) and outcome.event is not None:
        return ledger_time_view.thaw_value(outcome.event)
    if outcome.status == ledger_time_view.WriteStatus.DEFERRED_HIDDEN:
        raise LedgerBusy(outcome.error_detail or "grant.recorded hidden by later ledger time")
    raise LedgerError(outcome.error_detail or "grant record conflict", code=outcome.error_code or "E_HEAD_MISMATCH")


def _grant_record_plan(actor: dict[str, str], obj: dict[str, Any], payload: dict[str, Any]) -> Callable[[ledger_time_view.WriteView], ledger_time_view.WritePlan]:
    frozen_identity = ledger_time_view.freeze_value(payload["object"])

    def decide(_view: ledger_time_view.WriteView) -> ledger_time_view.WritePlan:
        return ledger_time_view.WritePlan.append(
            GRANT_RECORDED, actor, obj, payload,
            key_match=lambda _ev: False, semantic_match=lambda _ev: False,
            relevant=lambda ev: ev.get("type") == GRANT_RECORDED and (ev.get("payload") or {}).get("object") == frozen_identity,
        )

    return decide


if __name__ == "__main__":
    raise SystemExit(main())
