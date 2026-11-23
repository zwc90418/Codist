"""账本 IO：跨段读取、单写者追加、HEAD 缓存与不可变归档。"""

from __future__ import annotations

import json
import os
import re
import secrets
import uuid
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Any, Iterator

from . import clock, deferred_resume, flow_model
from ._ledger_recover import _recover
from .canonical import canonical_bytes
from .ledger_core import (
    DISPATCH_EVENT_TYPES, EVENT_TYPES, GRANT_RECORDED, OBJECT_KINDS, REVIEW_WAIVED, ZERO_HASH,
    CapabilityError, LedgerBusy, LedgerError, PayloadSchemaError,
    allowed_roles, envelope_hash, prepare_append_payload, should_rotate, validate_payload, verify_chain,
)

def utc_now_ms() -> str:
    """UTC ISO-8601，毫秒精度，以 ``Z`` 结尾。"""
    instant = clock.utc_now()
    return instant.strftime("%Y-%m-%dT%H:%M:%S.") + f"{instant.microsecond // 1000:03d}Z"


def uuid7() -> str:
    """UUIDv7：48 位毫秒时间戳 + 随机位。"""
    millis = clock.now_ms() & ((1 << 48) - 1)
    rand = secrets.token_bytes(10)
    rand_a = int.from_bytes(rand[:2], "big") & 0x0FFF
    rand_b = int.from_bytes(rand[2:], "big") & ((1 << 62) - 1)
    value = (millis << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=value))


HEAD_SCHEMA = "codist/ledger-head@1"
HEAD_KEYS = frozenset({"schema", "segment", "first_seq", "last_seq", "last_hash"})
_SEGMENT = re.compile(r"segment-([0-9]{6,})\.jsonl\Z")


def _write_atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _refusal(segment: str, seq: int, detail: str, code: str = "E_SEGMENT_TAMPERED") -> LedgerError:
    return LedgerError(f"{segment} seq={seq}: {detail}", code=code)


def _segment_name(first_seq: int) -> str:
    return f"archive/segment-{first_seq:06d}.jsonl"


def _safe_segment(segment: str) -> bool:
    if segment == "current.jsonl":
        return True
    if not segment.startswith("archive/"):
        return False
    match = _SEGMENT.fullmatch(segment[8:])
    return match is not None and int(match[1]) > 0 and segment == _segment_name(int(match[1]))


class Ledger:
    """一个账本根的读写入口；所有追加、缓存重建与切段共用一把锁。"""

    def __init__(self, root: str | Path = ".") -> None:
        self.dir = Path(root) / "ledger"
        self.path = self.dir / "current.jsonl"
        self.head_path = self.dir / "HEAD.json"
        self.lock_path = self.dir / ".lock"
        self._initializing = False

    def _require_current(self) -> None:
        if not self.dir.is_dir() or not self.path.is_file():
            raise _refusal("current.jsonl", 1, "账本或当前段不存在", "E_LEDGER_MISSING")

    def _segments(self) -> list[str]:
        if not self.dir.exists():
            return []
        if not self.path.is_file():
            # register 的外层事务先拿锁，再决定是否写第一条事件。
            # 仅当前持锁实例的新账本初始化允许没有任何段或 HEAD。
            if self._initializing and not self.head_path.exists() and not (self.dir / "archive").exists():
                return []
            raise _refusal("current.jsonl", 1, "当前段缺失")
        if self.path.is_symlink():
            raise _refusal("current.jsonl", 1, "段不能是符号链接")
        archive = self.dir / "archive"
        names = []
        if archive.exists():
            if not archive.is_dir() or archive.is_symlink():
                raise _refusal("archive", 1, "归档目录无效")
            for path in sorted(archive.iterdir(), key=lambda item: item.name):
                name = f"archive/{path.name}"
                if not _safe_segment(name) or not path.is_file() or path.is_symlink():
                    raise _refusal(name, 1, "归档段名或文件无效/重名")
                names.append(name)
        names.sort(key=lambda name: int(_SEGMENT.fullmatch(name[8:])[1]))
        return names + ["current.jsonl"]

    def _read_segment(self, segment: str, expected: int) -> list[dict[str, Any]]:
        records = []
        try:
            with (self.dir / segment).open("r", encoding="utf-8", newline="") as handle:
                for line in handle:
                    try:
                        event = json.loads(line)
                    except (ValueError, UnicodeError) as exc:
                        raise _refusal(segment, expected, "事件不是合法 JSON") from exc
                    if not isinstance(event, dict):
                        raise _refusal(segment, expected, "事件不是 JSON 对象")
                    seq = event.get("seq")
                    if type(seq) is not int or seq != expected:
                        raise _refusal(segment, expected, f"seq 空洞或重复，实际为 {seq!r}")
                    records.append(event)
                    expected += 1
        except (OSError, UnicodeError) as exc:
            raise _refusal(segment, expected, "段缺失或无法读取 UTF-8") from exc
        if segment != "current.jsonl" and (not records or segment != _segment_name(records[0]["seq"])):
            raise _refusal(segment, expected - len(records), "段名与首 seq 不符或归档段为空")
        return records

    def _scan(self) -> list[tuple[str, list[dict[str, Any]]]]:
        scanned = []
        expected = 1
        names = self._segments()
        for segment in names:
            records = self._read_segment(segment, expected)
            scanned.append((segment, records))
            expected += len(records)
        head = self._read_head()
        if names and head:
            segment = head["segment"]
            if not _safe_segment(segment):
                raise _refusal("HEAD.json", head["last_seq"], "HEAD.segment 必须是账本内的规范相对段名", "E_HEAD_MISMATCH")
            if segment not in names:
                raise _refusal(segment, head["last_seq"], "HEAD 所指段缺失")
        return scanned

    def events(self) -> list[dict[str, Any]]:
        """按 seq 读取全部段，只验证结构与连续性，不检查哈希链。"""
        return [event for _, records in self._scan() for event in records]

    @staticmethod
    def _verify_scanned(scanned: list[tuple[str, list[dict[str, Any]]]]) -> int:
        expected, previous = 1, ZERO_HASH
        for segment, records in scanned:
            # 逐条定位拒绝，使封套/payload 错误也带真实段名与 seq。
            for event in records:
                try:
                    verify_chain([event], first_seq=expected, prev_hash=previous)
                except PayloadSchemaError as exc:
                    raise _refusal(segment, expected, str(exc), exc.code) from exc
                except (LedgerError, TypeError, ValueError, KeyError) as exc:
                    raise _refusal(segment, expected, str(exc)) from exc
                previous = event["hash"]
                expected += 1
        return expected - 1

    def verified_events(self) -> list[dict[str, Any]]:
        """旧消费者的全量读取面；无账本仍返回零事件。"""
        scanned = self._scan()
        self._verify_scanned(scanned)
        return [event for _, records in scanned for event in records]

    def verify(self) -> int:
        """全量只读校验；旧格式/缺失 HEAD 只是缓存缺失。"""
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

    def _read_head(self) -> dict[str, Any]:
        try:
            head = json.loads(self.head_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError):
            return {}
        if not isinstance(head, dict) or set(head) != HEAD_KEYS or head.get("schema") != HEAD_SCHEMA:
            return {}
        if (
            not isinstance(head["segment"], str)
            or type(head["first_seq"]) is not int or type(head["last_seq"]) is not int
            or not 1 <= head["first_seq"] <= head["last_seq"]
            or not isinstance(head["last_hash"], str)
            or re.fullmatch(r"[0-9a-f]{64}", head["last_hash"]) is None
        ):
            return {}
        return head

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
        """归档非空 current；空段不动 HEAD，缺段不自行恢复。"""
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
        """追加一条事件；``at`` 可选，供调用方注入时钟（缺省才取墙钟）。"""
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
            validate_payload(event_type, payload)
        with nullcontext() if locked else self.locked():
            history = event_type in DISPATCH_EVENT_TYPES or (lifecycle and deferred_resume.needs_history(obj, payload))
            predecessors = self.verified_events() if history else None
            if lifecycle or predecessors is not None:
                payload = prepare_append_payload(event_type, obj, payload, predecessors or [])
            previous = self.last(locked=True) if predecessors is None else next(reversed(predecessors), None)
            size = self.path.stat().st_size if self.path.exists() else 0
            first = self._read_first("current.jsonl") if size else None
            count = previous["seq"] - first["seq"] + 1 if first and previous else 0
            if should_rotate(size, count):
                self.rotate(locked=True)
            event: dict[str, Any] = {
                "v": 1, "seq": previous["seq"] + 1 if previous else 1,
                "event_id": uuid7(), "type": event_type,
                "at": utc_now_ms() if at is None else at,
                "actor": actor, "object": obj, "cause_seq": cause_seq, "payload": payload,
                "prev_hash": previous["hash"] if previous else ZERO_HASH,
            }
            event["hash"] = envelope_hash(event)
            with self.path.open("ab") as handle:
                handle.write(canonical_bytes(event) + b"\n")
                handle.flush()
                os.fsync(handle.fileno())
            self._write_head({
                "schema": HEAD_SCHEMA, "segment": "current.jsonl", "first_seq": 1,
                "last_seq": event["seq"], "last_hash": event["hash"],
            })
            return event

    def record_waiver(
        self,
        payload: dict[str, Any],
        *,
        actor: dict[str, str],
        at: str | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """把一条占位放行（``review.waived``）写进账本；同键重放不追加第二条。

        幂等键是 ``(type, object.id, object.revision)``（REQ-110）：同一对象同一
        版本重复登记不会产生第二条事件，也不会改既有事件。payload 的五个必填事实
        由 :func:`codist.ledger_core.validate_payload` 判——缺理由/到期/授权来源在
        **任何磁盘写入之前**就被拒（fail-closed）。
        """
        return self._record_review_fact(REVIEW_WAIVED, payload, actor=actor, at=at)

    def record_grant(
        self,
        payload: dict[str, Any],
        *,
        actor: dict[str, str],
        at: str | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """把一条授权（``grant.recorded``）写进账本；语义与幂等键同 :meth:`record_waiver`。"""
        return self._record_review_fact(GRANT_RECORDED, payload, actor=actor, at=at)

    def _record_review_fact(
        self, event_type: str, payload: dict[str, Any], *, actor: dict[str, str], at: str | None
    ) -> tuple[dict[str, Any], bool]:
        """豁免/授权共用的写入口：先判 payload 与能力，再按 ``(type, 对象, 版本)`` 去重。

        能力判定在去重**之前**：越权的重放不能因为「这条事件已经存在」而被静默放行。
        """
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
        """AC-05：越权拒绝本身要留痕（``capability.denied``，validator 写）。

        这是**尽力而为**的审计：拒绝已经是终态，记账失败不得掩盖原始错误，
        也不得递归（本事件只允许 validator，且不再走能力检查的拒绝分支）。
        """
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
        """保留 register 的事务锁接口；锁内不做网络操作。"""
        with self._lock():
            # 锁文件本身不是账本事件；初始化状态只对持锁事务可见。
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
            try:
                if msvcrt is not None:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise LedgerBusy("另一个写者正持有账本锁") from exc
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
        and not (directory / "current.jsonl").is_file()
        and not (directory / "HEAD.json").exists()
        and not (directory / "archive").exists()
    )

def last(root: str | Path = ".") -> dict[str, Any] | None:
    return Ledger(root).last()

def rotate(root: str | Path = ".") -> bool:
    return Ledger(root).rotate()

def verify(root: str | Path = ".") -> int:
    return Ledger(root).verify()

def recover(root: str | Path = ".") -> int:
    return _recover(Ledger(root), _safe_segment, uuid7, utc_now_ms)
