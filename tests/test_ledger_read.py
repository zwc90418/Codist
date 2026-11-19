"""AC-63 收据：消费者跨段透明，结构损坏必须带码拒绝。"""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import prd
from codist.canonical import canonical_bytes
from codist.ledger_core import LedgerError
from codist.ledger_store import Ledger
from tests.support import sample_markdown, signed_sample
from tests.test_ledger_split import seed, write_events


class LedgerReadTest(unittest.TestCase):
    def test_prd_consumer_is_byte_identical_after_rotation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "prd/PRD-0001.md"
            path.parent.mkdir()
            path.write_text(sample_markdown(signed_sample()), encoding="utf-8")
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])
            ledger = Ledger(root)
            for _ in range(2):
                ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})

            def consume() -> bytes:
                return canonical_bytes({
                    "events": ledger.events(),
                    "registered": ledger.find_event("prd.registered", prd_id="PRD-0001", revision=1),
                    "findings": prd.check_file(path, root=root, today=date(2026, 11, 19)),
                })

            self.assertEqual(prd.check_file(path, root=root, today=date(2026, 11, 19)), [])
            before = consume()
            ledger.rotate()
            self.assertEqual(consume(), before)
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["already"])
            self.assertEqual(consume(), before)

    def reject(self, mutate) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = seed(root, split=True)
            mutate(root, expected)
            with self.assertRaises(LedgerError) as caught:
                Ledger(root).events()
            self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")
            self.assertIn("seq=", caught.exception.detail)

    def test_missing_archive_is_hard_rejection(self) -> None:
        self.reject(lambda root, _: (root / "ledger/archive/segment-000001.jsonl").unlink())

    def test_duplicate_sequence_is_hard_rejection(self) -> None:
        self.reject(lambda root, records: write_events(root / "ledger/current.jsonl", records[1:]))

    def test_duplicate_segment_identity_is_hard_rejection(self) -> None:
        self.reject(lambda root, records: write_events(root / "ledger/archive/segment-0000001.jsonl", records[:2]))

    def test_sequence_hole_is_hard_rejection(self) -> None:
        def hole(root, records):
            records[-1]["seq"] = 4
            write_events(root / "ledger/current.jsonl", records[-1:])
        self.reject(hole)

    def test_invalid_json_is_hard_rejection(self) -> None:
        self.reject(lambda root, _: (root / "ledger/current.jsonl").write_bytes(b'{broken}\n'))

    def test_archive_filename_must_match_first_seq(self) -> None:
        def wrong_name(root, _):
            (root / "ledger/archive/segment-000001.jsonl").rename(root / "ledger/archive/segment-000002.jsonl")
        self.reject(wrong_name)


if __name__ == "__main__":
    unittest.main()
