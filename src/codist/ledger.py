"""追加事件流水：封套、哈希链、单写者锁与最小校验。

M1 只实现"能安全追加一条合法事件"所需的部分；fold / 轮转 / 归档 / 全量
校验后续提交补。契约见 ``reqdiscuss/codist/REQUIREMENTS.draft.md`` §3.1–3.4、§5。

事件哈希覆盖封套除 ``hash`` 外的全部字段；``prev_hash`` 指向上一条的
``hash``，首条为 64 个 ``0``。写者锁用 OS 文件锁，崩溃自动释放。
"""

from __future__ import annotations

import json
import os
import secrets
import time
import uuid
from contextlib import contextmanager, nullcontext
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
    {"task", "prd", "drawing", "review", "dispatch", "proposal", "grant", "note", "milestone", "system"}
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
        "milestones.confirmed",
        "capability.denied",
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
    "milestones.confirmed": frozenset({"validator"}),
    "capability.denied": frozenset({"validator"}),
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


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_hex64(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def validate_payload(event_type: str, payload: Any) -> None:
    """按事件类型校验 payload 形状；未登记的 payload 形状暂不约束。"""
    if not isinstance(payload, dict):
        raise LedgerError("payload 必须是 JSON 对象")
    if event_type == "drawing.validated":
        _validate_drawing_payload(payload)
        return
    if event_type != "prd.registered":
        return
    required = {
        "prd_id",
        "revision",
        "prd_hash",
        "digest",
        "title",
        "req_count",
        "ac_count",
        "confirmed_by",
        "confirmed_at",
    }
    if set(payload) != required:
        raise LedgerError("prd.registered payload 字段不匹配")
    if not isinstance(payload["prd_id"], str) or not payload["prd_id"]:
        raise LedgerError("prd.registered.prd_id 必须是非空字符串")
    if not _is_int(payload["revision"]) or payload["revision"] < 1:
        raise LedgerError("prd.registered.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload["prd_hash"]) or not _is_hex64(payload["digest"]):
        raise LedgerError("prd.registered 的哈希必须是 64 位十六进制")
    if not isinstance(payload["title"], str):
        raise LedgerError("prd.registered.title 必须是字符串")
    if not _is_int(payload["req_count"]) or not _is_int(payload["ac_count"]):
        raise LedgerError("prd.registered 的计数必须是整数")
    if not isinstance(payload["confirmed_by"], str) or not isinstance(
        payload["confirmed_at"], str
    ):
        raise LedgerError("prd.registered 的确认人与确认时间必须是字符串")


def _validate_drawing_payload(payload: dict[str, Any]) -> None:
    """``drawing.validated``：图纸 id、版本、两个哈希、PRD 引用与任务清单。"""
    required = {"drawing_id", "revision", "drawing_hash", "json_hash", "prd", "task_ids"}
    if set(payload) != required:
        raise LedgerError("drawing.validated payload 字段不匹配")
    if not isinstance(payload["drawing_id"], str) or not payload["drawing_id"]:
        raise LedgerError("drawing.validated.drawing_id 必须是非空字符串")
    if not _is_int(payload["revision"]) or payload["revision"] < 1:
        raise LedgerError("drawing.validated.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload["drawing_hash"]) or not _is_hex64(payload["json_hash"]):
        raise LedgerError("drawing.validated 的哈希必须是 64 位十六进制")
    prd = payload["prd"]
    if not isinstance(prd, dict) or set(prd) != {"id", "rev", "hash"}:
        raise LedgerError("drawing.validated.prd 必须是 {id,rev,hash}")
    if not isinstance(prd["id"], str) or not prd["id"]:
        raise LedgerError("drawing.validated.prd.id 必须是非空字符串")
    if not _is_int(prd["rev"]) or prd["rev"] < 1:
        raise LedgerError("drawing.validated.prd.rev 必须是 ≥1 的整数")
    if not _is_hex64(prd["hash"]):
        raise LedgerError("drawing.validated.prd.hash 必须是 64 位十六进制")
    task_ids = payload["task_ids"]
    if not isinstance(task_ids, list) or any(not isinstance(item, str) for item in task_ids):
        raise LedgerError("drawing.validated.task_ids 必须是字符串数组")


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
        if not isinstance(event["event_id"], str) or not isinstance(event["at"], str):
            raise LedgerError(f"第 {index} 条事件的 event_id / at 不合法")
        if event["cause_seq"] is not None and not _is_int(event["cause_seq"]):
            raise LedgerError(f"第 {index} 条事件的 cause_seq 不合法")
        actor = event["actor"]
        if not isinstance(actor, dict) or actor.get("role") not in ROLES:
            raise LedgerError(f"第 {index} 条事件的 actor.role 不合法")
        obj = event["object"]
        if not isinstance(obj, dict) or obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"第 {index} 条事件的 object.kind 不合法")
        validate_payload(event["type"], event["payload"])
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

    def verified_events(self) -> list[dict[str, Any]]:
        """全量读取并校验哈希链；供 check / verify 使用。"""
        events = self.events()
        verify_events(events)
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
        locked: bool = False,
    ) -> dict[str, Any]:
        if event_type not in EVENT_TYPES:
            raise LedgerError(f"未登记的事件类型：{event_type}")
        if obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"未登记的 object.kind：{obj.get('kind')}")
        role = actor.get("role")
        if role not in allowed_roles(event_type):
            raise CapabilityError(f"{role} 无权产生 {event_type}")
        validate_payload(event_type, payload)
        self.dir.mkdir(parents=True, exist_ok=True)
        guard = nullcontext() if locked else self.locked()
        with guard:
            last = self._last_event()
            event: dict[str, Any] = {
                "v": 1,
                "seq": last["seq"] + 1 if last else 1,
                "event_id": uuid7(),
                "type": event_type,
                "at": utc_now_ms(),
                "actor": actor,
                "object": obj,
                "cause_seq": cause_seq,
                "payload": payload,
                "prev_hash": last["hash"] if last else ZERO_HASH,
            }
            event["hash"] = envelope_hash(event)
            line = canonical_bytes(event) + b"\n"
            with self.path.open("ab") as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
            self._write_head(event["seq"], event["hash"])
            return event

    @contextmanager
    def locked(self) -> Iterator[None]:
        """持有写者锁；register 用它覆盖整个事务，不只是 append。"""
        with self._lock():
            yield

    def _last_event(self) -> dict[str, Any] | None:
        """优先用 HEAD + 文件尾做 O(1) 快路径；对不上再全量校验。"""
        head = self._read_head()
        if head and self.path.exists():
            tail = self._read_tail()
            if (
                tail is not None
                and tail.get("seq") == head.get("last_seq")
                and tail.get("hash") == head.get("head_hash")
                and tail.get("hash") == envelope_hash(tail)
            ):
                return tail
        events = self.events()
        verify_events(events)
        return events[-1] if events else None

    def _read_head(self) -> dict[str, Any]:
        if not self.head_path.exists():
            return {}
        try:
            head = json.loads(self.head_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return {}
        return head if isinstance(head, dict) else {}

    def _read_tail(self) -> dict[str, Any] | None:
        """只读文件尾 64 KiB，取最后一条完整事件。"""
        try:
            size = self.path.stat().st_size
            with self.path.open("rb") as handle:
                handle.seek(max(0, size - 65536))
                data = handle.read()
        except OSError:
            return None
        data = data.rstrip(b"\n")
        if not data:
            return None
        line = data.rsplit(b"\n", 1)[-1]
        try:
            event = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return event if isinstance(event, dict) else None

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

    def _write_head(self, seq: int, head_hash: str) -> None:
        previous = self._read_head()
        head = {
            "seg": previous.get("seg", 1),
            "first_seq": previous.get("first_seq", 1),
            "last_seq": seq,
            "head_hash": head_hash,
            "snapshot_seq": previous.get("snapshot_seq", 0),
        }
        _write_atomic(self.head_path, canonical_bytes(head) + b"\n")
