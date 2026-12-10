"""Authorized drawing amendment and supervisor startup rituals."""
from __future__ import annotations

import json
import os
import re
import stat
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from . import clock, closure_model, deferred_resume, drawing_arch_pin, drawing_archive, evidence_waiver, flow_model, gate_adjudication, ledger_store, ledger_time_view, registration_transaction, review_inputs, review_record_gate, run_debt, supervisor_authority, supervisor_loop, supervisor_queue
from .canonical import canonical_bytes, sha256_hex
from .drawing_codes import is_blocking
from .drawing_parse import parse_document_bytes, split_machine_body
from .drawing_arch_pin import matching_registration
from .drawing_registry import REGISTRY_PATH, artifact_bytes
from .drawing_schema import drawing_hash
from .ledger_codes import LedgerError
from .ledger_core import LedgerBusy
from .ledger_store import CURRENT_SEGMENT, Ledger


@dataclass(frozen=True)
class ApplyRequest:
    capability_ref: str | None
    task_id: str | None

@dataclass(frozen=True)
class SignedSource:
    reviewed: bytes
    archived: bytes
    grant_seq: int

class RitualError(ValueError):
    def __init__(self, code: str, detail: str):
        self.code = code
        super().__init__(detail)

def safe_path(root: Path, path: Path) -> Path:
    """Reject links, reparse points, traversal and non-regular targets."""
    path = path.absolute()
    if not path.is_relative_to(root) or path == root or ".." in path.parts:
        raise RitualError("E_INPUT", "path must be inside the project root")
    for part in (root, *(parent for parent in reversed(path.parents) if parent.is_relative_to(root) and parent != root), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        directory = part != path
        if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or (not stat.S_ISDIR(info.st_mode) if directory else not stat.S_ISREG(info.st_mode) or info.st_nlink != 1)):
            raise RitualError("E_INPUT", f"unsafe path: {part.relative_to(root)}")
    return path


def replace_bytes(path: Path, content: bytes) -> None:
    if path.is_file() and path.read_bytes() == content:
        return
    drawing_archive.atomic_replace(path, content)

def candidate_receipt(root, path, source, events, at, *, tx=None, prepared_out=None):
    def verify(block, legacy_required):
        inputs = dict(kind="drawing", artifact_id=block["drawing_id"], revision=block["revision"], digest=drawing_hash(block), path=path, snapshot=source,
                      pins=review_record_gate.drawing_review_pins(block), scope=drawing_arch_pin._review_scope(block))
        if tx is not None or prepared_out is not None:
            confirmation = block.get("confirmation") or {}
            if confirmation.get("by") == "supervisor":
                identity = {"kind": "drawing", "id": block["drawing_id"], "revision": block["revision"]}
                moment = tx.moment if tx is not None else ledger_time_view.parse_at(at)
                grant = supervisor_queue.stage_grant("drawing", identity, events, moment)
                if grant is None or grant["payload"]["authorization"] != confirmation.get("capability_ref"):
                    return confirmation_refusal()
            if tx is not None:
                return tx.verify_receipt(**inputs, legacy_required=legacy_required)
            prep = registration_transaction.prepare_receipt(root, **inputs, legacy_required=legacy_required, events=events, at=at)
            prepared_out.append(prep)
            return list(prep.findings)
        if legacy_required or review_inputs.document_review_effective(events, kind="drawing", at=at):
            return review_record_gate.gate(root, **inputs, now=at, events=events)
        return []
    return verify

def confirmation_refusal():
    return [{"code": "E_CAPABILITY", "severity": "block", "path": "/confirmation/capability_ref", "message": "锁内代签授权不成立"}]

def verify_signed_source(source, block, moment_or_tx, events, sign):
    moment = moment_or_tx.moment if hasattr(moment_or_tx, "moment") else moment_or_tx
    identity = {"kind": "drawing", "id": block.get("drawing_id"), "revision": block.get("revision")}
    grant = supervisor_queue.stage_grant("drawing", identity, events, moment)
    if grant is None:
        return None, None
    signed = sign(source, deepcopy(block), moment, deepcopy(events))
    if signed is None:
        return None, None
    archived, grant_seq = signed
    if not isinstance(archived, bytes) or type(grant_seq) is not int or grant_seq != grant["seq"]:
        return None, None
    candidate, findings = parse_document_bytes(archived)
    if candidate is None or findings or split_machine_body(archived) != split_machine_body(source):
        return None, None
    unsigned = {key: value for key, value in candidate.items() if key != "confirmation"}
    confirmation = candidate.get("confirmation")
    if (canonical_bytes(unsigned) != canonical_bytes({key: value for key, value in block.items() if key != "confirmation"})
            or not isinstance(confirmation, dict) or confirmation.get("by") != "supervisor"
            or confirmation.get("drawing_hash") != drawing_hash(block)
            or confirmation.get("capability_ref") != grant["payload"]["authorization"]):
        return None, None
    return candidate, SignedSource(source, archived, grant_seq)


def registration_actor(*, apply_source=None, signed_from: SignedSource | None = None, archive_source: bytes | None = None) -> dict[str, str]:
    actor = {"role": "validator", "id": "codist.drawing"}
    if apply_source is not None:
        actor["apply_source_sha256"] = sha256_hex(apply_source)
    if signed_from is not None:
        actor["reviewed_source_sha256"], actor["signed_archive_sha256"] = sha256_hex(signed_from.reviewed), sha256_hex(signed_from.archived)
    if apply_source is None and signed_from is None and archive_source is not None:
        actor["archive_sha256"] = sha256_hex(archive_source)
    return actor

def append_registration(tx, payload, *, apply_source=None, signed_from: SignedSource | None = None):
    return tx.append("drawing.validated", registration_actor(apply_source=apply_source, signed_from=signed_from),
                     {"kind": "drawing", "id": payload["drawing_id"], "rev": payload["revision"]}, payload,
                     cause_seq=signed_from.grant_seq if signed_from is not None else None)

def waivable_finding_hashes(root: Path, block: dict, *, day, debt: run_debt.RunDebt | None = None) -> dict[tuple[str, str, str], str]:
    """N-05: map each blocking waivable finding to its exact canonical finding_hash."""
    loaded, result = (debt if debt is not None else run_debt.load(root)), {}
    if loaded.usable():
        for item in run_debt.expired_for(loaded, block.get("drawing_id"), block.get("revision"), day):
            msg = run_debt.expired_message(item, loaded)
            fhash = closure_model.finding_hash({"level": "L0", "code": "E_RUN_DEBT_EXPIRED", "subject": f"{item.drawing}/{item.task}/{item.run}", "detail": msg})
            result[("E_RUN_DEBT_EXPIRED", f"drawings/RUN-DEBT.json#/items/{item.index}", msg)] = fhash
    return result

def finding_matches_waiver(item: dict, waiver_payload: dict | None, expected_finding_hash: str | None, hash_map: dict[tuple[str, str, str], str]) -> bool:
    if (item.get("severity") != "block" or waiver_payload is None or item.get("code") != waiver_payload.get("finding_code")
            or not expected_finding_hash or waiver_payload.get("finding_hash") != expected_finding_hash):
        return False
    return hash_map.get((item.get("code", ""), item.get("path", ""), item.get("message", ""))) == expected_finding_hash

def _blk(code: str, path: str, message: str) -> list[dict[str, str]]:
    return [{"code": code, "severity": "block", "path": path, "message": message}]

def _phase_b_debt_findings(debt: run_debt.RunDebt | None, block: dict, day, visible: list[dict], moment_iso: str, waiver, expected_finding_hash: str | None) -> list[dict[str, str]]:
    if debt is None or not debt.usable():
        return []
    expired = run_debt.expired_for(debt, block.get("drawing_id"), block.get("revision"), day)
    if not expired:
        return []
    rows, hmap = [], {}
    for item in expired:
        msg, p = run_debt.expired_message(item, debt), f"drawings/RUN-DEBT.json#/items/{item.index}"
        rows.append({"code": "E_RUN_DEBT_EXPIRED", "severity": "block", "path": p, "message": msg})
        hmap[("E_RUN_DEBT_EXPIRED", p, msg)] = closure_model.finding_hash({"level": "L0", "code": "E_RUN_DEBT_EXPIRED", "subject": f"{item.drawing}/{item.task}/{item.run}", "detail": msg})
    rows, _ = gate_adjudication.fold_drawing_findings(visible, rows, block=block, current_hash=drawing_hash(block), check_at=moment_iso)
    w_pay = waiver[1]["payload"] if waiver is not None else None
    return [f for f in rows if f.get("severity") == "block" and not finding_matches_waiver(f, w_pay, expected_finding_hash, hmap)]

def commit_drawing_tx(
    root: Path, ledger: Ledger, block: dict, payload: dict, archive_source: bytes, *, expected_head: str, prep_receipt,
    signed_from: SignedSource | None = None, apply_source: bytes | None = None, frozen_fn=None, closed_fn=None, waiver=None,
    expected_finding_hash: str | None = None, run_debt_data: run_debt.RunDebt | None = None, write_owners_fn=None, rebuild_owners_fn=None,
) -> list[dict[str, str]]:
    """Phase A snapshot write + Phase B central write_tx(drawing.register) + Phase C projection."""
    did, rev, dhash = payload["drawing_id"], payload["revision"], payload["drawing_hash"]
    actor = registration_actor(apply_source=apply_source, signed_from=signed_from, archive_source=archive_source)
    obj, cause_seq = {"kind": "drawing", "id": did, "rev": rev}, (signed_from.grant_seq if signed_from is not None else None)
    snap_json, snap_arch = root / "drawings" / f"{did}.rev{rev}.json", root / drawing_archive.ARCHIVE_DIR / f"{did}.rev{rev}.md"
    arch_sha = sha256_hex(archive_source)
    if prep_receipt is not None:
        try:
            drawing_archive.write_immutable_drawing_json(root, did, rev, artifact_bytes(block))
            drawing_archive.write_immutable_archive(root, did, rev, archive_source)
        except drawing_archive.SnapshotConflictError as exc:
            return _blk(exc.code, "/revision", exc.detail)
    with registration_transaction.begin(root, ledger, entrypoint_id="drawing.register", expected_head=expected_head) as tx:
        if tx.cas_conflict is not None:
            return _blk("E_HEAD_MISMATCH", "/ledger", "注册期间账本链尾已改变")
        visible = tx.events
        if frozen_fn is not None and frozen_fn(block, visible):
            return _blk("E_MILESTONE_NOT_READY", "/milestone", f"{block.get('milestone')}：已收口，不能再新增或修改图纸")
        if closed_fn is not None and closed_fn(block, visible):
            return _blk("E_SCOPE_FROZEN", "/drawing_id", "图已收口；要改先 operator 授权重开（drawing.reopened）")
        conf = block.get("confirmation") or {}
        if conf.get("by") == "supervisor" or signed_from is not None:
            grant = supervisor_queue.stage_grant("drawing", {"kind": "drawing", "id": did, "revision": rev}, visible, tx.moment)
            if grant is None or grant["payload"]["authorization"] != conf.get("capability_ref") or (signed_from is not None and signed_from.grant_seq != grant["seq"]):
                return confirmation_refusal()
        if waiver is not None:
            _, ev, art, rev_raw, host, _ = waiver
            if issue := evidence_waiver.decide(visible, ev["payload"], check_at=tx.moment.isoformat(), actor_id=ev["actor"]["id"], envelope_object=ev["object"], expected_artifact=art, expected_finding_hash=expected_finding_hash, review_raw=rev_raw, rerun=json.loads(host.receipt), waiver_seq=ev["seq"], require_rerun=True, require_registered=False):
                raise LedgerError(issue[1], code=issue[0])
        locked_same = matching_registration(visible, did, rev, dhash)
        if locked_same is not None:
            ok_j, msg_j = drawing_archive.verify_bounded_sha256(snap_json, locked_same["payload"]["json_hash"])
            if not ok_j:
                return _blk("E_REGISTRY_MISMATCH", "/artifact", msg_j)
            outcome = tx.replay_visible("drawing.validated", actor, obj, payload, cause_seq=cause_seq)
        else:
            if debt_err := _phase_b_debt_findings(run_debt_data, block, tx.moment.date(), visible, tx.moment.isoformat(), waiver, expected_finding_hash):
                return debt_err
            if prep_receipt is None:
                return _blk("E_HEAD_MISMATCH", "/ledger", "注册期间可见状态已改变")
            if rc_err := tx.approve_prepared_receipt(prep_receipt):
                return rc_err
            ok_j, msg_j = drawing_archive.verify_bounded_sha256(snap_json, payload["json_hash"])
            ok_a, msg_a = drawing_archive.verify_bounded_sha256(snap_arch, arch_sha)
            if not ok_j or not ok_a:
                return _blk("E_REGISTRY_MISMATCH", "/artifact", msg_j or msg_a)
            outcome = tx.commit("drawing.validated", actor, obj, payload, cause_seq=cause_seq)
        try:
            _event, already = registration_transaction.unwrap_registration_outcome(outcome)
        except LedgerBusy:
            raise
        except LedgerError as exc:
            return _blk(exc.code, "/ledger", exc.detail)
        assert tx.view is not None
        visible_after, tx_moment = [ledger_time_view.thaw_value(e) for e in tx.view.visible], tx.moment
    drawing_archive.publish_drawing_projections(root, visible_after, target_id=did, target_rev=rev, archive_source=archive_source, replayed=already, write_owners_fn=write_owners_fn, rebuild_owners_fn=rebuild_owners_fn, min_cutoff=tx_moment, read_clock=ledger._read_clock)
    return []


def _preflight(root, candidate, request, reason, base, ledger, moment, *, events=None, prewritten_shas=None):
    source = safe_path(root, candidate).read_bytes()
    block, findings = parse_document_bytes(source)
    if block is None or findings:
        return findings, None
    owner, revision = block.get("drawing_id"), block.get("revision")
    if not isinstance(owner, str) or not re.fullmatch(r"DRW-[0-9]+", owner, flags=re.ASCII) or type(revision) is not int or base < 1 or revision != base + 1:
        raise RitualError("E_REVISION_NOT_MONOTONIC", "candidate must match --of + 1 and identify a drawing")
    if not re.fullmatch(r"T[0-9]+", request.task_id or "", flags=re.ASCII):
        raise RitualError("E_FIELD_MISSING", "apply requires a task ID")
    if not request.capability_ref:
        raise RitualError("E_FIELD_MISSING", "apply requires --capability-ref")
    canonical = safe_path(root, root / "drawings" / f"{owner}.md")
    if canonical == candidate:
        raise RitualError("E_INPUT", "apply requires a separate candidate")
    artifact = canonical.with_name(f"{owner}.rev{revision}.json")
    archive = canonical.parent / "archive" / f"{owner}.rev{revision}.md"
    for target in (artifact, artifact.with_suffix(".json.tmp"), root / REGISTRY_PATH, root / REGISTRY_PATH.with_suffix(".json.tmp"), archive, root / "OWNERS.json", root / "OWNERS.json.tmp", ledger.path, ledger.head_path, ledger.lock_path, ledger.head_path.with_suffix(".json.tmp")):
        safe_path(root, target)
    if not ledger.lock_path.is_file() or not ledger.lock_path.stat().st_size:
        raise RitualError("E_INPUT", "apply requires an existing initialized ledger lock")
    ledger_path = root / "ledger" / "archive"
    if ledger_path.exists():
        safe_path(root, ledger_path / "sentinel")
    events = ledger.verified_events() if events is None else events
    visible = supervisor_authority._ordered_events(events, now=moment)
    context = deferred_resume.DrawingContext()
    for event in visible:
        context.record(event)
    active, _ = context.active_registration()
    matching = [row for row in visible if row["type"] == "drawing.validated" and row["payload"]["drawing_id"] == owner]
    latest = max(matching, key=lambda row: row["payload"]["revision"], default=None)
    first_reg = next((row for row in matching if row["payload"]["revision"] == revision), None)
    if latest is None or active not in ({"id": owner, "rev": base}, {"id": owner, "rev": revision}):
        raise RitualError("E_DRAWING_NOT_ACTIVE", "apply requires the active drawing and base revision")
    pin = latest["payload"]
    digest = drawing_hash(block)
    recorded = pin["revision"] == revision and pin["drawing_hash"] == digest and pin.get("reason") == reason
    if not recorded and pin["revision"] != base:
        raise RitualError("E_REVISION_NOT_MONOTONIC", "candidate conflicts with the latest registration")
    if not recorded and supervisor_authority._drawing_work_facts(visible, owner)[1] >= supervisor_authority.effective_amend_budget(visible, owner):
        raise RitualError("E_SCOPE_FROZEN", "repair amend budget exhausted")
    old = next((row["payload"] for row in matching if row["payload"]["revision"] == base), None)
    raw = canonical.read_bytes()
    live, problems = parse_document_bytes(raw)
    if not old or problems or live is None or (live.get("revision"), drawing_hash(live)) not in (((base, old["drawing_hash"]), (revision, digest)) if recorded else ((base, old["drawing_hash"]),)) or (live.get("revision") == revision and raw != source):
        raise RitualError("E_SCOPE_FROZEN", "canonical drawing does not match the registered base or this exact candidate")
    arch_sha = prewritten_shas[1] if prewritten_shas is not None else sha256_hex(source)
    if (prewritten_shas is not None or archive.exists()) and not drawing_archive.verify_bounded_sha256(archive, arch_sha)[0]:
        raise RitualError("E_SCOPE_FROZEN", "candidate differs from the archived revision")
    if recorded and (bound := latest["actor"].get("apply_source_sha256")) and sha256_hex(source) != bound:
        raise RitualError("E_SCOPE_FROZEN", "candidate differs from the registered apply bytes")
    materialized = artifact.exists()
    if recorded and not materialized:
        raise RitualError("E_REGISTRY_MISMATCH", "registered artifact snapshot is missing")
    json_sha = prewritten_shas[0] if prewritten_shas is not None else sha256_hex(artifact_bytes(block))
    if (prewritten_shas is not None or materialized) and not drawing_archive.verify_bounded_sha256(artifact, json_sha)[0]:
        raise RitualError("E_SCOPE_FROZEN", "registered artifact differs from the candidate")
    if not any(isinstance(task, dict) and task.get("task_id") == request.task_id for task in block.get("tasks", ())):
        raise RitualError("E_SCOPE_FROZEN", "candidate must retain the active task")
    task_obj = {"kind": "task", "id": f"{owner}/{request.task_id}", "rev": revision}
    activation = next((row for row in visible if row["type"] == "task.activated" and row["object"] == task_obj), None)
    group = {"id": owner, "rev": revision}
    drawing_activation = next((row for row in visible if row["type"] == "drawing.activated" and row["payload"]["drawing"] == group), None)
    if activation:
        activated_at = supervisor_authority._parse_iso_aware(activation["at"])
        preceding = [row for row in visible if row["seq"] < activation["seq"]]
        if (not recorded or activation["seq"] <= latest["seq"] or activated_at is None or activation["actor"]["role"] != "supervisor"
                or not supervisor_authority._repair_grant_matches(supervisor_authority._ordered_events(preceding, now=activated_at),
                    activation["payload"].get("capability_ref"), drawing_id=owner, base_rev=base, cand_rev=revision, moment=activated_at)):
            raise RitualError("E_SCOPE_FROZEN", "task activation was not issued for this registered amendment")
    if drawing_activation and (not recorded or drawing_activation["seq"] <= latest["seq"]):
        raise RitualError("E_SCOPE_FROZEN", "drawing activation precedes this registered amendment")
    snap = supervisor_authority._derive_snapshot(visible, ledger_segment=CURRENT_SEGMENT, drawing_id=owner, task_id=None)
    if active["rev"] == base and (snap.task_id != request.task_id or snap.task_state not in (flow_model.CURRENT, flow_model.REPAIRING, flow_model.BLOCKED)):
        raise RitualError("E_SCOPE_FROZEN", "apply requires the active, non-terminal task on the base")
    if active["rev"] == revision and not activation:
        raise RitualError("E_SCOPE_FROZEN", "active candidate lacks its amendment task activation")
    if activation and not drawing_activation and active["rev"] != base:
        raise RitualError("E_SCOPE_FROZEN", "partial apply no longer targets the active base")
    replay = False
    if recorded and first_reg is not None and activation and drawing_activation and raw == source:
        reg_at = next((eff for ev, eff in ledger_time_view.prefix_effective_times(visible) if ev["seq"] == first_reg["seq"]), None)
        reg_prev = [row for row in visible if row["seq"] < first_reg["seq"]]
        replay = bool(
            first_reg["payload"]["drawing_hash"] == digest and first_reg["payload"].get("reason") == reason
            and first_reg["actor"].get("apply_source_sha256") == sha256_hex(source)
            and activation["payload"].get("capability_ref") == request.capability_ref and reg_at is not None
            and supervisor_authority._repair_grant_matches(supervisor_authority._ordered_events(reg_prev, now=reg_at), request.capability_ref, drawing_id=owner, base_rev=base, cand_rev=revision, moment=reg_at)
        )
    if reason != "repair" or (not replay and not supervisor_authority._repair_grant_matches(visible, request.capability_ref, drawing_id=owner, base_rev=base, cand_rev=revision, moment=moment)):
        raise RitualError("E_CAPABILITY", "apply requires a current repair-amend grant for this drawing and revision")
    return [], (source, block, events, canonical, replay, activation, drawing_activation, task_obj, group)

def amend_apply(path, *, root, request, reason, of, validate, commit, archive, dropped=None):
    """Recheck the write plan under the ledger lock before advancing any durable state."""
    root, path, ledger = Path(root).resolve(strict=True), Path(path).absolute(), Ledger(root, retry_busy=True)
    def prepare(moment, tx=None, prewritten_shas=None):
        findings, facts = _preflight(root, path, request, reason, of, ledger, moment, events=tx.events if tx is not None else None, prewritten_shas=prewritten_shas)
        if facts is None or facts[4]:
            return findings, facts, None, []
        receipt = candidate_receipt(root, path, facts[0], facts[2], moment.isoformat(), tx=tx)
        findings, record, drops = validate(facts[1], facts[2], moment.isoformat(), receipt, moment.date() if tx is not None else None)
        return findings, facts, record, drops
    try:
        pref_now = clock.utc_now()
        findings, facts, _, _ = prepare(pref_now)
        if facts is None or is_blocking(findings):
            return findings
        expected, blk_a, evs_a, _, replay_a, *_ = facts
        cutover_pending = any(e.get("type") == "operator.override" and (e.get("payload") or {}).get("scope") == {"kind": review_inputs.DOC_POLICY_SCOPE} and ledger_time_view.is_before(pref_now, e.get("at")) for e in evs_a)
        snap_prewritten, prewritten_shas = False, None
        if not replay_a and matching_registration(evs_a, blk_a["drawing_id"], blk_a["revision"], drawing_hash(blk_a)) is None and not cutover_pending:
            try:
                art_data = artifact_bytes(blk_a)
                drawing_archive.write_immutable_drawing_json(root, blk_a["drawing_id"], blk_a["revision"], art_data)
                drawing_archive.write_immutable_archive(root, blk_a["drawing_id"], blk_a["revision"], expected)
                snap_prewritten, prewritten_shas = True, (sha256_hex(art_data), sha256_hex(expected))
            except drawing_archive.SnapshotConflictError as exc:
                return _blk(exc.code, "/revision", exc.detail)
        with registration_transaction.begin(root, ledger, entrypoint_id="drawing.register") as tx:
            moment = tx.moment
            findings, facts, record, drops = prepare(moment, tx, prewritten_shas)
            if facts is None or is_blocking(findings):
                return findings
            if facts[0] != expected:
                raise RitualError("E_SCOPE_FROZEN", "candidate changed while taking the ledger lock")
            source, block, events, canonical, replay, activation, drawing_activation, task_obj, group = facts
            commit(block, record, tx, source, snap_prewritten=snap_prewritten, snap_verified=True)
            if replay:
                return findings
            at = moment.isoformat()
            replace_bytes(canonical, source)
            actor = {"role": "supervisor", "id": "codist.supervisor"}
            if not activation:
                ledger.append("task.activated", actor, task_obj, {"drawing_id": group["id"], "task_id": request.task_id, "capability_ref": request.capability_ref}, locked=True, at=ledger.legacy_stamp(at))
            if not drawing_activation:
                ledger.append("drawing.activated", actor, {"kind": "drawing", "id": group["id"]}, {"drawing": group}, locked=True, at=ledger.legacy_stamp(at))
        if dropped is not None:
            dropped.extend(drops)
        return findings
    except RitualError as exc:
        return _blk(exc.code, "/apply", str(exc))

@contextmanager
def archive_wake(verify_live, name: str, writer_lock):
    """Snapshot the old packet before recovery and archive only that packet after it."""
    logical = f"/run/supervisor/{name}"

    def snapshot(pinned):
        try:
            fd = supervisor_loop._open_file_fd(pinned, name, "read", logical)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if info.st_nlink != 1:
                raise RitualError("E_INPUT", "wake packet must be a single-link file")
            data = handle.read(65537)
            if len(data) > 65536:
                raise RitualError("E_INPUT", "wake packet exceeds the 64 KiB read limit")
            return (info.st_dev, info.st_ino), data

    with writer_lock():
        original = snapshot(verify_live())
    yield
    if original is not None:
        with writer_lock():
            pinned = verify_live()
            archived = f"wake_packet.archived-{uuid4().hex}.json"
            if snapshot(pinned) == original:
                supervisor_loop._rotate_file(pinned, name, archived, logical)
            else:
                supervisor_loop._write_atomic_pinned(pinned, archived, original[1], logical)
