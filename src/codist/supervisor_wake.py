"""One machine action per tick; terminal facts and process ownership stay separate."""
from __future__ import annotations
import json, os, subprocess, time
from concurrent.futures import ThreadPoolExecutor, wait as wait_futures
from contextlib import ExitStack, suppress
from dataclasses import asdict, dataclass, replace
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
from . import channel_adapter, code_bundle, dispatch, dsh_bridge, ledger_view, next_model, process_tree, review_debt, review_inputs, submit, supervisor_budget, supervisor_bundle, supervisor_bundle_state, supervisor_close_packet, supervisor_converge, supervisor_judge, supervisor_loop, supervisor_queue, supervisor_reconcile, supervisor_resume, worker_budget, worker_receipt, worker_runtime, worker_status, ledger_time_view
from .canonical import canonical_bytes, content_hash, sha256_hex
WAKE_PATH, STALL_PATH, STALL_SCHEMA, ACTOR = supervisor_queue.WAKE_PATH, supervisor_loop.SUPERVISOR_DIR / "stall.json", "codist/supervisor-stall@1", {"role": "supervisor", "id": "codist.supervisor"}
WAKE_INVALID, STALE, RED_MISSING = "E_SUPERVISOR_WAKE_INVALID", "E_PROGRESS_STALE", "red_evidence_missing"; MAX_STALLS, REMOTE_UNCONFIRMED, _BIND_ROOT = 2, "remote_unconfirmed", object()
def _invalid(message): return supervisor_loop.SupervisorLoopError(WAKE_INVALID, "/run/inbox", message)
def _read(root, relative, limit=65536):
    parts = supervisor_reconcile.validate_rel_posix_dir(relative, "/evidence"); result = supervisor_loop._read_safe_bytes(root, tuple(parts.split("/")), f"/{relative}", limit=limit)
    if result is None or len(result[0]) > limit: raise _invalid(f"evidence unavailable: {relative}")
    return result[0]
def _bound_attempt(events, requested):
    if requested is None: raise _invalid("no verified dispatch request")
    payload = requested["payload"]
    attempt = supervisor_judge.resident_attempts(events)[1].get(payload["target"])
    if attempt is None or attempt.request != requested: raise _invalid(f"{payload['dispatch_id']}: dispatch is not the latest worker request for {payload['target']}")
    if attempt.refusal: raise _invalid(f"{payload['dispatch_id']}: {attempt.refusal}")
    return attempt
def _live_evidence(root, run_dir):
    snap, stream, rel, limit = None, b"", run_dir.relative_to(root).as_posix(), supervisor_budget.DEFAULT_STREAM_TAIL_BYTES
    with suppress(OSError, ValueError): snap = asdict(worker_status.read_status(run_dir))
    with suppress(OSError):
        p = run_dir / "stream.log"
        if not supervisor_loop._is_link(p.lstat()):
            with p.open("rb") as fh:
                fh.seek(max(0, fh.seek(0, os.SEEK_END) - limit - 4)); stream = fh.read(limit + 4)
    return snap, stream, (f"{rel}/status.json", f"{rel}/stream.log")
def wait(root, *, timeout_s=None, sleep=time.sleep, monotonic=time.monotonic):
    deadline = None if timeout_s is None else monotonic() + timeout_s
    while True:
        try: marker = (root / WAKE_PATH).lstat()
        except FileNotFoundError: marker = None
        if marker is not None and marker.st_size:
            try: packet = json.loads(_read(root, WAKE_PATH.as_posix()), object_pairs_hook=supervisor_budget._unique_keys)
            except (UnicodeError, ValueError, RecursionError) as exc: raise _invalid("invalid wake packet") from exc
            if not isinstance(packet, dict) or packet.get("schema") != "codist/supervisor-wake@1" or any(not packet.get(key) for key in ("trigger", "reason", "actions", "evidence")): raise _invalid("invalid wake packet")
            return packet
        if deadline is not None and monotonic() >= deadline: return None
        sleep(0.05 if deadline is None else max(0, min(0.05, deadline - monotonic())))
def dsh_transport(root=None):
    base, home, session = (os.environ.get(key) for key in ("DSH_WEB_URL", "DSH_HOME", "DSH_SESSION_ID"))
    if not (base and home and session): return None
    def push(packet, target_root=root):
        resolved = Path(target_root).resolve() if target_root is not None else Path.cwd().resolve(); raw = _read(resolved, WAKE_PATH.as_posix()); disk = json.loads(raw.decode("utf-8"), object_pairs_hook=supervisor_budget._unique_keys)
        if canonical_bytes(disk) != canonical_bytes(dict(packet)): raise _invalid("wake packet changed before push")
        dsh_bridge.send_prompt(base, dsh_bridge.sign_cookie(base, dsh_bridge._read_secret(Path(home) / ".credentials.yaml")), session, f"Codist paused. Read {WAKE_PATH.as_posix()} (root={resolved}); trigger: {disk['trigger']}; at: {disk.get('at', '')}; sha256:{sha256_hex(raw)}; 收不到/校验不过就别动。", timeout=2)
    push._bind_root = _BIND_ROOT if root is None else None; return push
@dataclass
class ActiveRun:
    run: object; started: dict; control: process_tree.TreeControl; future: object; stalled: bool = False; reclaim_reason: str | None = None
class WakeService:
    def __init__(self, root, loop, store, *, start, prepare, collect_facts, gate_receipts, push=None, grace_s=supervisor_budget.DEFAULT_GRACE_S):
        self.root, self.loop, self.store, self.start, self.push, self.grace_s = root, loop, store, start, push, grace_s
        self.prepare, self.collect_facts, self.gate_receipts = prepare, collect_facts, gate_receipts
        self.budget = supervisor_budget.SupervisorBudget(root, loop.config, now_fn=loop._now)
        self.pool, self.delivery, self.active, self.stalls = ThreadPoolExecutor(max_workers=2), None, None, 0; supervisor_bundle.ensure_host_review_hook()
    def __enter__(self): return self
    def __exit__(self, *_exc):
        if self.active is not None and not self.active.future.done(): self.active.control.cancel()
        self.pool.shutdown(wait=True)
    def _stalls(self, target):
        if not (self.root / STALL_PATH).exists(): return 0
        data = json.loads(_read(self.root, STALL_PATH.as_posix()))
        if not isinstance(data, dict) or data.get("schema") != STALL_SCHEMA or type(data.get("count")) is not int or data["count"] < 0: raise _invalid("invalid supervisor stall state")
        return data["count"] if data.get("target") == target else 0
    def _set_stalls(self, target, count, at):
        self.stalls = count; supervisor_loop._write_atomic_pinned(self.loop.lock.verify_live(), STALL_PATH.name, canonical_bytes({"schema": STALL_SCHEMA, "target": target, "count": count, "updated_at": at.isoformat()}) + b"\n", STALL_PATH.as_posix())
    def _push_wake(self, packet, at):
        if self.push is not None:
            def deliver():
                try: self.push(packet, self.root) if getattr(self.push, "_bind_root", None) is _BIND_ROOT else self.push(packet)
                except Exception: self.loop.ops_log.append("warn", "supervisor.wake.push_fallback", at=at, data={"trigger": packet["trigger"], "delivery": "pull"})
                else: self.loop.ops_log.append("info", "supervisor.wake.pushed", at=at, data={"trigger": packet["trigger"]})
            self.delivery = self.pool.submit(deliver)
        return {"action": "wake", "trigger": packet["trigger"], "wake_packet": WAKE_PATH.as_posix()}
    def publish(self, packet, at, *, replace_wake=None):
        self.loop.lock.verify_live(); self.budget.write_wake(packet, replace_wake=replace_wake)
        if self.active is None or self.active.future.done(): self.loop.request_stop()
        return self._push_wake(packet, at)
    def pause(self, trigger, at, subject, reason, *, evidence=None, replace_wake=None, dispatch_id=None, proposal_id=None):
        return self.publish({"schema": "codist/supervisor-wake@1", "stage": "dispatch", "trigger": trigger, "at": at.isoformat(), "target": subject, "reason": reason, "actions": ["inspect", "repair", "continue"], "evidence": evidence or ["run/supervisor/ops.jsonl"]} | ({"dispatch_id": dispatch_id} if dispatch_id else {}) | ({"proposal_id": proposal_id} if proposal_id else {}), at, replace_wake=replace_wake)
    def _breaker_note(self, dec, at):
        if not dec.tripped or dec.brief is None: return
        path = self.budget.write_brief(dec.brief)
        ev = "supervisor.duty.breaker_continued" if dec.action == "reset_and_continue" else ("supervisor.duty.breaker_paused" if dec.action == "pause" else "supervisor.duty.breaker_tripped")
        self.loop.ops_log.append("info", ev, at=at, data={"action": dec.action, "brief": path, "dispatches": dec.brief.get("dispatches"), "trips": dec.state.breaker_trips})
    def _finish_budget(self, did, at, *, ending="completed"):
        state = self.budget.read()
        if ending and (snap := state.active) is not None and snap.dispatch_id == did and snap.is_active:
            if ending == "killed": self.budget.confirm_killed(did, now=at)
            else: self.budget.complete_run(dispatch_id=did, now=at)
        if state.duty.status == "draining_to_pause" and not supervisor_reconcile.find_orphans(self.store.verified_events()):
            self._breaker_note(self.budget.on_inflight_settled(now=at, summary={"dispatch_id": did}), at)
    def tick(self, at, events, *, drawing_active):
        try:
            self.budget.flush_pending_clear(now=at)
            return self._tick(at, events, drawing_active)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
            self.loop.ops_log.append("error", "supervisor.wake.rejected", at=at, data={"code": getattr(exc, "code", WAKE_INVALID), "reason": str(exc)} | ({"path": exc.path} if hasattr(exc, "path") else {}))
            if self.active is not None and self.active.run.group["channel"] == "dsh":
                with suppress(supervisor_budget.BudgetError): return self._remote_pause(at, self.active.run.route["target"], dispatch_id=self.active.run.dispatch_id)
                self.loop.request_stop(); return {"action": "paused", "wake_packet": WAKE_PATH.as_posix()}
            try: return self.pause(WAKE_INVALID, at, None, str(exc))
            except supervisor_budget.BudgetError: self.loop.request_stop(); return {"action": "paused", "wake_packet": WAKE_PATH.as_posix()}
    def _tick(self, at, events, pin):
        if (self.root / WAKE_PATH).is_file():
            if self.active is not None: return self._poll(at, events, paused=True)
            self.loop.request_stop(); return {"action": "paused", "wake_packet": WAKE_PATH.as_posix()}
        events = ledger_time_view.visible_prefix(events, at); folded = supervisor_reconcile.fold_dispatch_states(events); in_flight = {row.dispatch_id: row for row in folded.in_flight}
        states, attempts = supervisor_judge.resident_attempts(events, folded) if pin else ({}, {}); signals, resumed = {}, set()
        tracked = self.budget.read().active if self.active is None else None
        if tracked and ((ending := supervisor_judge.resident_end_type(events, tracked.dispatch_id)) or tracked.status == "killed"): self._finish_budget(tracked.dispatch_id, at, ending=ending); tracked = self.budget.read().active
        budget_claimed = tracked is not None and tracked.is_active
        owners = {attempt.request["payload"]["dispatch_id"]: attempt for attempt in attempts.values()}
        for orphan in folded.in_flight:
            if orphan.channel in (None, "dsh") or (self.active is not None and orphan.dispatch_id == self.active.run.dispatch_id) or ((owner := owners.get(orphan.dispatch_id)) and owner.phase is not supervisor_judge.AttemptPhase.RETIRED): continue
            if supervisor_resume.dispatch_event(events, dispatch.REQUESTED, orphan.dispatch_id)["payload"]["kind"] != "worker": continue
            reason = owner.refusal if owner else "no matching resident request"
            self.loop.ops_log.append("error", "supervisor.wake.rejected", at=at, data={"code": WAKE_INVALID, "dispatch_id": orphan.dispatch_id, "target": orphan.target, "reason": reason}); return self.pause(WAKE_INVALID, at, orphan.target, reason, dispatch_id=orphan.dispatch_id)
        if self.active is not None: return (None if self.active.future.done() else self._dispatch_signal(at, events, supervisor_resume.dispatch_event(events, dispatch.REQUESTED, self.active.run.dispatch_id))) or self._poll(at, events)
        for attempt in attempts.values():
            requested = attempt.request; did, target = requested["payload"]["dispatch_id"], requested["payload"]["target"]
            ended = supervisor_resume.dispatch_event(events, dispatch.ENDED, did) if attempt.can_settle else None; disposition = supervisor_resume.paused_disposition(events, requested, ended, attempt.pin)
            if disposition and disposition.approved: signals[target] = supervisor_resume.terminal_signal_history(events, requested=requested, ended=ended)
            if disposition and disposition.next_action == "dispatch": resumed.add(target)
            if attempt.phase is not supervisor_judge.AttemptPhase.RETIRED and (pause := self._dispatch_signal(at, signals.get(target, events), requested, disposition, ended)): return pause
            if (attempt.refusal or did in in_flight) and (pause := self._stray(at, events, target)): return pause
            if attempt.can_consume and (orphan := in_flight.get(did)):
                if not budget_claimed and (started := supervisor_resume.dispatch_event(events, dispatch.STARTED, did)):
                    p = requested["payload"]; self.budget.begin_run(dispatch_id=did, run_id=orphan.run_id, target=target, worker_type=p.get("worker_type") or "code", started_at=started["at"], timeout_s=p["timeout_s"], grace_s=self.grace_s, now=at); budget_claimed = True
                if result := self._consume(at, events, did, orphan.run_id): return self._finish_terminal(at, did, result)
            elif attempt.can_settle and (settled := self._settle(at, events, requested, folded, ended, disposition)): return settled
        if in_flight: return self._remote_pause(at, remote.target, dispatch_id=remote.dispatch_id) if (remote := next((row for row in folded.in_flight if row.channel == "dsh"), None)) else {"action": "in_flight"}
        try: raw = supervisor_loop._read_safe_bytes(self.root, supervisor_judge.REDISPATCH_LIST, supervisor_judge.REDISPATCH_PATH, code=supervisor_judge.FIELD_RANGE) if pin else None
        except OSError as exc: raise supervisor_loop.SupervisorLoopError(supervisor_judge.FIELD_RANGE, supervisor_judge.REDISPATCH_PATH, str(exc)) from exc
        facts = self.collect_facts(self.root, events=events) if pin else {}; explicit = supervisor_judge.select_redispatch_candidate(raw[0], pin, facts.get("active_contract"), facts.get("current_task")) if raw is not None else None
        stage = "dispatch" if explicit else next_model.select_stage(facts) if pin else None
        if stage == "close": return self.publish(supervisor_close_packet.build(events, at, facts=facts, pin=pin), at)
        if stage != "dispatch": return None
        target, current = explicit[0] if explicit else next_model.route_fields(stage, facts).get("target"), facts.get("current_task") or {}
        if not explicit and (facts.get("drawing_drift") or not facts.get("drawing") or (facts["drawing"]["id"], facts["drawing"]["revision"]) != (pin.drawing_id, pin.revision)): return self.pause(WAKE_INVALID, at, target, "active drawing does not match the verified next route")
        if target is None:
            waiting = [task for task, state in facts["task_states"].items() if state in ("completed", "repairing", "blocked")]
            if len(waiting) == 1 and facts["task_states"][waiting[0]] != "blocked":
                block = ledger_view._registered_contract(self.root, asdict(pin)); current = next(task for task in block["tasks"] if task["task_id"] == waiting[0]); target = f"{pin.drawing_id}/{current['task_id']}"
            elif not waiting and (candidate := next_model._ready_task(facts)) and facts["task_states"].get(candidate["task_id"], "pending") == "pending":
                if not self.budget.can_dispatch(): return self._breaker_pause(at, f"{pin.drawing_id}/{candidate['task_id']}")
                return {"action": "in_flight" if self._task_event("task.activated", f"{pin.drawing_id}/{candidate['task_id']}", at, events) else "activate_task"}
        if target is None: return self.pause(WAKE_INVALID, at, None, "no verified ready task")
        requested = attempt.request if (attempt := attempts.get(target)) and not attempt.refusal else None
        if pause := self._dispatch_signal(at, signals.get(target, events), requested) or self._stray(at, events, target): return pause
        if attempt and attempt.refusal == supervisor_judge.COMPLETED_REOPEN: return self.pause(WAKE_INVALID, at, target, attempt.refusal)
        state = states.get(target, "pending")
        if current.get("kind") == "repair" or state == "repairing": return self.pause("repair", at, target, "repair requires supervisor guidance")
        if requested and target not in resumed and supervisor_resume.is_terminal_successor(events, requested=requested, pin=pin): return self.pause("repair", at, target, "terminal approval already issued a successor dispatch")
        if target in resumed and not (cdec := supervisor_converge.ConvergenceAuthorityGate().evaluate_task(events, target=target, now=at, dispatch_id=(attempt.request["payload"]["dispatch_id"] if (attempt := supervisor_resume.terminal_attempt(events, target)) else None))).allowed: return self.publish(cdec.wake_packet, at) if cdec.wake_packet else self.pause(WAKE_INVALID, at, target, cdec.reason)
        return self._launch(at, target, expected_head=(supervisor_resume.resumed_ledger_head(self.store.verified_events() if self.store.dir.exists() else events, events, at=at, target=target, pin=pin) or "") if target in resumed else None, **({"dispatch_target": target, "redispatch_candidate": explicit[1]} if explicit else {})) if state == "active" else self.pause(WAKE_INVALID, at, target, "completed task has no bound dispatch")
    def _dispatch_signal(self, at, events, requested, disposition=None, ended=None):
        if requested and (signal := supervisor_resume.dispatch_wake_signal(events, requested, disposition))[0]: return self.pause(signal[0], at, requested["payload"]["target"], "current dispatch needs operator input", evidence=[path] if ended and disposition and disposition.proposal_id and signal[1] == disposition.proposal_id and (path := ended["payload"]["excerpt"].get("envelope_path")) else None, dispatch_id=requested["payload"]["dispatch_id"] if disposition else None, proposal_id=signal[1])
    def _stray(self, at, events, target):
        known = {row["payload"]["runner"].get("run_id") for row in events if row["type"] == dispatch.REQUESTED}
        if stray := next((path for path in (self.root / "run" / "inbox").glob("*.done.json") if path.name.removesuffix(".done.json") not in known), None): return self.pause(WAKE_INVALID, at, target, "terminal envelope has no verified dispatch", evidence=[stray.relative_to(self.root).as_posix()])
    def _settle(self, at, events, requested, folded, ended, disposition):
        did, target = requested["payload"]["dispatch_id"], requested["payload"]["target"]; excerpt = ended["payload"]["excerpt"] if ended else {}
        if requested["payload"]["runner"]["channel"] == "dsh" and (did in folded.reconciled_ids or (ended and not excerpt.get("envelope_sha256"))): return self._remote_pause(at, target, dispatch_id=did)
        if ended and (disposition or excerpt.get("reason") != STALE or self._stalls(target) >= MAX_STALLS): return self._stray(at, events, target) or self._terminal(at, events, requested, ended, disposition=disposition)
    def _breaker_pause(self, at, target):
        dec = self.budget.on_inflight_settled(now=at); self._breaker_note(dec, at)
        brief = dec.brief or self.budget.read().duty.last_brief
        ev = [self.budget.write_brief(brief), supervisor_budget.BUDGET_PATH.as_posix()] if brief else [supervisor_budget.BUDGET_PATH.as_posix()]
        return self.pause("duty_breaker", at, target, "duty dispatch breaker paused; awaiting operator resume", evidence=ev)
    def _launch(self, at, target, *, expected_head=None, **redispatch):
        if expected_head == "": raise _invalid("task or terminal approval changed while preparing the dispatch")
        if not self.budget.can_dispatch(): return self._breaker_pause(at, target)
        run_id, dispatch_id, guidance = uuid4().hex, "D-" + uuid4().hex, f"dispatch/{target}/task_guidance.md"
        run = self.prepare(self.root, lambda: at, dispatch_id=dispatch_id, run_id=run_id, guidance=_read(self.root, guidance).decode() if (self.root / guidance).exists() else "", **redispatch)
        if run.route["target"] != target or (expected_head is not None and run.head_hash != expected_head): raise _invalid("task or terminal approval changed while preparing the dispatch")
        if run.group is None: return self.pause("channel_deferred", at, target, "no available non-cooled channel group")
        timeout = channel_adapter.MAX_WALL_S if run.group["timeout_s"] is None else run.group["timeout_s"]
        self.budget.prepare_run(dispatch_id=run.dispatch_id, run_id=run.run_id, target=target, worker_type=run.route["worker_type"], started_at=at.isoformat(), timeout_s=timeout, grace_s=self.grace_s)
        self.active = self.start(run, at, self.pool)
        self._breaker_note(self.budget.start_run(dispatch_id=run.dispatch_id, run_id=run.run_id, target=target, worker_type=run.route["worker_type"], started_at=self.active.started["at"], timeout_s=timeout, grace_s=self.grace_s, now=at, replace_stale=True, summary={"dispatch_id": run.dispatch_id, "target": target})[1], at)
        return {"action": "dispatch", "target": target, "dispatch_id": dispatch_id}
    def _remote_pause(self, at, target, *, dispatch_id=None):
        rw = (dispatch_id, t.wake_id) if (dispatch_id and (t := self.budget.read().active) is not None and t.dispatch_id == dispatch_id and t.wake_id) else None
        return self.pause(REMOTE_UNCONFIRMED, at, target, "remote DSH worker termination is unverified", replace_wake=rw)
    def _check_budget(self, active, at, *, paused):
        run, started, tracked = active.run, active.started, self.budget.read().active
        if tracked is None or tracked.dispatch_id != run.dispatch_id:
            timeout = channel_adapter.MAX_WALL_S if run.group["timeout_s"] is None else run.group["timeout_s"]
            tracked, dec = self.budget.start_run(dispatch_id=run.dispatch_id, run_id=run.run_id, target=run.route["target"], worker_type=run.route["worker_type"], started_at=started["at"], timeout_s=timeout, grace_s=self.grace_s, now=at, replace_stale=True, summary={"dispatch_id": run.dispatch_id, "target": run.route["target"]}); self._breaker_note(dec, at)
        if paused and tracked.status == "running" and tracked.pending_action is None: return None
        need_ev = tracked.status == "wake_pending" or (tracked.status == "running" and worker_budget.budget_exceeded(tracked.started_at, tracked.effective_budget_s, now=at))
        snap, stream, ev = _live_evidence(self.root, run.run_dir) if need_ev else (None, b"", None)
        self.loop.lock.verify_live()
        try: dec = self.budget.evaluate(now=at, status_snapshot=snap, stream_bytes=stream, evidence_paths=ev, write_wake=True)
        except (OSError, supervisor_budget.BudgetError) as exc:
            self.loop.ops_log.append("error", "supervisor.budget.wake_publish_failed", at=at, data={"dispatch_id": run.dispatch_id, "code": getattr(exc, "code", WAKE_INVALID), "reason": str(exc)})
            return {"action": "wake_retry_pending", "dispatch_id": run.dispatch_id}
        if dec.action == "wake": return self._push_wake(dec.wake_packet, at)
        if dec.action in ("kill_pending", "killed", "reclaim_unreachable"):
            active.reclaim_reason = "reclaimed_unreachable" if dec.action == "reclaim_unreachable" else "killed"
            active.control.cancel()
            if active.reclaim_reason == "reclaimed_unreachable":
                self.loop.ops_log.append("warn", "supervisor.budget.reclaimed", at=at, data={"dispatch_id": run.dispatch_id, "reason": active.reclaim_reason})
                return {"action": "reclaiming", "reason": active.reclaim_reason}
            wait_futures((active.future,), timeout=0.5)
            return None if active.future.done() else {"action": "reclaiming", "reason": active.reclaim_reason}
        return None
    def _poll(self, at, events, *, paused=False):
        active = self.active; run, started = active.run, active.started
        if not active.future.done():
            if active.stalled or active.reclaim_reason: return {"action": "reclaiming"} | ({"reason": active.reclaim_reason} if active.reclaim_reason else {})
            last_activity = started["at"]
            with suppress(FileNotFoundError): last_activity = worker_status.read_status(run.run_dir).last_activity
            if process_tree.reclaim_if_stalled(active.control, last_activity, self.loop.config.stall_timeout_s, now=at):
                active.stalled = True; self.loop.ops_log.append("warn", "supervisor.worker.stalled", at=at, data={"code": STALE, "dispatch_id": run.dispatch_id}); return {"action": "reclaiming"}
            if (res := self._check_budget(active, at, paused=paused)) is not None: return res
            if not active.future.done(): return {"action": "paused" if paused else "in_flight"}
        if active.control.error is not None: raise _invalid(f"process-tree owner failed: {active.control.error}")
        active.future.result()
        if not active.stalled and not active.reclaim_reason and (tracked := self.budget.read().active) is not None and tracked.dispatch_id == run.dispatch_id and tracked.status in ("killed", "reclaimed_unreachable"): active.reclaim_reason = tracked.status
        if active.stalled or active.reclaim_reason:
            if run.group["channel"] == "dsh": self.active = None; return self._remote_pause(at, run.route["target"], dispatch_id=run.dispatch_id)
            excerpt = {"reason": STALE, "cooled_priority": run.group["priority"]} if active.stalled else {"reason": active.reclaim_reason, "terminal_state": active.reclaim_reason}
            with self.store.locked():
                gate_at, visible, current = self.store.gate_view(lambda: at)
                if ledger_time_view.classify_suffix(current, visible, relevant=lambda row: supervisor_judge.ledger_drift(row, target=run.route["target"], dispatch_id=run.dispatch_id, history=current), same_write=lambda row: row["type"] == dispatch.ENDED and row["payload"]["dispatch_id"] == run.dispatch_id)[0] != "clear": return {"action": "in_flight"}
                if (existing := supervisor_resume.dispatch_event(visible, dispatch.ENDED, run.dispatch_id)) is None:
                    self.store.append(dispatch.ENDED, ACTOR, started["object"], {"dispatch_id": run.dispatch_id, "outcome": "timeout", "exit_code": None, "error_class": None, "excerpt": excerpt, "tier": 1, "blocked_code": None}, at=self.store.legacy_stamp(gate_at.isoformat()), locked=True)
            self.active = None
            if existing is not None and existing["payload"].get("outcome") != "timeout": return self._finish_terminal(at, run.dispatch_id, existing, paused=paused)
            if active.stalled:
                self._finish_budget(run.dispatch_id, at)
                count = self._stalls(run.route["target"]) + 1
                self._set_stalls(run.route["target"], count, at)
                return self.pause(STALE, at, run.route["target"], "consecutive silent process trees reclaimed") if count >= MAX_STALLS else {"action": "channel_cooled", "code": STALE}
            reason = active.reclaim_reason; self._finish_budget(run.dispatch_id, at, ending=None)
            if reason == "killed": self.budget.confirm_killed(run.dispatch_id, now=at); self.loop.request_stop(); return {"action": "killed", "target": run.route["target"], "dispatch_id": run.dispatch_id}
            tracked = self.budget.read().active
            rw = (run.dispatch_id, tracked.wake_id) if (tracked is not None and tracked.dispatch_id == run.dispatch_id and tracked.wake_id) else None
            return self.pause(reason, at, run.route["target"], "supervisor unreachable and timeout_s reached", evidence=[supervisor_budget.BUDGET_PATH.as_posix()], replace_wake=rw)
        if (ended := self._consume(at, events, run.dispatch_id, run.run_id)) is None: return {"action": "in_flight"}
        self.active = None; return self._finish_terminal(at, run.dispatch_id, ended, paused=paused)
    def _finish_terminal(self, at, did, ended, *, paused=False):
        events = supervisor_resume.aware_events_up_to(self.store.verified_events(), at := ledger_time_view.observation_at(at, ended["at"]))
        requested = supervisor_resume.dispatch_event(events, dispatch.REQUESTED, did)
        if requested is None or (ended := supervisor_resume.dispatch_event(events, dispatch.ENDED, did)) is None: return {"action": "in_flight"}
        if ending := supervisor_judge.resident_end_type(events, did): self._finish_budget(did, at, ending=ending)
        if (self.root / STALL_PATH).exists(): self._set_stalls(requested["payload"]["target"], 0, at)
        if paused and ended["payload"]["excerpt"].get("terminal_state") == supervisor_resume.PROPOSE_PENDING:
            with suppress(supervisor_budget.BudgetError), self.budget._locked() as pinned: (supervisor_budget._unlink_pinned(pinned, WAKE_PATH.name, supervisor_budget._WAKE_LOGICAL) if (w := supervisor_budget._read_wake_pinned(pinned)) and w.get("trigger") == supervisor_resume.PROPOSE_PENDING and w.get("target") == requested["payload"]["target"] and not w.get("proposal_id") and not w.get("wake_id") else None)
        if paused and (self.root / WAKE_PATH).is_file(): self.loop.request_stop(); return {"action": "paused", "wake_packet": WAKE_PATH.as_posix()}
        return self._terminal(at, events, requested, ended, check_signals=True)
    def _consume(self, at, events, did, run_id):
        if (meta := supervisor_loop.read_inflight_meta(self.root, did, run_id)) is not None and (snapshot := supervisor_loop._find_envelope(self.root, did, meta)) is not None:
            with self.store.locked():
                gate_at, visible, current = self.store.gate_view(lambda: at)
                if (requested := supervisor_resume.dispatch_event(events, dispatch.REQUESTED, did)) is None: requested = supervisor_resume.dispatch_event(events := visible, dispatch.REQUESTED, did)
                same_write = lambda row: row["type"] == dispatch.ENDED and row["payload"]["dispatch_id"] == did
                if _verify_no_drift_check(self.root, events, visible, current, target=_bound_attempt(events, requested).request["payload"]["target"], dispatch_id=did, same_write=same_write): return None
                if ended := supervisor_resume.dispatch_event(events, dispatch.ENDED, did): return ended
                actions = supervisor_reconcile.SupervisorReconcile().plan(visible, envelopes={did: snapshot}, inflight={did: meta}, reconcile_at=gate_at.isoformat(), defer_early=True)
                if action := next((row for row in actions if row.dispatch_id == did and row.kind == "record_ended"), None):
                    return self.store.append(action.event_type, ACTOR, action.obj, action.payload, at=self.store.legacy_stamp(action.event_at), locked=True)
        elif self.active is not None: raise _invalid("worker returned without an envelope")
    def _terminal(self, at, visible, requested, ended, *, disposition=None, check_signals=False):
        target, excerpt = requested["payload"]["target"], ended["payload"]["excerpt"]; trigger = excerpt.get("terminal_state", "channel_failure"); trigger = trigger if isinstance(trigger, str) else "channel_failure"
        if trigger in supervisor_resume.RESUMABLE_TERMINALS and disposition is None: disposition = supervisor_resume.paused_disposition(visible, requested, ended, _bound_attempt(visible, requested).pin)
        history = supervisor_resume.terminal_signal_history(visible, requested=requested, ended=ended) if disposition and disposition.approved else visible
        if (check_signals or trigger == "ready_to_accept") and (pause := self._dispatch_signal(at, history, requested, disposition, ended)): return pause
        if disposition and (disposition.next_action == "dispatch" or disposition.state == supervisor_resume.Disposition.ALREADY_RESUMED): return None
        if trigger == "channel_deferred" and requested["payload"]["runner"]["channel"] == "dsh": return self._remote_pause(at, target, dispatch_id=requested["payload"]["dispatch_id"])
        return self._advance(at, visible, requested, ended) if trigger == "ready_to_accept" else self.pause(trigger, at, target, "terminal worker result requires attention", evidence=[path] if (path := excerpt.get("envelope_path")) else None, **({"dispatch_id": requested["payload"]["dispatch_id"], "proposal_id": disposition.proposal_id} if disposition else {}))
    def _advance(self, at, events, requested, ended):
        attempt = _bound_attempt(events, requested); pin, task_state = attempt.pin, attempt.state
        payload = requested["payload"]; did, target, started = payload["dispatch_id"], payload["target"], supervisor_resume.dispatch_event(events, dispatch.STARTED, payload["dispatch_id"])
        task = next((task for task in ledger_view._registered_contract(self.root, asdict(pin))["tasks"] if task["task_id"] == target.split("/")[1]), None)
        if task is None: raise _invalid("dispatch has no matching drawing pin and task")
        read = lambda relative, limit=65536: _read(self.root, relative, limit)
        path, base, report_path, receipt, report_sha, receipt_sha = worker_runtime.terminal_submission_evidence(read, events, requested, started, ended)
        if receipt["propose"]: return self.pause("propose_pending", at, target, "worker has unresolved proposals", evidence=[path])
        artifact = code_bundle.task_path(target)
        submission = {key: payload[key] for key in ("dispatch_id", "worker_type", "artifact_kind", "stage")} | {"receipt": receipt, "artifact": {"path": artifact, "sha256": receipt["artifact"]["hash"]}}
        bound_artifact = submit._artifact(self.root, submission)
        report_doc, digest, _ = submit._report(self.root, submission | {"report_path": report_path}, "code", bound_artifact, dispatch=did)
        if digest != report_sha: raise _invalid("report changed during validation")
        submit._check_receipt_report(receipt, digest)
        review_key = submit._code_review_key(submission, bound_artifact)
        registered = submit._code_review_request(events, *review_key) if task_state != "active" else None
        kind = "task.completed" if task_state == "active" else "task.accepted" if registered else "review.requested"
        same_write = lambda row: row["type"] == kind and (submit._code_review_request([row], *review_key) is not None if kind == "review.requested" else supervisor_resume.projection.same_task_write(row, target, pin.revision, review_key[0] if registered else None))
        steps = [step for step in task.get("steps", ()) if step.get("run")]; gates = [step["run"] for step in steps]
        failed = report_doc["conclusion"] == "fail"
        with self.store.locked():
            replay, _ = ledger_time_view.classify_suffix(self.store._write_history(), events, relevant=lambda row: False, same_write=same_write)
            if replay == "defer": return {"action": "in_flight"}
            if failed or (gates and report_doc["findings"]):
                stamp, visible, _ = self.store.gate_view(lambda: at)
                argued, blockers, _ = submit.classify_code_findings(report_doc["findings"], stamp, visible, report_path, digest, did)
                if failed or argued or blockers:
                    return self.pause("argue_pending" if argued else "repair", stamp, target, "; ".join(argued or blockers) or "review concluded fail", evidence=[report_path])
        if receipt["gates"] and self.gate_receipts(self.root / base, gates) != receipt["gates"]: raise _invalid("worker gate reference changed after receipt creation")
        digests = {path: ended["payload"]["excerpt"]["envelope_sha256"], f"{base}/receipt.json": receipt_sha or sha256_hex(read(f"{base}/receipt.json")), report_path: digest}
        for idx, (step, gate) in enumerate(zip(steps, gates)):
            if step.get("intent") == "red" or gate["expect_exit"] != 0:
                verified, err = worker_receipt._verify_red_evidence(self.root, target, gate, artifact, receipt["gates"][idx] if idx < len(receipt["gates"]) else None, read=read)
                if err: return self.pause(RED_MISSING, at, target, err, evidence=[path])
                self.loop.ops_log.append("info", "supervisor.gate.red_verified", at=at, data={"dispatch_id": did, "gate": gate["id"], "evidence": verified[0], "sha256": verified[1]}); continue
            actual, output = process_tree.run_registered_gate(self.root, gate, payload["timeout_s"])
            self.loop.ops_log.append("info", "supervisor.gate.executed", at=at, data={"dispatch_id": did, "gate": gate["id"], "exit_code": actual, "output": output})
            if actual != gate["expect_exit"]: return self.pause(WAKE_INVALID, at, target, f"gate {gate['id']} exited {actual}; expected {gate['expect_exit']}")
        with self.store.locked():
            stamp, visible, current = self.store.gate_view(lambda: at)
            if _verify_no_drift_check(self.root, events, visible, current, target=target, dispatch_id=did, digests=digests, same_write=same_write): return {"action": "in_flight"}
            argued, blockers, debts = submit.classify_code_findings(report_doc["findings"], stamp, visible, report_path, digest, did)
            if not argued and not blockers:
                submit._release_basis(report_doc)
                if issue := review_inputs.code_handoff_issue(receipt, [fid for fid, _ in debts]): raise submit.SubmitError("E_FIELD_OUT_OF_RANGE", issue)
                if task_state == "active":
                    submit.accept_code(self.root, submission, actor=ACTOR, events=visible)
                    self._append_task_event("task.completed", target, stamp, revision=pin.revision)
                    return {"action": "complete", "target": target}
                if registered is None:
                    submit.register_code_review(self.root, self.store, submission, actor=ACTOR, events=visible, at=self.store.legacy_stamp(stamp.isoformat()), current=current)
                    return {"action": "reviewing", "target": target}
                accepted = submit.accept_code(self.root, submission | {"status": "reviewing", "report_path": report_path}, actor=ACTOR, events=visible)
                if accepted["report_sha256"] != digest: raise _invalid("report changed during acceptance")
                if debts:
                    due = (stamp.astimezone(supervisor_queue.QUEUE_TZ).date() + timedelta(days=30)).isoformat()
                    review_debt.add_rows(self.root, [review_debt.code_handoff_row(did, target, fid, row, due) for fid, row in debts])
                self._append_task_event("task.accepted", target, stamp, revision=pin.revision, review_id=f"code:{did}")
                return {"action": "accept", "target": target, "report_sha256": digest}
        return self.pause("argue_pending" if argued else "repair", stamp, target, "; ".join(argued or blockers), evidence=[report_path])
    def _task_event(self, kind, target, at, events, *, dispatch_id=None, digests=None, **fields):
        with self.store.locked():
            stamp, visible, current = self.store.gate_view(lambda: at)
            same_write = lambda row: row["type"] == kind and supervisor_resume.projection.same_task_write(row, target, fields.get("revision"), fields.get("review_id"))
            if _verify_no_drift_check(self.root, events, visible, current, target=target, dispatch_id=dispatch_id, digests=digests, same_write=same_write): return True
            self._append_task_event(kind, target, stamp, **fields)
    def _append_task_event(self, kind, target, stamp, *, revision=None, **extra):
        drawing_id, task_id = target.split("/"); obj = {"kind": "task", "id": target} | ({"rev": revision} if revision is not None else {})
        self.store.append(kind, ACTOR, obj, dict(task_id=task_id, drawing_id=drawing_id, **extra), at=self.store.legacy_stamp(stamp.isoformat()), locked=True)
def _verify_no_drift_check(root, events, visible, current, *, target, dispatch_id=None, digests=None, same_write):
    for rel, expected in (digests or {}).items():
        if sha256_hex(_read(root, rel)) != expected: raise _invalid(f"evidence changed during validation: {rel}")
    if current[:len(events)] != events: raise _invalid("ledger history diverged during task validation")
    if supervisor_queue.drawing_facts(current).active != supervisor_queue.drawing_facts(events).active: raise _invalid("active drawing pin changed during task validation")
    req = supervisor_resume.dispatch_event(events, dispatch.REQUESTED, dispatch_id) if dispatch_id else None
    closed = {row["payload"].get("note_seq") for row in visible if row["type"] == "note.closed"}
    def relevant(row):
        return supervisor_judge.ledger_drift(row, target=target, dispatch_id=dispatch_id, history=current) or (row["type"] == "note.recorded" and row["payload"].get("kind") == "risk" and row["payload"].get("affects_current") is True and row["seq"] not in closed and (req is None or row["seq"] > req["seq"]))
    state, fact = ledger_time_view.classify_suffix(current, events, relevant=relevant, same_write=same_write)
    if state == "conflict": raise _invalid(f"relevant ledger drift during task validation: {fact['type']}")
    if dispatch_id: _bound_attempt(events if state == "defer" else current, req)
    return state == "defer"
class _PreparingBundleState(supervisor_bundle_state.HostBundleState):
    def __init__(self, root, cleanup):
        super().__init__(root, base=supervisor_bundle._HOST_STATE_BASE)
        self.cleanup = cleanup
    def _write_signed(self, filename, body, **options):
        created = super()._write_signed(filename, body, **options)
        if created: self.cleanup.callback((self.state_dir(create=False) / filename).unlink, missing_ok=True)
        return created
def start_dispatch(root, store, run, at, pool, now, execute, *, grace_s=supervisor_budget.DEFAULT_GRACE_S):
    group = run.group; timeout = channel_adapter.MAX_WALL_S if group["timeout_s"] is None else group["timeout_s"]
    prompt, raw = run.run_dir / "prompt.txt", run.prompt.encode("utf-8")
    runner = dispatch.Runner(*(group[key] for key in ("channel", "provider", "model", "effort")), run_id=run.run_id, group_id=content_hash({key: group[key] for key in ("channel", "provider", "model", "effort")}))
    spec = dispatch.DispatchSpec(run.dispatch_id, "worker", run.route["target"], runner, timeout, prompt.relative_to(root).as_posix(), sha256_hex(raw), worker_type=run.route["worker_type"], artifact_kind=run.route["artifact_kind"], stage=submit.STAGE_CHAIN["code"][0])
    dispatch.check_axes(spec.worker_type, spec.artifact_kind, spec.stage, spec.stage)
    with ExitStack() as cleanup:
        run.run_dir.mkdir(parents=True, exist_ok=False)
        cleanup.callback(run.run_dir.rmdir)
        cleanup.callback(prompt.unlink, missing_ok=True)
        with prompt.open("xb") as handle: handle.write(raw)
        wrapped = supervisor_bundle.wrap_execute(root, run, execute, store=store, state=_PreparingBundleState(root, cleanup))
        with store.locked():
            if store.last(locked=True)["hash"] != run.head_hash: raise ValueError("ledger advanced while preparing the worker prompt")
            stamp = dispatch.check_request_gates(root, spec, store, clock=at.isoformat)
            cleanup.callback(supervisor_loop.write_inflight_meta(root, run.dispatch_id, run_id=run.run_id, pid=None if group["channel"] == "dsh" else os.getpid(), exclusive=True).unlink, missing_ok=True)
            try: requested = dispatch.request(store, spec, store.legacy_stamp(stamp), actor=ACTOR, fields={"config_digest": run.config_digest}, locked=True)
            finally:
                if not store._physical_tail_matches(run.head_hash): cleanup.pop_all()  # The HEAD cache may lag a partial write.
            started = store.append(dispatch.STARTED, ACTOR, requested["object"], {"dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256, "group_id": runner.group_id, "config_digest": run.config_digest, "runner": spec.runner.as_payload()}, at=store.legacy_stamp(stamp), locked=True)
    control = process_tree.TreeControl()
    return ActiveRun(run, started, control, pool.submit(wrapped, replace(run, group=dict(group) | {"timeout_s": timeout if group["channel"] == "dsh" else None}), now, started=started, control=control))
def queue_tick(runtime, wake, tick, at):
    if not runtime.closed and not runtime.queue.path.exists(): return None
    decision = runtime.tick()
    if decision.action not in ("standby", "close"): return None
    data = {"action": decision.action, "tick": tick}
    if decision.action == "close": wake.publish(supervisor_close_packet.build(runtime.events, at, decision=decision), at); data.update(stage="close", wake_packet=WAKE_PATH.as_posix())
    wake.loop.ops_log.append("info", "supervisor.queue.exhausted", at=at, data=data); wake.loop.request_stop(); return data
