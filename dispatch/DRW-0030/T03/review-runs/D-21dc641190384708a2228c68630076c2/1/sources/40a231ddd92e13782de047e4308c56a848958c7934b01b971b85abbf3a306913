"""用户临时单独任务（target="adhoc/<标识>"）调度与双前提写权门服务（REQ-181 / AC-207，service 层）。"""
from __future__ import annotations

import json, os, secrets, stat
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4
from zoneinfo import ZoneInfo

from . import (
    activation, agents_config, channel_adapter, channel_probe, clock, codes, dispatch,
    ledger_store, plan_model, supervisor_budget, supervisor_lease, supervisor_queue,
    supervisor_reconcile, worker_config, worker_runtime,
)
from .canonical import canonical_bytes, content_hash

ADHOC_STATE_SCHEMA, ADHOC_STATE_PATH = "codist/supervisor-adhoc@1", Path("run/supervisor/adhoc_state.json")
ADHOC_TZ, ADHOC_ACTOR, ADHOC_OBJ = ZoneInfo("Asia/Shanghai"), {"role": "supervisor", "id": "codist.supervisor"}, {"kind": "system", "id": "supervisor"}
SCOPE_DRIFT, RANGE_ERROR, CHANNEL_CONFIG, QUEUE_INVALID = "E_SCOPE_DRIFT", "E_FIELD_OUT_OF_RANGE", "E_CHANNEL_CONFIG", "E_SUPERVISOR_QUEUE_INVALID"
MAX_PROMPT_BYTES, MAX_STATE_BYTES = 1024 * 1024, 65536
Category = Literal["business_reject", "input_error", "conflict", "system_error"]
caller_from_env, DispatchError = supervisor_lease.caller_from_env, dispatch.DispatchError
WorkerRunner = Callable[[channel_probe.Group, dispatch.DispatchSpec, Path], dispatch.RawResult]


class AdhocError(ValueError):
    """结构化临时单独任务拒绝错误（business_reject / input_error / conflict / system_error）。"""
    def __init__(self, code: str, path: str, detail: str, kind: Category = "business_reject") -> None:
        self.code, self.path, self.detail, self.kind = code, path, detail, kind
        self.fix = codes.OTHER_CODES[code]["fix"] if code in codes.OTHER_CODES else (codes.CODES[code].fix if code in codes.CODES else "")
        super().__init__(f"{code}: {path}: {detail}")
    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "fix": self.fix, "kind": self.kind, "message": self.detail, "ok": False, "path": self.path}


@dataclass(frozen=True, slots=True)
class AdhocState:
    status: str = "idle"; drain_mode: str | None = None; drained_at: str | None = None
    active_drawing: dict[str, Any] | None = None; last_adhoc_dispatch_id: str | None = None
    confirm_token: str | None = None; confirmed_at: str | None = None
    confirmed_dispatch_id: str | None = None; updated_at: str | None = None; schema: str = ADHOC_STATE_SCHEMA
    def document(self) -> dict[str, Any]:
        return {
            "active_drawing": self.active_drawing, "confirm_token": self.confirm_token,
            "confirmed_at": self.confirmed_at, "confirmed_dispatch_id": self.confirmed_dispatch_id,
            "drain_mode": self.drain_mode, "drained_at": self.drained_at,
            "last_adhoc_dispatch_id": self.last_adhoc_dispatch_id, "schema": self.schema,
            "status": self.status, "updated_at": self.updated_at,
        }


@dataclass(frozen=True, slots=True)
class AdhocResult:
    dispatch_id: str; run_id: str; target: str; readonly: bool; worker_type: str; artifact_kind: str | None
    group_id: str; selected_group: dict[str, Any]; config_digest: str; prompt_path: str; prompt_sha256: str
    outcome: str; exit_code: int | None; requested_seq: int; started_seq: int; ended_seq: int
    probe_attempts: tuple[dict[str, Any], ...]; confirm_token: str | None = None
    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_kind": self.artifact_kind, "config_digest": self.config_digest, "confirm_token": self.confirm_token,
            "dispatch_id": self.dispatch_id, "ended_seq": self.ended_seq, "exit_code": self.exit_code,
            "group_id": self.group_id, "ok": self.outcome == "returned", "outcome": self.outcome,
            "probe_attempts": list(self.probe_attempts), "prompt_path": self.prompt_path, "prompt_sha256": self.prompt_sha256,
            "readonly": self.readonly, "requested_seq": self.requested_seq, "run_id": self.run_id,
            "selected_group": dict(self.selected_group), "started_seq": self.started_seq, "target": self.target, "worker_type": self.worker_type,
        }


def _is_link(path: Path) -> bool:
    st = path.lstat()
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))

def _check_aware(value: object, path: str = "/clock") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise AdhocError(RANGE_ERROR, path, "injected timezone-aware clock is required", "input_error")
    return value.astimezone(ADHOC_TZ)

def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    if len(result := dict(pairs)) != len(pairs): raise ValueError("duplicate JSON key")
    return result

def _parse_iso_aware(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip(): return None
    try: parsed = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
    except ValueError: return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None

def _events_up_to(events: Sequence[Mapping[str, Any]], at: datetime) -> list[dict[str, Any]]:
    return [dict(ev) for ev in events if isinstance(ev, Mapping) and (m := _parse_iso_aware(ev.get("at"))) is not None and m <= at]

def adhoc_group_id(group: channel_probe.Group) -> str:
    return content_hash({k: group[k] for k in ("channel", "provider", "model", "effort")})

def validate_adhoc_target(target: object) -> str:
    if not isinstance(target, str) or not target.startswith("adhoc/") or "\\" in target or ":" in target:
        raise AdhocError(RANGE_ERROR, "/adhoc/target", "target must match 'adhoc/<id>'", "input_error")
    parts = target.split("/")
    if len(parts) != 2 or not parts[1]:
        raise AdhocError(RANGE_ERROR, "/adhoc/target", "target must be a single safe segment under adhoc/", "input_error")
    try: ident = supervisor_reconcile.validate_safe_token(parts[1], "/adhoc/target", code=RANGE_ERROR)
    except supervisor_reconcile.ReconcileError as exc: raise AdhocError(RANGE_ERROR, "/adhoc/target", exc.message, "input_error") from exc
    return f"adhoc/{ident}"


def _read_safe_prompt(root: Path, prompt_path: object) -> tuple[str, str, str]:
    if not isinstance(prompt_path, str) or not prompt_path.strip() or "\\" in prompt_path or prompt_path.startswith("/") or ":" in prompt_path:
        raise AdhocError(RANGE_ERROR, "/adhoc/prompt", "prompt path must be a repository-relative POSIX path", "input_error")
    parts = prompt_path.strip().split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise AdhocError(RANGE_ERROR, "/adhoc/prompt", "prompt path contains empty or traversal segments", "input_error")
    rel, cur, resolved_root = "/".join(parts), root, root.resolve()
    for part in parts:
        cur = cur / part
        try:
            if _is_link(cur): raise AdhocError(RANGE_ERROR, "/adhoc/prompt", "symlink or reparse point rejected in prompt path", "input_error")
        except FileNotFoundError: raise AdhocError(RANGE_ERROR, "/adhoc/prompt", f"prompt file does not exist: {rel}", "input_error") from None
    try:
        st = cur.lstat()
        if not stat.S_ISREG(st.st_mode) or not cur.resolve().is_relative_to(resolved_root):
            raise AdhocError(RANGE_ERROR, "/adhoc/prompt", "prompt must be a regular file inside project root", "input_error")
        with cur.open("rb") as fh: raw = fh.read(MAX_PROMPT_BYTES + 1)
    except AdhocError: raise
    except OSError as exc: raise AdhocError(RANGE_ERROR, "/adhoc/prompt", f"cannot read prompt file: {exc}", "system_error") from exc
    if len(raw) > MAX_PROMPT_BYTES: raise AdhocError(RANGE_ERROR, "/adhoc/prompt", f"prompt file exceeds {MAX_PROMPT_BYTES} bytes", "input_error")
    try: text = raw.decode("utf-8")
    except UnicodeError as exc: raise AdhocError(RANGE_ERROR, "/adhoc/prompt", "prompt file must be valid UTF-8", "input_error") from exc
    return rel, sha256(raw).hexdigest(), text


def _write_state_atomic(root: Path, state: AdhocState) -> None:
    target, cur, logical = root / ADHOC_STATE_PATH, root, f"/{ADHOC_STATE_PATH.as_posix()}"
    for part in ADHOC_STATE_PATH.parent.parts:
        cur = cur / part; cur.mkdir(exist_ok=True)
        if _is_link(cur) or not cur.is_dir(): raise AdhocError(RANGE_ERROR, logical, "adhoc state directory is not a real directory", "system_error")
    with suppress(FileNotFoundError):
        if _is_link(target) or not target.is_file(): raise AdhocError(RANGE_ERROR, logical, "adhoc state path is not a regular file", "system_error")
    raw, tmp = canonical_bytes(state.document()) + b"\n", target.parent / f".{target.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as fh: fh.write(raw); fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        with suppress(OSError): tmp.unlink()
        raise


def _read_state(root: Path) -> AdhocState:
    target, cur, logical = root / ADHOC_STATE_PATH, root, f"/{ADHOC_STATE_PATH.as_posix()}"
    for part in ADHOC_STATE_PATH.parts:
        cur = cur / part
        try:
            if _is_link(cur): raise AdhocError(RANGE_ERROR, logical, "symlink rejected in adhoc state path", "system_error")
        except FileNotFoundError: return AdhocState()
    try:
        with target.open("rb") as fh: raw = fh.read(MAX_STATE_BYTES + 1)
        if len(raw) > MAX_STATE_BYTES: raise AdhocError(RANGE_ERROR, logical, "adhoc state file exceeds size limit", "system_error")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
    except AdhocError: raise
    except (OSError, ValueError, UnicodeError, RecursionError) as exc: raise AdhocError(RANGE_ERROR, logical, f"corrupt adhoc state: {exc}", "system_error") from exc
    if not isinstance(data, dict) or data.get("schema") != ADHOC_STATE_SCHEMA or data.get("status") not in {"idle", "draining", "drained", "awaiting_confirm"}:
        raise AdhocError(RANGE_ERROR, logical, "invalid adhoc state schema", "system_error")
    return AdhocState(
        status=str(data["status"]), drain_mode=data.get("drain_mode"), drained_at=data.get("drained_at"),
        active_drawing=data.get("active_drawing"), last_adhoc_dispatch_id=data.get("last_adhoc_dispatch_id"),
        confirm_token=data.get("confirm_token"), confirmed_at=data.get("confirmed_at"),
        confirmed_dispatch_id=data.get("confirmed_dispatch_id"), updated_at=data.get("updated_at"),
    )


def _active_main_inflight(root: Path, events: Sequence[Mapping[str, Any]], *, now_fn: Callable[[], datetime]) -> list[str]:
    in_flight = [item.dispatch_id for item in supervisor_reconcile.fold_dispatch_states(events).in_flight if not (item.target or "").startswith("adhoc/")]
    try:
        bp = root / supervisor_budget.BUDGET_PATH
        if bp.is_file() and not _is_link(bp):
            snap = supervisor_budget.SupervisorBudget(root, agents_config.resolve(root).supervisor, now_fn=now_fn).read()
            if snap.active is not None and snap.active.is_active and not snap.active.target.startswith("adhoc/") and snap.active.dispatch_id not in in_flight:
                in_flight.append(snap.active.dispatch_id)
    except (supervisor_budget.BudgetError, agents_config.ConfigError, OSError): pass
    return sorted(set(in_flight))


def _active_current_tasks(events: Sequence[Mapping[str, Any]], drawing_id: str) -> set[str]:
    seen = {
        tid.strip() for ev in events
        if isinstance(ev.get("type"), str) and ev["type"].startswith("task.")
        and isinstance(pay := ev.get("payload"), Mapping) and pay.get("drawing_id") in (None, drawing_id)
        and isinstance(tid := pay.get("task_id"), str) and tid.strip()
    }
    return {f"{drawing_id}/{tid}" for tid in seen if plan_model.task_state(list(events), drawing_id, tid) == "active"}


def _default_probe(adapter: channel_adapter.ChannelAdapter) -> channel_probe.Transport:
    def transport(group: channel_probe.Group) -> dict[str, Any]:
        (attempt,) = adapter.probe(group).attempts
        return {"ok": attempt.ok, "reason": attempt.reason, "latency_ms": attempt.latency_ms}
    return transport


def _exec_via_adapter(adapter: channel_adapter.ChannelAdapter, group: channel_probe.Group, spec: dispatch.DispatchSpec, root: Path, prompt_text: str) -> dispatch.RawResult:
    log_dir = root / "run" / "adhoc" / (spec.runner.run_id or spec.dispatch_id)
    log_dir.mkdir(parents=True, exist_ok=True)
    res = adapter.execute(group, channel_adapter.ExecRequest(spec.runner.run_id or spec.dispatch_id, prompt_text, log_dir, read_only=spec.runner.readonly))
    if res.terminal == "timed_out": return dispatch.RawResult(None, res.error or "process_timeout", timed_out=True)
    if res.ok: return dispatch.RawResult(0, (res.last_message or b"").decode("utf-8", "replace"))
    code = res.exit_code if isinstance(res.exit_code, int) and res.exit_code != 0 else None
    return dispatch.RawResult(code, res.error or res.terminal, failure=None if code is not None else "crash")


class AdhocDispatcher:
    """临时单独任务调度服务：租约鉴权、探针选组、三事件记账、只读并发、写类排空+写权双前提门。"""

    def __init__(
        self, root: str | Path, *, lease_store: supervisor_lease.LeaseStore | None = None,
        ledger: ledger_store.Ledger | None = None, now_fn: Callable[[], datetime] | None = None,
        probe_transport: channel_probe.Transport | None = None, worker_runner: WorkerRunner | None = None,
        adapter: channel_adapter.ChannelAdapter | None = None,
    ) -> None:
        self.root, self._now_fn = Path(root).resolve(), (clock.utc_now if now_fn is None else now_fn)
        self.lease_store = lease_store or supervisor_lease.LeaseStore(self.root, now_fn=self._now_fn)
        self.ledger = ledger or ledger_store.Ledger(self.root)
        self._adapter = adapter or channel_adapter.ChannelAdapter(live_probe=os.environ.get("CODIST_LIVE_PROBE") == "1")
        self._probe_transport, self._worker_runner = probe_transport, worker_runner

    def _now(self, override: datetime | None = None) -> datetime:
        return _check_aware(self._now_fn() if override is None else override, "/clock")
    def _events(self, at: datetime) -> list[dict[str, Any]]:
        raw = self.ledger.verified_events() if (self.root / "ledger").exists() and not ledger_store.empty_skeleton(self.root) else []
        return _events_up_to(raw, at)
    def _deny(self, caller: supervisor_lease.CallerIdentity | None, command: str, code: str, path: str, reason: str, at: datetime, *, kind: Category = "business_reject") -> AdhocError:
        role, aid = supervisor_lease._safe_actor(caller.role if caller else None, caller.actor_id if caller else None, caller.session_id if caller else None)
        supervisor_lease.record_capability_denied(self.root, supervisor_lease.LeaseDenial(code, path, f"supervisor.{command}", role, aid, reason, kind), now=at, obj=ADHOC_OBJ, ledger=self.ledger)
        return AdhocError(code, path, reason, kind)
    def _authorize(self, caller: supervisor_lease.CallerIdentity | None, command: str, at: datetime) -> supervisor_lease.LeaseRecord:
        try: return self.lease_store.verify(caller, command=command)
        except supervisor_lease.LeaseError as exc:
            if exc.denial is not None: supervisor_lease.record_capability_denied(self.root, exc.denial, now=at, obj=ADHOC_OBJ, ledger=self.ledger)
            raise
    def read_state(self) -> AdhocState: return _read_state(self.root)

    def pause_drain(self, caller: supervisor_lease.CallerIdentity | None, *, drain: bool = True, interrupt: bool = False, now: datetime | None = None) -> dict[str, Any]:
        at = self._now(now); self._authorize(caller, "pause", at)
        if not drain and not interrupt: raise AdhocError(RANGE_ERROR, "/pause", "pause requires --drain or --interrupt", "input_error")
        events = self._events(at); in_flight = _active_main_inflight(self.root, events, now_fn=lambda: at)
        active_pin = supervisor_queue.drawing_facts(events).active
        drw_snap = {"id": active_pin.drawing_id, "rev": active_pin.revision} if active_pin is not None else None
        if interrupt: state = AdhocState(status="drained", drain_mode="interrupt", drained_at=at.isoformat(), active_drawing=drw_snap, updated_at=at.isoformat())
        elif in_flight: state = AdhocState(status="draining", drain_mode="drain", drained_at=None, active_drawing=drw_snap, updated_at=at.isoformat())
        else: state = AdhocState(status="drained", drain_mode="drain", drained_at=at.isoformat(), active_drawing=drw_snap, updated_at=at.isoformat())
        _write_state_atomic(self.root, state)
        return {"active_drawing": drw_snap, "drain_mode": state.drain_mode, "in_flight": in_flight, "ok": True, "status": state.status, "updated_at": state.updated_at}

    def confirm(self, caller: supervisor_lease.CallerIdentity | None, *, token: str | None = None, now: datetime | None = None) -> dict[str, Any]:
        at = self._now(now); self._authorize(caller, "adhoc.confirm", at); state = _read_state(self.root)
        if state.status != "awaiting_confirm" or not state.confirm_token:
            raise AdhocError(QUEUE_INVALID, "/adhoc/confirm", "no completed write adhoc task awaiting confirmation", "conflict")
        if token is not None and token != state.confirm_token:
            raise AdhocError(RANGE_ERROR, "/adhoc/confirm/token", "confirmation token mismatch", "conflict")
        next_state = AdhocState(status="idle", active_drawing=state.active_drawing, last_adhoc_dispatch_id=state.last_adhoc_dispatch_id, confirmed_at=at.isoformat(), confirmed_dispatch_id=state.last_adhoc_dispatch_id, updated_at=at.isoformat())
        _write_state_atomic(self.root, next_state)
        return {"confirmed_at": at.isoformat(), "confirmed_dispatch_id": state.last_adhoc_dispatch_id, "confirmed_once": True, "ok": True, "restored_drawing": state.active_drawing, "status": next_state.status}

    def _check_write_gates(self, caller: supervisor_lease.CallerIdentity | None, events: Sequence[Mapping[str, Any]], worker_type: str, artifact_kind: str | None, authority_task: str | None, at: datetime) -> AdhocState:
        state, in_flight = _read_state(self.root), _active_main_inflight(self.root, events, now_fn=lambda: at)
        if state.status == "draining" and not in_flight:
            state = AdhocState(status="drained", drain_mode=state.drain_mode or "drain", drained_at=at.isoformat(), active_drawing=state.active_drawing, updated_at=at.isoformat())
            _write_state_atomic(self.root, state)
        if state.status != "drained" or (in_flight and state.drain_mode != "interrupt"):
            raise AdhocError(QUEUE_INVALID, "/adhoc/drain", "write-class adhoc task requires drained exclusive workspace (run pause --drain first)", "conflict")
        if not isinstance(artifact_kind, str) or not artifact_kind.strip():
            raise self._deny(caller, "adhoc.run", SCOPE_DRIFT, "/adhoc/write_authority", "write-class adhoc task requires explicit artifact_kind", at)
        try: auth = worker_config.write_authority(worker_type, artifact_kind.strip())
        except worker_config.WorkerConfigError as exc: raise self._deny(caller, "adhoc.run", SCOPE_DRIFT, "/adhoc/write_authority", str(exc), at) from exc
        if auth == worker_config.WriteAuthority.WRITE_ACTIVE_CURRENT_CODE:
            active_pin = supervisor_queue.drawing_facts(events).active
            if active_pin is None or not activation.is_active(self.root, active_pin.drawing_id, active_pin.revision):
                raise self._deny(caller, "adhoc.run", SCOPE_DRIFT, "/adhoc/write_authority", "unplanned code write rejected: no active drawing in ledger (REQ-140/REQ-149)", at)
            bound = authority_task.strip() if isinstance(authority_task, str) and authority_task.strip() else None
            if bound is None or bound not in _active_current_tasks(events, active_pin.drawing_id):
                raise self._deny(caller, "adhoc.run", SCOPE_DRIFT, "/adhoc/write_authority", "unplanned code write rejected: missing active current task authority (REQ-140/REQ-149)", at)
            if not (dec := worker_runtime.require_role("code", "code.write", target=bound, current_task=bound)).allowed:
                raise self._deny(caller, "adhoc.run", SCOPE_DRIFT, "/adhoc/write_authority", dec.denial["reason"] if dec.denial else "code write unauthorized", at)
        return state

    def _select_channel(self, worker_type: str) -> tuple[agents_config.ResolvedConfig, channel_probe.Group, str, tuple[dict[str, Any], ...]]:
        resolved = agents_config.resolve(self.root); groups = resolved.worker.get(worker_type, ())
        if not groups: raise AdhocError(CHANNEL_CONFIG, f"/agents/worker/{worker_type}", f"no channel groups configured for worker_type {worker_type!r}", "business_reject")
        if any(Path(g["project"]).resolve() != self.root for g in groups):
            raise AdhocError(RANGE_ERROR, f"/agents/worker/{worker_type}/project", "channel project must resolve to project root", "input_error")
        ordered = channel_probe.ordered_groups(groups)
        transport = self._probe_transport if self._probe_transport is not None else _default_probe(self._adapter)
        decision = channel_probe.probe_serial(ordered, transport, identify=adhoc_group_id)
        attempts = tuple({"group_id": a.group_id, "latency_ms": a.latency_ms, "name": a.name, "ok": a.ok, "reason": a.reason} for a in decision.attempts)
        if decision.actual_index is None: raise AdhocError(CHANNEL_CONFIG, "/adhoc/channel", "no available channel group after serial probe", "conflict")
        return resolved, decision.groups[decision.actual_index], decision.attempts[decision.actual_index].group_id, attempts

    def dispatch(
        self, caller: supervisor_lease.CallerIdentity | None, *, target: str, prompt_path: str,
        worker_type: str = "code", artifact_kind: str | None = None, readonly: bool = False,
        authority_task: str | None = None, dispatch_id: str | None = None, run_id: str | None = None,
        executor: str = "worker", record_ledger: bool = True, now: datetime | None = None,
    ) -> AdhocResult:
        req_dt = self._now(now); self._authorize(caller, "adhoc.run", req_dt)
        if not record_ledger: raise self._deny(caller, "adhoc.run", SCOPE_DRIFT, "/adhoc/ledger", "off-ledger adhoc dispatch is forbidden", req_dt)
        if executor != "worker": raise self._deny(caller, "adhoc.run", SCOPE_DRIFT, "/adhoc/executor", f"supervisor direct execution ({executor!r}) is forbidden", req_dt)
        if type(readonly) is not bool: raise AdhocError(RANGE_ERROR, "/adhoc/readonly", "readonly must be a boolean", "input_error")
        clean_target = validate_adhoc_target(target)
        try: worker_config.type_map(worker_type)
        except worker_config.WorkerConfigError as exc: raise AdhocError(RANGE_ERROR, "/adhoc/worker_type", str(exc), "input_error") from exc
        rel_prompt, prompt_sha, prompt_text = _read_safe_prompt(self.root, prompt_path)
        drain_state = None if readonly else self._check_write_gates(caller, self._events(req_dt), worker_type, artifact_kind, authority_task, req_dt)
        resolved, group, gid, attempts = self._select_channel(worker_type)
        timeout_s = channel_adapter.MAX_WALL_S if group["timeout_s"] is None else int(group["timeout_s"])
        try: did = dispatch._require_dispatch_id(dispatch_id) if dispatch_id is not None else f"D-adhoc-{uuid4().hex[:16]}"
        except dispatch.DispatchError as exc: raise AdhocError(RANGE_ERROR, "/adhoc/dispatch_id", exc.detail, "input_error") from exc
        rid = supervisor_reconcile.validate_safe_token(run_id, "/adhoc/run_id", code=RANGE_ERROR) if run_id is not None else uuid4().hex
        runner = dispatch.Runner(group["channel"], group["provider"], group["model"], group["effort"], readonly=readonly, run_id=rid, group_id=gid)
        spec = dispatch.DispatchSpec(did, "worker", clean_target, runner, timeout_s, rel_prompt, prompt_sha, worker_type=worker_type, artifact_kind=None if readonly else artifact_kind.strip())
        start_dt = req_dt if now is not None else self._now()
        if start_dt < req_dt: raise AdhocError(RANGE_ERROR, "/clock", "started timestamp precedes requested timestamp", "input_error")
        with self.ledger.locked():
            req_ev = dispatch.request(self.ledger, spec, req_dt.isoformat(), locked=True, fields={"config_digest": resolved.config_digest}, actor=ADHOC_ACTOR)
            st_ev = self.ledger.append(dispatch.STARTED, ADHOC_ACTOR, req_ev["object"], {"config_digest": resolved.config_digest, "dispatch_id": spec.dispatch_id, "group_id": gid, "prompt_sha256": spec.prompt_sha256, "runner": spec.runner.as_payload()}, at=start_dt.isoformat(), locked=True)
        try: raw = self._worker_runner(group, spec, self.root) if self._worker_runner is not None else _exec_via_adapter(self._adapter, group, spec, self.root, prompt_text)
        except TimeoutError: raw = dispatch.RawResult(None, "timeout", timed_out=True)
        except Exception as exc: raw = dispatch.RawResult(None, type(exc).__name__, failure="crash")
        end_dt = start_dt if now is not None else max(start_dt, self._now())
        outcome = dispatch.classify_result(spec, raw)
        end_ev = dispatch.end(self.ledger, spec, outcome, dispatch.write_excerpt(self.root, spec.dispatch_id, raw.output), end_dt.isoformat(), actor=ADHOC_ACTOR)
        confirm_token: str | None = None
        if not readonly:
            confirm_token = f"confirm-{content_hash({'did': spec.dispatch_id, 'end_seq': end_ev['seq'], 'at': end_dt.isoformat()})[:16]}"
            _write_state_atomic(self.root, AdhocState(
                status="awaiting_confirm", drain_mode=drain_state.drain_mode if drain_state else "drain",
                drained_at=drain_state.drained_at if drain_state else req_dt.isoformat(),
                active_drawing=drain_state.active_drawing if drain_state else None,
                last_adhoc_dispatch_id=spec.dispatch_id, confirm_token=confirm_token, updated_at=end_dt.isoformat(),
            ))
        sel = {"channel": group["channel"], "effort": group["effort"], "model": group["model"], "priority": group["priority"], "provider": group["provider"], "timeout_s": timeout_s}
        return AdhocResult(spec.dispatch_id, rid, clean_target, readonly, worker_type, spec.artifact_kind, gid, sel, resolved.config_digest, rel_prompt, prompt_sha, outcome.outcome, outcome.exit_code, req_ev["seq"], st_ev["seq"], end_ev["seq"], attempts, confirm_token)
