"""仅供 ledger_store.recover 使用的修复步骤；消费者不从这里读取。"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, Callable

from .canonical import canonical_bytes
from .ledger_core import CapabilityError, LedgerError, allowed_roles, envelope_hash, validate_payload

if TYPE_CHECKING:
    from .ledger_store import Ledger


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
    event_id: Callable[[], str], now: Callable[[], str],
) -> dict[str, Any]:
    # 使用 T01 的能力权威；专用追加不轮转、不提前重建 HEAD，避免抹掉修前证据。
    event_type = "system.recovered"
    actor = {"role": "validator", "id": "codist.ledger"}
    if actor["role"] not in allowed_roles(event_type):
        raise CapabilityError(f"{actor['role']} 无权产生 {event_type}")
    validate_payload(event_type, payload)
    event = {
        "v": 1, "seq": previous["seq"] + 1, "event_id": event_id(),
        "type": event_type, "at": now(), "actor": actor,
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
    event_id: Callable[[], str], now: Callable[[], str],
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
            event = _append_recovered(ledger, records[-1], {
                "head_seq": head["last_seq"], "head_last_hash": head["last_hash"], "chain_len": count,
            }, event_id, now)
            scanned[-1][1].append(event)
            count += 1
        actual = ledger._head_from_scan(scanned)
        if actual is not None and head != actual:
            ledger._write_head(actual)
        elif actual is None and ledger.head_path.exists():
            ledger.head_path.unlink()
        return count
