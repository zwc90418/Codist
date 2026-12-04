"""DRW-0057/T05 regression cases for the ledger write boundary."""

import ast
import io
import tempfile
import unittest
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from codist import clock, ledger_store
from tests.registration_support import fixture_append


class Repair(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = ledger_store.Ledger(self.root)
        self.now = datetime(2026, 11, 19, tzinfo=timezone.utc)

    def seed_registered_drawing(self):
        return fixture_append(self.store,
            "drawing.validated", {"role": "validator", "id": "fixture"},
            {"kind": "drawing", "id": "DRW-9002", "rev": 1},
            {"drawing_id": "DRW-9002", "revision": 1, "drawing_hash": "a" * 64,
             "json_hash": "b" * 64, "prd": {"id": "PRD-9002", "rev": 1, "hash": "c" * 64},
             "task_ids": ["T01"]},
            at=self.now.isoformat(),
        )

    def test_no_raw_ledger_literal_in_drawing_rituals(self):
        source = Path(__file__).resolve().parents[1] / "src" / "codist" / "drawing_rituals.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        literal_lines = [node.lineno for node in ast.walk(tree)
                         if isinstance(node, ast.Constant) and node.value == ledger_store.CURRENT_SEGMENT]
        self.assertEqual(literal_lines, [], "use the ledger segment constant")

    def test_append_with_explicit_at_reads_no_wall_clock(self):
        with (
            patch.object(clock, "utc_now", side_effect=AssertionError("unexpected wall clock")) as utc_now,
            patch.object(ledger_store, "utc_now_ms", side_effect=AssertionError("unexpected wall clock")) as utc_now_ms,
        ):
            event = self.seed_registered_drawing()
            before_segment = self.store.path.read_bytes()
            before_head = self.store.head_path.read_bytes()
            with self.assertRaises(ledger_store.LedgerError) as caught:
                self.store.append(
                    "task.activated", {"role": "supervisor", "id": "fixture"},
                    {"kind": "task", "id": "DRW-9002/T01", "rev": 1},
                    {"task_id": "T01", "drawing_id": "DRW-9002"},
                    at=self.now.replace(tzinfo=None).isoformat(),
                )
        utc_now.assert_not_called()
        utc_now_ms.assert_not_called()
        self.assertEqual(event["at"], self.now.isoformat())
        self.assertEqual(self.store.verified_events(), [event])
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertNotIn("future tolerance", str(caught.exception).lower())
        self.assertEqual(self.store.path.read_bytes(), before_segment)
        self.assertEqual(self.store.head_path.read_bytes(), before_head)

    def test_future_at_rejected_with_field_out_of_range(self):
        from codist import dispatch

        with patch.object(clock, "utc_now", return_value=self.now):
            self.seed_registered_drawing()
            before = self.store.path.read_bytes()
            head = self.store.head_path.read_bytes()
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                status = dispatch.main([
                    "activate", "--drawing-id", "DRW-9002", "--revision", "1",
                    "--at", (self.now + timedelta(seconds=5, microseconds=1)).isoformat(),
                    "--root", str(self.root),
                ])
        self.assertEqual(status, 2)
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())
        self.assertIn("future tolerance", stderr.getvalue())
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual(self.store.head_path.read_bytes(), head)
