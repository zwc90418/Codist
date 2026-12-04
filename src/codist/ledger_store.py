"""账本 IO：跨段读取、单写者追加、HEAD 缓存与不可变归档。"""

from __future__ import annotations

import errno, hashlib, json, os, secrets, time, uuid
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from collections.abc import Iterator, Mapping, Sequence
from datetime import timedelta
from pathlib import Path
from typing import Any

from . import clock, deferred_resume, evidence_waiver, flow_model, ratchet_inputs, waiver_receipt_model, waiver_snapshot
from ._ledger_recover import _recover
from .canonical import canonical_bytes, sha256_hex
from .ledger_core import (
    ARCH_MODULE_PROVISIONAL, DISPATCH_EVENT_TYPES, EVENT_TYPES, EVIDENCE_WAIVED, GRANT_RECORDED, OBJECT_KINDS, RATCHET_ALLOCATED, REGISTRATION_EVENTS, REVIEW_WAIVED, ZERO_HASH,
    CapabilityError, LedgerBusy, LedgerError, PayloadSchemaError, allowed_roles, effective_arch_registration, envelope_hash, first_ratchet_allocation,
    _registration_permit, prepare_append_payload, provisional_layer_violations, provisional_module_layers, ratchet_approval_error, should_rotate, validate_append_at, validate_payload,
)
from .ledger_shapes import RATCHET_MEASURED_FROM
from .ratchet_inputs import HEAD_SCHEMA as HEAD_SCHEMA, VerifiedLedgerReader, _refusal, _safe_segment, _segment_name
CURRENT_SEGMENT = _segment_name()
FUTURE_AT_TOLERANCE = timedelta(seconds=5)
_LOCK_RETRY_DELAYS = (0.05, 0.10, 0.20)
_host_waiver: ContextVar[tuple[Path, str, waiver_receipt_model.HostRun] | None] = ContextVar("host_waiver", default=None)
def _approve_provisional(root: Path, obj: dict, payload: dict, events: list[dict]) -> None:
    registration = effective_arch_registration(events, obj.get("id"))
    try: layers, module_layers = ratchet_inputs.provisional_arch_inputs(root, obj, registration)
    except (OSError, ValueError, TypeError, KeyError) as exc: raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: {exc}", code="E_LEDGER_SCHEMA") from exc
    module_layers.update(provisional_module_layers(events, registration))
    if issues := provisional_layer_violations(payload["module"], payload["layer"], layers=layers, module_layers=module_layers):
        raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: {'; '.join(issues)}", code="E_LEDGER_SCHEMA")

def _approve_ratchet(root: Path, event: dict, events: list[dict]) -> None:
    payload = event["payload"]
    try:
        measured = len(ratchet_inputs.read_text(ratchet_inputs.checked_path(root, payload["file"])).splitlines())
    except (OSError, ValueError) as exc:
        raise PayloadSchemaError(f"{RATCHET_ALLOCATED}: cannot measure {payload['file']}: {exc}", code="E_LEDGER_SCHEMA") from exc
    event["payload"] = payload | {RATCHET_MEASURED_FROM: measured}
    grant = next((entry for entry in reversed(events) if entry["seq"] == payload["grant_seq"]), None)
    issue = ratchet_approval_error(event, grant)
    if (issue is None and isinstance(grant["payload"]["scope"].get("single_grant"), dict)
            and first_ratchet_allocation(events, grant) is not None):
        issue = f"single grant {payload['grant_seq']} already has an allocation"
    if issue is not None:
        raise PayloadSchemaError(f"{RATCHET_ALLOCATED}: {issue}", code="E_LEDGER_SCHEMA")
    try: limit = ratchet_inputs.effective_line_limit(root, events=events)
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
def _approve_waiver(root: Path, event: dict, events: list[dict]) -> None:
    bound = _host_waiver.get(); _host_waiver.set(None)
    if bound is None or bound[:2] != (root.resolve(), event["prev_hash"]) or not bound[2].verified_origin():
        raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 缺本轮宿主收据或快照摘要无效", code="E_LEDGER_SCHEMA")
    try: receipt = json.loads(bound[2].receipt)
    except (UnicodeError, ValueError) as exc: raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 宿主收据损坏", code="E_LEDGER_SCHEMA") from exc
    smap = receipt.get("source_map") if isinstance(receipt, dict) and isinstance(receipt.get("source_map"), dict) else {}
    try: live = _waiver_tree(root, events, waiver=True)
    except OSError as exc: raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 无法完整遍历工作树：{exc}", code="E_LEDGER_SCHEMA") from exc
    rev_path, final_at = evidence_waiver.review_report_path(events, event["payload"]), utc_now_ms()
    final_day = fm.date().isoformat() if (fm := evidence_waiver._iso_moment(final_at)) else ""
    if (not isinstance(receipt, dict) or receipt.get("schema") != evidence_waiver.RERUN_SCHEMA or not bound[2].matches(live, smap) or any(src not in live for src in smap.values())
            or (bound[2].eval_day and bound[2].eval_day != final_day)
            or not waiver_snapshot.same_snapshot(waiver_snapshot.identity_digest(live, smap), receipt.get("snapshot_digest"))):
        raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: 提交输入已漂移或快照摘要与收据不符", code="E_LEDGER_SCHEMA")
    if issue := evidence_waiver.decide(events, event["payload"], at=event["at"], check_at=final_at, actor_id=event["actor"].get("id"), envelope_object=event["object"],
                                       review_raw=_waiver_input_bytes(root, rev_path) if rev_path else None, rerun=receipt, waiver_seq=event["seq"], require_rerun=True, require_registered=False, allow_legacy_rerun=False):
        raise PayloadSchemaError(f"{EVIDENCE_WAIVED}: {issue[1]}", code=issue[0])
def utc_now_ms() -> str:
    instant = clock.utc_now()
    return instant.strftime("%Y-%m-%dT%H:%M:%S.") + f"{instant.microsecond // 1000:03d}Z"


def uuid7() -> str:
    millis = clock.now_ms() & ((1 << 48) - 1)
    rand = secrets.token_bytes(10)
    rand_a = int.from_bytes(rand[:2], "big") & 0x0FFF
    rand_b = int.from_bytes(rand[2:], "big") & ((1 << 62) - 1)
    value = (millis << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=value))


def _write_atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


class Ledger(VerifiedLedgerReader):
    def __init__(self, root: str | Path = ".", *, retry_busy: bool = False) -> None:
        super().__init__(root)
        self._lock_retry_delays = _LOCK_RETRY_DELAYS if retry_busy else ()

    def _require_current(self) -> None:
        if not self.dir.is_dir() or not self.path.is_file(): raise _refusal(CURRENT_SEGMENT, 1, "账本或当前段不存在", "E_LEDGER_MISSING")

    def verify(self) -> int:
        self._require_current()
        scanned = self._scan()
        count = self._verify_scanned(scanned)
        head = self._read_head()
        if head:
            actual = self._head_from_scan(scanned)
            if head != actual:
                raise _refusal(head["segment"], head["last_seq"], "HEAD 与链尾不符", "E_HEAD_MISMATCH")
        return count

    def find_event(self, event_type: str, **payload: Any) -> dict[str, Any] | None:
        for event in self.events():
            if event.get("type") != event_type:
                continue
            body = event.get("payload") or {}
            if all(body.get(key) == value for key, value in payload.items()):
                return event
        return None

    def _read_tail(self, segment: str) -> dict[str, Any] | None:
        """从尾部按块读取，支持一条事件超过 64 KiB。"""
        try:
            with (self.dir / segment).open("rb") as handle:
                position = handle.seek(0, os.SEEK_END)
                data = b""
                while position:
                    size = min(position, 65536)
                    position -= size
                    handle.seek(position)
                    data = handle.read(size) + data
                    if b"\n" in data.rstrip(b"\n"):
                        break
            line = data.rstrip(b"\n").rsplit(b"\n", 1)[-1]
            event = json.loads(line)
        except (OSError, ValueError, UnicodeError):
            return None
        return event if isinstance(event, dict) else None

    def _read_first(self, segment: str) -> dict[str, Any] | None:
        try:
            with (self.dir / segment).open("rb") as handle:
                event = json.loads(handle.readline())
        except (OSError, ValueError, UnicodeError):
            return None
        return event if isinstance(event, dict) else None

    def _cached_last(self) -> dict[str, Any] | None:
        head = self._read_head()
        if not head or not self.path.is_file() or not _safe_segment(head["segment"]):
            return None
        segment = head["segment"]
        segments = self._segments()
        if not self.path.stat().st_size:
            segments.pop()
        if not segments or segment != segments[-1] or (self.dir / segment).is_symlink():
            return None
        tail = self._read_tail(segment)
        if (
            tail and head["first_seq"] == 1
            and tail.get("seq") == head["last_seq"] and tail.get("hash") == head["last_hash"]
            and tail.get("hash") == envelope_hash(tail)
        ):
            return tail
        return None

    def last(self, *, locked: bool = False) -> dict[str, Any] | None:
        if not self.dir.exists():
            return None
        cached = self._cached_last()
        if cached is not None:
            return cached
        guard = nullcontext() if locked else self.locked()
        with guard:
            scanned = self._scan()
            self._verify_scanned(scanned)
            head = self._head_from_scan(scanned)
            if head is None:
                return None
            self._write_head(head)
            return next(records[-1] for _, records in reversed(scanned) if records)

    @staticmethod
    def _head_from_scan(scanned: list[tuple[str, list[dict[str, Any]]]]) -> dict[str, Any] | None:
        for segment, records in reversed(scanned):
            if records:
                return {
                    "schema": HEAD_SCHEMA, "segment": segment,
                    "first_seq": next(events[0]["seq"] for _, events in scanned if events),
                    "last_seq": records[-1]["seq"], "last_hash": records[-1]["hash"],
                }
        return None

    def _write_head(self, head: dict[str, Any]) -> None:
        _write_atomic(self.head_path, canonical_bytes(head) + b"\n")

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
        *, cause_seq: int | None = None, locked: bool = False, at: str | None = None,
    ) -> dict[str, Any]:
        validate_append_at(at)
        if event_type not in EVENT_TYPES:
            self._record_denial(event_type, actor, obj, "unregistered event type")
            raise CapabilityError(f"未登记的事件类型：{event_type}")
        if obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"未登记的 object.kind：{obj.get('kind')}")
        role = actor.get("role")
        if role not in allowed_roles(event_type):
            self._record_denial(event_type, actor, obj, "role not allowed")
            raise CapabilityError(f"{role} 无权产生 {event_type}")
        if event_type in REGISTRATION_EVENTS and not (
            (permit := _registration_permit.get()) and permit(self, event_type, actor, obj, payload, cause_seq, locked, at)
        ):
            self._record_denial(event_type, actor, obj, "registration permit missing or invalid")
            raise CapabilityError("注册事件需要本次事务的收据核验许可", path="/registration")
        lifecycle = deferred_resume.is_lifecycle(event_type, payload)
        if not lifecycle or event_type != "task.skipped" or flow_model.RESUME_AFTER not in payload:
            validate_payload(event_type, payload, object_kind=obj["kind"])
        with nullcontext() if locked else self.locked():
            at = utc_now_ms() if at is None else at
            history = (event_type in DISPATCH_EVENT_TYPES
                       or event_type in (RATCHET_ALLOCATED, ARCH_MODULE_PROVISIONAL, EVIDENCE_WAIVED, "arch.registered")
                       or (lifecycle and deferred_resume.needs_history(obj, payload)))
            predecessors = self.verified_events() if history else None
            if event_type == ARCH_MODULE_PROVISIONAL:
                _approve_provisional(self.dir.parent, obj, payload, predecessors)
            if lifecycle or event_type in DISPATCH_EVENT_TYPES:
                payload = prepare_append_payload(event_type, obj, payload, predecessors or [])
            previous = self.last(locked=True) if predecessors is None else next(reversed(predecessors), None)
            size = self.path.stat().st_size if self.path.exists() else 0
            first = self._read_first(CURRENT_SEGMENT) if size else None
            count = previous["seq"] - first["seq"] + 1 if first and previous else 0
            event: dict[str, Any] = {
                "v": 1, "seq": previous["seq"] + 1 if previous else 1,
                "event_id": uuid7(), "type": event_type,
                "at": at,
                "actor": actor, "object": obj, "cause_seq": cause_seq, "payload": payload,
                "prev_hash": previous["hash"] if previous else ZERO_HASH,
            }
            if event_type == RATCHET_ALLOCATED: _approve_ratchet(self.dir.parent, event, predecessors)
            elif event_type == EVIDENCE_WAIVED: _approve_waiver(self.dir.parent, event, predecessors)
            elif event_type == "arch.registered": effective_arch_registration([*predecessors, event], payload["arch_id"])
            if should_rotate(size, count):
                self.rotate(locked=True)
            event["hash"] = envelope_hash(event)
            with self.path.open("ab") as handle:
                handle.write(canonical_bytes(event) + b"\n")
                handle.flush()
                os.fsync(handle.fileno())
            self._write_head({
                "schema": HEAD_SCHEMA, "segment": CURRENT_SEGMENT, "first_seq": 1,
                "last_seq": event["seq"], "last_hash": event["hash"],
            })
            return event

    def record_waiver(self, payload: dict[str, Any], *, actor: dict[str, str], at: str | None = None) -> tuple[dict[str, Any], bool]:
        """登记占位放行；同对象同版本幂等，先校验能力和形状。"""
        return self._record_review_fact(REVIEW_WAIVED, payload, actor=actor, at=at)

    def record_grant(self, payload: dict[str, Any], *, actor: dict[str, str], at: str | None = None) -> tuple[dict[str, Any], bool]:
        """把一条授权（``grant.recorded``）写进账本；语义与幂等键同 :meth:`record_waiver`。"""
        return self._record_review_fact(GRANT_RECORDED, payload, actor=actor, at=at)

    def _record_review_fact(
        self, event_type: str, payload: dict[str, Any], *, actor: dict[str, str], at: str | None
    ) -> tuple[dict[str, Any], bool]:
        """先判能力，再按类型、对象和版本去重。"""
        # 先判形状再碰盘：缺字段的 payload 不留下任何账本目录或事件。
        validate_payload(event_type, payload)
        identity = payload["object"]
        obj = {"kind": identity["kind"], "id": identity["id"], "rev": identity["revision"]}
        role = actor.get("role")
        if role not in allowed_roles(event_type):
            # 与 ``append`` 同一份能力表，拒绝本身同样留痕（AC-05）。
            self._record_denial(event_type, actor, obj, "role not allowed")
            raise CapabilityError(f"{role} 无权产生 {event_type}")
        with self.locked():
            existing = self.find_event(event_type, object=identity)
            if existing is not None:
                return existing, False
            return self.append(event_type, actor, obj, payload, at=at, locked=True), True

    def _record_denial(
        self, event_type: str, actor: dict[str, str], obj: dict[str, Any], reason: str,
    ) -> None:
        """尽力审计越权拒绝；不得掩盖原错或递归（AC-05）。"""
        try:
            self.append(
                "capability.denied",
                {"role": "validator", "id": "codist.ledger"},
                {"kind": obj.get("kind") if obj.get("kind") in OBJECT_KINDS else "system",
                 "id": str(obj.get("id", "unknown"))},
                {
                    "attempted_type": str(event_type),
                    "actor_role": str(actor.get("role", "")),
                    "actor_id": str(actor.get("id", "")),
                    "reason": reason,
                },
            )
        except LedgerError:
            return

    @contextmanager
    def locked(self) -> Iterator[None]:
        with self._lock():
            self._initializing = not self.path.exists() and not self.head_path.exists() and not (self.dir / "archive").exists()
            try:
                yield
            finally:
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
                if msvcrt is not None:
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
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
    return (
        directory.is_dir()
        and not (directory / CURRENT_SEGMENT).is_file()
        and not (directory / "HEAD.json").exists()
        and not (directory / "archive").exists()
    )

def last(root: str | Path = ".") -> dict[str, Any] | None:
    return Ledger(root).last()

def rotate(root: str | Path = ".", *, retry_busy: bool = False) -> bool:
    return Ledger(root, retry_busy=retry_busy).rotate()

def verify(root: str | Path = ".") -> int:
    return Ledger(root).verify()

def recover(root: str | Path = ".", *, retry_busy: bool = False) -> int:
    return _recover(Ledger(root, retry_busy=retry_busy), _safe_segment, uuid7, utc_now_ms)
