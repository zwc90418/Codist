"""账本 IO：跨段读取、单写者追加、HEAD 缓存与不可变归档。"""

from __future__ import annotations

import errno, hashlib, json, os, secrets, time, uuid
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from threading import get_ident
from typing import Any, Protocol

from . import clock, deferred_resume, evidence_waiver, flow_model, ledger_time_view, ledger_write_tx, ratchet_inputs, waiver_receipt_model, waiver_snapshot
from ._ledger_recover import _LedgerHead, _recover, _write_atomic as _write_atomic
from .canonical import canonical_bytes, sha256_hex
from .ledger_core import (
    ARCH_MODULE_PROVISIONAL, DISPATCH_EVENT_TYPES, EVENT_TYPES, EVIDENCE_WAIVED, GRANT_RECORDED, OBJECT_KINDS, RATCHET_ALLOCATED, REGISTRATION_EVENTS, REVIEW_WAIVED, ZERO_HASH,
    CapabilityError, LedgerBusy, LedgerError, PayloadSchemaError, allowed_roles, effective_arch_registration, envelope_hash, first_ratchet_allocation,
    _registration_permit, prepare_append_payload, provisional_layer_violations, provisional_module_layers, ratchet_approval_error, should_rotate, validate_append_at, validate_payload,
)
from .ledger_shapes import RATCHET_MEASURED_FROM
from .ratchet_inputs import HEAD_SCHEMA as HEAD_SCHEMA, _refusal, _safe_segment, _segment_name
CURRENT_SEGMENT = _segment_name()
FUTURE_AT_TOLERANCE = ledger_time_view.LEGACY_FUTURE_TOLERANCE
_LOCK_RETRY_DELAYS = (0.05, 0.10, 0.20)
_host_waiver: ContextVar[tuple[Path, str, waiver_receipt_model.HostRun] | None] = ContextVar("host_waiver", default=None)
visible_read_scope = ledger_write_tx.visible_read_scope
def _approve_provisional(root: Path, obj: dict, payload: dict, events: list[dict]) -> None:
    registration = effective_arch_registration(events, obj.get("id"))
    try: layers, module_layers = ratchet_inputs.provisional_arch_inputs(root, obj, registration)
    except (OSError, ValueError, TypeError, KeyError) as exc: raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: {exc}", code="E_LEDGER_SCHEMA") from exc
    module_layers.update(provisional_module_layers(events, registration))
    if issues := provisional_layer_violations(payload["module"], payload["layer"], layers=layers, module_layers=module_layers):
        raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: {'; '.join(issues)}", code="E_LEDGER_SCHEMA")

def _approve_ratchet(root: Path, event: dict, visible: list[dict], *, physical: list[dict], enforce_expiry: bool = False) -> None:
    payload = event["payload"]
    try:
        measured = len(ratchet_inputs.read_text(ratchet_inputs.checked_path(root, payload["file"])).splitlines())
    except (OSError, ValueError) as exc:
        raise PayloadSchemaError(f"{RATCHET_ALLOCATED}: cannot measure {payload['file']}: {exc}", code="E_LEDGER_SCHEMA") from exc
    event["payload"] = payload | {RATCHET_MEASURED_FROM: measured}
    grant = next((entry for entry in reversed(visible) if entry["seq"] == payload["grant_seq"]), None)
    issue = ratchet_approval_error(event, grant)
    if issue is None and enforce_expiry and not ledger_time_view.is_unexpired(grant["payload"]["expires_at"], at=event["at"]):
        issue = "headroom grant expired at the effective append time"
    if (issue is None and isinstance(grant["payload"]["scope"].get("single_grant"), dict)
            and first_ratchet_allocation(physical, grant) is not None):
        issue = f"single grant {payload['grant_seq']} already has an allocation"
    if issue is not None:
        raise PayloadSchemaError(f"{RATCHET_ALLOCATED}: {issue}", code="E_LEDGER_SCHEMA")
    try: limit = ratchet_inputs.effective_line_limit(root, events=visible)
    except (OSError, LedgerError, ValueError) as exc: raise PayloadSchemaError(f"{RATCHET_ALLOCATED}: {exc}", code="E_LEDGER_SCHEMA") from exc
    if payload["limit"] != limit:
        raise PayloadSchemaError(f"{RATCHET_ALLOCATED}: limit {payload['limit']} != configured arch.line_limit {limit}", code="E_LEDGER_SCHEMA")

def _waiver_input_bytes(root: Path, path: str) -> bytes | None:
    try: target = ratchet_inputs.checked_path(root, path); return target.read_bytes() if target.is_file() else None
    except (OSError, ValueError): return None
def _waiver_tree(root: Path, events: Sequence[Mapping[str, Any]] = (), *, waiver: bool = True, copy_to: Path | None = None) -> dict[str, str]:
    base, extra, files, temps, fold = root.resolve(), waiver_snapshot.review_report_paths(events) if waiver else frozenset(), {}, {"docs/closure/replay-basis/"}, os.name == "nt"
    for val in (os.environ.get(v) for v in ("TEMP", "TMP", "TMPDIR")):
        try:
            if val and (tp := Path(val).resolve()).is_dir() and (rel := tp.relative_to(base).as_posix()) != ".": temps.add(rel + "/")
        except (OSError, ValueError): pass
    tpref = tuple(sorted(temps))
    def _fail_walk(exc: OSError) -> None: raise exc
    for d, subdirs, names in base.walk(on_error=_fail_walk, follow_symlinks=False):
        rel_d = "" if d == base else d.relative_to(base).as_posix() + "/"
        subdirs[:] = [n for n in sorted(subdirs) if not ((d / n).is_symlink() or (d / n).is_junction() or waiver_snapshot.is_excluded(rel_d + n, is_dir=True, extra_excluded=extra, skip_projections=waiver, temp_prefixes=tpref, fold_case=fold))]
        for n in sorted(names):
            child, rel = d / n, rel_d + n
            if child.is_symlink() or not child.is_file() or waiver_snapshot.is_excluded(rel, is_dir=False, extra_excluded=extra, skip_projections=waiver, temp_prefixes=tpref, fold_case=fold): continue
            h, dst = hashlib.sha256(), (copy_to / rel) if copy_to is not None else None
            if dst is not None: dst.parent.mkdir(parents=True, exist_ok=True)
            with child.open("rb") as src, (dst.open("wb") if dst is not None else nullcontext()) as out:
                while chunk := src.read(65536):
                    h.update(chunk)
                    if out is not None: out.write(chunk)
            files[rel] = h.hexdigest()
    return files
def _approve_waiver(root: Path, event: dict, events: list[dict], *, effective: bool = False, check_at: str | None = None) -> None:
    bound = _host_waiver.get(); _host_waiver.set(None)
    if bound is None or bound[:2] != (root.resolve(), event["prev_hash"]) or not bound[2].verified_origin():
        raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 缺本轮宿主收据或快照摘要无效", code="E_LEDGER_SCHEMA")
    try: receipt = json.loads(bound[2].receipt)
    except (UnicodeError, ValueError) as exc: raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 宿主收据损坏", code="E_LEDGER_SCHEMA") from exc
    smap = receipt.get("source_map") if isinstance(receipt, dict) and isinstance(receipt.get("source_map"), dict) else {}
    try: live = _waiver_tree(root, events, waiver=True)
    except OSError as exc: raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 无法完整遍历工作树：{exc}", code="E_LEDGER_SCHEMA") from exc
    rev_path, final_at = evidence_waiver.review_report_path(events, event["payload"]), (event["at"] if effective else (check_at or utc_now_ms()))
    final_day = fm.date().isoformat() if (fm := evidence_waiver._iso_moment(final_at)) else ""
    if (not isinstance(receipt, dict) or receipt.get("schema") != evidence_waiver.RERUN_SCHEMA or not bound[2].matches(live, smap) or any(src not in live for src in smap.values())
            or (bound[2].eval_day and bound[2].eval_day != final_day)
            or not waiver_snapshot.same_snapshot(waiver_snapshot.identity_digest(live, smap), receipt.get("snapshot_digest"))):
        raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 提交输入已漂移或快照摘要与收据不符", code="E_LEDGER_SCHEMA")
    if issue := evidence_waiver.decide(events, event["payload"], at=event["at"], check_at=final_at, actor_id=event["actor"].get("id"), envelope_object=event["object"],
                                       review_raw=_waiver_input_bytes(root, rev_path) if rev_path else None, rerun=receipt, require_rerun=True, require_registered=False, allow_legacy_rerun=False):
        raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: {issue[1]}", code=issue[0])
def utc_now_ms() -> str:
    return ledger_time_view.format_utc_ms(clock.utc_now())


def uuid7(at: datetime | None = None) -> str:
    millis = (clock.now_ms() if at is None else int(at.timestamp() * 1000)) & ((1 << 48) - 1)
    rand = secrets.token_bytes(10)
    rand_a = int.from_bytes(rand[:2], "big") & 0x0FFF
    rand_b = int.from_bytes(rand[2:], "big") & ((1 << 62) - 1)
    value = (millis << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=value))


class _ClockSource(Protocol):
    def read_utc(self) -> datetime: ...


class _WriteState:
    def __init__(self) -> None:
        self.owner = get_ident()
        self.events: list[dict] | None = None
        self.stamp: tuple[datetime, str] | None = None
        self.commit_at: str | None = None


class Ledger(_LedgerHead):
    def __init__(self, root: str | Path = ".", *, retry_busy: bool = False,
                 clock_source: Callable[[], datetime] | _ClockSource | None = None) -> None:
        super().__init__(root)
        self._read_clock = clock_source if callable(clock_source) or clock_source is None else clock_source.read_utc
        self._write: _WriteState | None = None
        self._lock_retry_delays = _LOCK_RETRY_DELAYS if retry_busy else ()

    def verified_events(self) -> list[dict[str, Any]]:
        scoped = ledger_write_tx.scoped_visible_events(self.dir.parent)
        return scoped if scoped is not None else super().verified_events()

    def _write_history(self) -> list[dict]:
        if not self._owns_lock():
            raise LedgerError("a live ledger write lock is required", code="E_LEDGER_BUSY")
        if self._write.events is None:
            self._write.events = super().verified_events()
        return self._write.events

    def _owns_lock(self) -> bool:
        return self._write is not None and self._write.owner == get_ident()

    def monotonic_writes(self) -> bool:
        return ledger_time_view.foundation_activated_seq(self._write_history()) is not None

    def legacy_stamp(self, planned: str) -> str | None:
        return None if self.monotonic_writes() else planned

    def append_planned(self, event_type: str, actor: dict, obj: dict, payload: dict, *,
                       planned_at: str | Callable[[], str], cause_seq: int | None = None) -> dict:
        """Commit a planned event, evaluating a legacy stamp only when required."""
        with self.locked():
            stamp = None if self.monotonic_writes() else (planned_at() if callable(planned_at) else planned_at)
            return self.append(event_type, actor, obj, payload, locked=True, at=stamp, cause_seq=cause_seq)

    def check_explicit_at(self, at: str | None) -> None:
        if at is not None and self.monotonic_writes():
            raise LedgerError("explicit event at is forbidden after DRW-0064 activation", code=flow_model.FIELD_OUT_OF_RANGE)
        validate_append_at(at)

    def gate_time(self, fallback: Callable[[], datetime]) -> datetime:
        """Use the write stamp as the gate time once the foundation is active."""
        if self.monotonic_writes():
            return self.write_time()
        dt = fallback()
        self._write.commit_at = ledger_time_view.format_effective_at(dt)
        return dt

    def gate_view(self, fallback: Callable[[], datetime] | None = None) -> tuple[datetime, list[dict], list[dict]]:
        """Return the gate time, its visible prefix, and the verified physical history under this lock."""
        history = self._write_history()
        at = self.write_time() if fallback is None else self.gate_time(fallback)
        return at, ledger_time_view.visible_prefix(history, at), history

    def write_time(self) -> datetime:
        """Return the gate time of the currently held write lock."""
        history = self._write_history()
        if not self.monotonic_writes():
            return (self._read_clock or clock.utc_now)()
        return self._effective_stamp(history)[0]

    def write_tx(self, entrypoint_id: str | None, *, policy: ledger_time_view.SuffixPolicy | None = None,
                 explicit_at: str | None = None, expected_head: str | None = None,
                 decide: Callable[[ledger_time_view.WriteView], ledger_time_view.WritePlan] | None = None,
                 format_stamp: Callable[[datetime], str] = ledger_time_view.format_effective_at,
                 read_clock: Callable[[], datetime] | None = None, planned_at: str | None = None) -> ledger_write_tx.WriteTxSession:
        return ledger_write_tx.WriteTxSession(
            self, entrypoint_id=entrypoint_id, policy=policy, explicit_at=explicit_at, expected_head=expected_head,
            decide=decide, read_clock=self._read_clock or read_clock or clock.utc_now, commit_raw=self._commit_raw,
            record_denial=self._record_denial, format_stamp=format_stamp, planned_at=planned_at,
        )

    def _effective_stamp(self, history: list[dict]) -> tuple[datetime, str]:
        if self._write.stamp is None:
            self._write.stamp = ledger_time_view.compute_write_effective_at((self._read_clock or clock.utc_now)(), history)
        return self._write.stamp

    def _clock_ms(self) -> str:
        return utc_now_ms() if self._read_clock is None else ledger_time_view.format_utc_ms(self._read_clock())

    def _require_current(self) -> None:
        if not self.dir.is_dir() or not self.path.is_file(): raise _refusal(CURRENT_SEGMENT, 1, "账本或当前段不存在", "E_LEDGER_MISSING")

    def verify(self) -> int:
        self._require_current()
        scanned = self._scan()
        count = self._verify_scanned(scanned)
        head = self._read_head()
        if head and head != self._head_from_scan(scanned):
            raise _refusal(head["segment"], head["last_seq"], "HEAD 与链尾不符", "E_HEAD_MISMATCH")
        return count

    def find_event(self, event_type: str, **payload: Any) -> dict[str, Any] | None:
        for event in self.events():
            if event.get("type") == event_type and all((event.get("payload") or {}).get(k) == v for k, v in payload.items()):
                return event
        return None

    def rotate(self, *, locked: bool = False) -> bool:
        self._require_current()
        guard = nullcontext() if locked else self.locked()
        with guard:
            self._require_current()
            if self.path.stat().st_size == 0:
                return False
            scanned = self._scan()
            self._verify_scanned(scanned)
            records = scanned[-1][1]
            segment = _segment_name(records[0]["seq"])
            destination = self.dir / segment
            if destination.exists():
                raise _refusal(segment, records[0]["seq"], "归档段重名")
            destination.parent.mkdir(exist_ok=True)
            self.path.rename(destination)
            self.path.touch(exist_ok=False)
            scanned[-1] = (segment, records)
            self._write_head(self._head_from_scan(scanned))
            return True

    def append(
        self, event_type: str, actor: dict[str, str], obj: dict[str, Any], payload: dict[str, Any],
        *, cause_seq: int | None = None, locked: bool = False, at: str | None = None, expected_head: str | None = None,
    ) -> dict[str, Any]:
        if event_type in ledger_write_tx.MIGRATED_EVENT_TYPES:
            self._record_denial(event_type, actor, obj, "migrated event requires write_tx")
            path = "/registration" if event_type in REGISTRATION_EVENTS else "/write_tx"
            raise CapabilityError(f"{event_type} 已迁入中央写事务，禁止直接调用 Ledger.append", path=path)
        validate_append_at(at)
        if at is not None:
            if not locked:
                with self.locked():
                    return self.append(event_type, actor, obj, payload, cause_seq=cause_seq, locked=True, at=at, expected_head=expected_head)
            self.check_explicit_at(at)
        if event_type not in EVENT_TYPES:
            self._record_denial(event_type, actor, obj, "unregistered event type")
            raise CapabilityError(f"未登记的事件类型：{event_type}")
        if obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"未登记的 object.kind：{obj.get('kind')}")
        role = actor.get("role")
        if role not in allowed_roles(event_type):
            self._record_denial(event_type, actor, obj, "role not allowed")
            raise CapabilityError(f"{role} 无权产生 {event_type}")
        lifecycle = deferred_resume.is_lifecycle(event_type, payload)
        if not lifecycle or event_type != "task.skipped" or flow_model.RESUME_AFTER not in payload:
            validate_payload(event_type, payload, object_kind=obj["kind"])
        with nullcontext() if locked else self.locked():
            return self._commit_raw(event_type, actor, obj, payload, cause_seq=cause_seq, at=at, expected_head=expected_head)

    def _commit_raw(
        self, event_type: str, actor: dict[str, str], obj: dict[str, Any], payload: dict[str, Any],
        *, cause_seq: int | None = None, at: str | None = None, expected_head: str | None = None,
    ) -> dict[str, Any]:
        if event_type in ledger_write_tx.MIGRATED_EVENT_TYPES and not ledger_write_tx.has_commit_permit(self, event_type, actor):
            path = "/registration" if event_type in REGISTRATION_EVENTS else "/write_tx"
            raise CapabilityError(f"{event_type} 缺少中央写事务提交许可", path=path)
        if event_type in REGISTRATION_EVENTS and not ((permit := _registration_permit.get()) and permit(self, event_type, actor, obj, payload, cause_seq, True, at)):
            self._record_denial(event_type, actor, obj, "registration permit missing or invalid")
            raise CapabilityError("注册事件需要本次事务的收据核验许可", path="/registration")
        if not self._owns_lock():
            raise LedgerError("a live ledger write lock is required", code="E_LEDGER_BUSY")
        predecessors = self._write_history()
        previous = predecessors[-1] if predecessors else None
        if expected_head is not None and expected_head != (previous["hash"] if previous else ZERO_HASH):
            raise LedgerError("ledger predecessor changed", code="E_HEAD_MISMATCH")
        effective = self.monotonic_writes()
        if effective:
            effective_at, at = self._effective_stamp(predecessors)
        else:
            if at is None:
                at = self._write.commit_at = self._clock_ms()
            effective_at = ledger_time_view.parse_at(at)
        if event_type == ARCH_MODULE_PROVISIONAL:
            _approve_provisional(self.dir.parent, obj, payload, ledger_time_view.visible_prefix(predecessors, effective_at))
        if deferred_resume.is_lifecycle(event_type, payload) or event_type in DISPATCH_EVENT_TYPES:
            payload = prepare_append_payload(event_type, obj, payload, predecessors or [])
        size = self.path.stat().st_size if self.path.exists() else 0
        first = self._read_first(CURRENT_SEGMENT) if size else None
        count = previous["seq"] - first["seq"] + 1 if first and previous else 0
        event: dict[str, Any] = {
            "v": 1, "seq": previous["seq"] + 1 if previous else 1, "event_id": uuid7(effective_at),
            "type": event_type, "at": at, "actor": actor, "object": obj, "cause_seq": cause_seq, "payload": payload,
            "prev_hash": previous["hash"] if previous else ZERO_HASH,
        }
        if event_type == RATCHET_ALLOCATED: _approve_ratchet(self.dir.parent, event, ledger_time_view.visible_prefix(predecessors, effective_at), physical=predecessors, enforce_expiry=effective)
        elif event_type == EVIDENCE_WAIVED: _approve_waiver(self.dir.parent, event, ledger_time_view.visible_prefix(predecessors, effective_at), effective=effective, check_at=event["at"] if effective else (self._write.commit_at or self._clock_ms()))
        elif event_type == "arch.registered": effective_arch_registration([*predecessors, event], payload["arch_id"])
        if should_rotate(size, count):
            self.rotate(locked=True)
        event["hash"] = envelope_hash(event)
        encoded = canonical_bytes(event)
        with self.path.open("ab") as handle:
            handle.write(encoded + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
        predecessors.append(json.loads(encoded))
        self._write_head({"schema": HEAD_SCHEMA, "segment": CURRENT_SEGMENT, "first_seq": 1, "last_seq": event["seq"], "last_hash": event["hash"]})
        return event

    def record_waiver(self, payload: dict[str, Any], *, actor: dict[str, str], at: str | None = None) -> tuple[dict[str, Any], bool]:
        """登记占位放行；同对象同版本幂等，先校验能力和形状。"""
        return self._record_review_fact(REVIEW_WAIVED, payload, actor=actor, at=at)

    def record_grant(self, payload: dict[str, Any], *, actor: dict[str, str], at: str | None = None) -> tuple[dict[str, Any], bool]:
        """把一条授权（``grant.recorded``）写进账本；语义与幂等键同 :meth:`record_waiver`。"""
        return self._record_review_fact(GRANT_RECORDED, payload, actor=actor, at=at)

    def _record_review_fact(self, event_type: str, payload: dict[str, Any], *, actor: dict[str, str], at: str | None) -> tuple[dict[str, Any], bool]:
        """先判能力，再按类型、对象和版本经中央写事务去重。"""
        validate_payload(event_type, payload)
        identity = payload["object"]
        obj = {"kind": identity["kind"], "id": identity["id"], "rev": identity["revision"]}
        ep = "ledger.record_grant" if event_type == GRANT_RECORDED else "ledger.record_waiver"
        plan = ledger_write_tx.review_fact_plan(event_type, actor, obj, payload)
        with self.write_tx(ep, explicit_at=at, decide=lambda _v: plan) as session:
            assert session.outcome is not None
            return ledger_write_tx.unwrap_review_fact(session.outcome)

    def _record_denial(self, event_type: str, actor: dict[str, str], obj: dict[str, Any], reason: str) -> None:
        """尽力审计越权拒绝；不得掩盖原错或递归（AC-05）。"""
        try:
            self.append(
                "capability.denied", {"role": "validator", "id": "codist.ledger"},
                {"kind": obj.get("kind") if obj.get("kind") in OBJECT_KINDS else "system", "id": str(obj.get("id", "unknown"))},
                {"attempted_type": str(event_type), "actor_role": str(actor.get("role", "")), "actor_id": str(actor.get("id", "")), "reason": reason},
                locked=self._owns_lock(),
            )
        except LedgerError:
            return

    @contextmanager
    def locked(self) -> Iterator[None]:
        with self._lock():
            self._initializing = not self.path.exists() and not self.head_path.exists() and not (self.dir / "archive").exists()
            self._write = _WriteState()
            try:
                yield
            finally:
                self._write = None
                self._initializing = False

    @contextmanager
    def _lock(self) -> Iterator[None]:
        self.dir.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        msvcrt = fcntl = None
        if os.name == "nt":
            import msvcrt  # type: ignore[no-redef]
        else:
            import fcntl  # type: ignore[no-redef]
        locked = False
        try:
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"\0")
            os.lseek(fd, 0, os.SEEK_SET)
            for delay in (*self._lock_retry_delays, None):
                try:
                    if msvcrt is not None: msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    else: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EAGAIN, errno.EACCES, errno.EDEADLK): raise
                    if delay is None: raise LedgerBusy("另一个写者正持有账本锁") from exc
                    time.sleep(delay)
            locked = True
            yield
        finally:
            if locked:
                os.lseek(fd, 0, os.SEEK_SET)
                if msvcrt is not None: msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else: fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

def events(root: str | Path = ".") -> list[dict[str, Any]]:
    return Ledger(root).events()

def empty_skeleton(root: str | Path = ".") -> bool:
    """``codist init`` 建的空骨架：``ledger/`` 在，但一条事件都没写过（AC-127）。

    只读消费者（如 ``codist.next``）要能把这种骨架当成"零事件"，而不是当成
    "当前段缺失"的损坏账本；有 ``HEAD``、归档段或当前段时一律不算空骨架，
    交回 :class:`Ledger` 按损坏拒绝。
    """
    directory = Path(root) / "ledger"
    return (directory.is_dir() and not (directory / CURRENT_SEGMENT).is_file()
            and not (directory / "HEAD.json").exists() and not (directory / "archive").exists())

def last(root: str | Path = ".") -> dict[str, Any] | None:
    return Ledger(root).last()

def rotate(root: str | Path = ".", *, retry_busy: bool = False) -> bool:
    return Ledger(root, retry_busy=retry_busy).rotate()

def verify(root: str | Path = ".") -> int:
    return Ledger(root).verify()

def recover(root: str | Path = ".", *, retry_busy: bool = False) -> int:
    return _recover(Ledger(root, retry_busy=retry_busy), _safe_segment, uuid7, utc_now_ms)
