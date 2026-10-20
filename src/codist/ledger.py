"""追加事件流水：封套、哈希链、单写者锁与最小校验。

M1 只实现"能安全追加一条合法事件"所需的部分；fold / 轮转 / 归档 / 全量
校验后续提交补。契约见 ``docs/REQUIREMENTS.draft.md`` §3.1–3.4、§5。

事件哈希覆盖封套除 ``hash`` 外的全部字段；``prev_hash`` 指向上一条的
``hash``，首条为 64 个 ``0``。写者锁用 OS 文件锁，崩溃自动释放。
"""

from __future__ import annotations

import json
import os
import secrets
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .canonical import canonical_bytes, sha256_hex

ZERO_HASH = "0" * 64
LEDGER_DIR = Path("ledger")
CURRENT_NAME = "current.jsonl"
HEAD_NAME = "HEAD.json"
LOCK_NAME = ".lock"

ENVELOPE_KEYS = frozenset(
    {
        "v",
        "seq",
        "event_id",
        "type",
        "at",
        "actor",
        "object",
        "cause_seq",
        "payload",
        "prev_hash",
        "hash",
    }
)

ROLES = frozenset(
    {"operator", "supervisor", "worker", "reviewer", "dispatch", "validator", "system"}
)
OBJECT_KINDS = frozenset(
    {"task", "prd", "drawing", "review", "dispatch", "proposal", "grant", "note", "system"}
)

EVENT_TYPES = frozenset(
    {
        "prd.registered",
        "drawing.validated",
        "drawing.rejected",
        "task.activated",
        "task.completed",
        "task.accepted",
        "task.repairing",
        "task.blocked",
        "task.unblocked",
        "task.skipped",
        "review.requested",
        "review.received",
        "finding.resolved",
        "finding.disputed",
        "finding.adjudicated",
        "dispatch.requested",
        "dispatch.ended",
        "proposal.raised",
        "proposal.decided",
        "note.recorded",
        "note.closed",
        "grant.issued",
        "grant.revoked",
        "operator.override",
        "system.recovered",
        "loop.started",
        "loop.stopped",
        "escalation.raised",
        "polish.requested",
    }
)

_SUPERVISOR_ONLY = frozenset({"supervisor"})
_CAPABILITIES: dict[str, frozenset[str]] = {
    "prd.registered": frozenset({"validator"}),
    "drawing.validated": frozenset({"validator"}),
    "drawing.rejected": frozenset({"validator"}),
    "proposal.raised": frozenset({"worker"}),
    "note.recorded": frozenset({"worker"}),
    "finding.disputed": frozenset({"worker"}),
    "review.received": frozenset({"reviewer"}),
}


class LedgerError(RuntimeError):
    """账本不可用或内容不合法。"""


class CapabilityError(LedgerError):
    """发起者无权产生该类事件。"""


class LedgerBusy(LedgerError):
    """另一个写者持有锁。"""


def utc_now_ms() -> str:
    """UTC ISO-8601，毫秒精度，以 ``Z`` 结尾。"""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def uuid7() -> str:
    """UUIDv7：48 位毫秒时间戳 + 随机位。"""
    millis = int(time.time() * 1000) & ((1 << 48) - 1)
    rand = secrets.token_bytes(10)
    rand_a = int.from_bytes(rand[:2], "big") & 0x0FFF
    rand_b = int.from_bytes(rand[2:], "big") & ((1 << 62) - 1)
    value = (millis << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return str(uuid.UUID(int=value))


def envelope_hash(event: dict[str, Any]) -> str:
    """封套哈希：除 ``hash`` 外的全部字段。"""
    body = {key: value for key, value in event.items() if key != "hash"}
    return sha256_hex(canonical_bytes(body))


def verify_events(events: list[dict[str, Any]]) -> int:
    """校验 seq、prev_hash、hash 与封套形状；返回事件条数。"""
    prev = ZERO_HASH
    for index, event in enumerate(events, start=1):
        if not isinstance(event, dict) or set(event) != ENVELOPE_KEYS:
            raise LedgerError(f"第 {index} 条事件的封套字段不完整")
        if event["v"] != 1:
            raise LedgerError(f"第 {index} 条事件的 v 必须是 1")
        if event["seq"] != index:
            raise LedgerError(f"第 {index} 条事件的 seq 应为 {index}，实际 {event['seq']}")
        if event["prev_hash"] != prev:
            raise LedgerError(f"第 {index} 条事件的 prev_hash 不连续")
        if event["hash"] != envelope_hash(event):
            raise LedgerError(f"第 {index} 条事件的 hash 不匹配")
        if event["type"] not in EVENT_TYPES:
            raise LedgerError(f"第 {index} 条事件类型未登记：{event['type']}")
        actor = event["actor"]
        if not isinstance(actor, dict) or actor.get("role") not in ROLES:
            raise LedgerError(f"第 {index} 条事件的 actor.role 不合法")
        obj = event["object"]
        if not isinstance(obj, dict) or obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"第 {index} 条事件的 object.kind 不合法")
        prev = event["hash"]
    return len(events)


def allowed_roles(event_type: str) -> frozenset[str]:
    """该类事件的发起者闭集；未列出的只有 supervisor 能发。"""
    return _CAPABILITIES.get(event_type, _SUPERVISOR_ONLY)


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


class Ledger:
    """一个账本目录的读写入口；所有 append 都在同一把锁内完成。"""

    def __init__(self, root: str | Path = ".") -> None:
        self.dir = Path(root) / LEDGER_DIR
        self.path = self.dir / CURRENT_NAME
        self.head_path = self.dir / HEAD_NAME
        self.lock_path = self.dir / LOCK_NAME

    def events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        events: list[dict[str, Any]] = []
        for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise LedgerError(f"账本第 {number} 行不是合法 JSON") from exc
            if not isinstance(event, dict):
                raise LedgerError(f"账本第 {number} 行不是 JSON 对象")
            events.append(event)
        return events

    def find_event(self, event_type: str, **payload: Any) -> dict[str, Any] | None:
        for event in self.events():
            if event.get("type") != event_type:
                continue
            body = event.get("payload") or {}
            if all(body.get(key) == value for key, value in payload.items()):
                return event
        return None

    def append(
        self,
        event_type: str,
        actor: dict[str, str],
        obj: dict[str, Any],
        payload: dict[str, Any],
        *,
        cause_seq: int | None = None,
    ) -> dict[str, Any]:
        if event_type not in EVENT_TYPES:
            raise LedgerError(f"未登记的事件类型：{event_type}")
        if obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"未登记的 object.kind：{obj.get('kind')}")
        role = actor.get("role")
        if role not in allowed_roles(event_type):
            raise CapabilityError(f"{role} 无权产生 {event_type}")
        self.dir.mkdir(parents=True, exist_ok=True)
        with self._lock():
            events = self.events()
            verify_events(events)
            prev = events[-1]["hash"] if events else ZERO_HASH
            event: dict[str, Any] = {
                "v": 1,
                "seq": len(events) + 1,
                "event_id": uuid7(),
                "type": event_type,
                "at": utc_now_ms(),
                "actor": actor,
                "object": obj,
                "cause_seq": cause_seq,
                "payload": payload,
                "prev_hash": prev,
            }
            event["hash"] = envelope_hash(event)
            line = canonical_bytes(event) + b"\n"
            with self.path.open("ab") as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
            self._write_head(events + [event])
            return event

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

    def _write_head(self, events: list[dict[str, Any]]) -> None:
        previous: dict[str, Any] = {}
        if self.head_path.exists():
            try:
                previous = json.loads(self.head_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise LedgerError("HEAD.json 不是合法 JSON") from exc
        last = events[-1]
        head = {
            "seg": previous.get("seg", 1),
            "first_seq": previous.get("first_seq", 1),
            "last_seq": last["seq"],
            "head_hash": last["hash"],
            "snapshot_seq": previous.get("snapshot_seq", 0),
        }
        _write_atomic(self.head_path, canonical_bytes(head) + b"\n")
