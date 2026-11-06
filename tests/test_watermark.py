"""T01：真实 8 MiB / 20000 条水线与不截断的追加收据。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.canonical import canonical_bytes
from codist.ledger_core import (
    HIGH_WATER_PERCENT, MAX_SEGMENT_BYTES, MAX_SEGMENT_EVENTS,
    ZERO_HASH, envelope_hash, should_rotate,
)
from codist.ledger_store import HEAD_SCHEMA, Ledger
from tests.test_ledger_split import write_events


def note_payload(text: str = "") -> dict:
    """水位测试只关心事件字节数：``note.closed`` 的 ``reason`` 可放任意长度填充。"""
    return {"note_seq": 1, "disposition": "fixed", "reason": text}


def small_event(seq: int, previous: str, payload: dict | None = None) -> dict:
    event = {
        "v": 1, "seq": seq, "event_id": f"fixed-{seq}",
        "at": "2026-10-20T00:00:00.000Z", "type": "note.closed",
        "actor": {"role": "supervisor", "id": "sup"},
        "object": {"kind": "note", "id": "N-W1"}, "cause_seq": None,
        "payload": payload or note_payload(), "prev_hash": previous,
    }
    event["hash"] = envelope_hash(event)
    return event


def install(root: Path, events: list[dict]) -> Ledger:
    write_events(root / "ledger/current.jsonl", events)
    head = {
        "schema": HEAD_SCHEMA, "segment": "current.jsonl", "first_seq": events[0]["seq"],
        "last_seq": events[-1]["seq"], "last_hash": events[-1]["hash"],
    }
    (root / "ledger/HEAD.json").write_bytes(canonical_bytes(head) + b"\n")
    return Ledger(root)


def sized_event(target: int) -> dict:
    event = small_event(1, ZERO_HASH, note_payload())
    event["payload"]["reason"] = "x" * (target - len(canonical_bytes(event)) - 1)
    event["hash"] = envelope_hash(event)
    assert len(canonical_bytes(event)) + 1 == target
    return event


def append(ledger: Ledger, payload: dict | None = None) -> dict:
    return ledger.append(
        "note.closed", {"role": "supervisor", "id": "sup"},
        {"kind": "note", "id": "N-W1"}, payload or note_payload(),
    )


class WatermarkTest(unittest.TestCase):
    def test_pure_thresholds_and_invalid_usage(self) -> None:
        byte_limit = (MAX_SEGMENT_BYTES * HIGH_WATER_PERCENT + 99) // 100
        count_limit = MAX_SEGMENT_EVENTS * HIGH_WATER_PERCENT // 100
        self.assertEqual((MAX_SEGMENT_BYTES, MAX_SEGMENT_EVENTS, HIGH_WATER_PERCENT), (8388608, 20000, 90))
        self.assertFalse(should_rotate(byte_limit - 1, count_limit - 1))
        self.assertTrue(should_rotate(byte_limit, 0))
        self.assertTrue(should_rotate(0, count_limit))
        for usage in ((-1, 0), (0, -1), (True, 0), (0, 1.0)):
            with self.subTest(usage=usage), self.assertRaises(ValueError):
                should_rotate(*usage)

    def test_byte_threshold_rotates_before_append_and_freezes_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            limit = (MAX_SEGMENT_BYTES * HIGH_WATER_PERCENT + 99) // 100
            first = sized_event(limit)
            ledger = install(root, [first])
            original = ledger.path.read_bytes()
            event = append(ledger)
            archive = root / "ledger/archive/segment-000001.jsonl"
            self.assertEqual(archive.read_bytes(), original)
            self.assertEqual(json.loads(ledger.path.read_bytes())["seq"], 2)
            self.assertEqual(event["prev_hash"], first["hash"])
            append(ledger)
            self.assertEqual(archive.read_bytes(), original)
            self.assertEqual(ledger.verify(), 3)

    def test_count_threshold_is_independent_of_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            events, previous = [], ZERO_HASH
            limit = MAX_SEGMENT_EVENTS * HIGH_WATER_PERCENT // 100
            for seq in range(1, limit):
                event = small_event(seq, previous)
                events.append(event)
                previous = event["hash"]
            ledger = install(root, events)
            self.assertLess(ledger.path.stat().st_size * 100, MAX_SEGMENT_BYTES * HIGH_WATER_PERCENT)
            at_limit = append(ledger)
            self.assertEqual(at_limit["seq"], limit)
            self.assertFalse((root / "ledger/archive").exists())
            original = ledger.path.read_bytes()
            self.assertLess(len(original) * 100, MAX_SEGMENT_BYTES * HIGH_WATER_PERCENT)
            after = append(ledger)
            archive = root / "ledger/archive/segment-000001.jsonl"
            self.assertEqual(archive.read_bytes(), original)
            self.assertEqual(after["seq"], limit + 1)
            self.assertEqual(after["prev_hash"], at_limit["hash"])
            self.assertEqual(ledger.verify(), limit + 1)

    def test_below_waterline_can_write_past_100_percent_without_truncation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            limit = (MAX_SEGMENT_BYTES * HIGH_WATER_PERCENT + 99) // 100
            ledger = install(root, [sized_event(limit - 1)])
            payload = note_payload("完整事件" + "y" * (1024 * 1024))
            event = append(ledger, payload)
            self.assertGreater(ledger.path.stat().st_size, MAX_SEGMENT_BYTES)
            self.assertFalse((root / "ledger/archive").exists())
            self.assertEqual(ledger.events()[-1], event)
            self.assertEqual(ledger.last(), event)
            self.assertEqual(event["payload"], payload)
            original = ledger.path.read_bytes()
            next_event = append(ledger)
            self.assertEqual((root / "ledger/archive/segment-000001.jsonl").read_bytes(), original)
            self.assertEqual(next_event["prev_hash"], event["hash"])
            self.assertEqual(ledger.verify(), 3)


if __name__ == "__main__":
    unittest.main()
