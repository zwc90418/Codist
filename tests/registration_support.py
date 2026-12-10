"""Explicit registration history seeds for temporary ledgers."""

from contextlib import nullcontext
from pathlib import Path

from codist import ledger_core, ledger_store
from codist.canonical import canonical_bytes
from codist.ledger_store import CURRENT_SEGMENT, HEAD_SCHEMA


def fixture_append(ledger, event_type, actor, obj, payload, *, at=None, locked=False, cause_seq=None):
    if event_type not in ledger_core.REGISTRATION_EVENTS:
        raise ValueError(f"不是注册历史夹具事件：{event_type}")
    if ledger.dir.parent.resolve() == Path(__file__).resolve().parents[1]:
        raise ValueError("注册历史夹具只能写测试账本")
    role = actor.get("role")
    if role not in ledger_core.allowed_roles(event_type):
        raise ledger_core.CapabilityError(f"{role} 无权产生 {event_type}")
    with nullcontext() if locked else ledger.locked():
        events = ledger.verified_events()
        payload = ledger_core.prepare_append_payload(event_type, obj, payload, events)
        ledger_core.validate_payload(event_type, payload, for_write=True, object_kind=obj["kind"])
        previous = events[-1] if events else None
        event = {
            "v": 1, "seq": previous["seq"] + 1 if previous else 1, "event_id": ledger_store.uuid7(),
            "type": event_type, "at": ledger_store.utc_now_ms() if at is None else at,
            "actor": {**actor, "registration_fixture": "true"}, "object": obj,
            "cause_seq": cause_seq, "payload": payload,
            "prev_hash": previous["hash"] if previous else ledger_core.ZERO_HASH,
        }
        if event_type == "arch.registered":
            ledger_core.effective_arch_registration([*events, event], payload["arch_id"])
        event["hash"] = ledger_core.envelope_hash(event)
        with ledger.path.open("ab") as handle:
            handle.write(canonical_bytes(event) + b"\n")
        ledger._write_head({
            "schema": HEAD_SCHEMA, "segment": CURRENT_SEGMENT, "first_seq": 1,
            "last_seq": event["seq"], "last_hash": event["hash"],
        })
        return event
