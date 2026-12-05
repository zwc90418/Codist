"""One machine action per tick; terminal facts and process ownership stay separate."""
from __future__ import annotations
import json, os, subprocess, time
from concurrent.futures import ThreadPoolExecutor, wait as wait_futures
from contextlib import suppress
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4
from . import channel_adapter, code_bundle, dispatch, dsh_bridge, ledger_view, next_model, process_tree, review_debt, submit, supervisor_budget, supervisor_bundle, supervisor_bundle_state, supervisor_close_packet, supervisor_judge, supervisor_loop, supervisor_queue, supervisor_reconcile, worker_budget, worker_receipt, worker_status
from .canonical import canonical_bytes, content_hash, sha256_hex
from .worker_receipt import _parse_red_records, _verify_red_evidence
WAKE_PATH, STALL_PATH, STALL_SCHEMA, ACTOR = supervisor_queue.WAKE_PATH, supervisor_loop.SUPERVISOR_DIR / "stall.json", "codist/supervisor-stall@1", {"role": "supervisor", "id": "codist.supervisor"}
WAKE_INVALID, STALE, RED_MISSING = "E_SUPERVISOR_WAKE_INVALID", "E_PROGRESS_STALE", "red_evidence_missing"
MAX_STALLS, REMOTE_UNCONFIRMED, _BIND_ROOT = 2, "remote_unconfirmed", object()
def _invalid(message): return supervisor_loop.SupervisorLoopError(WAKE_INVALID, "/run/inbox", message)
def _read(root, relative, limit=65536):
    parts = supervisor_reconcile.validate_rel_posix_dir(relative, "/evidence"); result = supervisor_loop._read_safe_bytes(root, tuple(parts.split("/")), f"/{relative}", limit=limit)
    if result is None or len(result[0]) > limit: raise _invalid(f"evidence unavailable: {relative}")
    return result[0]
def _event(events, kind, did): return next((row for row in reversed(events) if row["type"] == kind and row["payload"]["dispatch_id"] == did), None)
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
        self.stalls = count
        supervisor_loop._write_atomic_pinned(self.loop.lock.verify_live(), STALL_PATH.name, canonical_bytes({"schema": STALL_SCHEMA, "target": target, "count": count, "updated_at": at.isoformat()}) + b"\n", STALL_PATH.as_posix())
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
    def pause(self, trigger, at, subject, reason, *, evidence=None, replace_wake=None, dispatch_id=None):
        return self.publish({"schema": "codist/supervisor-wake@1", "stage": "dispatch", "trigger": trigger, "at": at.isoformat(), "target": subject, "reason": reason, "actions": ["inspect", "repair", "continue"], "evidence": evidence or ["run/supervisor/ops.jsonl"]} | ({"dispatch_id": dispatch_id} if dispatch_id else {}), at, replace_wake=replace_wake)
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
        folded = supervisor_reconcile.fold_dispatch_states(events); in_flight = {row.dispatch_id: row for row in folded.in_flight}
        states, attempts = supervisor_judge.resident_attempts(events, folded) if pin else ({}, {})
        tracked = self.budget.read().active if self.active is None else None
        if tracked and ((ending := supervisor_judge.resident_end_type(events, tracked.dispatch_id)) or tracked.status == "killed"): self._finish_budget(tracked.dispatch_id, at, ending=ending); tracked = self.budget.read().active
        budget_claimed = tracked is not None and tracked.is_active
        owners = {attempt.request["payload"]["dispatch_id"]: attempt for attempt in attempts.values()}
        for orphan in folded.in_flight:
            if orphan.channel in (None, "dsh") or (self.active is not None and orphan.dispatch_id == self.active.run.dispatch_id) or ((owner := owners.get(orphan.dispatch_id)) and owner.phase is not supervisor_judge.AttemptPhase.RETIRED): continue
            if _event(events, dispatch.REQUESTED, orphan.dispatch_id)["payload"]["kind"] != "worker": continue
            reason = owner.refusal if owner else "no matching resident request"
            self.loop.ops_log.append("error", "supervisor.wake.rejected", at=at, data={"code": WAKE_INVALID, "dispatch_id": orphan.dispatch_id, "target": orphan.target, "reason": reason}); return self.pause(WAKE_INVALID, at, orphan.target, reason, dispatch_id=orphan.dispatch_id)
        if self.active is not None: return self._dispatch_signal(at, events, _event(events, dispatch.REQUESTED, self.active.run.dispatch_id)) or self._poll(at, events)
        for attempt in attempts.values():
            requested = attempt.request; did, target = requested["payload"]["dispatch_id"], requested["payload"]["target"]
            if attempt.phase is not supervisor_judge.AttemptPhase.RETIRED and (pause := self._dispatch_signal(at, events, requested)): return pause
            if (attempt.refusal or did in in_flight) and (pause := self._stray(at, events, target)): return pause
            if attempt.can_consume and (orphan := in_flight.get(did)):
                if not budget_claimed and (started := _event(events, dispatch.STARTED, did)):
                    p = requested["payload"]; self.budget.begin_run(dispatch_id=did, run_id=orphan.run_id, target=target, worker_type=p.get("worker_type") or "code", started_at=started["at"], timeout_s=p["timeout_s"], grace_s=self.grace_s, now=at)
                    budget_claimed = True
                if result := self._consume(at, events, did, orphan.run_id):
                    events = self.store.verified_events()
                    if ending := supervisor_judge.resident_end_type(events, did): self._finish_budget(did, at, ending=ending)
                    if (self.root / STALL_PATH).exists(): self._set_stalls(target, 0, at)
                    return self._terminal(at, events, requested, result)
            elif attempt.can_settle and (settled := self._settle(at, events, requested, folded)): return settled
        if in_flight: return self._remote_pause(at, remote.target, dispatch_id=remote.dispatch_id) if (remote := next((row for row in folded.in_flight if row.channel == "dsh"), None)) else {"action": "in_flight"}
        try: raw = supervisor_loop._read_safe_bytes(self.root, supervisor_judge.REDISPATCH_LIST, supervisor_judge.REDISPATCH_PATH, code=supervisor_judge.FIELD_RANGE) if pin else None
        except OSError as exc: raise supervisor_loop.SupervisorLoopError(supervisor_judge.FIELD_RANGE, supervisor_judge.REDISPATCH_PATH, str(exc)) from exc
        facts = self.collect_facts(self.root, events=events) if pin else {}; explicit = supervisor_judge.select_redispatch_candidate(raw[0], pin, facts.get("active_contract"), facts.get("current_task")) if raw is not None else None
        stage = "dispatch" if explicit else next_model.select_stage(facts) if pin else None
        if stage == "close": return self.publish(supervisor_close_packet.build(events, at, facts=facts, pin=pin), at)
        if stage != "dispatch": return None
        target, current = explicit[0] if explicit else next_model.route_fields(stage, facts).get("target"), facts.get("current_task") or {}
        if not explicit and (facts.get("drawing_drift") or not facts.get("drawing") or (facts["drawing"]["id"], facts["drawing"]["revision"]) != (pin.drawing_id, pin.revision)):
            return self.pause(WAKE_INVALID, at, target, "active drawing does not match the verified next route")
        if target is None:
            waiting = [task for task, state in facts["task_states"].items() if state in ("completed", "repairing", "blocked")]
            if len(waiting) == 1 and facts["task_states"][waiting[0]] != "blocked":
                block = ledger_view._registered_contract(self.root, asdict(pin)); current = next(task for task in block["tasks"] if task["task_id"] == waiting[0]); target = f"{pin.drawing_id}/{current['task_id']}"
            elif not waiting and (candidate := next_model._ready_task(facts)) and facts["task_states"].get(candidate["task_id"], "pending") == "pending":
                if not self.budget.can_dispatch(): return self._breaker_pause(at, f"{pin.drawing_id}/{candidate['task_id']}")
                self._task_event("task.activated", f"{pin.drawing_id}/{candidate['task_id']}", at, events); return {"action": "activate_task"}
        if target is None: return self.pause(WAKE_INVALID, at, None, "no verified ready task")
        requested = attempt.request if (attempt := attempts.get(target)) and not attempt.refusal else None
        if pause := self._dispatch_signal(at, events, requested) or self._stray(at, events, target): return pause
        if attempt and attempt.refusal == supervisor_judge.COMPLETED_REOPEN: return self.pause(WAKE_INVALID, at, target, attempt.refusal)
        state = states.get(target, "pending")
        if current.get("kind") == "repair" or state == "repairing": return self.pause("repair", at, target, "repair requires supervisor guidance")
        return self._launch(at, target, **({"dispatch_target": target, "redispatch_candidate": explicit[1]} if explicit else {})) if state == "active" else self.pause(WAKE_INVALID, at, target, "completed task has no bound dispatch")
    def _dispatch_signal(self, at, events, requested):
        if requested and (trigger := supervisor_judge.open_dispatch_signal(events, requested["seq"], target := requested["payload"]["target"])): return self.pause(trigger, at, target, "current dispatch needs operator input")
    def _stray(self, at, events, target):
        known = {row["payload"]["runner"].get("run_id") for row in events if row["type"] == dispatch.REQUESTED}
        if stray := next((path for path in (self.root / "run" / "inbox").glob("*.done.json") if path.name.removesuffix(".done.json") not in known), None): return self.pause(WAKE_INVALID, at, target, "terminal envelope has no verified dispatch", evidence=[stray.relative_to(self.root).as_posix()])
    def _settle(self, at, events, requested, folded):
        did, target = requested["payload"]["dispatch_id"], requested["payload"]["target"]; ended = _event(events, dispatch.ENDED, did); excerpt = ended["payload"]["excerpt"] if ended else {}
        if requested["payload"]["runner"]["channel"] == "dsh" and (did in folded.reconciled_ids or (ended and not excerpt.get("envelope_sha256"))): return self._remote_pause(at, target, dispatch_id=did)
        if ended and (excerpt.get("reason") != STALE or self._stalls(target) >= MAX_STALLS): return self._stray(at, events, target) or self._terminal(at, events, requested, ended)
    def _breaker_pause(self, at, target):
        dec = self.budget.on_inflight_settled(now=at); self._breaker_note(dec, at)
        brief = dec.brief or self.budget.read().duty.last_brief
        ev = [self.budget.write_brief(brief), supervisor_budget.BUDGET_PATH.as_posix()] if brief else [supervisor_budget.BUDGET_PATH.as_posix()]
        return self.pause("duty_breaker", at, target, "duty dispatch breaker paused; awaiting operator resume", evidence=ev)
    def _launch(self, at, target, **redispatch):
        if not self.budget.can_dispatch(): return self._breaker_pause(at, target)
        run_id, dispatch_id, guidance = uuid4().hex, "D-" + uuid4().hex, f"dispatch/{target}/task_guidance.md"
        run = self.prepare(self.root, lambda: at, dispatch_id=dispatch_id, run_id=run_id, guidance=_read(self.root, guidance).decode() if (self.root / guidance).exists() else "", **redispatch)
        if run.route["target"] != target: raise _invalid("task changed while preparing the dispatch")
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
        if not active.stalled and not active.reclaim_reason and (tracked := self.budget.read().active) is not None and tracked.dispatch_id == run.dispatch_id and tracked.status in ("killed", "reclaimed_unreachable"):
            active.reclaim_reason = tracked.status
        if active.stalled:
            self.active = None
            if run.group["channel"] == "dsh": return self._remote_pause(at, run.route["target"], dispatch_id=run.dispatch_id)
            self.store.append(dispatch.ENDED, ACTOR, started["object"], {"dispatch_id": run.dispatch_id, "outcome": "timeout", "exit_code": None, "error_class": None, "excerpt": {"reason": STALE, "cooled_priority": run.group["priority"]}, "tier": 1, "blocked_code": None}, at=at.isoformat())
            self._finish_budget(run.dispatch_id, at)
            count = self._stalls(run.route["target"]) + 1; self._set_stalls(run.route["target"], count, at)
            return self.pause(STALE, at, run.route["target"], "consecutive silent process trees reclaimed") if count >= MAX_STALLS else {"action": "channel_cooled", "code": STALE}
        if active.reclaim_reason:
            reason = active.reclaim_reason; self.active = None
            if run.group["channel"] == "dsh": return self._remote_pause(at, run.route["target"], dispatch_id=run.dispatch_id)
            self.store.append(dispatch.ENDED, ACTOR, started["object"], {"dispatch_id": run.dispatch_id, "outcome": "timeout", "exit_code": None, "error_class": None, "excerpt": {"reason": reason, "terminal_state": reason}, "tier": 1, "blocked_code": None}, at=at.isoformat())
            self._finish_budget(run.dispatch_id, at, ending=None)
            if reason == "killed": self.budget.confirm_killed(run.dispatch_id, now=at); self.loop.request_stop(); return {"action": "killed", "target": run.route["target"], "dispatch_id": run.dispatch_id}
            tracked = self.budget.read().active
            rw = (run.dispatch_id, tracked.wake_id) if (tracked is not None and tracked.dispatch_id == run.dispatch_id and tracked.wake_id) else None
            return self.pause(reason, at, run.route["target"], "supervisor unreachable and timeout_s reached", evidence=[supervisor_budget.BUDGET_PATH.as_posix()], replace_wake=rw)
        ended = self._consume(at, events, run.dispatch_id, run.run_id)
        if ended is None: return {"action": "in_flight"}
        self.active = None; events = self.store.verified_events()
        if ending := supervisor_judge.resident_end_type(events, run.dispatch_id): self._finish_budget(run.dispatch_id, at, ending=ending)
        if (self.root / STALL_PATH).exists(): self._set_stalls(run.route["target"], 0, at)
        if paused and (self.root / WAKE_PATH).is_file(): self.loop.request_stop(); return {"action": "paused", "wake_packet": WAKE_PATH.as_posix()}
        return self._terminal(at, events, _event(events, dispatch.REQUESTED, run.dispatch_id), ended)
    def _consume(self, at, events, did, run_id):
        requested = _event(events, dispatch.REQUESTED, did); _bound_attempt(events, requested)
        meta = supervisor_reconcile.InflightMeta(did, run_id); snapshot = supervisor_loop._find_envelope(self.root, did, meta)
        if snapshot is None:
            if self.active is not None: raise _invalid("worker returned without an envelope")
            return None
        actions = supervisor_reconcile.SupervisorReconcile().plan(events, envelopes={did: snapshot}, inflight={did: meta}, reconcile_at=at.isoformat(), defer_early=True)
        if action := next((row for row in actions if row.dispatch_id == did and row.kind == "record_ended"), None):
            return self._append_at_head(events, action.event_type, action.obj, action.payload, action.event_at, target=requested["payload"]["target"], dispatch_id=did)
    def _terminal(self, at, events, requested, ended):
        target, excerpt = requested["payload"]["target"], ended["payload"]["excerpt"]; trigger = excerpt.get("terminal_state", "channel_failure")
        if trigger == "channel_deferred" and requested["payload"]["runner"]["channel"] == "dsh": return self._remote_pause(at, target, dispatch_id=requested["payload"]["dispatch_id"])
        if trigger != "ready_to_accept":
            return self.pause(trigger, at, target, "terminal worker result requires attention", evidence=[path] if (path := excerpt.get("envelope_path")) else None)
        return self._advance(at, events, requested, ended)
    def _advance(self, at, events, requested, ended):
        attempt = _bound_attempt(events, requested); pin, task_state = attempt.pin, attempt.state
        payload = requested["payload"]; did, target, started = payload["dispatch_id"], payload["target"], _event(events, dispatch.STARTED, payload["dispatch_id"])
        task = next((task for task in ledger_view._registered_contract(self.root, asdict(pin))["tasks"] if task["task_id"] == target.split("/")[1]), None)
        if task is None: raise _invalid("dispatch has no matching drawing pin and task")
        read = lambda relative, limit=65536: _read(self.root, relative, limit)
        path, base, report_path, receipt, report_sha = worker_receipt.terminal_evidence(read, requested, started, ended)
        if receipt["propose"]: return self.pause("propose_pending", at, target, "worker has unresolved proposals", evidence=[path])
        artifact = code_bundle.task_path(target)
        submission = {key: payload[key] for key in ("dispatch_id", "worker_type", "artifact_kind", "stage")} | {"receipt": receipt, "artifact": {"path": artifact, "sha256": receipt["artifact"]["hash"]}}
        binding = submit._artifact(self.root, submission)
        report_doc, digest, _ = submit._report(self.root, submission | {"report_path": report_path}, "code", binding, dispatch=did)
        if digest != report_sha: raise _invalid("report changed during validation")
        submit._check_receipt_report(receipt, digest)
        argued, blocking, open_p2 = _classify_findings(report_doc["findings"], at, events, report_path, digest, did)
        if argued: return self.pause("argue_pending", at, target, "; ".join(argued), evidence=[report_path])
        if blocking or report_doc["conclusion"] == "fail": return self.pause("repair", at, target, "; ".join(blocking) or "review concluded fail", evidence=[report_path])
        submit._release_basis(report_doc)
        if open_p2:
            handoff = receipt["review"].get("handoff") if isinstance(receipt.get("review"), dict) else None
            if not isinstance(handoff, list): raise submit.SubmitError("E_FIELD_OUT_OF_RANGE", "receipt.review.handoff must be a list")
            listed = {item.strip() for item in handoff if isinstance(item, str) and item.strip()}
            if len({fid for fid, _ in open_p2}) != len(open_p2): raise submit.SubmitError("E_FIELD_OUT_OF_RANGE", "duplicate open P2 finding id")
            if missing := [fid for fid, _ in open_p2 if fid not in listed]: raise submit.SubmitError("E_FIELD_OUT_OF_RANGE", f"receipt.review.handoff missing open P2: {', '.join(missing)}")
        steps = [step for step in task.get("steps", ()) if step.get("run")]; gates = [step["run"] for step in steps]
        if receipt["gates"] and self.gate_receipts(self.root / base, gates) != receipt["gates"]: raise _invalid("worker gate reference changed after receipt creation")
        digests = {path: ended["payload"]["excerpt"]["envelope_sha256"], f"{base}/receipt.json": sha256_hex(_read(self.root, f"{base}/receipt.json")), report_path: digest}
        for idx, step in enumerate(steps):
            gate = step["run"]
            if step.get("intent") == "red" or gate["expect_exit"] != 0:
                verified, err = _verify_red_evidence(self.root, target, gate, artifact, receipt["gates"][idx] if idx < len(receipt["gates"]) else None, read=read)
                if err: return self.pause(RED_MISSING, at, target, err, evidence=[path])
                self.loop.ops_log.append("info", "supervisor.gate.red_verified", at=at, data={"dispatch_id": did, "gate": gate["id"], "evidence": verified[0], "sha256": verified[1]}); continue
            actual, output = process_tree.run_registered_gate(self.root, gate, payload["timeout_s"])
            self.loop.ops_log.append("info", "supervisor.gate.executed", at=at, data={"dispatch_id": did, "gate": gate["id"], "exit_code": actual, "output": output})
            if actual != gate["expect_exit"]: return self.pause(WAKE_INVALID, at, target, f"gate {gate['id']} exited {actual}; expected {gate['expect_exit']}")
        if task_state == "active":
            submit.accept_code(self.root, submission, actor=ACTOR); self._task_event("task.completed", target, at, events, dispatch_id=did, digests=digests, revision=pin.revision); return {"action": "complete", "target": target}
        review_id = f"code:{did}"
        if not any(row["type"] == "review.requested" and row["payload"]["review_id"] == review_id for row in events):
            with self.store.locked():
                current = _verify_no_drift_check(self.root, self.store, events, target=target, dispatch_id=did, digests=digests)
                submit.register_code_review(self.root, self.store, submission, actor=ACTOR, events=events, at=at.isoformat(), current=current)
            return {"action": "reviewing", "target": target}
        accepted = submit.accept_code(self.root, submission | {"status": "reviewing", "report_path": report_path}, actor=ACTOR)
        if accepted["report_sha256"] != digest: raise _invalid("report changed during acceptance")
        def land_p2():
            if at.tzinfo is None or at.utcoffset() is None: raise _invalid("acceptance timestamp requires timezone offset")
            due = (at.astimezone(supervisor_queue.QUEUE_TZ).date() + timedelta(days=30)).isoformat()
            review_debt.add_rows(self.root, [_p2_debt_row(did, target, row, due) for _, row in open_p2])
        self._task_event("task.accepted", target, at, events, dispatch_id=did, digests=digests, revision=pin.revision, review_id=review_id, before_append=land_p2 if open_p2 else None)
        return {"action": "accept", "target": target, "report_sha256": digest}
    def _task_event(self, kind, target, at, events, *, dispatch_id=None, digests=None, before_append=None, revision=None, **extra):
        drawing_id, task_id = target.split("/")
        obj = {"kind": "task", "id": target} | ({"rev": revision} if revision is not None else {})
        self._append_at_head(events, kind, obj, dict(task_id=task_id, drawing_id=drawing_id, **extra), at.isoformat(), target=target, dispatch_id=dispatch_id, digests=digests, before_append=before_append)
    def _append_at_head(self, events, kind, obj, payload, stamp, *, target=None, dispatch_id=None, digests=None, before_append=None):
        with self.store.locked():
            _verify_no_drift_check(self.root, self.store, events, target=target, dispatch_id=dispatch_id, digests=digests)
            if before_append is not None: before_append()
            return self.store.append(kind, ACTOR, obj, payload, at=stamp, locked=True)
def _finding_disputes(events, report_path, digest, did, fids):
    rpath = Path(report_path)
    scope = {report_path.casefold(), rpath.name.casefold(), rpath.stem.casefold(), f"code:{did}".casefold()}
    by_fold, disputed, closed = {}, set(), set()
    for item in fids: by_fold.setdefault(item.casefold(), []).append(item)
    for ev in events:
        if ev["type"] not in ("finding.disputed", "finding.adjudicated"): continue
        data = ev["payload"]; rid = data.get("review_id")
        if not (isinstance(rid := rid if isinstance(rid, str) and rid.strip() else (ev["object"].get("id") if isinstance(ev.get("object"), dict) and ev["object"].get("kind") == "review" else None), str) and rid.strip().casefold() in scope): continue
        fid = data.get("fid"); key = fid.strip() if isinstance(fid, str) else ""
        targets = (key,) if key in fids else tuple(by_fold.get(key.casefold(), ()))
        if not targets: continue
        if ev["type"] == "finding.disputed": disputed.update(targets); closed.difference_update(targets)
        elif len(targets) == 1 and data.get("report_sha256") == digest and data.get("verdict") in submit._CLOSING_VERDICTS:
            disputed.discard(targets[0]); closed.add(targets[0])
    return disputed, closed
def _classify_findings(findings, at, events, report_path, digest, did):
    fids = {review_debt.finding_id(row) for row in findings}
    disputed, closed = _finding_disputes(events, report_path, digest, did, fids)
    now_iso, argued, blocking, open_p2 = at.isoformat(), [], [], []
    for row in findings:
        norm = review_debt.debt_row_from_finding(row); fid = norm["id"]
        if fid in disputed or (norm["status"] == "argued" and fid not in closed): argued.append(f"{fid}: {row['message']}"); continue
        if norm["status"] == "argued": continue
        if review_debt.cleared(norm, now=now_iso) and (norm["status"] != "waived" or submit._valid_waiver(norm.get("waiver"), now=now_iso)): continue
        if norm["severity"] in review_debt.BLOCKING_SEVERITIES: blocking.append(f"{fid}: {row['message']}")
        elif norm["severity"] in review_debt.CLOSURE_DEBT_SEVERITIES: open_p2.append((fid, row))
    return argued, blocking, open_p2
def _p2_debt_row(did, target, row, due):
    fid, line = review_debt.finding_id(row), row.get("line")
    artifact = f"{target}:{row['path']}:{line}" if type(line) is int and line > 0 else f"{target}:{row['path']}"
    return {"id": f"{did}:{fid}", "severity": "p2", "status": "open", "owner": "supervisor", "due": due, "artifact": artifact, "summary": f"[{row['code']}] {row['message']}"}
def _verify_no_drift_check(root, store, events, *, target=None, dispatch_id=None, digests=None):
    for rel, expected in (digests or {}).items():
        if sha256_hex(_read(root, rel)) != expected: raise _invalid(f"evidence changed during validation: {rel}")
    current = events if store.last(locked=True)["hash"] == events[-1]["hash"] else store.verified_events()
    if len(current) < len(events) or current[:len(events)] != events: raise _invalid("ledger history diverged during task validation")
    if dispatch_id: _bound_attempt(current, _event(events, dispatch.REQUESTED, dispatch_id))
    if current is events: return current
    if supervisor_queue.drawing_facts(current).active != supervisor_queue.drawing_facts(events).active: raise _invalid("active drawing pin changed during task validation")
    for row in current[len(events):]:
        if supervisor_judge.ledger_drift(row, target=target, dispatch_id=dispatch_id, history=current): raise _invalid(f"relevant ledger drift during task validation: {row['type']}")
    return current
def start_dispatch(root, store, run, at, pool, now, execute, *, grace_s=supervisor_budget.DEFAULT_GRACE_S):
    group, stamp = run.group, at.isoformat(); timeout = channel_adapter.MAX_WALL_S if group["timeout_s"] is None else group["timeout_s"]
    prompt = run.run_dir / "prompt.txt"; run.run_dir.mkdir(parents=True, exist_ok=False); raw = run.prompt.encode("utf-8")
    with prompt.open("xb") as handle: handle.write(raw)
    group_id = content_hash({key: group[key] for key in ("channel", "provider", "model", "effort")})
    runner = dispatch.Runner(group["channel"], group["provider"], group["model"], group["effort"], run_id=run.run_id, group_id=group_id)
    spec = dispatch.DispatchSpec(run.dispatch_id, "worker", run.route["target"], runner, timeout, prompt.relative_to(root).as_posix(), sha256_hex(raw), worker_type=run.route["worker_type"], artifact_kind=run.route["artifact_kind"], stage=submit.STAGE_CHAIN["code"][0])
    wrapped = supervisor_bundle.wrap_execute(root, run, execute, store=store, state=supervisor_bundle_state.HostBundleState(root)); supervisor_loop.write_inflight_meta(root, run.dispatch_id, run_id=run.run_id, pid=None if group["channel"] == "dsh" else os.getpid())
    dispatch.check_axes(spec.worker_type, spec.artifact_kind, spec.stage, spec.stage); dispatch.review_gate(root, now=stamp); dispatch.impact_gate(root, spec, now=stamp)
    with store.locked():
        if store.last(locked=True)["hash"] != run.head_hash: raise ValueError("ledger advanced while preparing the worker prompt")
        if reason := dispatch._drawing_closed_reason(store, spec): raise ValueError(reason)
        requested = dispatch.request(store, spec, stamp, actor=ACTOR, fields={"config_digest": run.config_digest}, locked=True)
        started = store.append(dispatch.STARTED, ACTOR, requested["object"], {"dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256, "group_id": group_id, "config_digest": run.config_digest, "runner": spec.runner.as_payload()}, at=stamp, locked=True)
    exec_timeout = timeout if group["channel"] == "dsh" else None
    control, exec_run = process_tree.TreeControl(), replace(run, group=dict(group) | {"timeout_s": exec_timeout})
    return ActiveRun(run, started, control, pool.submit(wrapped, exec_run, now, started=started, control=control))
def queue_tick(runtime, wake, tick, at):
    if not runtime.closed and not runtime.queue.path.exists(): return None
    decision = runtime.tick()
    if decision.action not in ("standby", "close"): return None
    data = {"action": decision.action, "tick": tick}
    if decision.action == "close": wake.publish(supervisor_close_packet.build(runtime.events, at, decision=decision), at); data.update(stage="close", wake_packet=WAKE_PATH.as_posix())
    wake.loop.ops_log.append("info", "supervisor.queue.exhausted", at=at, data=data); wake.loop.request_stop(); return data
