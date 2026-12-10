"""Central two-phase registration transaction wrapping ledger_write_tx."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import arch_impact, arch_schema, clock, declarations, doc_facts, drawing_arch_pin, drawing_archive, drawing_parse
from . import ledger_core, ledger_store, ledger_time_view, ledger_write_tx, prd_parse, review_inputs, review_model, review_placeholder, review_record_gate, review_schema
from .canonical import canonical_bytes, content_hash, prd_hash, sha256_hex
from .drawing_codes import is_blocking
from .drawing_registry import artifact_bytes
from .ledger_codes import CapabilityError, LedgerError
from .ledger_core import LedgerBusy, REGISTRATION_EVENTS, ZERO_HASH, _registration_permit
from .ledger_store import Ledger
from .ledger_time_view import WriteOutcome, WritePlan, WriteStatus, WriteView
from .review_schema import finding

_RECEIPT_TARGET = {
    "arch.registered": ("arch", "arch", ledger_core.ARCH_ID, ledger_core.ARCH_REVISION, ledger_core.ARCH_HASH),
    "prd.registered": ("prd", "prd", ledger_core.PRD_ID, ledger_core.PRD_REVISION, ledger_core.PRD_HASH),
    "drawing.validated": ("drawing", "drawing", ledger_core.DRAWING_ID, ledger_core.DRAWING_REVISION, ledger_core.DRAWING_HASH),
    "milestones.confirmed": ("milestones", "milestone", ledger_core.PLAN_PRD_ID, ledger_core.PLAN_PRD_REVISION, ledger_core.PLAN_DIGEST),
}
_EVENT_ENTRYPOINT = {
    "prd.registered": "prd.register", "arch.registered": "arch.register",
    "milestones.confirmed": "milestones.confirm", "drawing.validated": "drawing.register",
}
_CANDIDATE_BLOCK = {
    "arch": (arch_schema.parse, arch_schema.content_digest),
    "prd": (prd_parse.parse_document, prd_hash),
    "drawing": (drawing_parse.parse_document, declarations.drawing_hash),
}
_DOC_PLAN_KEYS = {
    "prd.registered": ("prd_id", "prd_hash", ("digest", "title", "req_count", "ac_count", "validator", "schema")),
    "arch.registered": ("arch_id", "arch_hash", ("prd", "component_count", "module_count", "snapshot", "rollback_of", "schema")),
}
_ARCHIVE_DIGEST_KEYS = ("archive_sha256", "signed_archive_sha256", "apply_source_sha256", "reviewed_source_sha256")

@dataclass(frozen=True)
class PreparedReceipt:
    kind: str
    artifact_id: str
    revision: int
    digest: str
    block: dict[str, Any] | None
    effective_at_prep: bool
    prd_required_at_prep: bool
    legacy_required: bool
    arch_fixture: bool
    review_policy: str | None
    findings: list[dict[str, str]]
    gate_checked: bool
    binding: tuple[str | None, str | None, str, str, str] | None = None
    proof: Mapping[str, Any] | None = None

def _denied() -> CapabilityError:
    return CapabilityError("注册事件需要本次候选的有效收据核验许可", path="/registration")

def _stale_candidate() -> list[dict[str, str]]:
    return [finding("E_REVIEW_RECORD_STALE", "/artifact/path", "收据核验对象与本次候选文件不一致")]

def prd_review_required(events: Sequence[Mapping[str, Any]], at: str | None) -> bool:
    return review_inputs.document_review_effective(events, kind="prd", at=at) or arch_impact.adoption_seq(events) is not None

def preflight_visible(ledger: Ledger, at: datetime | None = None) -> tuple[list[dict[str, Any]], str, datetime]:
    """Lock-free Phase A chain verification returning (visible_events, expected_head, now)."""
    drawing_archive.assert_lock_available(ledger.lock_path)
    physical = ledger.verified_events()
    expected_head = physical[-1]["hash"] if physical else ZERO_HASH
    now = at if at is not None else (ledger._read_clock or clock.utc_now)()
    return ledger_time_view.visible_prefix(physical, now), expected_head, now

def resolve_candidate_path(root: Path, path: str | Path | None) -> Path:
    try:
        if path is None:
            raise ValueError("未提供候选路径")
        target = Path(path).resolve(strict=True)
        target.relative_to(root)
        if not target.is_file():
            raise ValueError("候选路径不是文件")
    except (OSError, TypeError, ValueError) as exc:
        raise review_record_gate.GateInputsUnreadable([finding("E_FIELD_MISSING", "/artifact/path", f"无法定位项目内的候选文件（{exc}）")]) from exc
    return target

def _drawing_leg_req(kind: str, block: Mapping[str, Any], events: Sequence[Mapping[str, Any]], legacy_required: bool) -> bool:
    if kind != "drawing" or legacy_required:
        return legacy_required
    ver = drawing_arch_pin.schema_version(block.get("schema"))
    return bool(ver is not None and ver >= 6 and drawing_arch_pin.arch_pin_of(block) is not None and arch_impact.adoption_seq(events) is not None)

def _policy_fp(events: Sequence[Mapping[str, Any]], kind: str, artifact_id: str, revision: int, snap_sha: str | None,
               claimed_exec: str | None, at: str, block: Mapping[str, Any], legacy_required: bool, arch_fixture: bool) -> tuple[bool, bool, bool, str]:
    effective = review_inputs.document_review_effective(events, kind=kind, at=at)
    prd_req = prd_review_required(events, at) if kind == "prd" else False
    leg_req = _drawing_leg_req(kind, block, events, legacy_required)
    pol = review_record_gate.policy_snapshot(events, kind, artifact_id, revision, snap_sha, claimed_exec, at)
    fp = sha256_hex(canonical_bytes({"kind": kind, "effective": effective, "prd_required": prd_req, "legacy_required": leg_req, "arch_fixture": arch_fixture, **pol}))
    return effective, prd_req, leg_req, fp

def _parse_candidate(kind: str, artifact_id: str, revision: int, digest: str, snapshot: bytes,
                     events: Sequence[Mapping[str, Any]], legacy_required: bool, *, allow_replay_rev: bool = False) -> tuple[dict[str, Any] | None, bool, list[dict[str, str]]]:
    if kind == "milestones":
        try:
            block, problems = doc_facts.parse_milestones(snapshot.decode("utf-8"))
            next_r = review_model.milestone_candidate(events)[1]
            rev_ok = revision == next_r or (allow_replay_rev and revision == next_r - 1 and revision >= 1)
            if problems or block is None or artifact_id != review_model.MILESTONES_ID or not rev_ok or content_hash(doc_facts.plan_projection(block)) != digest:
                return None, legacy_required, _stale_candidate()
        except (UnicodeError, KeyError, TypeError, AttributeError):
            return None, legacy_required, _stale_candidate()
        return block, block.get("schema") == doc_facts.MILESTONES_SCHEMA, []
    if kind in _CANDIDATE_BLOCK:
        parse, hash_block = _CANDIDATE_BLOCK[kind]
        try:
            block, problems = parse(snapshot.decode("utf-8"))
        except UnicodeError:
            return None, legacy_required, _stale_candidate()
        if block is None or problems or block.get(f"{kind}_id") != artifact_id or block.get("revision") != revision or hash_block(block) != digest:
            return None, legacy_required, _stale_candidate()
        return block, _drawing_leg_req(kind, block, events, legacy_required), []
    return None, legacy_required, _stale_candidate()

def prepare_receipt(
    root: str | Path, *, kind: str, artifact_id: str, revision: int, digest: str,
    path: str | Path | None = None, snapshot: bytes | None = None, pins: Any = None, scope: Any = None,
    pin_only: bool = False, arch_fixture: bool = False, legacy_required: bool = True, legacy_fix: str = "",
    events: Sequence[Mapping[str, Any]], at: str, allow_replay_rev: bool = False,
) -> PreparedReceipt:
    """Phase A unlocked receipt preparation (reads candidate/reviews outside ledger lock)."""
    def _fail(problems: list[dict[str, str]], leg: bool = legacy_required) -> PreparedReceipt:
        return PreparedReceipt(kind, artifact_id, revision, digest, None, False, False, leg, arch_fixture, None, problems, False)

    base = Path(root).resolve()
    try:
        target = resolve_candidate_path(base, path)
        if not isinstance(snapshot, bytes) or not snapshot:
            return _fail([finding("E_FIELD_MISSING", "/artifact/path", "缺本次候选的原文字节")])
        if target.read_bytes() != snapshot:
            return _fail(_stale_candidate())
    except review_record_gate.GateInputsUnreadable as exc:
        return _fail(exc.findings)
    except OSError as exc:
        return _fail([finding("E_FIELD_MISSING", "/artifact/path", f"读不到本次候选（{exc}）")])
    block, leg_req, parse_err = _parse_candidate(kind, artifact_id, revision, digest, snapshot, events, legacy_required, allow_replay_rev=allow_replay_rev)
    if parse_err or block is None:
        return _fail(parse_err, leg_req)
    snap_sha = sha256_hex(snapshot)
    effective = review_inputs.document_review_effective(events, kind=kind, at=at)
    prd_req = prd_review_required(events, at) if kind == "prd" else False
    policy, gate_checked, mode_tag, gate_proof = None, False, "gate", {}
    if kind == "arch" and arch_fixture:
        findings, mode_tag = review_record_gate.arch_fixture_findings(effective), "arch_fixture"
    elif kind == "prd" and not prd_req:
        findings, mode_tag = [], "prd_not_required"
    elif kind in ("drawing", "milestones") and not effective and not leg_req:
        findings, policy, mode_tag = [], "pre-effective", "pre_effective"
    else:
        gate_checked = True
        with ledger_store.visible_read_scope(base, events):
            findings = review_record_gate.gate(
                base, kind=kind, artifact_id=artifact_id, revision=revision, digest=digest,
                path=target, snapshot=snapshot, pins=pins, scope=scope, pin_only=pin_only,
                now=at, legacy_fix=legacy_fix, events=events, proof_out=gate_proof,
            )
    if is_blocking(findings):
        return PreparedReceipt(kind, artifact_id, revision, digest, block, effective, prd_req, leg_req, arch_fixture, policy, findings, gate_checked)
    cexec, pmode, proof_obj = review_record_gate.build_receipt_proof(mode_tag, gate_proof, snap_sha, len(snapshot), digest)
    if proof_obj is None:
        return _fail([finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "收据门未返回匹配本次候选的有效证明")], leg_req)
    effective, prd_req, leg_req, pol_fp = _policy_fp(events, kind, artifact_id, revision, snap_sha, cexec, at, block, leg_req, arch_fixture)
    if pmode == "review@2" and proof_obj.get("policy") != review_record_gate.policy_snapshot(events, kind, artifact_id, revision, snap_sha, cexec, at):
        return _fail([finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "收据门核验策略与当前可见视图不一致")], leg_req)
    frozen_proof = ledger_time_view.freeze_value(proof_obj)
    return PreparedReceipt(kind, artifact_id, revision, digest, block, effective, prd_req, leg_req, arch_fixture, policy, findings, gate_checked, (snap_sha, cexec, pmode, pol_fp, review_record_gate.proof_fp(frozen_proof)), frozen_proof)

def _actor_matches(ev_actor: Any, req_actor: Mapping[str, Any], event_type: str) -> bool:
    if ev_actor == req_actor:
        return True
    if not isinstance(ev_actor, Mapping):
        return False
    ev_cmp = {k: v for k, v in ev_actor.items() if k != "document_review_policy" or "document_review_policy" in req_actor}
    if ev_cmp == dict(req_actor):
        return True
    if event_type == "drawing.validated" and not any(k in ev_cmp for k in _ARCHIVE_DIGEST_KEYS) and set(req_actor) - set(ev_cmp) == {"archive_sha256"}:
        return ev_cmp == {k: v for k, v in req_actor.items() if k != "archive_sha256"}
    return False

def registration_plan(event_type: str, actor: Mapping[str, str], obj: Mapping[str, Any], payload: Mapping[str, Any], *, cause_seq: int | None = None) -> WritePlan:
    """Build WritePlan with Batch 2 section 2.8 exact key/semantic/relevant predicates."""
    f_actor, f_obj, f_pay = ledger_time_view.freeze_value(dict(actor)), ledger_time_view.freeze_value(dict(obj)), ledger_time_view.freeze_value(dict(payload))

    def _common(ev: Mapping[str, Any]) -> bool:
        return ev.get("type") == event_type and ev.get("object") == f_obj and _actor_matches(ev.get("actor"), f_actor, event_type) and ev.get("cause_seq") == cause_seq

    def _make(key_fn, sem_fn, rel_fn) -> WritePlan:
        return WritePlan(action="append", event_type=event_type, actor=actor, obj=obj, payload=payload, cause_seq=cause_seq, key_match=key_fn, semantic_match=sem_fn, relevant=rel_fn)

    if event_type in _DOC_PLAN_KEYS:
        id_k, hash_k, sem_keys = _DOC_PLAN_KEYS[event_type]
        oid, rev, digest = payload[id_k], payload["revision"], payload[hash_k]
        expected = {k: f_pay.get(k) for k in sem_keys}
        return _make(
            lambda ev: ev.get("type") == event_type and (p := ev.get("payload") or {}).get(id_k) == oid and p.get("revision") == rev and p.get(hash_k) == digest,
            lambda ev: _common(ev) and {k: (ev.get("payload") or {}).get(k) for k in sem_keys} == expected,
            lambda ev: ev.get("type") == event_type and (p := ev.get("payload") or {}).get(id_k) == oid and type(p.get("revision")) is int and p["revision"] >= rev,
        )
    if event_type == "milestones.confirmed":
        rev, pdig = obj["rev"], payload.get("plan_digest")
        return _make(
            lambda ev: ev.get("type") == "milestones.confirmed" and ev.get("object") == f_obj and (ev.get("payload") or {}).get("plan_digest") == pdig,
            lambda ev: _common(ev) and ev.get("payload") == f_pay,
            lambda ev: ev.get("type") == "milestones.confirmed" and (o := ev.get("object") or {}).get("id") == "PLAN" and type(o.get("rev")) is int and o["rev"] >= rev,
        )
    if event_type == "drawing.validated":
        did, rev, dhash = payload["drawing_id"], payload["revision"], payload["drawing_hash"]
        return _make(
            lambda ev: ev.get("type") == "drawing.validated" and (p := ev.get("payload") or {}).get("drawing_id") == did and p.get("revision") == rev and p.get("drawing_hash") == dhash,
            lambda ev: _common(ev) and ev.get("payload") == f_pay,
            lambda ev: ev.get("type") == "drawing.validated" and (p := ev.get("payload") or {}).get("drawing_id") == did and type(p.get("revision")) is int and p["revision"] >= rev,
        )
    raise _denied()

def unwrap_registration_outcome(outcome: WriteOutcome) -> tuple[dict[str, Any], bool]:
    """Map WriteOutcome to (event, already) or raise LedgerBusy / LedgerError per section 2.6."""
    if outcome.status == WriteStatus.APPENDED_VISIBLE and outcome.event is not None:
        return ledger_time_view.thaw_value(outcome.event), False
    if outcome.status == WriteStatus.REPLAYED_VISIBLE and outcome.event is not None:
        return ledger_time_view.thaw_value(outcome.event), True
    if outcome.status in (WriteStatus.APPENDED_HIDDEN, WriteStatus.DEFERRED_HIDDEN):
        detail = f"{outcome.entrypoint_id} 事件被账本更晚时间戳隐藏，禁止发布投影"
        if outcome.event is not None:
            detail += f"（seq={outcome.event['seq']} hash={outcome.event['hash']}）"
        raise LedgerBusy(detail)
    raise LedgerError(outcome.error_detail or "注册事务冲突", code=outcome.error_code or "E_HEAD_MISMATCH")

class _Transaction:
    def __init__(self, root: Path, ledger: Ledger, session: ledger_write_tx.WriteTxSession, post_commits: list[Callable[[], None]]) -> None:
        self._root, self._ledger, self._session, self._post_commits = root, ledger, session, post_commits
        self._active, self._approved, self._review_policy = True, None, None

    def _req_view(self) -> WriteView:
        assert self._session.view is not None
        return self._session.view

    @property
    def view(self) -> WriteView | None: return self._session.view
    @property
    def cas_conflict(self) -> WriteOutcome | None:
        out = self._session.outcome
        return out if out is not None and out.status == WriteStatus.CONFLICT else None
    @property
    def moment(self) -> datetime: return self._req_view().gate_at
    @property
    def stamp_at(self) -> str: return self._req_view().stamp_at
    @property
    def events(self) -> list[dict]: return [ledger_time_view.thaw_value(ev) for ev in self._req_view().visible]
    @property
    def outcome(self) -> WriteOutcome | None: return self._session.outcome
    def add_post_commit(self, fn: Callable[[], None]) -> None: self._post_commits.append(fn)

    def candidate_path(self, path: str | Path | None) -> Path:
        if not self._active:
            raise _denied()
        return resolve_candidate_path(self._root, path)

    def approve_prepared_receipt(self, prepared: PreparedReceipt) -> list[dict[str, str]]:
        """Phase B pure locked re-check of a Phase A PreparedReceipt (zero disk IO)."""
        self._approved = None
        if not self._active:
            raise _denied()
        if is_blocking(prepared.findings) or prepared.block is None:
            return list(prepared.findings)
        visible, at = self.events, self.moment.isoformat()
        stale = [finding("E_REVIEW_RECORD_STALE", "/input/doc_receipt", "文档评审生效状态或绑定在锁内发生变化")]
        if prepared.binding is None or not isinstance(prepared.proof, Mapping):
            return review_record_gate.arch_fixture_findings(True) if (prepared.kind == "arch" and prepared.arch_fixture and review_inputs.document_review_effective(visible, kind="arch", at=at)) else stale
        snap_sha, cexec, pmode, pol_fp, pfp = prepared.binding
        effective, prd_req, leg_req, cur_fp = _policy_fp(visible, prepared.kind, prepared.artifact_id, prepared.revision, snap_sha, cexec, at, prepared.block, prepared.legacy_required, prepared.arch_fixture)
        if prepared.kind == "arch" and prepared.arch_fixture and effective:
            return review_record_gate.arch_fixture_findings(True)
        if effective != prepared.effective_at_prep or (prepared.kind == "prd" and prd_req != prepared.prd_required_at_prep) or (prepared.kind in ("drawing", "milestones") and (effective or leg_req) and not prepared.gate_checked):
            return stale
        cur_pol = review_record_gate.policy_snapshot(visible, prepared.kind, prepared.artifact_id, prepared.revision, snap_sha, cexec, at)
        if cur_fp != pol_fp or (effective and pmode != "review@2" and not (prepared.kind == "arch" and prepared.arch_fixture)) or not review_record_gate.verify_receipt_proof(prepared.proof, pmode=pmode, snap_sha=snap_sha, cexec=cexec, digest=prepared.digest, pfp=pfp, cur_pol=cur_pol, at=at):
            return stale
        self._review_policy = prepared.review_policy
        self._approved = (prepared.kind, prepared.artifact_id, prepared.revision, prepared.digest, prepared.block)
        return []

    def verify_receipt(
        self, *, kind: str, artifact_id: str, revision: int, digest: str, path: str | Path | None = None,
        snapshot: bytes | None = None, pins: Any = None, scope: Any = None, pin_only: bool = False,
        arch_fixture: bool = False, legacy_required: bool = True, legacy_fix: str = "",
    ) -> list[dict[str, str]]:
        """Legacy direct verification inside an already-open transaction."""
        self._approved = None
        if not self._active:
            raise _denied()
        prepared = prepare_receipt(
            self._root, kind=kind, artifact_id=artifact_id, revision=revision, digest=digest, path=path, snapshot=snapshot,
            pins=pins, scope=scope, pin_only=pin_only, arch_fixture=arch_fixture, legacy_required=legacy_required,
            legacy_fix=legacy_fix, events=self.events, at=self.moment.isoformat(),
        )
        if not is_blocking(prepared.findings) and prepared.block is not None:
            self._review_policy = prepared.review_policy
            self._approved = (kind, artifact_id, revision, digest, prepared.block)
        return prepared.findings

    def _check_binding(self, event_type: str, obj: dict, payload: dict, approval: tuple) -> None:
        kind, owner, revision, _, block = approval
        t_kind, object_kind, id_field, rev_field, digest_field = _RECEIPT_TARGET[event_type]
        if kind != t_kind:
            raise _denied()
        object_id, payload_id, payload_rev = (review_model.PLAN_ID, block["prd"]["id"], block["prd"]["rev"]) if kind == "milestones" else (owner, owner, revision)
        if (approval[:4] != (kind, owner, obj.get("rev"), payload.get(digest_field))
                or obj.get("kind") != object_kind or obj.get("id") != object_id or type(obj.get("rev")) is not int
                or payload.get(id_field) != payload_id or payload.get(rev_field) != payload_rev or type(payload.get(rev_field)) is not int):
            raise _denied()
        if kind == "drawing":
            candidate_tasks = {t.get("task_id") for t in block.get("tasks", ()) if isinstance(t, dict) and isinstance(t.get("task_id"), str)}
            task_ids = payload.get(ledger_core.DRAWING_TASK_IDS, [])
            if not isinstance(task_ids, list) or any(not isinstance(t, str) for t in task_ids) or not candidate_tasks.issuperset(task_ids) or payload.get(ledger_core.DRAWING_JSON_HASH) != sha256_hex(artifact_bytes(block)):
                raise _denied()

    def replay_visible(self, event_type: str, actor: dict, obj: dict, payload: dict, *, cause_seq: int | None = None) -> WriteOutcome:
        """Check visible replay / hidden suffix without granting a new-append permit."""
        if not self._active or event_type not in REGISTRATION_EVENTS:
            raise _denied()
        plan = registration_plan(event_type, actor, obj, payload, cause_seq=cause_seq)
        return self._session.apply(lambda _view: plan, entrypoint_id=_EVENT_ENTRYPOINT[event_type])

    def commit(self, event_type: str, actor: dict, obj: dict, payload: dict, *, cause_seq: int | None = None) -> WriteOutcome:
        if not self._active or event_type not in REGISTRATION_EVENTS or self._approved is None:
            raise _denied()
        self._check_binding(event_type, obj, payload, self._approved)
        self._approved = None
        if self._review_policy:
            actor = {**actor, "document_review_policy": self._review_policy}
        plan = registration_plan(event_type, actor, obj, payload, cause_seq=cause_seq)
        expected_head, request = self._session.observed_head, canonical_bytes([event_type, actor, obj, payload, cause_seq])
        def consume(writer, kind, who, target, body, cause, locked, _stamp):
            nonlocal request
            if writer is not self._ledger or not locked or request != canonical_bytes([kind, who, target, body, cause]):
                return False
            request = None
            hist = self._ledger._write_history()
            if (hist[-1]["hash"] if hist else ZERO_HASH) != expected_head:
                raise LedgerError("注册期间账本链尾已改变", code="E_HEAD_MISMATCH")
            return True
        token = _registration_permit.set(consume)
        try:
            return self._session.apply(lambda _view: plan, entrypoint_id=_EVENT_ENTRYPOINT[event_type])
        finally:
            request = None
            _registration_permit.reset(token)

    def _commit(self, event_type: str, actor: dict, obj: dict, payload: dict, cause_seq: int | None = None) -> dict:
        return unwrap_registration_outcome(self.commit(event_type, actor, obj, payload, cause_seq=cause_seq))[0]

    append = _commit

@contextmanager
def begin(root: str | Path, ledger: Ledger, *, entrypoint_id: str | None = None,
          expected_head: str | None = None, explicit_at: str | None = None) -> Iterator[_Transaction]:
    """Open the central registration transaction backed by Ledger.write_tx."""
    base = Path(root).resolve()
    if base != ledger.dir.parent.resolve():
        raise _denied()
    post_commits: list[Callable[[], None]] = []
    with ledger.write_tx(entrypoint_id, expected_head=expected_head, explicit_at=explicit_at,
                         format_stamp=datetime.isoformat, read_clock=lambda: clock.utc_now()) as session:
        tx = _Transaction(base, ledger, session, post_commits)
        try:
            yield tx
        finally:
            tx._active = False
    for fn in post_commits:
        fn()
