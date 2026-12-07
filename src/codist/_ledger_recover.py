"""Ledger HEAD reads, atomic updates and recovery of verified segments."""

from __future__ import annotations

import json
import os
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

from . import ledger_time_view
from .ratchet_inputs import HEAD_SCHEMA, VerifiedLedgerReader, _safe_segment
from .canonical import canonical_bytes
from .ledger_core import CapabilityError, LedgerError, allowed_roles, envelope_hash, validate_payload

if TYPE_CHECKING:
    from .ledger_store import Ledger


def matches_append_bytes(paths: list[Path], expected_suffix: bytes, prior_fingerprint: str | None) -> bool:
    """Check a physical ledger append, including any newly rotated segments."""
    digest, tail = sha256(), bytearray()
    remaining = sum(path.stat().st_size for path in paths) - len(expected_suffix)
    if remaining < 0:
        return False
    for path in paths:
        with path.open("rb") as handle:
            while chunk := handle.read(65536):
                digest.update(chunk[:remaining])
                tail.extend(chunk[remaining:])
                remaining = max(0, remaining - len(chunk))
    return remaining == 0 and (prior_fingerprint or "file:" + sha256(b"").hexdigest()) == "file:" + digest.hexdigest() and bytes(tail) == expected_suffix


def _write_atomic(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


class _LedgerHead(VerifiedLedgerReader):
    """Read and rebuild the chain-tail cache under the ledger lock."""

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

    def _physical_tail_matches(self, expected_hash: str) -> bool:
        """Confirm the physical predecessor, including an empty segment after rotation."""
        try:
            if self.path.stat().st_size:
                segment = self.path.name
            else:
                archives = self._segments()[:-1]
                if not archives:
                    return False
                segment = archives[-1]
            tail = self._read_tail(segment)
            return bool(tail and tail.get("hash") == expected_hash and envelope_hash(tail) == expected_hash)
        except (OSError, ValueError, RuntimeError, TypeError):
            return False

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

def _scan(ledger: Ledger, safe_segment: Callable[[str], bool]) -> list[tuple[str, list[dict[str, Any]]]]:
    if ledger.path.exists() or ledger.path.is_symlink():
        names = ledger._segments()
    else:
        # 崩在归档改名后时只虚拟一个空 current；验证前不能创建文件。
        archive = ledger.dir / "archive"
        names = []
        if archive.exists() or archive.is_symlink():
            if not archive.is_dir() or archive.is_symlink():
                raise LedgerError("archive seq=1: 归档目录无效")
            for path in sorted(archive.iterdir(), key=lambda item: item.name):
                name = f"archive/{path.name}"
                if not safe_segment(name) or not path.is_file() or path.is_symlink():
                    raise LedgerError(f"{name} seq=1: 归档段名或文件无效/重名")
                names.append(name)
        names.sort(key=lambda name: int(name[16:-6]))
        names.append("current.jsonl")
    scanned = []
    expected = 1
    for name in names:
        records = [] if name == "current.jsonl" and not ledger.path.exists() else ledger._read_segment(name, expected)
        scanned.append((name, records))
        expected += len(records)
    return scanned


def _append_recovered(
    ledger: Ledger, previous: dict[str, Any], payload: dict[str, Any],
    event_id: str, stamp: str,
) -> dict[str, Any]:
    # 使用 T01 的能力权威；专用追加不轮转、不提前重建 HEAD，避免抹掉修前证据。
    event_type = "system.recovered"
    actor = {"role": "validator", "id": "codist.ledger"}
    if actor["role"] not in allowed_roles(event_type):
        raise CapabilityError(f"{actor['role']} 无权产生 {event_type}")
    validate_payload(event_type, payload)
    event = {
        "v": 1, "seq": previous["seq"] + 1, "event_id": event_id,
        "type": event_type, "at": stamp, "actor": actor,
        "object": {"kind": "system", "id": "ledger"}, "cause_seq": None,
        "payload": payload, "prev_hash": previous["hash"],
    }
    event["hash"] = envelope_hash(event)
    with ledger.path.open("ab") as handle:
        handle.write(canonical_bytes(event) + b"\n")
        handle.flush()
        os.fsync(handle.fileno())
    return event


def _recover(
    ledger: Ledger, safe_segment: Callable[[str], bool],
    event_id: Callable[..., str], now: Callable[[], str],
) -> int:
    if not ledger.dir.is_dir():
        raise LedgerError("ledger/ 不存在", code="E_LEDGER_MISSING")
    with ledger.locked():
        scanned = _scan(ledger, safe_segment)
        count = ledger._verify_scanned(scanned)
        records = [event for _, events in scanned for event in events]
        head = ledger._read_head()
        if head and not safe_segment(head["segment"]):
            head = {}
        if head and (
            not records
            or not records[0]["seq"] <= head["first_seq"] <= records[-1]["seq"]
            or not records[0]["seq"] <= head["last_seq"] <= records[-1]["seq"]
        ):
            raise LedgerError(f"HEAD.json seq={head['last_seq']}: HEAD 首尾 seq 落在链范围外，链长={count}")
        mismatch = bool(head) and head["last_hash"] != records[head["last_seq"] - 1]["hash"]
        already_recovered = mismatch and any(
            event["type"] == "system.recovered" and event["payload"].get("head_last_hash") == head["last_hash"]
            for event in records
        )
        if not ledger.path.exists():
            ledger.path.touch(exist_ok=False)
        if mismatch and not already_recovered:
            ledger._write.events = records
            if ledger_time_view.foundation_activated_seq(records) is not None:
                instant, stamp = ledger._effective_stamp(records)
            else:
                instant, stamp = None, now()
            event = _append_recovered(ledger, records[-1], {
                "head_seq": head["last_seq"], "head_last_hash": head["last_hash"], "chain_len": count,
            }, event_id(instant), stamp)
            scanned[-1][1].append(event)
            count += 1
        actual = ledger._head_from_scan(scanned)
        if actual is not None and head != actual:
            ledger._write_head(actual)
        elif actual is None and ledger.head_path.exists():
            ledger.head_path.unlink()
        return count
