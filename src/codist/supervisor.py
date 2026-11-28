"""python -m codist.supervisor：机器督导 CLI 入口。"""
from __future__ import annotations
import argparse, hashlib, hmac, io, json, os, secrets, sys, threading, time
from collections.abc import Callable, Iterator, Mapping, Sequence; from contextlib import contextmanager, nullcontext, redirect_stderr, redirect_stdout, suppress; from dataclasses import asdict, replace; from datetime import datetime; from pathlib import Path; from tempfile import TemporaryDirectory; from typing import Any
from . import activation, agents_config, arch_register, arch_schema, clock, code_bundle, drawing, drawing_arch_pin, drawing_registry, drawing_schema, ledger_core, ledger_store, milestones, next as next_route, next_model, plan_inputs, review_schema, submit, supervisor_adhoc, supervisor_authority, supervisor_brief, supervisor_budget, supervisor_converge, supervisor_handover, supervisor_judge, supervisor_lease, supervisor_loop, supervisor_preview, supervisor_queue as queue_model, supervisor_reconcile, supervisor_wake, worker; from .canonical import canonical_bytes; from .drawing_codes import is_blocking
COMMANDS = ("check-config", "dry-run", "adjudicate", "run", "logs", "queue", "wait", "intervene", "preview", "handover", "pause", "adhoc")
IMPLEMENTED, USAGE, _CONTROLS_LOCK, _ACTIVE_CONTROLS = COMMANDS, "usage: python -m codist.supervisor {" + ",".join(COMMANDS) + "} ...", threading.Lock(), {}
_SUPERVISOR, _HANDOVER_OBJ, _WAKE_CFG = {"id": "supervisor", "role": "supervisor"}, {"kind": "system", "id": "supervisor"}, supervisor_budget.SupervisorConfig(agents_config.supervisor_config.DEFAULT_TASK_BUDGET_S, 10, agents_config.supervisor_config.DEFAULT_ON_BREAKER, agents_config.supervisor_config.DEFAULT_STALL_TIMEOUT_S, agents_config.supervisor_config.DEFAULT_TICK_S, agents_config.supervisor_config.DEFAULT_HEARTBEAT_S)
def _write_wake_safe(root: Path, packet: Mapping[str, Any], *, replace_wake: tuple[str, str] | None = None, raise_on_busy: bool = False) -> str | None:
    try: supervisor_budget.SupervisorBudget(root, _WAKE_CFG, now_fn=clock.utc_now).write_wake(packet, replace_wake=replace_wake); return supervisor_wake.WAKE_PATH.as_posix()
    except supervisor_budget.BudgetError as exc: return (_ for _ in ()).throw(exc) if raise_on_busy else None
@contextmanager
def bind_control(root: Path, dispatch_id: str, control: object, *, wait_reclaimed: Callable[[], object] | None = None) -> Iterator[None]:
    key, entry = (Path(root).resolve(), dispatch_id), (control, wait_reclaimed)
    with _CONTROLS_LOCK: _ACTIVE_CONTROLS[key] = entry
    try: yield
    finally:
        with _CONTROLS_LOCK: (_ACTIVE_CONTROLS.pop(key, None) if _ACTIVE_CONTROLS.get(key) == entry else None)
def _reclaim_bound_control(root: Path, dispatch_id: str) -> bool:
    with _CONTROLS_LOCK: entry = _ACTIVE_CONTROLS.get((Path(root).resolve(), dispatch_id))
    if entry is None or not hasattr(entry[0], "cancel"): return False
    try: entry[0].cancel(); return False if entry[1] is None else bool(entry[1]())
    except TimeoutError: return False
def _wait_kill_confirmed(budget: supervisor_budget.SupervisorBudget, dispatch_id: str, timeout_s: float) -> supervisor_budget.RunBudgetState | None:
    deadline, last_marker = time.monotonic() + timeout_s, None
    while True:
        try: st = budget.path.lstat(); marker = (st.st_mtime_ns, st.st_size)
        except OSError: marker = None
        if marker != last_marker and (last_marker := marker) is not None and (active := budget.read().active) is not None and active.dispatch_id == dispatch_id and active.status == "killed": return active
        if (rem := deadline - time.monotonic()) <= 0: return None
        time.sleep(min(0.05, rem))
def _verify_commit_lease(guard: SupervisorLeaseGuard, store: ledger_store.Ledger, caller: supervisor_lease.CallerIdentity | None, lease: supervisor_lease.LeaseRecord, at: datetime, command: str) -> None:
    try:
        if (live := guard.store.verify(caller, command=command)).epoch != lease.epoch or live.session_id != lease.session_id: raise supervisor_lease.LeaseError(supervisor_lease.SCOPE_DRIFT, "/lease/epoch", f"stale lease epoch during commit ({lease.epoch} != {live.epoch})", "conflict", denial=supervisor_lease.LeaseDenial(supervisor_lease.SCOPE_DRIFT, "/lease/epoch", f"supervisor.{command}", "supervisor", lease.session_id, f"stale lease epoch during commit ({lease.epoch} != {live.epoch})"))
    except supervisor_lease.LeaseError as exc:
        with suppress(ledger_core.LedgerError, OSError): (store.append("capability.denied", supervisor_lease.VALIDATOR_ACTOR, {"kind": "system", "id": "supervisor"}, exc.denial.ledger_payload(), at=at.isoformat(), locked=True) if exc.denial is not None else None)
        raise
class SupervisorLeaseGuard:
    def __init__(self, root: str | Path, *, codist_home: str | Path | None = None, project_id: str | None = None, now_fn: Callable[[], datetime] | None = None, key_fn: Callable[[], str] | None = None, ledger: ledger_store.Ledger | None = None) -> None: self.root, self._now_fn, self._ledger = Path(root), (clock.utc_now if now_fn is None else now_fn), ledger; self.store = supervisor_lease.LeaseStore(self.root, codist_home=codist_home, project_id=project_id, now_fn=self._now_fn, key_fn=key_fn)
    def _at(self, now: datetime | None) -> datetime: return self._now_fn() if now is None else now
    def _run_guarded(self, fn: Callable[[], supervisor_lease.LeaseRecord], *, now: datetime | None, obj: Mapping[str, Any] | None = None) -> supervisor_lease.LeaseRecord:
        try: return fn()
        except supervisor_lease.LeaseError as exc: (supervisor_lease.record_capability_denied(self.root, exc.denial, now=self._at(now), obj=obj, ledger=self._ledger) if exc.denial is not None else None); raise
    def bind(self, session_id: str, *, supervisor_pid: int | None = None, expected_epoch: int | None = None, now: datetime | None = None, actor_role: str = "supervisor") -> supervisor_lease.LeaseRecord: at = self._at(now); return self._run_guarded(lambda: self.store.bind(session_id, supervisor_pid=supervisor_pid, expected_epoch=expected_epoch, now=at, actor_role=actor_role), now=at)
    def rotate(self, to_session: str, *, expected_epoch: int | None = None, supervisor_pid: int | None = None, now: datetime | None = None, actor_role: str = "supervisor", current_lease_key: str | None = None, takeover: bool = False) -> supervisor_lease.LeaseRecord: at = self._at(now); return self._run_guarded(lambda: self.store.rotate(to_session, expected_epoch=expected_epoch, supervisor_pid=supervisor_pid, now=at, actor_role=actor_role, current_lease_key=current_lease_key, takeover=takeover), now=at)
    def authorize(self, command: str, caller: supervisor_lease.CallerIdentity | None, *, now: datetime | None = None, obj: Mapping[str, Any] | None = None) -> supervisor_lease.LeaseRecord: return self._run_guarded(lambda: self.store.verify(caller, command=command), now=now, obj=obj)
    def authorize_cli(self, command: str, *, env: Mapping[str, str] | None = None, now: datetime | None = None, obj: Mapping[str, Any] | None = None) -> supervisor_lease.LeaseRecord: return self.authorize(command, supervisor_lease.caller_from_env(env), now=now, obj=obj)
    @contextmanager
    def run_lease(self, *, env: Mapping[str, str] | None = None, now: datetime | None = None) -> Iterator[tuple[supervisor_lease.LeaseRecord, bool, bool]]:
        at, sl = self._at(now), supervisor_lease
        if (caller := sl.caller_from_env(env)) is not None: lease, boot, rec = self.authorize("run", caller, now=at), False, False
        elif (cur := self.store.read()) is None: lease, boot, rec = self.bind(f"bootstrap:{os.getpid()}:{secrets.token_hex(4)}", supervisor_pid=os.getpid(), now=at), True, False
        elif cur.session_id.startswith("bootstrap:") and supervisor_loop._default_is_pid_alive(cur.supervisor_pid) == "dead": lease, boot, rec = self.rotate(f"bootstrap:{os.getpid()}:{secrets.token_hex(4)}", expected_epoch=cur.epoch, supervisor_pid=os.getpid(), current_lease_key=cur.lease_key, now=at), True, True
        else: lease, boot, rec = self.authorize("run", None, now=at), False, False
        try: yield lease, boot, rec
        finally:
            if boot:
                logical = f"/runtime/{self.store.project_id}/{sl.LEASE_FILENAME}"
                with suppress(sl.LeaseError, OSError), self.store._runtime_locked(), sl._pin_path(self.store.home, (sl.RUNTIME_DIRNAME, self.store.project_id), create=False, logical=logical) as pdir:
                    if pdir is not None and (raw := sl._read_pinned_bytes(pdir, sl.LEASE_FILENAME, logical)) is not None and (cur := sl._parse_lease(raw, logical, expected_project=self.store.project_id)) and (cur.session_id, cur.epoch) == (lease.session_id, lease.epoch) and hmac.compare_digest(cur.lease_key, lease.lease_key): sl._unlink_pinned(pdir, sl.LEASE_FILENAME)
class _ParserError(ValueError): pass
class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None: raise _ParserError(message)
def _add_common(p: argparse.ArgumentParser) -> argparse.ArgumentParser: p.add_argument("--json", action="store_true"); p.add_argument("--root", type=Path); p.add_argument("--project", default="current"); return p
def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="python -m codist.supervisor", allow_abbrev=False); sub = parser.add_subparsers(dest="command")
    _add_common(sub.add_parser("check-config", allow_abbrev=False)); _add_common(sub.add_parser("dry-run", allow_abbrev=False)).add_argument("--ticks"); _add_common(sub.add_parser("run", allow_abbrev=False)).add_argument("--max-ticks"); _add_common(sub.add_parser("wait", allow_abbrev=False)).add_argument("--timeout-s"); _add_common(sub.add_parser("preview", allow_abbrev=False)).add_argument("--drawing"); adj = _add_common(sub.add_parser("adjudicate", allow_abbrev=False)); adj.add_argument("--request-file"); adj.add_argument("--idempotency-key"); logs = _add_common(sub.add_parser("logs", allow_abbrev=False)); logs.add_argument("--tail"); logs.add_argument("--since"); logs.add_argument("--level")
    iv = _add_common(sub.add_parser("intervene", allow_abbrev=False)); iv.add_argument("--action"); iv.add_argument("--extra-seconds"); iv.add_argument("--dispatch-id"); iv.add_argument("--wake-id"); iv.add_argument("--idempotency-key"); iv.add_argument("--wait-timeout-s"); ho = _add_common(sub.add_parser("handover", allow_abbrev=False)); ho.add_argument("--check", action="store_true"); ho.add_argument("--to-session"); ho.add_argument("--reason"); ho.add_argument("--takeover", action="store_true"); ho.add_argument("--capability-ref"); ps = _add_common(sub.add_parser("pause", allow_abbrev=False)); ps.add_argument("--drain", action="store_true"); ps.add_argument("--interrupt", action="store_true")
    adhoc = sub.add_parser("adhoc", allow_abbrev=False).add_subparsers(dest="adhoc_action"); ar = _add_common(adhoc.add_parser("run", allow_abbrev=False)); ar.add_argument("--target"); ar.add_argument("--prompt"); ar.add_argument("--worker-type", default="code"); ar.add_argument("--artifact-kind"); ar.add_argument("--readonly", action="store_true"); ar.add_argument("--authority-task"); _add_common(adhoc.add_parser("confirm", allow_abbrev=False)).add_argument("--token"); actions = sub.add_parser("queue", allow_abbrev=False).add_subparsers(dest="queue_action")
    for action in ("add", "drop", "list"): cmd = _add_common(actions.add_parser(action, allow_abbrev=False)); (cmd.add_argument("drawing_id") if action != "list" else None); (cmd.add_argument("--repair", action="store_true") if action == "add" else None)
    return parser
def _parse_positive_int(raw: str | None, path: str) -> int | None: return None if raw is None else (int(s) if isinstance(raw, str) and raw.isascii() and raw.isdigit() and (s := raw.lstrip("0")) and len(s) <= 18 else (_ for _ in ()).throw(supervisor_loop.SupervisorLoopError("E_FIELD_OUT_OF_RANGE", path, "expected a positive integer")))
def _read_wake_packet(root: Path) -> dict[str, Any] | None:
    if not (root / supervisor_wake.WAKE_PATH).exists(): return None
    try: return data if (raw := supervisor_loop._read_safe_bytes(root, supervisor_wake.WAKE_PATH.parts, f"/{supervisor_wake.WAKE_PATH.as_posix()}", limit=65536)) and isinstance(data := json.loads(raw[0].decode("utf-8"), object_pairs_hook=supervisor_budget._unique_keys), dict) else {"trigger": "invalid_wake_packet", "reason": "unreadable wake_packet.json"}
    except (OSError, ValueError, UnicodeError, RecursionError): return {"trigger": "invalid_wake_packet", "reason": "unreadable wake_packet.json"}
def _hash_evidence_file(root: Path, rel_path: str, field_path: str, *, max_bytes: int = supervisor_authority.MAX_EVIDENCE_FILE_BYTES, read_body: bool = False) -> tuple[bytes | None, supervisor_authority.EvidenceRef, int]:
    sa = supervisor_authority; clean = sa.validate_rel_posix(rel_path, field_path); target = root.joinpath(*clean.split("/"))
    if target.is_symlink() or not target.is_file() or root.resolve() not in target.resolve().parents or target.stat().st_size > max_bytes: raise sa.AuthorityError(sa.FIELD_RANGE, field_path, f"external evidence missing, unsafe or oversized: {clean}", "input_error")
    h, chunks, total = hashlib.sha256(), ([] if read_body else None), 0
    with target.open("rb") as fh:
        while chunk := fh.read(65536):
            if (total := total + len(chunk)) > max_bytes: raise sa.AuthorityError(sa.FIELD_RANGE, field_path, f"external evidence exceeds {max_bytes} bytes: {clean}", "input_error")
            h.update(chunk); (chunks.append(chunk) if chunks is not None else None)
    return (b"".join(chunks) if chunks is not None else None), sa.EvidenceRef(clean, h.hexdigest()), total
def _check_bundle_bounds(root: Path, bundle_rel: str, report: Mapping[str, Any] | None = None) -> bool:
    sa = supervisor_authority; clean = sa.validate_rel_posix(bundle_rel, "/review/bundle"); target = root.joinpath(*clean.split("/"))
    if target.is_symlink() or not target.is_file() or root.resolve() not in target.resolve().parents: return False
    if target.stat().st_size > sa.MAX_REVIEW_REPORT_BYTES: raise sa.AuthorityError(sa.FIELD_RANGE, "/review/bundle", f"code bundle exceeds {sa.MAX_REVIEW_REPORT_BYTES} bytes", "input_error")
    try: data = json.loads((_hash_evidence_file(root, clean, "/review/bundle", max_bytes=sa.MAX_REVIEW_REPORT_BYTES, read_body=True)[0] or b"").decode("utf-8"))
    except (UnicodeError, ValueError): return False
    if not isinstance(data, dict) or not isinstance(files := data.get("files"), list): return False
    changed = data.get("changed") if isinstance(data.get("changed"), list) else []; diff_p = (data.get("code_facts") or {}).get("diff_path") if isinstance(data.get("code_facts"), Mapping) else None; all_paths = {fp for item in files if isinstance(item, Mapping) and isinstance(fp := item.get("path"), str)} | {p for p in changed if isinstance(p, str)} | ({diff_p} if isinstance(diff_p, str) else set()); (None if len(files) <= sa.MAX_EVIDENCE_ITEMS and len(all_paths) <= sa.MAX_EVIDENCE_ITEMS else (_ for _ in ()).throw(sa.AuthorityError(sa.FIELD_RANGE, "/review/bundle/files", f"code bundle materials exceed MAX_EVIDENCE_ITEMS ({sa.MAX_EVIDENCE_ITEMS})", "input_error")))
    [_hash_evidence_file(root, fp, f"/review/bundle/files/{i}", max_bytes=sa.MAX_EVIDENCE_FILE_BYTES) for i, fp in enumerate(sorted(all_paths))]; (_hash_evidence_file(root, lp, "/review/lens_answer", max_bytes=sa.MAX_EVIDENCE_FILE_BYTES) if isinstance(report, Mapping) and isinstance(la := (report.get("input") or {}).get("lens_answer"), Mapping) and isinstance(lp := la.get("path"), str) else None); return True
def _adj_name(idem: str) -> str: return f"adj-{hashlib.sha256(idem.encode('utf-8')).hexdigest()}.json"
def _read_journal(root: Path, idem: str) -> dict[str, Any] | None:
    try:
        with supervisor_loop._pin_dir(root, create=False) as pinned: (None if pinned is None or not os.path.lexists(pinned[0] / "adjudication-journal.json") else (_ for _ in ()).throw(supervisor_authority.AuthorityError(supervisor_authority.FIELD_RANGE, "/journal", "legacy adjudication-journal.json must be migrated before per-key adjudication writes", "conflict")))
        return None if (raw := supervisor_loop._read_safe_bytes(root, ("run", "supervisor", _adj_name(idem)), "/journal", limit=supervisor_authority.MAX_REVIEW_REPORT_BYTES)) is None else (data if isinstance(data := json.loads(raw[0].decode("utf-8")), dict) else (_ for _ in ()).throw(ValueError("expected JSON object")))
    except supervisor_authority.AuthorityError: raise
    except (supervisor_loop.SupervisorLoopError, UnicodeError, ValueError) as exc: raise supervisor_authority.AuthorityError(supervisor_authority.FIELD_RANGE, "/journal", f"adjudication journal unreadable: {exc}", "input_error") from exc
def _write_journal(root: Path, idem: str, entry: Mapping[str, Any]) -> None:
    if len(raw := canonical_bytes(entry) + b"\n") > supervisor_authority.MAX_REVIEW_REPORT_BYTES: raise supervisor_authority.AuthorityError(supervisor_authority.FIELD_RANGE, "/journal", "adjudication journal entry exceeds MAX_REVIEW_REPORT_BYTES", "input_error")
    with supervisor_loop._pin_dir(root, create=True) as pinned: assert pinned is not None; supervisor_loop._write_atomic_pinned(pinned, _adj_name(idem), raw, "/journal")
def _pending_wake(root: Path, target: str, packet: Mapping[str, Any] | None = None, *, block_id: tuple[int, str | None] | None = None, clear: bool = False) -> dict[str, Any] | None:
    name = f"pending-wake-{hashlib.sha256(target.encode('utf-8')).hexdigest()}.json"
    if clear or packet is not None:
        raw = b"" if clear else canonical_bytes({"block_id": [block_id[0], block_id[1]], "packet": dict(packet)} if block_id is not None else dict(packet)) + b"\n"; (None if clear or len(raw) <= 65536 else (_ for _ in ()).throw(supervisor_budget.BudgetError(supervisor_budget.RANGE_ERROR, "/pending_wake", "pending wake exceeds 65536 bytes", "input_error")))  # type: ignore[arg-type]
        with supervisor_loop._pin_dir(root, create=not clear) as pinned: ((p.unlink(missing_ok=True) if pinned is not None and os.path.lexists(p := pinned[0] / name) and not p.is_symlink() else None) if clear else supervisor_loop._write_atomic_pinned(pinned, name, raw, "/pending_wake"))  # type: ignore[arg-type]
        return None if clear else dict(packet)  # type: ignore[arg-type]
    try: return (data["packet"] if isinstance(data.get("packet"), dict) and (block_id is None or data.get("block_id") == [block_id[0], block_id[1]]) else (data if block_id is None and "packet" not in data else None)) if (raw := supervisor_loop._read_safe_bytes(root, ("run", "supervisor", name), "/pending_wake", limit=65536)) is not None and isinstance(data := json.loads(raw[0].decode("utf-8")), dict) else None
    except (supervisor_loop.SupervisorLoopError, UnicodeError, ValueError) as exc: raise supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, "/pending_wake", f"pending wake unreadable: {exc}", "conflict") from exc
def _match_planned(ev: Mapping[str, Any], pl: Mapping[str, Any]) -> bool: return ev.get("type") == pl.get("event_type") and (ev.get("actor") or {}).get("role") == pl.get("actor_role") and ev.get("object") == pl.get("object") and ev.get("payload") == pl.get("payload") and ev.get("at") == pl.get("at")
class _QueueRuntime:
    def __init__(self, root: Path) -> None: self.root, self.queue, self.store, self._at, self.events, self.head_seq, self.closed, self.registered, self.active, self.registry, self.blocks = root, queue_model.SupervisorQueue(root, now_fn=clock.utc_now), ledger_store.Ledger(root), None, [], 0, {}, {}, None, None, {}
    def facts(self, at: datetime | None = None) -> queue_model.DrawingFacts: raw = self.store.verified_events() if (self.root / "ledger").exists() and not ledger_store.empty_skeleton(self.root) else []; self.head_seq, self.events = (int(raw[-1]["seq"]) if raw else 0), supervisor_adhoc._events_up_to(raw, self._at if at is None else at); snap = queue_model.drawing_facts(self.events); self.closed, self.registered, self.active = snap.closed, snap.registered, snap.active; return snap
    def registrations(self) -> dict[tuple[str, int], queue_model.DrawingPin]: self.registry = ({(r["drawing_id"], r["revision"]): queue_model.DrawingPin(r["drawing_id"], r["revision"], r["drawing_hash"]) for r in drawing_registry.load_registry(self.root)} if self.registry is None else self.registry); return self.registry
    def select(self, drawing_id: str, *, repair: bool) -> queue_model.DrawingPin:
        if not queue_model.DRAWING_ID.fullmatch(drawing_id) or (pin := max((p for p in self.registrations().values() if p.drawing_id == drawing_id), key=lambda p: p.revision, default=None)) is None: raise queue_model.QueueError(queue_model.CYCLE, f"{drawing_id!r} is not a registered drawing", "business_reject")
        return pin if not repair or ((tasks := self.block(pin)["tasks"]) and all(t["kind"] in drawing_schema.REPAIR_TASK_KINDS for t in tasks)) else (_ for _ in ()).throw(queue_model.QueueError(queue_model.INVALID, "--repair requires an independent repair drawing", "business_reject"))
    def block(self, pin: queue_model.DrawingPin) -> dict:
        if pin not in self.blocks:
            key = pin.drawing_id, pin.revision; (None if queue_model.DRAWING_ID.fullmatch(pin.drawing_id) and not any(row is None or row.drawing_hash != pin.drawing_hash for row in (self.registrations().get(key), self.registered.get(key))) else (_ for _ in ()).throw(queue_model.QueueError(queue_model.CYCLE, f"{pin.drawing_id} rev{pin.revision} is not registered", "business_reject")))
            self.blocks[pin] = block if (block := drawing_registry._registered_text_block(self.root, pin.drawing_id, pin.revision, pin.drawing_hash)) is not None and isinstance(block.get("tasks"), list) else (_ for _ in ()).throw(queue_model.QueueError(queue_model.INVALID, f"registered drawing source is unavailable for {pin.drawing_id}"))
        return self.blocks[pin]
    def dependencies(self, pin: queue_model.DrawingPin) -> frozenset[str]: return queue_model.dependencies(self.block(pin), pin.drawing_id)
    def activate(self, pin: queue_model.DrawingPin, at: datetime) -> None: activation.activate(self.root, pin.drawing_id, pin.revision, actor=_SUPERVISOR, at=at.isoformat(), ledger=self.store)
    def exhausted(self) -> queue_model.TickDecision:
        try: return queue_model.exhaustion(plan_inputs.read_milestone_json(self.root), self.events, self.closed, self.block)
        except FileNotFoundError: return queue_model.TickDecision("standby")
    def tick(self, *, expected: queue_model.DrawingPin | None = None) -> queue_model.TickDecision: self.registry, self.blocks = None, {}; return self.queue.tick(lambda: self.facts(self._at), self.dependencies, self.activate, self.exhausted, expected=expected)
    def design_confirmation(self, at: datetime) -> dict | None:
        if (snapshot := self.facts(at)).active or snapshot.closed or not any(event["type"] == "prd.registered" for event in self.events): return None
        facts = next_route.collect_facts(self.root, events=self.events); stage = next_model.select_stage(facts); state = self.queue.read() if stage in ("drawing", "dispatch", "close") else queue_model.QueueState()
        if (target := queue_model.confirmation_target(stage, facts, state, milestones.next_rev(self.events))) is None: return None
        stage, identity = target; pending = state.pending[0] if state.pending else None
        if (grant := queue_model.stage_grant(stage, identity, self.events, at)) is None: return {"stage": stage, "blocker": "BLOCK_CONFIRM_REQUIRED"}
        blocked = {"stage": stage, "grant_seq": grant["seq"], "blocker": "BLOCK_CONFIRM_REQUIRED"}
        if stage == "arch":
            with self.store.locked():
                if queue_model.stage_grant(stage, identity, supervisor_adhoc._events_up_to(self.store.verified_events(), at), at) != grant or not arch_schema.ID.fullmatch(identity["id"]): return blocked
                source = self.root / "arch" / f"{identity['id']}.md"; raw = source.read_bytes(); text = raw.decode("utf-8"); block, findings = arch_schema.parse(text)
                if not block or findings or (block.get("arch_id"), block.get("revision")) != (identity["id"], identity["revision"]): return {**blocked, "findings": findings}
                signed = queue_model.signed_arch(text, block, grant, at); validated, findings = arch_register.load_text(signed, self.root, path=source, review_snapshot=raw)
                if validated is None or is_blocking(findings) or not (report := arch_register._commit_registration(self.root, validated, signed, arch_register._split_findings(findings), self.store))["ok"]: return {**blocked, "findings": findings if validated is None or is_blocking(findings) else report["findings"]}
        elif stage == "milestones":
            if not (self.root / "docs/MILESTONES.draft.md").is_file(): return blocked
            with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
                if milestones.main(["confirm", "--root", str(self.root), "--now", at.isoformat(), "--json"]): return {**blocked, "detail": output.getvalue() or errors.getvalue()}
        else:
            if not all(facts["pins"].values()): return blocked
            if pending is None and facts["drawing"] is None and is_blocking(findings := self.register_candidate(identity, grant, at)): return {**blocked, "findings": findings}
            if pending is None and facts["drawing"] is None: self.facts(at)
            if (pin := pending or self.registered.get((identity["id"], identity["revision"]))) is None or (reg := next_route._read_drawing(self.root, asdict(pin)))["drift"] or reg["milestone"] != facts["milestone"] or not next_route._drawing_pin_ok(reg, facts["prd"], facts["arch"]): return blocked
            (self.tick(expected=pending) if pending is not None else (queue_model.check_order((pin,), self.closed, self.dependencies), self.activate(pin, at)))
        self.facts(at); return {"stage": next_model.select_stage(next_route.collect_facts(self.root, events=self.events)), "from_stage": stage, "grant_seq": grant["seq"]}
    def register_candidate(self, identity: dict, grant: dict, at: datetime) -> list[dict[str, str]]:
        owner, revision = identity["id"], identity["revision"]; (None if queue_model.DRAWING_ID.fullmatch(owner) else (_ for _ in ()).throw(queue_model.QueueError(queue_model.INVALID, "invalid candidate drawing ID")))
        text = (self.root / "drawings" / f"{owner}.md").read_text(encoding="utf-8"); block, findings = queue_model.candidate_block(text, owner, revision)
        if block is None or is_blocking(findings := drawing_arch_pin._review_findings(block, self.root, owner, revision, now=at.isoformat())): return findings
        with TemporaryDirectory(dir=self.queue.path.parent) as temp: signed = Path(temp) / f"{owner}.md"; signed.write_text(queue_model.signed_drawing(text, block, grant, at), encoding="utf-8"); return drawing.check_file(signed, root=self.root, now=at.isoformat())
class _BriefHook:
    def __init__(self, root: Path) -> None: self.writer, self.seen_trips, self.recorded_trips, self.last_block, self.emitted = supervisor_brief.BriefWriter(root), None, set(), None, set()
    def _block_code(self, data: dict, events: list[dict]) -> str | None:
        if (hit := next((v for v in (data.get("blocker"), data.get("trigger"), data.get("blocked_code")) if isinstance(v, str) and v.startswith("BLOCK_")), None)) is not None or not events: return hit
        pay = events[-1].get("payload") or {}; return str(pay.get("code") or "BLOCK_TASK") if events[-1]["type"] == "task.blocked" else next((v for v in (pay.get("blocked_code"), (pay.get("excerpt") or {}).get("suggested_action")) if isinstance(v, str) and v.startswith("BLOCK_")), None)
    def seed(self, duty: supervisor_budget.DutyBreakerState) -> None: self.seen_trips = (duty.breaker_trips - 1 if duty.status == "draining_to_pause" else duty.breaker_trips) if self.seen_trips is None else self.seen_trips
    def after_tick(self, runtime: _QueueRuntime, wake: supervisor_wake.WakeService, loop: supervisor_loop.SupervisorLoop, data: dict, at: datetime) -> None:
        runtime.facts(at); snap = wake.budget.read(); duty = snap.duty; self.seed(duty); assert self.seen_trips is not None; in_flight = wake.active is not None or (snap.active is not None and snap.active.is_active) or bool(supervisor_reconcile.fold_dispatch_states(runtime.events).in_flight)
        if duty.breaker_trips > self.seen_trips or (data.get("trigger") == "duty_breaker" and duty.breaker_trips not in self.recorded_trips): self.seen_trips = duty.breaker_trips; self.recorded_trips.add(duty.breaker_trips); mode = (duty.last_brief or {}).get("mode", duty.on_breaker); self.writer.register_intent("breaker", status=f"熔断暂停（on_breaker=pause，dispatch {duty.dispatches}/{duty.max_duty_dispatches}）" if mode == "pause" else f"熔断留痕自动续跑（on_breaker=continue，累计触发 #{duty.breaker_trips}）", next_step="A：核对简报与账本后重启 supervisor run 续跑；B：调整 agents.json 的 max_duty_dispatches/on_breaker 后再启" if mode == "pause" else "已按 on_breaker=continue 自动重置计数续跑；如需暂停请改为 on_breaker=pause", now=at)
        if (bcode := self._block_code(data, runtime.events)) is not None and (sig := (bcode, runtime.events[-1]["seq"] if runtime.events else 0)) != self.last_block: self.last_block = sig; self.writer.register_intent("blocked", status=f"阻塞停机（{bcode}）", next_step="A：按阻塞码补齐确认或修复后重启 supervisor run；B：核对 run/supervisor/wake_packet.json 人工裁决", now=at)
        if (data.get("trigger") == "stage=close" or data.get("stage") == "close" or data.get("action") == "close") and "stage_close" not in self.emitted: self.emitted.add("stage_close"); self.writer.register_intent("stage_close", status="里程碑收口（stage=close）", next_step="A：核对 L4 清债台账与全部 AC 证据后执行里程碑收口；B：若有未清 P2 债先补修复图或登记豁免", now=at)
        elif data.get("action") == "standby" and "queue_empty" not in self.emitted: self.emitted.add("queue_empty"); self.writer.register_intent("queue_empty", status="队列跑空停机待命（standby）", next_step="A：执行 codist.supervisor queue add <DRW-ID> 入队下一张已注册图纸后重启；B：确认阶段目标已完备则进入收口", now=at)
        if in_flight or not self.writer.has_pending: return
        try: pending = tuple(item.drawing_id for item in runtime.queue.read().pending)
        except queue_model.QueueError: pending = ()
        try: [loop.ops_log.append("info", "supervisor.brief.written", at=at, data={"after_wake": bool(data.get("wake_packet")), "lines": rec.line_count, "path": rec.path, "sha256": rec.sha256, "trigger": rec.trigger}) for rec in self.writer.flush_after_inflight(in_flight=False, events=runtime.events, pending_drawings=pending, active_drawing=runtime.active.drawing_id if runtime.active else None, now=at)]
        except supervisor_brief.BriefError as exc: loop.ops_log.append("error", "supervisor.brief.rejected", at=at, data={"code": exc.code, "kind": exc.kind, "path": exc.path}); loop.request_stop()
def _read_bounded_abs(rp: Path, limit: int) -> bytes:
    if rp.is_symlink() or not rp.is_file() or rp.stat().st_size > limit: raise supervisor_authority.AuthorityError(supervisor_authority.FIELD_RANGE, "/request-file", "request file missing, unsafe or oversized", "input_error")
    with rp.open("rb") as fh: return raw if len(raw := fh.read(limit + 1)) <= limit else (_ for _ in ()).throw(supervisor_authority.AuthorityError(supervisor_authority.FIELD_RANGE, "/request-file", "request file missing, unsafe or oversized", "input_error"))
class SupervisorPreviewCli:
    def __init__(self, *, now_fn: Callable[[], datetime] | None = None) -> None: self.now_fn = now_fn
    def run(self, args: argparse.Namespace) -> int:
        try:
            if not isinstance(args.drawing, str) or not args.drawing.strip(): raise supervisor_preview.PreviewError("E_FIELD_OUT_OF_RANGE", "/drawing", "--drawing is required")
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _): preview = supervisor_preview.PreviewService(root).preview_drawing(args.drawing, now=self.now_fn() if self.now_fn is not None else clock.utc_now()); print(json.dumps(preview.document(), ensure_ascii=False, sort_keys=True) if args.json else supervisor_preview.render_preview_text(preview)); return 0
        except (supervisor_preview.PreviewError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc: print(exc, file=sys.stderr); return 3 if getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
class SupervisorDryRunCli:
    def __init__(self, *, now_fn: Callable[[], datetime] | None = None) -> None: self.now_fn = now_fn
    def run(self, args: argparse.Namespace) -> int:
        try:
            ticks = 1 if args.ticks is None else _parse_positive_int(args.ticks, "/ticks"); assert ticks is not None; at = self.now_fn() if self.now_fn is not None else clock.utc_now()
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _): events = supervisor_adhoc._events_up_to(ledger_store.Ledger(root).verified_events(), at) if (root / "ledger").exists() and not ledger_store.empty_skeleton(root) else []; report = supervisor_judge.plan_dry_run_ticks(events, ticks=ticks, now=at, facts=next_route.collect_facts(root, events=events) if events else {}, pending_drawings=tuple(i.drawing_id for i in queue_model.SupervisorQueue(root, now_fn=lambda: at).read().pending) if (root / queue_model.QUEUE_PATH).exists() else ()); print(json.dumps(report.to_dict(), ensure_ascii=False, sort_keys=True) if args.json else supervisor_judge.render_dry_run_text(report)); return 0
        except (supervisor_judge.JudgeError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError, queue_model.QueueError, OSError) as exc: print(exc, file=sys.stderr); return 3 if isinstance(exc, OSError) or getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
    def adjudicate_cli(self, args: argparse.Namespace) -> int:
        try:
            sa = supervisor_authority; (None if isinstance(args.request_file, str) and args.request_file.strip() else (_ for _ in ()).throw(sa.AuthorityError(sa.FIELD_RANGE, "/request-file", "--request-file is required", "input_error")))
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                rp = Path(args.request_file); raw_bytes = _read_bounded_abs(rp, sa.MAX_REVIEW_REPORT_BYTES) if rp.is_absolute() else _hash_evidence_file(root, args.request_file, "/request-file", max_bytes=sa.MAX_REVIEW_REPORT_BYTES, read_body=True)[0]; (None if raw_bytes is not None else (_ for _ in ()).throw(sa.AuthorityError(sa.FIELD_RANGE, "/request-file", "request file missing, unsafe or oversized", "input_error")))
                req, opts = sa.request_from_mapping(json.loads(raw_bytes.decode("utf-8"))); res = self.record_adjudication(root, req, now=None, evidence_paths=opts["evidence_paths"], verdict=opts["verdict"], proposal_id=opts["proposal_id"], proposal_decision=opts["proposal_decision"], capability_ref=opts["capability_ref"], idempotency_key=args.idempotency_key or opts["idempotency_key"])
            print(json.dumps(res, ensure_ascii=False, sort_keys=True) if args.json else f"{'ok' if res['ok'] else 'denied'}: action={res['record']['action']} error_code={res['error_code']}"); return 0 if res["ok"] else 2
        except (supervisor_authority.AuthorityError, supervisor_budget.BudgetError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError, UnicodeError, ValueError, OSError) as exc:
            err_doc = exc.to_dict() if hasattr(exc, "to_dict") else ({"code": exc.code, "fix": getattr(exc, "fix", ""), "kind": getattr(exc, "kind", "input_error"), "message": getattr(exc, "detail", str(exc)), "ok": False, "path": getattr(exc, "path", "/")} if hasattr(exc, "code") else (supervisor_authority.AuthorityError(supervisor_authority.FIELD_RANGE, "/request-file", f"invalid request JSON: {exc}", "input_error").to_dict() if isinstance(exc, (UnicodeError, ValueError)) else {"code": "E_INTERNAL", "fix": "", "kind": "system_error", "message": str(exc), "ok": False, "path": "/"}))
            print(json.dumps(err_doc, ensure_ascii=False, sort_keys=True) if args.json else exc, file=sys.stderr); return 3 if isinstance(exc, OSError) or getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
    def _load_verified_review(self, root: Path, eff_req: supervisor_authority.AuthorityRequest, orig_req: supervisor_authority.AuthorityRequest, ev_refs: list[supervisor_authority.EvidenceRef]) -> supervisor_authority.AuthorityRequest:
        sa, loaded, parsed_ok = supervisor_authority, None, None
        if eff_req.action == sa.ACTION_ADJUDICATE_FINDING and sa.is_review_report_path(eff_req.review_report_path):
            raw_rep, rep_ref, _ = _hash_evidence_file(root, str(eff_req.review_report_path), "/request/review_report_path", max_bytes=sa.MAX_REVIEW_REPORT_BYTES, read_body=True)
            try: parsed = json.loads((raw_rep or b"").decode("utf-8"))
            except (UnicodeError, ValueError) as exc: raise sa.AuthorityError(sa.FIELD_RANGE, "/request/review_report_path", f"invalid review report JSON: {exc}", "input_error") from exc
            if not isinstance(parsed, dict) or (orig_req.review_report is not None and not sa.reports_canonical_equal(parsed, orig_req.review_report)): raise sa.AuthorityError(sa.FIELD_RANGE, "/request/review_report_path", "review report must be JSON object matching disk bytes", "input_error")
            ev_refs.append(rep_ref); return replace(eff_req, review_report=parsed)
        if eff_req.action != sa.ACTION_ACCEPT_REVIEW: return eff_req
        if sa.is_review_report_path(eff_req.review_report_path):
            with suppress(sa.AuthorityError, OSError, UnicodeError, ValueError):
                raw_rep, rep_ref, _ = _hash_evidence_file(root, str(eff_req.review_report_path), "/request/review_report_path", max_bytes=sa.MAX_REVIEW_REPORT_BYTES, read_body=True)
                if raw_rep is not None and isinstance(parsed := json.loads(raw_rep.decode("utf-8")), dict) and (orig_req.review_report is None or sa.reports_canonical_equal(parsed, orig_req.review_report)) and parsed.get("schema") == review_schema.SCHEMA and not review_schema.validate_report(parsed)[0] and not review_schema.check_release_basis(parsed): parsed_ok = (parsed, rep_ref)
            if parsed_ok is not None:
                parsed, rep_ref = parsed_ok; art = parsed["input"]["artifact"]; ap = art["path"]; bounded = _check_bundle_bounds(root, ap, parsed) if ap.endswith("code-bundle.json") else True
                with suppress(code_bundle.BundleError, submit.SubmitError, sa.AuthorityError, KeyError, TypeError, OSError, UnicodeError, ValueError):
                    _, resolved_tid = sa._resolve_task_scope(eff_req.target.strip(), sa._opt_line(eff_req.drawing_id, "/request/drawing_id"), sa._opt_line(eff_req.task_id, "/request/task_id"))
                    if bounded and (parsed.get("type") == "code" or art.get("kind") == "code" or ap.endswith("code-bundle.json")):
                        if resolved_tid is not None and (acc := submit.accept_code(root, {"worker_type": "code", "artifact_kind": "code", "stage": "build", "dispatch_id": parsed["rubric"]["lenses"]["dispatch_id"], "status": "reviewing", "artifact": {"path": ap, "sha256": art["sha256"]}, "report_path": eff_req.review_report_path, "receipt": sa._thaw(eff_req.review_receipt) if isinstance(eff_req.review_receipt, Mapping) else None}, actor={"role": "supervisor", "id": eff_req.actor_id})).get("status") == "accepted" and acc.get("report_sha256") == rep_ref.sha256: loaded = parsed; ev_refs.append(rep_ref)
                    elif bounded and str(art.get("id") or "").strip() == eff_req.target.strip() and (af := _hash_evidence_file(root, ap, "/review/artifact"))[1].sha256 == art.get("sha256") and af[2] == art.get("bytes_len"): loaded = parsed; ev_refs.append(rep_ref)
        return replace(eff_req, review_report=loaded)
    def record_adjudication(self, root: str | Path, request: supervisor_authority.AuthorityRequest, *, now: datetime | None = None, evidence_paths: Sequence[str] = (), evidence: Sequence[supervisor_authority.EvidenceRef] = (), policy: supervisor_authority.AuthorityPolicy | None = None, verdict: str | None = None, proposal_id: str | None = None, proposal_decision: str | None = None, capability_ref: str | None = None, idempotency_key: str | None = None, env: Mapping[str, str] | None = None, ops_max_bytes: int = supervisor_loop.DEFAULT_OPS_MAX_BYTES) -> dict[str, Any]:
        at, sa = (now if now is not None else (self.now_fn() if self.now_fn is not None else clock.utc_now())), supervisor_authority
        with supervisor_loop.pin_project_root("current", Path(root)) as (pinned_root, _):
            store, ops_log = ledger_store.Ledger(pinned_root), supervisor_loop.OpsLog(pinned_root, max_bytes=ops_max_bytes); guard, caller = SupervisorLeaseGuard(pinned_root, now_fn=lambda: at, ledger=store), supervisor_lease.caller_from_env(env); lease = guard.authorize("adjudicate", caller, now=at, obj={"kind": "system", "id": "supervisor"})
            if len(evidence_paths) + len(evidence) > sa.MAX_EVIDENCE_ITEMS: raise sa.AuthorityError(sa.FIELD_RANGE, "/evidence", "evidence count exceeds MAX_EVIDENCE_ITEMS", "input_error")
            ev_refs = [_hash_evidence_file(pinned_root, p, f"/evidence_paths/{i}")[1] for i, p in enumerate(evidence_paths)] + [d if (d := _hash_evidence_file(pinned_root, item.path, f"/evidence/{idx}")[1]).sha256 == item.sha256 else (_ for _ in ()).throw(sa.AuthorityError(sa.FIELD_RANGE, f"/evidence/{idx}/sha256", f"evidence sha256 mismatch for {item.path}", "input_error")) for idx, item in enumerate(evidence)]
            eff_req = self._load_verified_review(pinned_root, replace(request, actor_role="supervisor", actor_id=f"supervisor:{lease.session_id}"), request, ev_refs); valid_ev = sa._validate_evidence_refs(ev_refs); req_fp = sa.adjudication_request_fingerprint(eff_req, valid_ev, verdict=verdict, proposal_id=proposal_id, proposal_decision=proposal_decision, capability_ref=capability_ref); idem = sa._non_empty_line(idempotency_key, "/idempotency_key") if idempotency_key is not None else req_fp
            with store.locked(), guard.store._runtime_locked():
                _verify_commit_lease(guard, store, caller, lease, at, "adjudicate"); scanned = store._scan() if store.dir.exists() and not ledger_store.empty_skeleton(pinned_root) else []; (store._verify_scanned(scanned) if scanned else None); events, by_seq, ent = [e for _, recs in scanned for e in recs], {int(e["seq"]): e for _, recs in scanned for e in recs}, _read_journal(pinned_root, idem)
                if isinstance(ent, dict):
                    if ent.get("request_fingerprint") != req_fp: raise sa.AuthorityError(sa.FIELD_RANGE, "/idempotency_key", "idempotency_key conflict: request differs from recorded adjudication", "conflict")
                    head_seq = int(events[-1]["seq"]) if events else 0; rb, pld, od, rec_at = sa.verify_journal_entry(ent, events=events, head_seq=head_seq, idempotency_key=idem); oe, c_seqs = ent.get("ops_entry"), ent.get("committed_seqs")
                    if ent.get("state") == "committed":
                        if not isinstance(c_seqs, list) or len(c_seqs) != len(pld) or not isinstance(oe, Mapping) or oe.get("at") != supervisor_loop._format_iso(rec_at) or oe.get("level") != ent["ops_level"] or oe.get("event") != ent["ops_event"] or oe.get("data") != {**od, "committed_seqs": c_seqs, "idempotency_key": idem} or any(type(s) is not int or s not in by_seq or not _match_planned(by_seq[s], pl) for s, pl in zip(c_seqs, pld)): raise sa.AuthorityError(sa.FIELD_RANGE, "/journal", "committed adjudication journal diverges from verified ledger", "conflict")
                        return {**rb, "committed_events": [by_seq[s] for s in c_seqs], "ops_entry": oe, "replayed": True}
                    if ent.get("state") != "pending": raise sa.AuthorityError(sa.FIELD_RANGE, "/journal", "pending adjudication journal invalid state", "conflict")
                    tail, plan_hits, pos, next_seq, ops_logs = [e for e in events if int(e["seq"]) > ent["base_seq"]], [], 0, head_seq, supervisor_loop.read_ops_logs(pinned_root)
                    for pl in pld: hit = next(((i, ev) for i in range(pos, len(tail)) if _match_planned(ev := tail[i], pl)), None); pos, next_seq = (hit[0] + 1, next_seq) if hit is not None else (len(tail), next_seq + 1); plan_hits.append((pl, hit[1] if hit is not None else None, int(hit[1]["seq"]) if hit is not None else next_seq))
                    pred_seqs = [s for _, _, s in plan_hits]; existing_ops = next((e for e in reversed(ops_logs) if isinstance(d := e.get("data"), Mapping) and d.get("idempotency_key") == idem and d.get("committed_seqs") == pred_seqs and not e.get("truncated")), None) if all(ev is not None for _, ev, _ in plan_hits) else None; pred_ops = existing_ops or {"at": supervisor_loop._format_iso(rec_at), "data": {**od, "committed_seqs": pred_seqs, "idempotency_key": idem}, "event": ent["ops_event"], "level": ent["ops_level"]}
                    if (existing_ops is None and len(canonical_bytes(pred_ops)) + 1 > ops_log.max_bytes) or len(canonical_bytes({**ent, "state": "committed", "committed_seqs": pred_seqs, "ops_entry": pred_ops})) + 1 > sa.MAX_REVIEW_REPORT_BYTES: raise sa.AuthorityError(sa.FIELD_RANGE, "/ops" if existing_ops is None and len(canonical_bytes(pred_ops)) + 1 > ops_log.max_bytes else "/journal", "recovered adjudication ops or journal entry exceeds size limit", "input_error")
                    committed = [ev if ev is not None else store.append(pl["event_type"], {"role": pl["actor_role"], "id": sa.ROLE_ACTORS.get(pl["actor_role"], eff_req.actor_id)}, pl["object"], pl["payload"], at=pl["at"], locked=True) for pl, ev, _ in plan_hits]; c_seqs = [int(e["seq"]) for e in committed]; ops_entry = existing_ops or ops_log.append(ent["ops_level"], ent["ops_event"], at=rec_at, data={**od, "committed_seqs": c_seqs, "idempotency_key": idem})
                    if ops_entry.get("truncated"): raise sa.AuthorityError(sa.FIELD_RANGE, "/ops", "ops entry truncated", "input_error")
                    if not rb["allowed"] and isinstance(bc := rb.get("blocked_code"), str) and _write_wake_safe(pinned_root, ent["wake_packet"] if isinstance(ent.get("wake_packet"), Mapping) else supervisor_converge._build_block_wake(rb["decision"]["target"], bc, rb["decision"]["reason"], (), (), rb["decision"]["at"]), raise_on_busy=True) is None: raise supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, supervisor_budget._WAKE_LOGICAL, "unrelated wake_packet.json already exists", "conflict")
                    _write_journal(pinned_root, idem, {**ent, "state": "committed", "committed_seqs": c_seqs, "ops_entry": ops_entry}); return {**rb, "committed_events": committed, "ops_entry": ops_entry, "replayed": True}
                visible_seg = next((seg for seg, recs in reversed(scanned) for ev in reversed(recs) if (em := sa._parse_iso_aware(ev.get("at"))) is not None and em <= at), "current.jsonl"); record, gate_dec = supervisor_converge.ConvergenceAuthorityGate(policy=policy).evaluate_authority(eff_req, events=events, now=at, evidence=valid_ev, ledger_segment=visible_seg, verdict=verdict, proposal_id=proposal_id, proposal_decision=proposal_decision, capability_ref=capability_ref, idempotency_key=idem); base_seq = int(events[-1]["seq"]) if events else 0
                sim_seqs = [max(base_seq + len(record.ledger_events), 10**18 - 1)] * len(record.ledger_events); sim_ops = {"at": supervisor_loop._format_iso(at), "data": record.ops_payload(sim_seqs, idempotency_key=idem), "event": record.ops_event, "level": record.ops_level}; pending = {"at": at.isoformat(), "base_seq": base_seq, "ops_data": record.ops_data, "ops_event": record.ops_event, "ops_level": record.ops_level, "planned": [ev.to_dict() for ev in record.ledger_events], "request_fingerprint": req_fp, "result_base": record.cli_result([], {}), "state": "pending"} | ({"wake_packet": gate_dec.wake_packet} if gate_dec.stop_required and gate_dec.wake_packet is not None else {})
                if len(canonical_bytes(sim_ops)) + 1 > ops_log.max_bytes or len(canonical_bytes({**pending, "committed_seqs": sim_seqs, "ops_entry": sim_ops, "state": "committed"})) + 1 > sa.MAX_REVIEW_REPORT_BYTES: raise sa.AuthorityError(sa.FIELD_RANGE, "/ops" if len(canonical_bytes(sim_ops)) + 1 > ops_log.max_bytes else "/journal", "adjudication ops or journal entry exceeds size limit", "input_error")
                _write_journal(pinned_root, idem, pending); committed = [store.append(ev.event_type, {"role": ev.actor_role, "id": sa.ROLE_ACTORS.get(ev.actor_role, eff_req.actor_id)}, ev.obj, ev.payload, at=ev.at, locked=True) for ev in record.ledger_events]; c_seqs = [int(e["seq"]) for e in committed]; ops_entry = ops_log.append(record.ops_level, record.ops_event, at=at, data=record.ops_payload(c_seqs, idempotency_key=idem))
                if ops_entry.get("truncated"): raise sa.AuthorityError(sa.FIELD_RANGE, "/ops", "ops entry unexpectedly truncated", "input_error")
                if gate_dec.stop_required and gate_dec.wake_packet is not None and _write_wake_safe(pinned_root, gate_dec.wake_packet, raise_on_busy=True) is None: raise supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, supervisor_budget._WAKE_LOGICAL, "unrelated wake_packet.json already exists", "conflict")
                _write_journal(pinned_root, idem, {**pending, "committed_seqs": c_seqs, "ops_entry": ops_entry, "state": "committed"}); return record.cli_result(committed, ops_entry)
    def enforce_convergence_gate(self, root: str | Path, *, target: str, now: datetime | None = None, dispatch_id: str | None = None, envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), group_signature: str | None = None, allow_group_switch: bool = False, amend_action: str | None = None, reason: str | None = None, k: int | None = None, env: Mapping[str, str] | None = None, commit_block: bool = True, replace_wake: tuple[str, str] | None = None, ops_max_bytes: int = supervisor_loop.DEFAULT_OPS_MAX_BYTES) -> dict[str, Any]:
        at, sc = (now if now is not None else (self.now_fn() if self.now_fn is not None else clock.utc_now())), supervisor_converge
        with supervisor_loop.pin_project_root("current", Path(root)) as (pinned_root, _):
            store, ops_log = ledger_store.Ledger(pinned_root), supervisor_loop.OpsLog(pinned_root, max_bytes=ops_max_bytes); guard, caller = SupervisorLeaseGuard(pinned_root, now_fn=lambda: at, ledger=store), supervisor_lease.caller_from_env(env); lease = guard.authorize("adjudicate", caller, now=at, obj={"kind": "system", "id": "supervisor"}) if commit_block else None
            with (store.locked() if commit_block else nullcontext()), (guard.store._runtime_locked() if commit_block else nullcontext()):
                (_verify_commit_lease(guard, store, caller, lease, at, "adjudicate") if commit_block and lease is not None else None); events = store.verified_events() if store.dir.exists() and not ledger_store.empty_skeleton(pinned_root) else []; gate = sc.ConvergenceAuthorityGate(); drw, tid = sc._split_task_key(target.strip()); dec = gate.evaluate_amend(amend_action, events=events, now=at, drawing_id=drw or target, task_id=tid, reason=reason or f"amend {amend_action} for {target}", envelopes=envelopes, k=k)[1] if amend_action is not None else gate.evaluate_task(events, target=target, now=at, envelopes=envelopes, dispatch_id=dispatch_id, group_signature=group_signature, allow_group_switch=allow_group_switch, k=k)
                planned_evs = dec.planned_events if commit_block and dec.auto_blocked else (); sim_head = max((int(events[-1]["seq"]) if events else 0) + len(planned_evs), 10**18 - 1); sim_seqs = [sim_head] * len(planned_evs); (_pending_wake(pinned_root, dec.target, clear=True) if commit_block and not dec.stop_required else None)
                blk_rec = gate.block_state(events, task_key=dec.target, now=at)[0] if (commit_block and dec.stop_required and not dec.auto_blocked) else None; cur_bid = (blk_rec.blocked_seq, blk_rec.blocked_code) if blk_rec is not None else (0, dec.blocked_code); saved_wake = _pending_wake(pinned_root, dec.target, block_id=cur_bid) if (commit_block and dec.stop_required and not dec.auto_blocked) else None
                if commit_block and dec.stop_required and saved_wake is None and (len(canonical_bytes({"at": supervisor_loop._format_iso(at), "data": dec.ops_payload(sim_seqs), "event": dec.ops_event, "level": dec.ops_level})) + 1 > ops_log.max_bytes or (dec.wake_packet is not None and len(canonical_bytes({"block_id": [sim_head, dec.blocked_code], "packet": dec.wake_packet}) + b"\n") > 65536)): raise sc.ConvergenceError(sc.FIELD_RANGE, "/pending_wake" if (dec.wake_packet is not None and len(canonical_bytes({"block_id": [sim_head, dec.blocked_code], "packet": dec.wake_packet}) + b"\n") > 65536) else "/ops", "convergence ops or wake packet exceeds size limit", "input_error")
                committed = [store.append(ev.event_type, {"role": ev.actor_role, "id": supervisor_authority.ROLE_ACTORS.get(ev.actor_role, _SUPERVISOR["id"])}, ev.obj, ev.payload, at=ev.at, locked=True) for ev in planned_evs]; c_seqs, ops_entry, wake_rel = [int(e["seq"]) for e in committed], None, None
                if commit_block and dec.stop_required:
                    ops_entry, target_wake, cur_wake, eff_bid = (None if (saved_wake is not None and not committed) else ops_log.append(dec.ops_level, dec.ops_event, at=at, data=dec.ops_payload(c_seqs))), (saved_wake if saved_wake is not None else dec.wake_packet), (_read_wake_packet(pinned_root) if (saved_wake is None and not committed and dec.blocked_code is not None) else None), ((c_seqs[-1], dec.blocked_code) if c_seqs else cur_bid)
                    if isinstance(cur_wake, Mapping) and cur_wake.get("target") == dec.target and cur_wake.get("blocked_code") == dec.blocked_code: wake_rel = supervisor_wake.WAKE_PATH.as_posix(); _pending_wake(pinned_root, dec.target, clear=True)
                    elif target_wake is not None:
                        try: wake_rel = _write_wake_safe(pinned_root, target_wake, replace_wake=replace_wake, raise_on_busy=True) or (_ for _ in ()).throw(supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, supervisor_budget._WAKE_LOGICAL, "unrelated wake_packet.json already exists", "conflict"))
                        except supervisor_budget.BudgetError: _pending_wake(pinned_root, dec.target, target_wake, block_id=eff_bid); raise
                        _pending_wake(pinned_root, dec.target, clear=True)
                return dec.cli_result(committed, ops_entry, wake_path=wake_rel)
class SupervisorCli:
    def __init__(self, argv: Sequence[str] | None = None) -> None: self.argv = list(sys.argv[1:] if argv is None else argv)
    def run(self) -> int:
        if not self.argv: _parser().parse_args([]); print(USAGE, file=sys.stderr); return 2
        parser, command = _parser(), self.argv[0]
        if command in ("-h", "--help"):
            try: parser.parse_args(self.argv); return 0
            except SystemExit as exc: return int(exc.code or 0)
        if command not in COMMANDS or command not in IMPLEMENTED: print(f"E_FIELD_OUT_OF_RANGE: /command: {'unknown subcommand' if command not in COMMANDS else 'subcommand not implemented'} {command!r}", file=sys.stderr); return 2
        try: args = parser.parse_args(self.argv)
        except _ParserError as exc: print(f"E_FIELD_OUT_OF_RANGE: /args: {exc}", file=sys.stderr); return 2
        except SystemExit as exc: return int(exc.code or 0)
        if (handler := {"check-config": self._check_config, "dry-run": SupervisorDryRunCli().run, "adjudicate": SupervisorDryRunCli().adjudicate_cli, "run": self._run, "queue": self._queue, "intervene": self._intervene, "handover": self._handover, "pause": self._pause, "adhoc": self._adhoc, "preview": SupervisorPreviewCli().run, "logs": self._logs}.get(command)) is not None: return handler(args)
        try:
            root, timeout = agents_config.project_root(args.project, args.root), _parse_positive_int(args.timeout_s, "/timeout-s"); (None if not (args.root is None and args.project == "current" and not (root / supervisor_wake.WAKE_PATH.parent).is_dir()) else (_ for _ in ()).throw(ValueError("implicit wait is not implemented for an uninitialized supervisor; use --root to wait before startup")))
            print(json.dumps(packet := supervisor_wake.wait(root, timeout_s=timeout), ensure_ascii=False, sort_keys=True)); return 0 if packet else 1
        except (OSError, ValueError) as exc: print(f"{supervisor_wake.WAKE_INVALID}: {exc}", file=sys.stderr); return 2
    def _emit_err(self, exc: Any, as_json: bool) -> int: print((json.dumps(exc.to_dict(), ensure_ascii=False, sort_keys=True) if hasattr(exc, "to_dict") else (json.dumps({"ok": False, "code": exc.code, "message": exc.detail, "kind": exc.kind, "fix": exc.fix}, ensure_ascii=False, sort_keys=True) if isinstance(exc, (supervisor_lease.LeaseError, queue_model.QueueError)) else str(exc))) if as_json else exc, file=sys.stderr); return 3 if getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
    def _pause(self, args: argparse.Namespace) -> int:
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                now = clock.utc_now(); guard = SupervisorLeaseGuard(root, now_fn=lambda: now); coord = supervisor_adhoc.AdhocDrainCoordinator(root, lease_store=guard.store, now_fn=lambda: now); res = coord.pause_drain(supervisor_lease.caller_from_env(), drain=args.drain, interrupt=args.interrupt, now=now)
                if args.interrupt and res["in_flight"]:
                    reclaimed, sync_now = [did for did in res["in_flight"] if _reclaim_bound_control(root, did)], max(now, clock.utc_now()); st = coord.sync_drain(coord.dispatcher._events(sync_now), now=sync_now); res = {**res, "reclaimed": reclaimed, "status": st.status}; supervisor_loop.OpsLog(root).append("info", "supervisor.pause.recorded", at=sync_now, data={"drain_mode": res["drain_mode"], "reclaimed": reclaimed, "status": st.status})
                    if st.status != "drained": raise supervisor_adhoc.AdhocError(supervisor_adhoc.QUEUE_INVALID, "/pause/interrupt", "interrupt recorded in draining state; in-flight reclamation not yet confirmed", "conflict")
                else: supervisor_loop.OpsLog(root).append("info", "supervisor.pause.recorded", at=now, data={"drain_mode": res["drain_mode"], "status": res["status"]})
            print(json.dumps(res, ensure_ascii=False, sort_keys=True) if args.json else f"ok: status={res['status']} mode={res['drain_mode']}"); return 0
        except (supervisor_adhoc.AdhocError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(exc, file=sys.stderr); return 3
    def _adhoc(self, args: argparse.Namespace) -> int:
        if args.adhoc_action is None: print("E_FIELD_OUT_OF_RANGE: /args: bare adhoc is not implemented; specify run or confirm", file=sys.stderr); return 2
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                guard, caller = SupervisorLeaseGuard(root, now_fn=clock.utc_now), supervisor_lease.caller_from_env(); coord = supervisor_adhoc.AdhocDrainCoordinator(root, lease_store=guard.store, now_fn=clock.utc_now)
                if args.adhoc_action == "confirm": now = clock.utc_now(); res = coord.confirm(caller, token=args.token, now=now); supervisor_loop.OpsLog(root).append("info", "supervisor.adhoc.confirmed", at=now, data={"dispatch_id": res["confirmed_dispatch_id"], "status": res["status"]}); print(json.dumps(res, ensure_ascii=False, sort_keys=True) if args.json else f"ok: confirmed dispatch_id={res['confirmed_dispatch_id']}"); return 0
                out = coord.dispatch(caller, target=args.target, prompt_path=args.prompt, worker_type=args.worker_type, artifact_kind=args.artifact_kind, readonly=args.readonly, authority_task=args.authority_task); supervisor_loop.OpsLog(root).append("info", "supervisor.adhoc.completed", at=clock.utc_now(), data={"dispatch_id": out.dispatch_id, "outcome": out.outcome, "readonly": out.readonly, "target": out.target}); print(json.dumps(out.to_dict(), ensure_ascii=False, sort_keys=True) if args.json else f"ok: dispatch_id={out.dispatch_id} outcome={out.outcome}"); return 0 if out.outcome == "returned" else 1
        except (supervisor_adhoc.AdhocError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError, supervisor_adhoc.DispatchError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(exc, file=sys.stderr); return 3
    def _handover(self, args: argparse.Namespace) -> int:
        if args.check and args.takeover: return self._emit_err(supervisor_handover.HandoverError("E_FIELD_OUT_OF_RANGE", "/args", "--check and --takeover cannot be combined", "input_error"), args.json)
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                now, policy, store = clock.utc_now(), supervisor_handover.HandoverPolicy(), ledger_store.Ledger(root); guard = SupervisorLeaseGuard(root, now_fn=lambda: now, ledger=store); events = store.verified_events() if (root / "ledger").exists() and not ledger_store.empty_skeleton(root) else []; wake_pkt = _read_wake_packet(root)
                try: pending = tuple(item.drawing_id for item in queue_model.SupervisorQueue(root, now_fn=lambda: now).read().pending)
                except (queue_model.QueueError, OSError): pending = ()
                if args.takeover:
                    caller, existing = supervisor_lease.caller_from_env(), guard.store.read()
                    if caller is not None and (caller.role != "supervisor" or (caller.epoch is not None and (existing is None or caller.epoch != existing.epoch)) or (caller.lease_key is not None and (existing is None or not hmac.compare_digest(caller.lease_key, existing.lease_key)))): guard.authorize("handover.takeover", caller, now=now, obj=_HANDOVER_OBJ)
                    try: cap = policy.validate_capability_ref(args.capability_ref)
                    except supervisor_handover.HandoverError as exc: role, aid = supervisor_lease._safe_actor(caller.role if caller else None, caller.actor_id if caller else None, caller.session_id if caller else args.to_session); supervisor_lease.record_capability_denied(root, supervisor_lease.LeaseDenial(exc.code, exc.path, "supervisor.handover.takeover", role, aid, exc.detail), now=now, obj=_HANDOVER_OBJ, ledger=store); raise
                    if existing is None: guard.rotate(args.to_session or "missing", now=now, actor_role="supervisor", takeover=True)
                    assert existing is not None; plan = policy.plan_takeover(events, from_session=existing.session_id, to_session=args.to_session, reason=args.reason, current_epoch=existing.epoch, capability_ref=cap, now=now, wake_packet=wake_pkt, pending_drawings=pending); new_lease = guard.rotate(plan.to_session, expected_epoch=existing.epoch, now=now, actor_role="supervisor", takeover=True)
                else:
                    existing = guard.authorize_cli("handover", now=now, obj=_HANDOVER_OBJ)
                    if args.check:
                        if not (res := policy.check_warm(events, from_session=existing.session_id, to_session=args.to_session, reason=args.reason, current_epoch=existing.epoch, now=now, wake_packet=wake_pkt, pending_drawings=pending)).ok: raise supervisor_handover.HandoverError(res.code or "E_FIELD_MISSING", "/handover/check", f"warm check refused (missing={len(res.missing)}, dangling={len(res.dangling)})", "business_reject", missing=res.missing, dangling=res.dangling)
                        print(json.dumps(res.to_dict(), ensure_ascii=False, sort_keys=True) if args.json else f"ok: handover check passed (epoch={existing.epoch})"); return 0
                    plan = policy.plan_warm(events, from_session=existing.session_id, to_session=args.to_session, reason=args.reason, current_epoch=existing.epoch, now=now, wake_packet=wake_pkt, pending_drawings=pending); new_lease = guard.rotate(plan.to_session, expected_epoch=existing.epoch, current_lease_key=existing.lease_key, now=now, actor_role="supervisor")
                ev = store.append("supervisor.handover", supervisor_lease.VALIDATOR_ACTOR, _HANDOVER_OBJ, plan.payload, at=plan.at); supervisor_loop.OpsLog(root).append("info", "supervisor.handover.completed", at=now, data=plan.ops_data(ev["seq"]))
            print(json.dumps(plan.cli_result(ev["seq"]), ensure_ascii=False, sort_keys=True) if args.json else f"ok: mode={plan.mode} epoch={new_lease.epoch} from={plan.from_session} to={plan.to_session}"); return 0
        except (supervisor_handover.HandoverError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(exc, file=sys.stderr); return 3
    def _intervene(self, args: argparse.Namespace) -> int:
        if args.action is None and args.extra_seconds is None: print("E_FIELD_OUT_OF_RANGE: /action: bare intervene is not implemented; specify --action kill or --action extend --extra-seconds <N>", file=sys.stderr); return 2
        try:
            cmd, wait_s = supervisor_budget.validate_intervene_args(args.action, args.extra_seconds), (supervisor_budget.parse_positive_int_arg(args.wait_timeout_s, "/wait-timeout-s") if args.wait_timeout_s is not None else 5)
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                now = clock.utc_now(); SupervisorLeaseGuard(root, now_fn=lambda: now).authorize_cli("intervene", now=now, obj={"kind": "dispatch", "id": args.dispatch_id or "active"}); budget = supervisor_budget.SupervisorBudget(root, agents_config.resolve(root).supervisor, now_fn=lambda: now); result = budget.intervene(action=cmd.action, extra_seconds=cmd.extra_seconds, dispatch_id=args.dispatch_id, wake_id=args.wake_id, idempotency_key=args.idempotency_key, confirm_kill=False, now=now); state, reclaimed_live = result.state, bool(result.reclaim and result.state.status == "killed")
                if result.reclaim and state.status != "killed":
                    if _reclaim_bound_control(root, state.dispatch_id): state, reclaimed_live = budget.confirm_killed(state.dispatch_id, now=clock.utc_now()), True
                    elif (confirmed := _wait_kill_confirmed(budget, state.dispatch_id, float(wait_s))) is not None: state, reclaimed_live = confirmed, True
                    else: raise supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, "/active", "kill requested but process-tree reclamation was not confirmed", "conflict")
                supervisor_loop.OpsLog(root).append("info", "supervisor.budget.intervene", at=now, data={"action": result.action, "dispatch_id": state.dispatch_id, "effective_budget_s": result.effective_budget_s, "extra_seconds": result.extra_seconds, "reclaim": result.reclaim, "reclaimed_live": reclaimed_live, "replayed": result.replayed})
        except (supervisor_budget.BudgetError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc: print(exc, file=sys.stderr); return 3 if getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
        payload = {"action": result.action, "base_budget_s": state.base_budget_s, "dispatch_id": state.dispatch_id, "effective_budget_s": result.effective_budget_s, "extensions": state.extensions, "extra_seconds": state.extra_seconds, "ok": True, "reclaim": result.reclaim, "reclaimed_live": reclaimed_live, "replayed": result.replayed, "status": state.status, "target": state.target}; print(json.dumps(payload, ensure_ascii=False, sort_keys=True) if args.json else f"ok: action={result.action} status={state.status} effective_budget_s={result.effective_budget_s}"); return 0
    def _queue(self, args: argparse.Namespace) -> int:
        if args.queue_action is None: print("E_FIELD_OUT_OF_RANGE: /args: bare queue is not implemented; specify add, drop or list", file=sys.stderr); return 2
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                if args.queue_action in ("add", "drop"): SupervisorLeaseGuard(root).authorize_cli(f"queue.{args.queue_action}", obj={"kind": "drawing", "id": args.drawing_id})
                with supervisor_adhoc.guard_queue_write(root) if args.queue_action in ("add", "drop") else nullcontext():
                    runtime = _QueueRuntime(root); queue = runtime.queue; state = ((queue.push_repair(lambda: runtime.select(args.drawing_id, repair=True), runtime.facts, runtime.dependencies, runtime.activate), queue.read())[1] if args.repair else queue.add(lambda: runtime.select(args.drawing_id, repair=False), runtime.facts, runtime.dependencies, by=_SUPERVISOR["id"])) if args.queue_action == "add" else (queue.drop(args.drawing_id, runtime.facts, runtime.dependencies) if args.queue_action == "drop" else queue.read()); active = runtime.facts().active
            print(json.dumps({**state.document(), **queue_model.delegate_anchor(), "active": asdict(active) if active else None, "ok": True}, sort_keys=True)); return 0
        except (queue_model.QueueError, supervisor_adhoc.AdhocError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError, activation.ActivationError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(queue_model.QueueError(queue_model.INVALID, str(exc), "system_error"), file=sys.stderr); return 3
    def _check_config(self, args: argparse.Namespace) -> int:
        try: resolved = agents_config.resolve(agents_config.project_root(args.project, args.root)); print(json.dumps({"ok": True, "config_digest": resolved.config_digest, "supervisor": resolved.supervisor.view()}, ensure_ascii=False, sort_keys=True)); return 0
        except agents_config.ConfigError as exc: print(exc, file=sys.stderr); return 3 if exc.code == "E_INTERNAL" else 2
    def _run(self, args: argparse.Namespace) -> int:
        try:
            max_ticks = _parse_positive_int(args.max_ticks, "/max-ticks")
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id), SupervisorLeaseGuard(root).run_lease() as (lease, boot, rec):
                resolved, runtime, progress = agents_config.resolve(root), _QueueRuntime(root), {}; adhoc_coord = supervisor_adhoc.AdhocDrainCoordinator(root, ledger=runtime.store, now_fn=clock.utc_now)
                def on_tick(tick_number: int, at: datetime) -> None:
                    nonlocal progress; runtime._at, runtime.queue.now_fn, step_data = at, lambda: at, {}
                    def _design() -> dict[str, Any] | None: return None if (conf := runtime.design_confirmation(at)) is None else (loop.ops_log.append("info", "supervisor.queue.design_confirmation", at=at, data=conf), (loop.request_stop() if "blocker" in conf else None), conf)[2]
                    def _converge_guard() -> dict[str, Any] | None:
                        if runtime.active is None or wake.active is not None or (root / supervisor_wake.WAKE_PATH).is_file() or supervisor_reconcile.fold_dispatch_states(runtime.events).in_flight or not (atask := supervisor_converge._active_selected_task(runtime.events, runtime.active.drawing_id, runtime.active.revision)) or not supervisor_converge.ConvergenceAuthorityGate().evaluate_task(runtime.events, target=atask, now=at).stop_required: return None
                        with runtime.store.locked():
                            live_raw = runtime.store.verified_events(); live_head = int(live_raw[-1]["seq"]) if live_raw else 0; live = supervisor_adhoc._events_up_to(live_raw, at); fact_a = queue_model.drawing_facts(live).active; ftask = supervisor_converge._active_selected_task(live, fact_a.drawing_id, fact_a.revision) if fact_a is not None else None
                            if live_head != runtime.head_seq or fact_a != runtime.active or ftask != atask or supervisor_reconcile.fold_dispatch_states(live).in_flight: raise supervisor_converge.ConvergenceError(supervisor_converge.WAKE_INVALID, f"/task/{atask}", "ledger advanced before convergence guard commit; deferring to next tick", "conflict")
                            if not (gdec := supervisor_converge.ConvergenceAuthorityGate().evaluate_task(live, target=atask, now=at)).stop_required: return None
                            pevs = gdec.planned_events if gdec.auto_blocked else (); sim_s = [max(live_head + len(pevs), 10**18 - 1)] * len(pevs)
                            if len(canonical_bytes({"at": supervisor_loop._format_iso(at), "data": gdec.ops_payload(sim_s), "event": gdec.ops_event, "level": gdec.ops_level})) + 1 > loop.ops_log.max_bytes: raise supervisor_converge.ConvergenceError(supervisor_converge.FIELD_RANGE, "/ops", "convergence ops entry exceeds size limit", "input_error")
                            c_seqs = [int(runtime.store.append(ev.event_type, {"role": ev.actor_role, "id": supervisor_authority.ROLE_ACTORS.get(ev.actor_role, _SUPERVISOR["id"])}, ev.obj, ev.payload, at=ev.at, locked=True)["seq"]) for ev in pevs]
                        loop.ops_log.append(gdec.ops_level, gdec.ops_event, at=at, data=gdec.ops_payload(c_seqs)); runtime.facts(at); return wake.publish(gdec.wake_packet, at) if gdec.wake_packet is not None else (loop.request_stop() or {"action": "blocked", "blocked_code": gdec.blocked_code, "target": atask})
                    def _run_wake() -> dict[str, Any] | None: return _converge_guard() or wake.tick(at, runtime.events, drawing_active=runtime.active)
                    try:
                        wake.budget.flush_pending_clear(now=at); runtime.facts(at); _, gdata = adhoc_coord.guard_tick(runtime.events, at=at, has_live_active=lambda: wake.active is not None, cancel_active=lambda: (setattr(wake.active, "reclaim_reason", wake.active.reclaim_reason or "killed"), wake.active.control.cancel()) if wake.active is not None else None, run_design=_design, run_wake=_run_wake, run_queue=lambda: supervisor_wake.queue_tick(runtime, wake, tick_number, at), refresh=lambda: (runtime.facts(at), runtime.events)[1], log=lambda ev, d: loop.ops_log.append("info", ev, at=at, data=d), request_stop=loop.request_stop, run_normal=lambda: (None if (root / supervisor_wake.WAKE_PATH).is_file() else _design()) or _run_wake() or supervisor_wake.queue_tick(runtime, wake, tick_number, at))
                        if gdata: progress = step_data = gdata
                    except (queue_model.QueueError, supervisor_adhoc.AdhocError, supervisor_converge.ConvergenceError) as exc: loop.ops_log.append("warn", "supervisor.queue.rejected", at=at, data={"code": exc.code, "fix": exc.fix, "kind": exc.kind}); (loop.request_stop() if exc.kind != "conflict" else None)
                    brief_hook.after_tick(runtime, wake, loop, step_data, at)
                def on_startup(at: datetime) -> None: (loop.ops_log.append("info", "supervisor.lease.bootstrapped", at=at, data={"epoch": lease.epoch, "project_id": lease.project_id, "recovered": rec, "session_id": lease.session_id, "supervisor_pid": lease.supervisor_pid}) if boot else None); brief_hook.seed(wake.budget.read().duty)
                loop = supervisor_loop.SupervisorLoop(root, resolved.supervisor, expected_root_id=root_id, on_startup=on_startup, on_tick=on_tick, lifetime=lambda: wake); wake = supervisor_wake.WakeService(root, loop, runtime.store, start=lambda run, at, pool: supervisor_wake.start_dispatch(root, runtime.store, run, at, pool, clock.utc_now, worker.execute_prepared), prepare=supervisor_preview.validated_prepare(worker.prepare), collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts, push=supervisor_wake.dsh_transport(root)); brief_hook = _BriefHook(root); summary = loop.run(max_ticks=max_ticks)
            print(json.dumps({**progress, "heartbeat_writes": summary.heartbeat_writes, "ok": True, "stopped_by": summary.stopped_by, "ticks": summary.ticks}, ensure_ascii=False, sort_keys=True) if args.json else f"ok: ticks={summary.ticks} heartbeat_writes={summary.heartbeat_writes} stopped_by={summary.stopped_by}"); return 0
        except (supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, OSError, ledger_core.LedgerError, activation.ActivationError, queue_model.QueueError) as exc: print(exc, file=sys.stderr); return 3 if isinstance(exc, (OSError, ledger_core.LedgerError, activation.ActivationError, queue_model.QueueError)) or getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
    def _logs(self, args: argparse.Namespace) -> int:
        try:
            tail = _parse_positive_int(args.tail, "/tail"); supervisor_loop.validate_log_filters(tail=tail, since=args.since, level=args.level)
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id): entries = supervisor_loop.read_ops_logs(root, tail=tail, since=args.since, level=args.level, expected_root_id=root_id)
            (print(json.dumps({"count": len(entries), "entries": entries, "ok": True}, ensure_ascii=False, sort_keys=True)) if args.json else [print(json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":"))) for e in entries]); return 0
        except (agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc: print(exc, file=sys.stderr); return 3 if exc.code == "E_INTERNAL" else 2
def main(argv: Sequence[str] | None = None) -> int: return SupervisorCli(argv).run()
if __name__ == "__main__": raise SystemExit(main())
