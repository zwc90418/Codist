"""追加账本：封套、哈希链、权限与 HEAD。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.ledger import (
    ZERO_HASH,
    CapabilityError,
    Ledger,
    LedgerError,
    envelope_hash,
    verify_events,
)


def validator() -> dict[str, str]:
    return {"role": "validator", "id": "codist.prd"}


class AppendTest(unittest.TestCase):
    def test_first_event_chain_and_head(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            event = ledger.append(
                "prd.registered",
                validator(),
                {"kind": "prd", "id": "PRD-0001", "rev": 1},
                {"prd_id": "PRD-0001", "revision": 1},
            )
            self.assertEqual(event["seq"], 1)
            self.assertEqual(event["prev_hash"], ZERO_HASH)
            self.assertEqual(event["hash"], envelope_hash(event))
            self.assertEqual(len(event), 11)
            self.assertEqual(verify_events(ledger.events()), 1)
            head = json.loads((Path(tmp) / "ledger" / "HEAD.json").read_text(encoding="utf-8"))
            self.assertEqual(head["last_seq"], 1)
            self.assertEqual(head["head_hash"], event["hash"])

    def test_second_event_links_previous(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            first = ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {})
            second = ledger.append("loop.stopped", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {})
            self.assertEqual(second["seq"], 2)
            self.assertEqual(second["prev_hash"], first["hash"])
            self.assertEqual(verify_events(ledger.events()), 2)

    def test_capability_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CapabilityError):
                Ledger(tmp).append(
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
            ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {})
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
            ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {})
            (Path(tmp) / "ledger" / "HEAD.json").unlink()
            second = ledger.append("loop.stopped", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {})
            self.assertEqual(second["seq"], 2)
            head = json.loads((Path(tmp) / "ledger" / "HEAD.json").read_text(encoding="utf-8"))
            self.assertEqual(head["last_seq"], 2)

    def test_find_event(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            ledger.append(
                "prd.registered",
                validator(),
                {"kind": "prd", "id": "PRD-0001", "rev": 1},
                {"prd_id": "PRD-0001", "revision": 1, "prd_hash": "abc"},
            )
            self.assertIsNotNone(
                ledger.find_event("prd.registered", prd_id="PRD-0001", revision=1, prd_hash="abc")
            )
            self.assertIsNone(
                ledger.find_event("prd.registered", prd_id="PRD-0001", revision=1, prd_hash="nope")
            )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
