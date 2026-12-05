"""python -m codist.supervisor：机器督导 CLI 入口。"""
from __future__ import annotations
import argparse, hmac, io, json, os, secrets, sys, threading, time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager, redirect_stderr, redirect_stdout, suppress
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from . import activation, agents_config, arch_register, arch_schema, clock, drawing, drawing_arch_pin, drawing_registry, drawing_schema
from . import ledger_core, ledger_store, milestones, next as next_route, next_model, plan_inputs, supervisor_adhoc, supervisor_brief
from . import supervisor_budget, supervisor_handover, supervisor_lease, supervisor_loop, supervisor_preview, supervisor_queue as queue_model, supervisor_reconcile, supervisor_wake, worker
from .drawing_codes import is_blocking
COMMANDS = ("check-config", "run", "logs", "queue", "wait", "intervene", "preview", "handover", "pause", "adhoc")
IMPLEMENTED, USAGE = COMMANDS, "usage: python -m codist.supervisor {" + ",".join(COMMANDS) + "} ..."
_CONTROLS_LOCK, _ACTIVE_CONTROLS = threading.Lock(), {}
_SUPERVISOR, _HANDOVER_OBJ = {"id": "supervisor", "role": "supervisor"}, {"kind": "system", "id": "supervisor"}
@contextmanager
def bind_control(root: Path, dispatch_id: str, control: object, *, wait_reclaimed: Callable[[], object] | None = None) -> Iterator[None]:
    key, entry = (Path(root).resolve(), dispatch_id), (control, wait_reclaimed)
    with _CONTROLS_LOCK: _ACTIVE_CONTROLS[key] = entry
    try: yield
    finally:
        with _CONTROLS_LOCK:
            if _ACTIVE_CONTROLS.get(key) == entry: del _ACTIVE_CONTROLS[key]
def _reclaim_bound_control(root: Path, dispatch_id: str) -> bool:
    with _CONTROLS_LOCK: entry = _ACTIVE_CONTROLS.get((Path(root).resolve(), dispatch_id))
    if entry is None or not hasattr(entry[0], "cancel"): return False
    entry[0].cancel()
    try: return False if entry[1] is None else bool(entry[1]())
    except TimeoutError: return False
def _wait_kill_confirmed(budget: supervisor_budget.SupervisorBudget, dispatch_id: str, timeout_s: float) -> supervisor_budget.RunBudgetState | None:
    deadline, last_marker = time.monotonic() + timeout_s, None
    while True:
        try: st = budget.path.lstat(); marker = (st.st_mtime_ns, st.st_size)
        except OSError: marker = None
        if marker != last_marker:
            last_marker = marker
            if (active := budget.read().active) is not None and active.dispatch_id == dispatch_id and active.status == "killed": return active
        if time.monotonic() >= deadline: return None
        time.sleep(min(0.05, max(0.0, deadline - time.monotonic())))
class SupervisorLeaseGuard:
    """督导管理命令的仓外租约、角色与 epoch 统一守卫（被拒统一经 supervisor_lease 落 capability.denied）。"""
    def __init__(self, root: str | Path, *, codist_home: str | Path | None = None, project_id: str | None = None, now_fn: Callable[[], datetime] | None = None, key_fn: Callable[[], str] | None = None, ledger: ledger_store.Ledger | None = None) -> None:
        self.root, self._now_fn, self._ledger = Path(root), (clock.utc_now if now_fn is None else now_fn), ledger
        self.store = supervisor_lease.LeaseStore(self.root, codist_home=codist_home, project_id=project_id, now_fn=self._now_fn, key_fn=key_fn)
    def _at(self, now: datetime | None) -> datetime: return self._now_fn() if now is None else now
    def _run_guarded(self, fn: Callable[[], supervisor_lease.LeaseRecord], *, now: datetime | None, obj: Mapping[str, Any] | None = None) -> supervisor_lease.LeaseRecord:
        at = self._at(now)
        try: return fn()
        except supervisor_lease.LeaseError as exc:
            if exc.denial is not None: supervisor_lease.record_capability_denied(self.root, exc.denial, now=at, obj=obj, ledger=self._ledger)
            raise
    def bind(self, session_id: str, *, supervisor_pid: int | None = None, expected_epoch: int | None = None, now: datetime | None = None, actor_role: str = "supervisor") -> supervisor_lease.LeaseRecord:
        at = self._at(now); return self._run_guarded(lambda: self.store.bind(session_id, supervisor_pid=supervisor_pid, expected_epoch=expected_epoch, now=at, actor_role=actor_role), now=at)
    def rotate(self, to_session: str, *, expected_epoch: int | None = None, supervisor_pid: int | None = None, now: datetime | None = None, actor_role: str = "supervisor", current_lease_key: str | None = None, takeover: bool = False) -> supervisor_lease.LeaseRecord:
        at = self._at(now); return self._run_guarded(lambda: self.store.rotate(to_session, expected_epoch=expected_epoch, supervisor_pid=supervisor_pid, now=at, actor_role=actor_role, current_lease_key=current_lease_key, takeover=takeover), now=at)
    def authorize(self, command: str, caller: supervisor_lease.CallerIdentity | None, *, now: datetime | None = None, obj: Mapping[str, Any] | None = None) -> supervisor_lease.LeaseRecord:
        return self._run_guarded(lambda: self.store.verify(caller, command=command), now=now, obj=obj)
    def authorize_cli(self, command: str, *, env: Mapping[str, str] | None = None, now: datetime | None = None, obj: Mapping[str, Any] | None = None) -> supervisor_lease.LeaseRecord:
        return self.authorize(command, supervisor_lease.caller_from_env(env), now=now, obj=obj)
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
def _add_common(p: argparse.ArgumentParser) -> None: p.add_argument("--json", action="store_true"); p.add_argument("--root", type=Path); p.add_argument("--project", default="current")
def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="python -m codist.supervisor", allow_abbrev=False); sub = parser.add_subparsers(dest="command")
    _add_common(sub.add_parser("check-config", allow_abbrev=False))
    run = sub.add_parser("run", allow_abbrev=False); _add_common(run); run.add_argument("--max-ticks")
    logs = sub.add_parser("logs", allow_abbrev=False); _add_common(logs); logs.add_argument("--tail"); logs.add_argument("--since"); logs.add_argument("--level")
    wait = sub.add_parser("wait", allow_abbrev=False); _add_common(wait); wait.add_argument("--timeout-s")
    iv = sub.add_parser("intervene", allow_abbrev=False); _add_common(iv)
    iv.add_argument("--action"); iv.add_argument("--extra-seconds"); iv.add_argument("--dispatch-id")
    iv.add_argument("--wake-id"); iv.add_argument("--idempotency-key"); iv.add_argument("--wait-timeout-s")
    preview = sub.add_parser("preview", allow_abbrev=False); _add_common(preview); preview.add_argument("--drawing")
    ho = sub.add_parser("handover", allow_abbrev=False); _add_common(ho)
    ho.add_argument("--check", action="store_true"); ho.add_argument("--to-session"); ho.add_argument("--reason")
    ho.add_argument("--takeover", action="store_true"); ho.add_argument("--capability-ref")
    ps = sub.add_parser("pause", allow_abbrev=False); _add_common(ps); ps.add_argument("--drain", action="store_true"); ps.add_argument("--interrupt", action="store_true")
    adhoc = sub.add_parser("adhoc", allow_abbrev=False).add_subparsers(dest="adhoc_action")
    ar = adhoc.add_parser("run", allow_abbrev=False); _add_common(ar)
    ar.add_argument("--target"); ar.add_argument("--prompt"); ar.add_argument("--worker-type", default="code")
    ar.add_argument("--artifact-kind"); ar.add_argument("--readonly", action="store_true"); ar.add_argument("--authority-task")
    ac = adhoc.add_parser("confirm", allow_abbrev=False); _add_common(ac); ac.add_argument("--token")
    actions = sub.add_parser("queue", allow_abbrev=False).add_subparsers(dest="queue_action")
    for action in ("add", "drop", "list"):
        command = actions.add_parser(action, allow_abbrev=False); _add_common(command)
        if action != "list": command.add_argument("drawing_id")
        if action == "add": command.add_argument("--repair", action="store_true")
    return parser
def _parse_positive_int(raw: str | None, path: str) -> int | None:
    if raw is None: return None
    try: value = int(raw) if raw.isascii() and raw.isdigit() else 0
    except ValueError: value = 0
    if value < 1: raise supervisor_loop.SupervisorLoopError("E_FIELD_OUT_OF_RANGE", path, "expected a positive integer")
    return value
def _read_wake_packet(root: Path) -> dict[str, Any] | None:
    if not (root / supervisor_wake.WAKE_PATH).exists(): return None
    try:
        raw = supervisor_loop._read_safe_bytes(root, supervisor_wake.WAKE_PATH.parts, f"/{supervisor_wake.WAKE_PATH.as_posix()}", limit=65536)
        data = json.loads(raw[0].decode("utf-8"), object_pairs_hook=supervisor_budget._unique_keys) if raw else None
        return data if isinstance(data, dict) else {"trigger": "invalid_wake_packet", "reason": "unreadable wake_packet.json"}
    except (OSError, ValueError, UnicodeError, RecursionError): return {"trigger": "invalid_wake_packet", "reason": "unreadable wake_packet.json"}
class _QueueRuntime:
    def __init__(self, root: Path) -> None:
        self.root, self.queue, self.store = root, queue_model.SupervisorQueue(root, now_fn=clock.utc_now), ledger_store.Ledger(root)
        self.events, self.closed, self.registered, self.active, self.registry, self.blocks = [], {}, {}, None, None, {}
    def facts(self) -> queue_model.DrawingFacts:
        self.events = (self.store.verified_events() if (self.root / "ledger").exists() and not ledger_store.empty_skeleton(self.root) else [])
        snapshot = queue_model.drawing_facts(self.events); self.closed, self.registered, self.active = snapshot.closed, snapshot.registered, snapshot.active; return snapshot
    def registrations(self) -> dict[tuple[str, int], queue_model.DrawingPin]:
        if self.registry is None: self.registry = {(r["drawing_id"], r["revision"]): queue_model.DrawingPin(r["drawing_id"], r["revision"], r["drawing_hash"]) for r in drawing_registry.load_registry(self.root)}
        return self.registry
    def select(self, drawing_id: str, *, repair: bool) -> queue_model.DrawingPin:
        if not queue_model.DRAWING_ID.fullmatch(drawing_id): raise queue_model.QueueError(queue_model.CYCLE, f"{drawing_id!r} is not a registered drawing", "business_reject")
        pin = max((p for p in self.registrations().values() if p.drawing_id == drawing_id), key=lambda p: p.revision, default=None)
        if pin is None: raise queue_model.QueueError(queue_model.CYCLE, f"{drawing_id} is not registered", "business_reject")
        tasks = self.block(pin)["tasks"]
        if repair and (not tasks or any(task["kind"] not in drawing_schema.REPAIR_TASK_KINDS for task in tasks)):
            raise queue_model.QueueError(queue_model.INVALID, "--repair requires an independent repair drawing", "business_reject")
        return pin
    def block(self, pin: queue_model.DrawingPin) -> dict:
        if pin not in self.blocks:
            key = pin.drawing_id, pin.revision
            if not queue_model.DRAWING_ID.fullmatch(pin.drawing_id) or any(row is None or row.drawing_hash != pin.drawing_hash for row in (self.registrations().get(key), self.registered.get(key))):
                raise queue_model.QueueError(queue_model.CYCLE, f"{pin.drawing_id} rev{pin.revision} is not registered", "business_reject")
            block = drawing_registry._registered_text_block(self.root, pin.drawing_id, pin.revision, pin.drawing_hash)
            if block is None or not isinstance(block.get("tasks"), list): raise queue_model.QueueError(queue_model.INVALID, f"registered drawing source is unavailable for {pin.drawing_id}")
            self.blocks[pin] = block
        return self.blocks[pin]
    def dependencies(self, pin: queue_model.DrawingPin) -> frozenset[str]: return queue_model.dependencies(self.block(pin), pin.drawing_id)
    def activate(self, pin: queue_model.DrawingPin, at: datetime) -> None: activation.activate(self.root, pin.drawing_id, pin.revision, actor=_SUPERVISOR, at=at.isoformat(), ledger=self.store)
    def exhausted(self) -> queue_model.TickDecision:
        try: plan = plan_inputs.read_milestone_json(self.root)
        except FileNotFoundError: return queue_model.TickDecision("standby")
        return queue_model.exhaustion(plan, self.events, self.closed, self.block)
    def tick(self, *, expected: queue_model.DrawingPin | None = None) -> queue_model.TickDecision:
        self.registry, self.blocks = None, {}; return self.queue.tick(self.facts, self.dependencies, self.activate, self.exhausted, expected=expected)
    def design_confirmation(self, at: datetime) -> dict | None:
        snapshot = self.facts()
        if snapshot.active or snapshot.closed or not any(event["type"] == "prd.registered" for event in self.events): return None
        facts = next_route.collect_facts(self.root, events=self.events); stage = next_model.select_stage(facts)
        state = self.queue.read() if stage in ("drawing", "dispatch", "close") else queue_model.QueueState()
        if (target := queue_model.confirmation_target(stage, facts, state, milestones.next_rev(self.events))) is None: return None
        stage, identity = target; pending = state.pending[0] if state.pending else None
        if (grant := queue_model.stage_grant(stage, identity, self.events, at)) is None: return {"stage": stage, "blocker": "BLOCK_CONFIRM_REQUIRED"}
        blocked = {"stage": stage, "grant_seq": grant["seq"], "blocker": "BLOCK_CONFIRM_REQUIRED"}
        if stage == "arch":
            with self.store.locked():
                if queue_model.stage_grant(stage, identity, self.store.verified_events(), at) != grant or not arch_schema.ID.fullmatch(identity["id"]): return blocked
                source = self.root / "arch" / f"{identity['id']}.md"; raw = source.read_bytes(); text = raw.decode("utf-8"); block, findings = arch_schema.parse(text)
                if not block or findings or (block.get("arch_id"), block.get("revision")) != (identity["id"], identity["revision"]): return {**blocked, "findings": findings}
                signed = queue_model.signed_arch(text, block, grant, at); validated, findings = arch_register.load_text(signed, self.root, path=source, review_snapshot=raw)
                if validated is None or is_blocking(findings): return {**blocked, "findings": findings}
                if not (report := arch_register._commit_registration(self.root, validated, signed, arch_register._split_findings(findings), self.store))["ok"]: return {**blocked, "findings": report["findings"]}
        elif stage == "milestones":
            if not (self.root / "docs/MILESTONES.draft.md").is_file(): return blocked
            with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors: status = milestones.main(["confirm", "--root", str(self.root), "--now", at.isoformat(), "--json"])
            if status: return {**blocked, "detail": output.getvalue() or errors.getvalue()}
        else:
            if not all(facts["pins"].values()): return blocked
            if pending is None and facts["drawing"] is None:
                if is_blocking(findings := self.register_candidate(identity, grant, at)): return {**blocked, "findings": findings}
                self.facts()
            if (pin := pending or self.registered.get((identity["id"], identity["revision"]))) is None: return blocked
            registered = next_route._read_drawing(self.root, asdict(pin))
            if registered["drift"] or registered["milestone"] != facts["milestone"] or not next_route._drawing_pin_ok(registered, facts["prd"], facts["arch"]): return blocked
            if pending is not None: self.tick(expected=pending)
            else: queue_model.check_order((pin,), self.closed, self.dependencies); self.activate(pin, at)
        return {"stage": next_model.select_stage(next_route.collect_facts(self.root)), "from_stage": stage, "grant_seq": grant["seq"]}
    def register_candidate(self, identity: dict, grant: dict, at: datetime) -> list[dict[str, str]]:
        owner, revision = identity["id"], identity["revision"]
        if not queue_model.DRAWING_ID.fullmatch(owner): raise queue_model.QueueError(queue_model.INVALID, "invalid candidate drawing ID")
        text = (self.root / "drawings" / f"{owner}.md").read_text(encoding="utf-8"); block, findings = queue_model.candidate_block(text, owner, revision)
        if block is None: return findings
        if is_blocking(findings := drawing_arch_pin._review_findings(block, self.root, owner, revision, now=at.isoformat())): return findings
        with TemporaryDirectory(dir=self.queue.path.parent) as temp:
            signed = Path(temp) / f"{owner}.md"; signed.write_text(queue_model.signed_drawing(text, block, grant, at), encoding="utf-8")
            return drawing.check_file(signed, root=self.root, now=at.isoformat())
class _BriefHook:
    def __init__(self, root: Path) -> None: self.writer, self.seen_trips, self.recorded_trips, self.last_block, self.emitted = supervisor_brief.BriefWriter(root), None, set(), None, set()
    def _block_code(self, data: dict, events: list[dict]) -> str | None:
        for key in ("blocker", "trigger", "blocked_code"):
            if isinstance(val := data.get(key), str) and val.startswith("BLOCK_"): return val
        if events:
            ev, pay = events[-1], events[-1].get("payload") or {}
            if ev["type"] == "task.blocked": return str(pay.get("code") or "BLOCK_TASK")
            for val in (pay.get("blocked_code"), (pay.get("excerpt") or {}).get("suggested_action")):
                if isinstance(val, str) and val.startswith("BLOCK_"): return val
        return None
    def seed(self, duty: supervisor_budget.DutyBreakerState) -> None:
        if self.seen_trips is None: self.seen_trips = duty.breaker_trips - 1 if duty.status == "draining_to_pause" else duty.breaker_trips
    def after_tick(self, runtime: _QueueRuntime, wake: supervisor_wake.WakeService, loop: supervisor_loop.SupervisorLoop, data: dict, at: datetime) -> None:
        runtime.facts(); snap = wake.budget.read(); duty = snap.duty; self.seed(duty); assert self.seen_trips is not None
        in_flight = wake.active is not None or (snap.active is not None and snap.active.is_active) or bool(supervisor_reconcile.fold_dispatch_states(runtime.events).in_flight)
        if duty.breaker_trips > self.seen_trips or (data.get("trigger") == "duty_breaker" and duty.breaker_trips not in self.recorded_trips):
            self.seen_trips = duty.breaker_trips; self.recorded_trips.add(duty.breaker_trips); mode = (duty.last_brief or {}).get("mode", duty.on_breaker)
            st = f"熔断暂停（on_breaker=pause，dispatch {duty.dispatches}/{duty.max_duty_dispatches}）" if mode == "pause" else f"熔断留痕自动续跑（on_breaker=continue，累计触发 #{duty.breaker_trips}）"
            nxt = "A：核对简报与账本后重启 supervisor run 续跑；B：调整 agents.json 的 max_duty_dispatches/on_breaker 后再启" if mode == "pause" else "已按 on_breaker=continue 自动重置计数续跑；如需暂停请改为 on_breaker=pause"
            self.writer.register_intent("breaker", status=st, next_step=nxt, now=at)
        if (bcode := self._block_code(data, runtime.events)) is not None and (sig := (bcode, runtime.events[-1]["seq"] if runtime.events else 0)) != self.last_block:
            self.last_block = sig; self.writer.register_intent("blocked", status=f"阻塞停机（{bcode}）", next_step="A：按阻塞码补齐确认或修复后重启 supervisor run；B：核对 run/supervisor/wake_packet.json 人工裁决", now=at)
        if (data.get("trigger") == "stage=close" or data.get("stage") == "close" or data.get("action") == "close") and "stage_close" not in self.emitted:
            self.emitted.add("stage_close"); self.writer.register_intent("stage_close", status="里程碑收口（stage=close）", next_step="A：核对 L4 清债台账与全部 AC 证据后执行里程碑收口；B：若有未清 P2 债先补修复图或登记豁免", now=at)
        elif data.get("action") == "standby" and "queue_empty" not in self.emitted:
            self.emitted.add("queue_empty"); self.writer.register_intent("queue_empty", status="队列跑空停机待命（standby）", next_step="A：执行 codist.supervisor queue add <DRW-ID> 入队下一张已注册图纸后重启；B：确认阶段目标已完备则进入收口", now=at)
        if in_flight or not self.writer.has_pending: return
        try: pending = tuple(item.drawing_id for item in runtime.queue.read().pending)
        except queue_model.QueueError: pending = ()
        try:
            for rec in self.writer.flush_after_inflight(in_flight=False, events=runtime.events, pending_drawings=pending, active_drawing=runtime.active.drawing_id if runtime.active else None, now=at):
                loop.ops_log.append("info", "supervisor.brief.written", at=at, data={"after_wake": bool(data.get("wake_packet")), "lines": rec.line_count, "path": rec.path, "sha256": rec.sha256, "trigger": rec.trigger})
        except supervisor_brief.BriefError as exc: loop.ops_log.append("error", "supervisor.brief.rejected", at=at, data={"code": exc.code, "kind": exc.kind, "path": exc.path}); loop.request_stop()
class SupervisorPreviewCli:
    def __init__(self, *, now_fn: Callable[[], datetime] | None = None) -> None: self.now_fn = now_fn
    def run(self, args: argparse.Namespace) -> int:
        try:
            if not isinstance(args.drawing, str) or not args.drawing.strip(): raise supervisor_preview.PreviewError("E_FIELD_OUT_OF_RANGE", "/drawing", "--drawing is required")
            at = self.now_fn() if self.now_fn is not None else clock.utc_now()
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _): preview = supervisor_preview.PreviewService(root).preview_drawing(args.drawing, now=at)
        except supervisor_preview.PreviewError as exc: print(exc, file=sys.stderr); return 3 if exc.kind == "system_error" else 2
        except (agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc: print(exc, file=sys.stderr); return 3 if exc.code == "E_INTERNAL" else 2
        print(json.dumps(preview.document(), ensure_ascii=False, sort_keys=True) if args.json else supervisor_preview.render_preview_text(preview)); return 0
class SupervisorCli:
    def __init__(self, argv: Sequence[str] | None = None) -> None: self.argv = list(sys.argv[1:] if argv is None else argv)
    def run(self) -> int:
        parser = _parser()
        if not self.argv: parser.parse_args([]); print(USAGE, file=sys.stderr); return 2
        command = self.argv[0]
        if command in ("-h", "--help"):
            try: parser.parse_args(self.argv); return 0
            except SystemExit as exc: return int(exc.code or 0)
        if command not in COMMANDS: print(f"E_FIELD_OUT_OF_RANGE: /command: unknown subcommand {command!r}", file=sys.stderr); return 2
        if command not in IMPLEMENTED: print(f"E_FIELD_OUT_OF_RANGE: /command: subcommand {command!r} is not implemented yet", file=sys.stderr); return 2
        try: args = parser.parse_args(self.argv)
        except _ParserError as exc: print(f"E_FIELD_OUT_OF_RANGE: /args: {exc}", file=sys.stderr); return 2
        except SystemExit as exc: return int(exc.code or 0)
        dispatch_map = {"check-config": self._check_config, "run": self._run, "queue": self._queue, "intervene": self._intervene, "handover": self._handover, "pause": self._pause, "adhoc": self._adhoc, "preview": SupervisorPreviewCli().run}
        if command in dispatch_map: return dispatch_map[command](args)
        if command == "wait":
            try:
                root, timeout = agents_config.project_root(args.project, args.root), _parse_positive_int(args.timeout_s, "/timeout-s")
                if args.root is None and args.project == "current" and not (root / supervisor_wake.WAKE_PATH.parent).is_dir(): raise ValueError("implicit wait is not implemented for an uninitialized supervisor; use --root to wait before startup")
                print(json.dumps(packet := supervisor_wake.wait(root, timeout_s=timeout), ensure_ascii=False, sort_keys=True)); return 0 if packet else 1
            except (OSError, ValueError) as exc: print(f"{supervisor_wake.WAKE_INVALID}: {exc}", file=sys.stderr); return 2
        return self._logs(args)
    def _emit_err(self, exc: Any, as_json: bool) -> int:
        if hasattr(exc, "to_dict"): print(json.dumps(exc.to_dict(), ensure_ascii=False, sort_keys=True) if as_json else exc, file=sys.stderr)
        elif isinstance(exc, (supervisor_lease.LeaseError, queue_model.QueueError)): print(json.dumps({"ok": False, "code": exc.code, "message": exc.detail, "kind": exc.kind, "fix": exc.fix}, ensure_ascii=False, sort_keys=True) if as_json else exc, file=sys.stderr)
        else: print(exc, file=sys.stderr)
        return 3 if getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
    def _pause(self, args: argparse.Namespace) -> int:
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                now = clock.utc_now(); guard = SupervisorLeaseGuard(root, now_fn=lambda: now)
                res = supervisor_adhoc.AdhocDispatcher(root, lease_store=guard.store, now_fn=lambda: now).pause_drain(supervisor_lease.caller_from_env(), drain=args.drain, interrupt=args.interrupt, now=now)
                supervisor_loop.OpsLog(root).append("info", "supervisor.pause.recorded", at=now, data={"drain_mode": res["drain_mode"], "status": res["status"]})
            print(json.dumps(res, ensure_ascii=False, sort_keys=True) if args.json else f"ok: status={res['status']} mode={res['drain_mode']}"); return 0
        except (supervisor_adhoc.AdhocError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(exc, file=sys.stderr); return 3
    def _adhoc(self, args: argparse.Namespace) -> int:
        if args.adhoc_action is None: print("E_FIELD_OUT_OF_RANGE: /args: bare adhoc is not implemented; specify run or confirm", file=sys.stderr); return 2
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                guard = SupervisorLeaseGuard(root, now_fn=clock.utc_now); disp = supervisor_adhoc.AdhocDispatcher(root, lease_store=guard.store, now_fn=clock.utc_now); caller = supervisor_lease.caller_from_env()
                if args.adhoc_action == "confirm":
                    now = clock.utc_now(); res = disp.confirm(caller, token=args.token, now=now)
                    supervisor_loop.OpsLog(root).append("info", "supervisor.adhoc.confirmed", at=now, data={"dispatch_id": res["confirmed_dispatch_id"], "status": res["status"]})
                    print(json.dumps(res, ensure_ascii=False, sort_keys=True) if args.json else f"ok: confirmed dispatch_id={res['confirmed_dispatch_id']}"); return 0
                out = disp.dispatch(caller, target=args.target, prompt_path=args.prompt, worker_type=args.worker_type, artifact_kind=args.artifact_kind, readonly=args.readonly, authority_task=args.authority_task)
                supervisor_loop.OpsLog(root).append("info", "supervisor.adhoc.completed", at=clock.utc_now(), data={"dispatch_id": out.dispatch_id, "outcome": out.outcome, "readonly": out.readonly, "target": out.target})
                print(json.dumps(out.to_dict(), ensure_ascii=False, sort_keys=True) if args.json else f"ok: dispatch_id={out.dispatch_id} outcome={out.outcome}"); return 0 if out.outcome == "returned" else 1
        except (supervisor_adhoc.AdhocError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError, supervisor_adhoc.DispatchError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(exc, file=sys.stderr); return 3
    def _handover(self, args: argparse.Namespace) -> int:
        if args.check and args.takeover: return self._emit_err(supervisor_handover.HandoverError("E_FIELD_OUT_OF_RANGE", "/args", "--check and --takeover cannot be combined", "input_error"), args.json)
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                now, policy, store = clock.utc_now(), supervisor_handover.HandoverPolicy(), ledger_store.Ledger(root)
                guard = SupervisorLeaseGuard(root, now_fn=lambda: now, ledger=store)
                events = store.verified_events() if (root / "ledger").exists() and not ledger_store.empty_skeleton(root) else []
                wake_pkt = _read_wake_packet(root)
                try: pending = tuple(item.drawing_id for item in queue_model.SupervisorQueue(root, now_fn=lambda: now).read().pending)
                except (queue_model.QueueError, OSError): pending = ()
                if args.takeover:
                    caller, existing = supervisor_lease.caller_from_env(), guard.store.read()
                    if caller is not None and (caller.role != "supervisor" or (caller.epoch is not None and (existing is None or caller.epoch != existing.epoch)) or (caller.lease_key is not None and (existing is None or not hmac.compare_digest(caller.lease_key, existing.lease_key)))):
                        guard.authorize("handover.takeover", caller, now=now, obj=_HANDOVER_OBJ)
                    try: cap = policy.validate_capability_ref(args.capability_ref)
                    except supervisor_handover.HandoverError as exc:
                        role, aid = supervisor_lease._safe_actor(caller.role if caller else None, caller.actor_id if caller else None, caller.session_id if caller else args.to_session)
                        supervisor_lease.record_capability_denied(root, supervisor_lease.LeaseDenial(exc.code, exc.path, "supervisor.handover.takeover", role, aid, exc.detail), now=now, obj=_HANDOVER_OBJ, ledger=store); raise
                    if existing is None: guard.rotate(args.to_session or "missing", now=now, actor_role="supervisor", takeover=True)
                    assert existing is not None
                    plan = policy.plan_takeover(events, from_session=existing.session_id, to_session=args.to_session, reason=args.reason, current_epoch=existing.epoch, capability_ref=cap, now=now, wake_packet=wake_pkt, pending_drawings=pending)
                    new_lease = guard.rotate(plan.to_session, expected_epoch=existing.epoch, now=now, actor_role="supervisor", takeover=True)
                else:
                    existing = guard.authorize_cli("handover", now=now, obj=_HANDOVER_OBJ)
                    if args.check:
                        res = policy.check_warm(events, from_session=existing.session_id, to_session=args.to_session, reason=args.reason, current_epoch=existing.epoch, now=now, wake_packet=wake_pkt, pending_drawings=pending)
                        if not res.ok: raise supervisor_handover.HandoverError(res.code or "E_FIELD_MISSING", "/handover/check", f"warm check refused (missing={len(res.missing)}, dangling={len(res.dangling)})", "business_reject", missing=res.missing, dangling=res.dangling)
                        print(json.dumps(res.to_dict(), ensure_ascii=False, sort_keys=True) if args.json else f"ok: handover check passed (epoch={existing.epoch})"); return 0
                    plan = policy.plan_warm(events, from_session=existing.session_id, to_session=args.to_session, reason=args.reason, current_epoch=existing.epoch, now=now, wake_packet=wake_pkt, pending_drawings=pending)
                    new_lease = guard.rotate(plan.to_session, expected_epoch=existing.epoch, current_lease_key=existing.lease_key, now=now, actor_role="supervisor")
                ev = store.append("supervisor.handover", supervisor_lease.VALIDATOR_ACTOR, _HANDOVER_OBJ, plan.payload, at=plan.at)
                supervisor_loop.OpsLog(root).append("info", "supervisor.handover.completed", at=now, data=plan.ops_data(ev["seq"]))
            print(json.dumps(plan.cli_result(ev["seq"]), ensure_ascii=False, sort_keys=True) if args.json else f"ok: mode={plan.mode} epoch={new_lease.epoch} from={plan.from_session} to={plan.to_session}"); return 0
        except (supervisor_handover.HandoverError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(exc, file=sys.stderr); return 3
    def _intervene(self, args: argparse.Namespace) -> int:
        if args.action is None and args.extra_seconds is None: print("E_FIELD_OUT_OF_RANGE: /action: bare intervene is not implemented; specify --action kill or --action extend --extra-seconds <N>", file=sys.stderr); return 2
        try:
            cmd, wait_s = supervisor_budget.validate_intervene_args(args.action, args.extra_seconds), (supervisor_budget.parse_positive_int_arg(args.wait_timeout_s, "/wait-timeout-s") if args.wait_timeout_s is not None else 5)
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                now = clock.utc_now(); SupervisorLeaseGuard(root, now_fn=lambda: now).authorize_cli("intervene", now=now, obj={"kind": "dispatch", "id": args.dispatch_id or "active"})
                budget = supervisor_budget.SupervisorBudget(root, agents_config.resolve(root).supervisor, now_fn=lambda: now)
                result = budget.intervene(action=cmd.action, extra_seconds=cmd.extra_seconds, dispatch_id=args.dispatch_id, wake_id=args.wake_id, idempotency_key=args.idempotency_key, confirm_kill=False, now=now)
                state, reclaimed_live = result.state, False
                if result.reclaim and state.status != "killed":
                    if _reclaim_bound_control(root, state.dispatch_id): state, reclaimed_live = budget.confirm_killed(state.dispatch_id, now=clock.utc_now()), True
                    elif (confirmed := _wait_kill_confirmed(budget, state.dispatch_id, float(wait_s))) is not None: state, reclaimed_live = confirmed, True
                    else: raise supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, "/active", "kill requested but process-tree reclamation was not confirmed", "conflict")
                elif result.reclaim and state.status == "killed": reclaimed_live = True
                supervisor_loop.OpsLog(root).append("info", "supervisor.budget.intervene", at=now, data={"action": result.action, "dispatch_id": state.dispatch_id, "effective_budget_s": result.effective_budget_s, "extra_seconds": result.extra_seconds, "reclaim": result.reclaim, "reclaimed_live": reclaimed_live, "replayed": result.replayed})
        except (supervisor_budget.BudgetError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc: print(exc, file=sys.stderr); return 3 if getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
        payload = {"action": result.action, "base_budget_s": state.base_budget_s, "dispatch_id": state.dispatch_id, "effective_budget_s": result.effective_budget_s, "extensions": state.extensions, "extra_seconds": state.extra_seconds, "ok": True, "reclaim": result.reclaim, "reclaimed_live": reclaimed_live, "replayed": result.replayed, "status": state.status, "target": state.target}
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True) if args.json else f"ok: action={result.action} status={state.status} effective_budget_s={result.effective_budget_s}"); return 0
    def _queue(self, args: argparse.Namespace) -> int:
        if args.queue_action is None: print("E_FIELD_OUT_OF_RANGE: /args: bare queue is not implemented; specify add, drop or list", file=sys.stderr); return 2
        try:
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, _):
                if args.queue_action in ("add", "drop"): SupervisorLeaseGuard(root).authorize_cli(f"queue.{args.queue_action}", obj={"kind": "drawing", "id": args.drawing_id})
                runtime = _QueueRuntime(root); queue = runtime.queue
                if args.queue_action == "add":
                    select = lambda: runtime.select(args.drawing_id, repair=args.repair)
                    if args.repair: queue.push_repair(select, runtime.facts, runtime.dependencies, runtime.activate); state = queue.read()
                    else: state = queue.add(select, runtime.facts, runtime.dependencies, by=_SUPERVISOR["id"])
                elif args.queue_action == "drop": state = queue.drop(args.drawing_id, runtime.facts, runtime.dependencies)
                else: state = queue.read()
                active = runtime.facts().active
            print(json.dumps({**state.document(), **queue_model.delegate_anchor(), "active": asdict(active) if active else None, "ok": True}, sort_keys=True)); return 0
        except (queue_model.QueueError, supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError, ledger_core.LedgerError, activation.ActivationError) as exc: return self._emit_err(exc, args.json)
        except (OSError, ValueError, RuntimeError) as exc: print(queue_model.QueueError(queue_model.INVALID, str(exc), "system_error"), file=sys.stderr); return 3
    def _check_config(self, args: argparse.Namespace) -> int:
        try: resolved = agents_config.resolve(agents_config.project_root(args.project, args.root))
        except agents_config.ConfigError as exc: print(exc, file=sys.stderr); return 3 if exc.code == "E_INTERNAL" else 2
        print(json.dumps({"ok": True, "config_digest": resolved.config_digest, "supervisor": resolved.supervisor.view()}, ensure_ascii=False, sort_keys=True)); return 0
    def _run(self, args: argparse.Namespace) -> int:
        try:
            max_ticks = _parse_positive_int(args.max_ticks, "/max-ticks")
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id), SupervisorLeaseGuard(root).run_lease() as (lease, boot, rec):
                resolved, runtime, progress = agents_config.resolve(root), _QueueRuntime(root), {}
                def on_tick(tick_number: int, at: datetime) -> None:
                    nonlocal progress; runtime.queue.now_fn, step_data = lambda: at, {}
                    try:
                        wake.budget.flush_pending_clear(now=at); runtime.facts()
                        if not (root / supervisor_wake.WAKE_PATH).is_file() and (confirmation := runtime.design_confirmation(at)) is not None:
                            progress = step_data = confirmation; loop.ops_log.append("info", "supervisor.queue.design_confirmation", at=at, data=confirmation)
                            if "blocker" in confirmation: loop.request_stop()
                        elif (action := wake.tick(at, runtime.events, drawing_active=runtime.active)) is not None: progress = step_data = action
                        elif (qdata := supervisor_wake.queue_tick(runtime, wake, tick_number, at)) is not None: progress = step_data = qdata
                    except queue_model.QueueError as exc:
                        loop.ops_log.append("warn", "supervisor.queue.rejected", at=at, data={"code": exc.code, "fix": exc.fix, "kind": exc.kind})
                        if exc.kind != "conflict": loop.request_stop()
                    brief_hook.after_tick(runtime, wake, loop, step_data, at)
                def on_startup(at: datetime) -> None:
                    if boot: loop.ops_log.append("info", "supervisor.lease.bootstrapped", at=at, data={"epoch": lease.epoch, "project_id": lease.project_id, "recovered": rec, "session_id": lease.session_id, "supervisor_pid": lease.supervisor_pid})
                    brief_hook.seed(wake.budget.read().duty)
                loop = supervisor_loop.SupervisorLoop(root, resolved.supervisor, expected_root_id=root_id, on_startup=on_startup, on_tick=on_tick, lifetime=lambda: wake)
                def start(run, at, pool): return supervisor_wake.start_dispatch(root, runtime.store, run, at, pool, clock.utc_now, worker.execute_prepared)
                wake = supervisor_wake.WakeService(root, loop, runtime.store, start=start, prepare=supervisor_preview.validated_prepare(worker.prepare), collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts, push=supervisor_wake.dsh_transport(root))
                brief_hook = _BriefHook(root); summary = loop.run(max_ticks=max_ticks)
        except (supervisor_lease.LeaseError, agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc: print(exc, file=sys.stderr); return 3 if getattr(exc, "kind", None) == "system_error" or getattr(exc, "code", None) == "E_INTERNAL" else 2
        except (OSError, ledger_core.LedgerError, activation.ActivationError, queue_model.QueueError) as exc: print(exc, file=sys.stderr); return 3
        print(json.dumps({**progress, "heartbeat_writes": summary.heartbeat_writes, "ok": True, "stopped_by": summary.stopped_by, "ticks": summary.ticks}, ensure_ascii=False, sort_keys=True) if args.json else f"ok: ticks={summary.ticks} heartbeat_writes={summary.heartbeat_writes} stopped_by={summary.stopped_by}"); return 0
    def _logs(self, args: argparse.Namespace) -> int:
        try:
            tail = _parse_positive_int(args.tail, "/tail"); supervisor_loop.validate_log_filters(tail=tail, since=args.since, level=args.level)
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id): entries = supervisor_loop.read_ops_logs(root, tail=tail, since=args.since, level=args.level, expected_root_id=root_id)
        except (agents_config.ConfigError, supervisor_loop.SupervisorLoopError) as exc: print(exc, file=sys.stderr); return 3 if exc.code == "E_INTERNAL" else 2
        if args.json: print(json.dumps({"count": len(entries), "entries": entries, "ok": True}, ensure_ascii=False, sort_keys=True))
        else: [print(json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":"))) for e in entries]
        return 0
def main(argv: Sequence[str] | None = None) -> int: return SupervisorCli(argv).run()
if __name__ == "__main__": raise SystemExit(main())
