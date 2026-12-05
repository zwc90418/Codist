"""追加账本：封套、哈希链、权限与 HEAD。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.ledger_core import ZERO_HASH, CapabilityError, LedgerError, envelope_hash, verify_events
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append


def validator() -> dict[str, str]:
    return {"role": "validator", "id": "codist.prd"}


def pr_payload(**overrides: object) -> dict:
    payload = {
        "prd_id": "PRD-0001",
        "revision": 1,
        "prd_hash": "a" * 64,
        "digest": "b" * 64,
        "title": "样例",
        "req_count": 1,
        "ac_count": 1,
        "confirmed_by": "operator",
        "confirmed_at": "2026-10-20T00:00:00.000Z",
    }
    payload.update(overrides)
    return payload


class AppendTest(unittest.TestCase):
    def test_lock_directory_with_residue_is_not_an_empty_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            ledger.lock_path.mkdir(parents=True)
            (ledger.lock_path / "residue").write_bytes(b"unverified data")

            with self.assertRaises(LedgerError) as caught:
                ledger.verified_events()
            self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")

    def test_first_event_chain_and_head(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            event = fixture_append(ledger,
                "prd.registered",
                validator(),
                {"kind": "prd", "id": "PRD-0001", "rev": 1},
                pr_payload(),
            )
            self.assertEqual(event["seq"], 1)
            self.assertEqual(event["prev_hash"], ZERO_HASH)
            self.assertEqual(event["hash"], envelope_hash(event))
            self.assertEqual(len(event), 11)
            self.assertEqual(verify_events(ledger.events()), 1)
            head = json.loads((Path(tmp) / "ledger" / "HEAD.json").read_text(encoding="utf-8"))
            self.assertEqual(head["last_seq"], 1)
            self.assertEqual(head["last_hash"], event["hash"])

    def test_second_event_links_previous(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            first = ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})
            second = ledger.append("loop.stopped", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"reason": "测试停止"})
            self.assertEqual(second["seq"], 2)
            self.assertEqual(second["prev_hash"], first["hash"])
            self.assertEqual(verify_events(ledger.events()), 2)

    def test_capability_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CapabilityError):
                fixture_append(Ledger(tmp),
                    "prd.registered",
                    {"role": "worker", "id": "wk-1"},
                    {"kind": "prd", "id": "PRD-0001"},
                    {},
                )

    def test_unknown_event_type_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(LedgerError):
                Ledger(tmp).append("made.up", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "x"}, {})

    def test_tampered_line_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})
            path = Path(tmp) / "ledger" / "current.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            event = json.loads(lines[0])
            event["payload"]["tampered"] = True
            lines[0] = json.dumps(event, ensure_ascii=False)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(LedgerError):
                verify_events(ledger.events())

    def test_missing_head_is_cold_start_not_corruption(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})
            (Path(tmp) / "ledger" / "HEAD.json").unlink()
            second = ledger.append("loop.stopped", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"reason": "测试停止"})
            self.assertEqual(second["seq"], 2)
            head = json.loads((Path(tmp) / "ledger" / "HEAD.json").read_text(encoding="utf-8"))
            self.assertEqual(head["last_seq"], 2)

    def test_find_event(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            fixture_append(ledger,
                "prd.registered",
                validator(),
                {"kind": "prd", "id": "PRD-0001", "rev": 1},
                pr_payload(),
            )
            self.assertIsNotNone(
                ledger.find_event(
                    "prd.registered", prd_id="PRD-0001", revision=1, prd_hash="a" * 64
                )
            )
            self.assertIsNone(
                ledger.find_event(
                    "prd.registered", prd_id="PRD-0001", revision=1, prd_hash="nope"
                )
            )

    def test_invalid_payload_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = pr_payload()
            del payload["digest"]
            with self.assertRaises(LedgerError):
                fixture_append(Ledger(tmp),
                    "prd.registered",
                    validator(),
                    {"kind": "prd", "id": "PRD-0001", "rev": 1},
                    payload,
                )

    def test_stale_head_is_rebuilt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})
            head_path = Path(tmp) / "ledger" / "HEAD.json"
            head = json.loads(head_path.read_text(encoding="utf-8"))
            head["last_seq"] = 99
            head_path.write_text(json.dumps(head), encoding="utf-8")
            third = ledger.append("loop.stopped", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"reason": "测试停止"})
            self.assertEqual(third["seq"], 2)
            self.assertEqual(verify_events(ledger.events()), 2)
            rebuilt = json.loads(head_path.read_text(encoding="utf-8"))
            self.assertEqual(rebuilt["last_seq"], 2)

    def test_middle_tamper_is_caught_by_full_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            loop_payloads = {
                "loop.started": {"degraded": False},
                "escalation.raised": {
                    "reason": "channels_degraded",
                    "object": {"kind": "system", "id": "loop"},
                    "detail": "夹具：一条普通事件",
                    "suggested_action": "忽略",
                },
                "loop.stopped": {"reason": "测试停止"},
            }
            for event_type in ("loop.started", "escalation.raised", "loop.stopped"):
                ledger.append(
                    event_type, {"role": "supervisor", "id": "sup"},
                    {"kind": "system", "id": "loop"}, loop_payloads[event_type],
                )
            path = Path(tmp) / "ledger" / "current.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            first = json.loads(lines[0])
            first["payload"]["tampered"] = True
            lines[0] = json.dumps(first, ensure_ascii=False)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            # 快路径信任 HEAD + 尾条，append 不会发现中间被改；全量校验才会。
            ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})
            with self.assertRaises(LedgerError):
                ledger.verified_events()


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
