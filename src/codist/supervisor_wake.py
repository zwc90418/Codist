"""One machine action per tick; terminal facts and process ownership stay separate."""
from __future__ import annotations
import json, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from . import channel_adapter, code_bundle, dispatch, dsh_bridge, ledger_view, next_model, plan_model, process_tree
from . import submit, supervisor_loop, supervisor_queue, supervisor_reconcile, worker_budget, worker_receipt, worker_status
from .canonical import canonical_bytes, content_hash, sha256_hex

WAKE_PATH, STALL_PATH = supervisor_queue.WAKE_PATH, supervisor_loop.SUPERVISOR_DIR / "stall.json"
STALL_SCHEMA, ACTOR = "codist/supervisor-stall@1", {"role": "supervisor", "id": "codist.supervisor"}
WAKE_INVALID, STALE, RED_MISSING = "E_SUPERVISOR_WAKE_INVALID", "E_PROGRESS_STALE", "red_evidence_missing"
MAX_STALLS, REMOTE_UNCONFIRMED = 2, "remote_unconfirmed"
_HEX64, _EXIT_COL, _ACTUAL_KEY, _ACTUAL_EXIT = re.compile(r"[0-9a-f]{64}"), re.compile(r"(-?\d+)"), re.compile(r"actual_exit\s*:", re.I), re.compile(r"actual_exit:\s*(-?\d+)")
_GATE_OUT, _GATE_SHA, _GATE_EXIT = re.compile(r"\bout=(run/[^\s|]+\.out)\b"), re.compile(r"\bsha256=([0-9a-f]{64})\b"), re.compile(r"\bexit=(-?\d+)\b")

def _invalid(message): return supervisor_loop.SupervisorLoopError(WAKE_INVALID, "/run/inbox", message)
def _read(root, relative, limit=65536):
    parts = supervisor_reconcile.validate_rel_posix_dir(relative, "/evidence")
    result = supervisor_loop._read_safe_bytes(root, tuple(parts.split("/")), f"/{relative}", limit=limit)
    if result is None or len(result[0]) > limit: raise _invalid(f"evidence unavailable: {relative}")
    return result[0]
def _proposal_target(row, drawing_id, task_id, target):
    data, obj = row["payload"], row["object"]
    if "drawing_id" in data or "task_id" in data: return data.get("drawing_id") in (None, drawing_id) and data.get("task_id") in (None, task_id, target)
    return obj.get("id") == target if obj.get("kind") == "task" else True
def _grant_target(data, drawing_id, task_id, target):
    grant_task = data.get("task").strip() if isinstance(data.get("task"), str) else ""
    drawings = (data.get("scope") or {}).get("drawings")
    if not grant_task or grant_task == target: return True
    return grant_task == task_id and (not drawings or drawing_id in drawings)
def _is_drift(row, *, target, dispatch_id, history=()):
    kind, obj, data = row["type"], row["object"], row["payload"]
    if kind in ("note.recorded", "note.closed", "arch.registered") or kind.startswith("review."): return False
    if target is None: return True
    drawing_id, task_id = target.split("/")
    if kind.startswith("task."):
        return obj.get("id") == target or (data.get("drawing_id") == drawing_id and data.get("task_id") in (task_id, target))
    if kind.startswith("dispatch."):
        return (dispatch_id is not None and data.get("dispatch_id") == dispatch_id) or data.get("target") == target or obj.get("id") in (dispatch_id, target)
    if kind.startswith("proposal."):
        if kind == "proposal.raised": return _proposal_target(row, drawing_id, task_id, target)
        raised = [ev for ev in history if ev["type"] == "proposal.raised" and ev["payload"].get("proposal_id") == data.get("proposal_id")]
        return not raised or any(_proposal_target(ev, drawing_id, task_id, target) for ev in raised)
    if kind == "grant.issued": return _grant_target(data, drawing_id, task_id, target)
    if kind == "grant.revoked":
        issued = [ev for ev in history if ev["type"] == "grant.issued" and ev["payload"].get("grant_id") == data.get("grant_id")]
        return not issued or any(_grant_target(ev["payload"], drawing_id, task_id, target) for ev in issued)
    return True
def _out_actual_exit(raw):
    exits = []
    for line in raw.decode("utf-8", errors="replace").lstrip("\ufeff").splitlines():
        if not (stripped := line.strip()): break
        if _ACTUAL_KEY.match(stripped): exits.append(int(match.group(1)) if (match := _ACTUAL_EXIT.fullmatch(stripped)) else None)
    return exits[0] if len(exits) == 1 else None
def _parse_red_records(root, target, gate):
    report_recs, log_recs, base, gate_id, expect = [], [], f"dispatch/{target}", gate["id"], gate["expect_exit"]
    id_pat = re.compile(rf"(?<![A-Za-z0-9]){re.escape(gate_id)}(?![A-Za-z0-9])")
    if (root / base / "report.md").exists():
        for line in _read(root, f"{base}/report.md", limit=1024 * 1024).decode("utf-8", errors="replace").splitlines():
            if "|" not in line: continue
            cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
            if len(cells) >= 4 and cells[0] == gate_id:
                out_rel, m_code, m_sha = cells[1], _EXIT_COL.match(cells[2]), _HEX64.fullmatch(cells[3])
                if not (out_rel.startswith("run/") and out_rel.endswith(".out") and m_code and m_sha): return None, None, f"malformed report.md red evidence row for {gate_id}"
                report_recs.append((out_rel, m_sha.group(0), int(m_code.group(1))))
    report_outs = {out_rel for out_rel, _, _ in report_recs}
    if (root / base / "run" / "gates.log").exists():
        for line in _read(root, f"{base}/run/gates.log", limit=1024 * 1024).decode("utf-8", errors="replace").splitlines():
            parts = [part.strip() for part in line.split("|")]
            if not parts or not parts[0] or parts[0].upper() == "ANNOTATION": continue
            m_out, m_sha, m_exit = _GATE_OUT.search(line), _GATE_SHA.search(line), _GATE_EXIT.search(line)
            if not (m_out and m_sha and m_exit): continue
            out_rel, sha, code = m_out.group(1), m_sha.group(1), int(m_exit.group(1))
            if id_pat.search(out_rel) or out_rel in report_outs or (len(parts) >= 3 and parts[2] == gate["cmd"] and code == expect): log_recs.append((out_rel, sha, code))
    return report_recs, log_recs, None
def _verify_red_evidence(root, target, gate, artifact, receipt_gate):
    gate_id, expect = gate["id"], gate["expect_exit"]
    if expect == 0: return None, f"red step {gate_id} requires non-zero expect_exit"
    if not isinstance(receipt_gate, dict) or receipt_gate.get("cmd") != gate["cmd"] or type(receipt_gate.get("exit_code")) is not int or receipt_gate["exit_code"] != expect:
        return None, f"missing or mismatched worker receipt entry for red gate {gate_id}"
    try: report_recs, log_recs, err = _parse_red_records(root, target, gate)
    except supervisor_loop.SupervisorLoopError as exc: return None, str(exc)
    if err or not report_recs or not log_recs: return None, err or f"missing historical failure record for {gate_id} in {'report.md' if not report_recs else 'gates.log'}"
    if any(code != expect for _, _, code in report_recs + log_recs): return None, f"red evidence exit code mismatch for {gate_id}"
    unique = {(out_rel, sha) for out_rel, sha, _ in report_recs + log_recs}
    if len(unique) != 1: return None, f"conflicting red evidence records for {gate_id}"
    (out_rel, sha), = unique; full_rel = f"dispatch/{target}/{out_rel}"
    try: raw = _read(root, full_rel, limit=16 * 1024 * 1024)
    except supervisor_loop.SupervisorLoopError: return None, f"missing or unreadable red evidence file: {full_rel}"
    if sha256_hex(raw) != sha: return None, f"red evidence hash mismatch for {full_rel}"
    if receipt_gate.get("output_sha256") != sha: return None, f"red evidence hash differs from worker receipt for {gate_id}"
    if (actual := _out_actual_exit(raw)) is None or actual == 0 or actual != expect: return None, f"red evidence {full_rel} actual_exit {actual} invalid (expected {expect})"
    changed = json.loads(_read(root, artifact, limit=1024 * 1024)).get("changed", ())
    impl = [rel for rel in changed if not rel.startswith("tests/")] or list(changed)
    impl_mtime = min((root / rel).stat().st_mtime_ns for rel in impl) if impl else (root / artifact).stat().st_mtime_ns
    if (root / full_rel).stat().st_mtime_ns >= impl_mtime: return None, f"red evidence {full_rel} is not older than implementation"
    return (full_rel, sha), None

def wait(root, *, timeout_s=None, sleep=time.sleep, monotonic=time.monotonic):
    deadline = None if timeout_s is None else monotonic() + timeout_s
    while True:
        try: marker = (root / WAKE_PATH).lstat()
        except FileNotFoundError: marker = None
        if marker is not None and marker.st_size:
            packet = json.loads(_read(root, WAKE_PATH.as_posix()))
            if not isinstance(packet, dict) or packet.get("schema") != "codist/supervisor-wake@1" or any(not packet.get(key) for key in ("trigger", "reason", "actions", "evidence")):
                raise _invalid("invalid wake packet")
            return packet
        if deadline is not None and monotonic() >= deadline: return None
        sleep(0.05 if deadline is None else max(0, min(0.05, deadline - monotonic())))

def dsh_transport():
    base, home, session = (os.environ.get(key) for key in ("DSH_WEB_URL", "DSH_HOME", "DSH_SESSION_ID"))
    if not (base and home and session): return None
    def push(packet):
        secret = dsh_bridge._read_secret(Path(home) / ".credentials.yaml")
        dsh_bridge.send_prompt(base, dsh_bridge.sign_cookie(base, secret), session, "Codist paused. Read " + WAKE_PATH.as_posix() + "; trigger: " + packet["trigger"], timeout=2)
    return push

@dataclass
class ActiveRun:
    run: object; started: dict; control: process_tree.TreeControl; future: object; stalled: bool = False

class WakeService:
    def __init__(self, root, loop, store, *, start, prepare, collect_facts, gate_receipts, push=None):
        self.root, self.loop, self.store, self.start, self.push = root, loop, store, start, push
        self.prepare, self.collect_facts, self.gate_receipts = prepare, collect_facts, gate_receipts
        self.pool, self.delivery, self.active, self.stalls = ThreadPoolExecutor(max_workers=2), None, None, 0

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
        payload = {"schema": STALL_SCHEMA, "target": target, "count": count, "updated_at": at.isoformat()}
        supervisor_loop._write_atomic_pinned(self.loop.lock.verify_live(), STALL_PATH.name, canonical_bytes(payload) + b"\n", STALL_PATH.as_posix())

    def publish(self, packet, at):
        supervisor_loop._write_atomic_pinned(self.loop.lock.verify_live(), WAKE_PATH.name, canonical_bytes(packet) + b"\n", WAKE_PATH.as_posix())
        if self.active is None or self.active.future.done(): self.loop.request_stop()
        if self.push is not None:
            def deliver():
                try: self.push(packet)
                except Exception:
                    self.loop.ops_log.append("warn", "supervisor.wake.push_fallback", at=at, data={"trigger": packet["trigger"], "delivery": "pull"})
                else:
                    self.loop.ops_log.append("info", "supervisor.wake.pushed", at=at, data={"trigger": packet["trigger"]})
            self.delivery = self.pool.submit(deliver)
        return {"action": "wake", "trigger": packet["trigger"], "wake_packet": WAKE_PATH.as_posix()}

    def pause(self, trigger, at, subject, reason, *, evidence=None):
        return self.publish({"schema": "codist/supervisor-wake@1", "stage": "dispatch", "trigger": trigger, "at": at.isoformat(), "target": subject, "reason": reason, "actions": ["inspect", "repair", "continue"], "evidence": evidence or ["run/supervisor/ops.jsonl"]}, at)

    def tick(self, at, events, *, drawing_active):
        try:
            if (self.root / WAKE_PATH).is_file():
                if self.active is not None and (self.active.stalled or not self.active.future.done()):
                    return self._poll(at, events, paused=True)
                self.loop.request_stop()
                return {"action": "paused", "wake_packet": WAKE_PATH.as_posix()}
            return self._tick(at, events, drawing_active) if drawing_active else None
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
            self.loop.ops_log.append("error", "supervisor.wake.rejected", at=at, data={"code": getattr(exc, "code", WAKE_INVALID), "reason": str(exc)})
            if self.active is not None and self.active.run.group["channel"] == "dsh":
                return self._remote_pause(at, self.active.run.route["target"])
            return self.pause(WAKE_INVALID, at, None, str(exc))

    def _tick(self, at, events, pin):
        folded, facts = supervisor_reconcile.fold_dispatch_states(events), self.collect_facts(self.root, events=events)
        stage = next_model.select_stage(facts)
        if stage == "close": return self.publish(supervisor_queue.close_packet(facts["milestone"], events[-1]["seq"], at), at)
        if stage != "dispatch": return None
        route = next_model.route_fields(stage, facts)
        target, current = route.get("target"), facts.get("current_task") or {}
        if facts.get("drawing_drift") or not facts.get("drawing") or (facts["drawing"]["id"], facts["drawing"]["revision"]) != (pin.drawing_id, pin.revision):
            return self.pause(WAKE_INVALID, at, target, "active drawing does not match the verified next route")
        if target is None:
            waiting = [task for task, state in facts["task_states"].items() if state in ("completed", "repairing", "blocked")]
            if len(waiting) == 1 and facts["task_states"][waiting[0]] != "blocked":
                block = ledger_view._registered_contract(self.root, {"drawing_id": pin.drawing_id, "revision": pin.revision, "drawing_hash": pin.drawing_hash})
                current = next(task for task in block["tasks"] if task["task_id"] == waiting[0])
                target = f"{pin.drawing_id}/{current['task_id']}"
            elif not folded.in_flight and not waiting and (candidate := next_model._ready_task(facts)) and facts["task_states"].get(candidate["task_id"], "pending") == "pending":
                self._task_event("task.activated", f"{pin.drawing_id}/{candidate['task_id']}", at, events)
                return {"action": "activate_task"}
        if target is None: return self.pause(WAKE_INVALID, at, None, "no verified ready task")
        activation_seq = next((row["seq"] for row in reversed(events) if row["type"] == "task.activated" and row["object"]["id"] == target), 0)
        requested = next((row for row in reversed(events) if row["type"] == dispatch.REQUESTED
                          and row["seq"] > activation_seq and row["payload"]["target"] == target and row["payload"]["runner"].get("run_id")), None)
        if requested and (trigger := self._open_signal(events, requested["seq"], target)):
            return self.pause(trigger, at, target, "current dispatch needs operator input")
        if self.active is not None: return self._poll(at, events)
        known = {row["payload"]["runner"].get("run_id") for row in events if row["type"] == dispatch.REQUESTED}
        stray = next((path for path in (self.root / "run" / "inbox").glob("*.done.json") if path.name.removesuffix(".done.json") not in known), None)
        if stray is not None:
            return self.pause(WAKE_INVALID, at, target, "terminal envelope has no verified dispatch", evidence=[stray.relative_to(self.root).as_posix()])
        if folded.in_flight:
            orphan = next((row for row in folded.in_flight if row.target == target and row.run_id), None)
            if orphan is not None and (result := self._consume(at, events, orphan.dispatch_id, orphan.run_id)):
                if (self.root / STALL_PATH).exists(): self._set_stalls(target, 0, at)
                return self._terminal(at, self.store.verified_events(), self._event(events, dispatch.REQUESTED, orphan.dispatch_id), result, current)
            if remote := next((row for row in folded.in_flight if row.channel == "dsh"), None): return self._remote_pause(at, remote.target)
            return {"action": "in_flight"}
        if requested:
            did = requested["payload"]["dispatch_id"]; ended = self._event(events, dispatch.ENDED, did)
            excerpt = ended["payload"]["excerpt"] if ended else {}
            if requested["payload"]["runner"]["channel"] == "dsh" and (did in folded.reconciled_ids or (ended and not excerpt.get("envelope_sha256"))):
                return self._remote_pause(at, target)
            if ended and (excerpt.get("reason") != STALE or self._stalls(target) >= MAX_STALLS):
                return self._terminal(at, events, requested, ended, current)
        state = plan_model.task_state(events, *target.split("/"))
        if current.get("kind") == "repair" or state == "repairing": return self.pause("repair", at, target, "repair requires supervisor guidance")
        if state != "active": return self.pause(WAKE_INVALID, at, target, "completed task has no bound dispatch")
        return self._launch(at, target)

    @staticmethod
    def _open_signal(events, after, target):
        closed = {row["payload"].get("note_seq") for row in events if row["type"] == "note.closed"}
        decided = {row["payload"].get("proposal_id") for row in events if row["type"] == "proposal.decided"}
        drawing_id, task_id = target.split("/")
        for row in events:
            if row["seq"] <= after: continue
            data = row["payload"]
            if row["type"] == "note.recorded" and row["seq"] not in closed and data["kind"] == "risk" and data["affects_current"] is True:
                return "risk_note"
            if row["type"] == "proposal.raised" and data["proposal_id"] not in decided and data.get("drawing_id") == drawing_id and data.get("task_id") in (task_id, target):
                return "propose_pending"
        return None

    @staticmethod
    def _event(events, kind, did): return next((row for row in reversed(events) if row["type"] == kind and row["payload"]["dispatch_id"] == did), None)

    def _launch(self, at, target):
        run_id, dispatch_id, guidance = uuid4().hex, "D-" + uuid4().hex, f"dispatch/{target}/task_guidance.md"
        text = _read(self.root, guidance).decode() if (self.root / guidance).exists() else ""
        run = self.prepare(self.root, lambda: at, dispatch_id=dispatch_id, run_id=run_id, guidance=text)
        if run.route["target"] != target: raise _invalid("task changed while preparing the dispatch")
        if run.group is None: return self.pause("channel_deferred", at, target, "no available non-cooled channel group")
        self.active = self.start(run, at, self.pool)
        return {"action": "dispatch", "target": target, "dispatch_id": dispatch_id}

    def _remote_pause(self, at, target): return self.pause(REMOTE_UNCONFIRMED, at, target, "remote DSH worker termination is unverified")

    def _poll(self, at, events, *, paused=False):
        active = self.active; run, started = active.run, active.started
        if not active.future.done():
            if active.stalled: return {"action": "reclaiming"}
            last_activity = started["at"]
            with suppress(FileNotFoundError): last_activity = worker_status.read_status(run.run_dir).last_activity
            if process_tree.reclaim_if_stalled(active.control, last_activity, self.loop.config.stall_timeout_s, now=at):
                active.stalled = True
                self.loop.ops_log.append("warn", "supervisor.worker.stalled", at=at, data={"code": STALE, "dispatch_id": run.dispatch_id})
                return {"action": "reclaiming"}
            if not paused and worker_budget.budget_exceeded(started["at"], self.loop.config.budget_for("code"), now=at):
                return self.pause("soft_budget", at, run.route["target"], "task budget exceeded")
            return {"action": "paused" if paused else "in_flight"}
        if active.control.error is not None: raise _invalid(f"process-tree owner failed: {active.control.error}")
        active.future.result()
        if active.stalled:
            self.active = None
            if run.group["channel"] == "dsh": return self._remote_pause(at, run.route["target"])
            self.store.append(dispatch.ENDED, ACTOR, started["object"], {
                "dispatch_id": run.dispatch_id, "outcome": "timeout", "exit_code": None, "error_class": None,
                "excerpt": {"reason": STALE, "cooled_priority": run.group["priority"]}, "tier": 1, "blocked_code": None}, at=at.isoformat())
            count = self._stalls(run.route["target"]) + 1; self._set_stalls(run.route["target"], count, at)
            if count >= MAX_STALLS: return self.pause(STALE, at, run.route["target"], "consecutive silent process trees reclaimed")
            return {"action": "channel_cooled", "code": STALE}
        ended = self._consume(at, events, run.dispatch_id, run.run_id)
        if ended is None: return {"action": "in_flight"}
        self.active = None
        if (self.root / STALL_PATH).exists(): self._set_stalls(run.route["target"], 0, at)
        updated = self.store.verified_events()
        current = self.collect_facts(self.root, events=updated).get("current_task") or {}
        return self._terminal(at, updated, self._event(updated, dispatch.REQUESTED, run.dispatch_id), ended, current)

    def _consume(self, at, events, did, run_id):
        meta = supervisor_reconcile.InflightMeta(did, run_id); snapshot = supervisor_loop._find_envelope(self.root, did, meta)
        if snapshot is None:
            if self.active is not None: raise _invalid("worker returned without an envelope")
            return None
        actions = supervisor_reconcile.SupervisorReconcile().plan(events, envelopes={did: snapshot}, inflight={did: meta}, reconcile_at=at.isoformat(), defer_early=True)
        if action := next((row for row in actions if row.dispatch_id == did and row.kind == "record_ended"), None):
            target = (self._event(events, dispatch.REQUESTED, did) or {}).get("payload", {}).get("target")
            return self._append_at_head(events, action.event_type, action.obj, action.payload, action.event_at, target=target, dispatch_id=did)

    def _terminal(self, at, events, requested, ended, current):
        target, excerpt = requested["payload"]["target"], ended["payload"]["excerpt"]
        trigger = excerpt.get("terminal_state", "channel_failure")
        if trigger == "channel_deferred" and requested["payload"]["runner"]["channel"] == "dsh": return self._remote_pause(at, target)
        if trigger != "ready_to_accept":
            path = excerpt.get("envelope_path")
            return self.pause(trigger, at, target, "terminal worker result requires attention", evidence=[path] if path else None)
        return self._advance(at, events, requested, ended, current)

    def _advance(self, at, events, requested, ended, task):
        payload = requested["payload"]; did, target = payload["dispatch_id"], payload["target"]
        started = self._event(events, dispatch.STARTED, did)
        path, base, report_path, receipt, report_sha = worker_receipt.terminal_evidence(lambda relative, limit=65536: _read(self.root, relative, limit), requested, started, ended)
        if worker_budget.budget_exceeded(started["at"], self.loop.config.budget_for("code"), now=datetime.fromisoformat(ended["at"])):
            return self.pause("soft_budget", at, target, "task budget exceeded", evidence=[path])
        if receipt["propose"]: return self.pause("propose_pending", at, target, "worker has unresolved proposals", evidence=[path])
        artifact = code_bundle.task_path(target)
        submission = {key: payload[key] for key in ("dispatch_id", "worker_type", "artifact_kind", "stage")} | {"receipt": receipt, "artifact": {"path": artifact, "sha256": receipt["artifact"]["hash"]}}
        binding = submit._artifact(self.root, submission)
        report_doc, digest, _ = submit._report(self.root, submission | {"report_path": report_path}, "code", binding, dispatch=did)
        if digest != report_sha: raise _invalid("report changed during validation")
        submit._check_receipt_report(receipt, digest)
        blocking = [f"{row['id']}: {row['message']}" for row in report_doc["findings"] if row["severity"] in ("P0", "P1", "P2")]
        if report_doc["conclusion"] == "fail" or blocking:
            return self.pause("repair", at, target, "; ".join(blocking) or "review concluded fail", evidence=[report_path])
        submit._release_basis(report_doc)
        steps = [step for step in task.get("steps", ()) if step.get("run")]; gates = [step["run"] for step in steps]
        if receipt["gates"] and self.gate_receipts(self.root / base, gates) != receipt["gates"]: raise _invalid("worker gate reference changed after receipt creation")
        digests = {path: ended["payload"]["excerpt"]["envelope_sha256"], f"{base}/receipt.json": sha256_hex(_read(self.root, f"{base}/receipt.json")), report_path: digest}
        for idx, step in enumerate(steps):
            gate = step["run"]
            if step.get("intent") == "red" or gate["expect_exit"] != 0:
                verified, err = _verify_red_evidence(self.root, target, gate, artifact, receipt["gates"][idx] if idx < len(receipt["gates"]) else None)
                if err: return self.pause(RED_MISSING, at, target, err, evidence=[path])
                self.loop.ops_log.append("info", "supervisor.gate.red_verified", at=at, data={"dispatch_id": did, "gate": gate["id"], "evidence": verified[0], "sha256": verified[1]})
                continue
            actual, output = process_tree.run_registered_gate(self.root, gate, payload["timeout_s"])
            self.loop.ops_log.append("info", "supervisor.gate.executed", at=at, data={"dispatch_id": did, "gate": gate["id"], "exit_code": actual, "output": output})
            if actual != gate["expect_exit"]: return self.pause(WAKE_INVALID, at, target, f"gate {gate['id']} exited {actual}; expected {gate['expect_exit']}")
        task_state = plan_model.task_state(events, *target.split("/"))
        if task_state == "active":
            submit.accept_code(self.root, submission, actor=ACTOR)
            self._task_event("task.completed", target, at, events, dispatch_id=did, digests=digests)
            return {"action": "complete", "target": target}
        if task_state != "completed": raise _invalid(f"cannot release task in {task_state}")
        review_id = f"code:{did}"
        if not any(row["type"] == "review.requested" and row["payload"]["review_id"] == review_id for row in events):
            with self.store.locked(): self._verify_no_drift(events, target=target, dispatch_id=did, digests=digests)
            submit.begin_code_review(self.root, submission | {"status": "completed"}, actor=ACTOR)
            return {"action": "reviewing", "target": target}
        accepted = submit.accept_code(self.root, submission | {"status": "reviewing", "report_path": report_path}, actor=ACTOR)
        if accepted["report_sha256"] != digest: raise _invalid("report changed during acceptance")
        self._task_event("task.accepted", target, at, events, dispatch_id=did, digests=digests, review_id=review_id)
        return {"action": "accept", "target": target, "report_sha256": digest}

    def _verify_no_drift(self, events, *, target=None, dispatch_id=None, digests=None):
        for rel, expected in (digests or {}).items():
            if sha256_hex(_read(self.root, rel)) != expected: raise _invalid(f"evidence changed during validation: {rel}")
        if self.store.last(locked=True)["hash"] == events[-1]["hash"]: return
        current = self.store.verified_events()
        if len(current) < len(events) or current[:len(events)] != events: raise _invalid("ledger history diverged during task validation")
        if supervisor_queue.drawing_facts(current).active != supervisor_queue.drawing_facts(events).active: raise _invalid("active drawing pin changed during task validation")
        for row in current[len(events):]:
            if _is_drift(row, target=target, dispatch_id=dispatch_id, history=current): raise _invalid(f"relevant ledger drift during task validation: {row['type']}")
    def _task_event(self, kind, target, at, events, *, dispatch_id=None, digests=None, **extra):
        drawing_id, task_id = target.split("/")
        self._append_at_head(events, kind, {"kind": "task", "id": target}, dict(task_id=task_id, drawing_id=drawing_id, **extra), at.isoformat(), target=target, dispatch_id=dispatch_id, digests=digests)
    def _append_at_head(self, events, kind, obj, payload, stamp, *, target=None, dispatch_id=None, digests=None):
        with self.store.locked():
            self._verify_no_drift(events, target=target, dispatch_id=dispatch_id, digests=digests)
            return self.store.append(kind, ACTOR, obj, payload, at=stamp, locked=True)

def start_dispatch(root, store, run, at, pool, now, execute):
    group, stamp = run.group, at.isoformat()
    timeout = channel_adapter.MAX_WALL_S if group["timeout_s"] is None else group["timeout_s"]
    prompt = run.run_dir / "prompt.txt"; run.run_dir.mkdir(parents=True, exist_ok=False); raw = run.prompt.encode("utf-8")
    with prompt.open("xb") as handle: handle.write(raw)
    group_id = content_hash({key: group[key] for key in ("channel", "provider", "model", "effort")})
    runner = dispatch.Runner(group["channel"], group["provider"], group["model"], group["effort"], run_id=run.run_id, group_id=group_id)
    spec = dispatch.DispatchSpec(run.dispatch_id, "worker", run.route["target"], runner, timeout, prompt.relative_to(root).as_posix(),
                                 sha256_hex(raw), worker_type=run.route["worker_type"], artifact_kind=run.route["artifact_kind"], stage=submit.STAGE_CHAIN["code"][0])
    supervisor_loop.write_inflight_meta(root, run.dispatch_id, run_id=run.run_id, pid=None if group["channel"] == "dsh" else os.getpid())
    dispatch.check_axes(spec.worker_type, spec.artifact_kind, spec.stage, spec.stage)
    dispatch.review_gate(root, now=stamp); dispatch.impact_gate(root, spec, now=stamp)
    with store.locked():
        if store.last(locked=True)["hash"] != run.head_hash: raise ValueError("ledger advanced while preparing the worker prompt")
        if reason := dispatch._drawing_closed_reason(store, spec): raise ValueError(reason)
        requested = dispatch.request(store, spec, stamp, actor=ACTOR, fields={"config_digest": run.config_digest}, locked=True)
        started = store.append(dispatch.STARTED, ACTOR, requested["object"], {
            "dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256,
            "group_id": group_id, "config_digest": run.config_digest, "runner": spec.runner.as_payload()}, at=stamp, locked=True)
    control = process_tree.TreeControl()
    return ActiveRun(run, started, control, pool.submit(execute, run, now, started=started, control=control))

def queue_tick(runtime, wake, tick, at):
    if not runtime.closed and not runtime.queue.path.exists(): return None
    decision = runtime.tick()
    if decision.action not in ("standby", "close"): return None
    data = {"action": decision.action, "tick": tick}
    if decision.milestone is not None:
        wake.publish(supervisor_queue.close_packet(decision.milestone, runtime.events[-1]["seq"], at), at)
        data.update(stage="close", wake_packet=WAKE_PATH.as_posix())
    wake.loop.ops_log.append("info", "supervisor.queue.exhausted", at=at, data=data); wake.loop.request_stop()
    return data
