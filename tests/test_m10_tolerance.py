"""DRW-0057/T08 offline regression cases for future-at tolerance at activation entry."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from codist import activation, clock, dispatch, ledger_store
from tests.registration_support import fixture_append

SHANGHAI = timezone(timedelta(hours=8))
SUPERVISOR = {"role": "supervisor", "id": "codist.supervisor"}


class Tolerance(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.store = ledger_store.Ledger(self.root)
        self.now = datetime(2026, 11, 19, 0, 0, 0, tzinfo=timezone.utc)
        self.now_ms = int(self.now.timestamp() * 1000)
        self.enterContext(patch.object(clock, "utc_now", return_value=self.now))
        self.enterContext(patch.object(clock, "now_ms", return_value=self.now_ms))

    def _register(self, drawing_id: str = "DRW-9008", revision: int = 1) -> dict:
        return fixture_append(self.store,
            "drawing.validated",
            {"role": "validator", "id": "fixture"},
            {"kind": "drawing", "id": drawing_id, "rev": revision},
            {
                "drawing_id": drawing_id,
                "revision": revision,
                "drawing_hash": "a" * 64,
                "json_hash": "b" * 64,
                "prd": {"id": "PRD-9008", "rev": 1, "hash": "c" * 64},
                "task_ids": ["T01"],
            },
            at=self.now.isoformat(),
        )

    def _run_activate_cli(self, drawing_id: str, revision: int, at: str) -> tuple[int, str]:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = dispatch.main([
                "activate",
                "--drawing-id", drawing_id,
                "--revision", str(revision),
                "--at", at,
                "--root", str(self.root),
            ])
        return code, stderr.getvalue()

    def test_within_tolerance_writes(self) -> None:
        self._register("DRW-9008", 1)
        self._register("DRW-9008", 2)
        tolerance = ledger_store.FUTURE_AT_TOLERANCE
        self.assertEqual(tolerance, timedelta(seconds=5))

        within_at = (self.now + tolerance - timedelta(microseconds=1)).isoformat()
        boundary_at = (self.now + tolerance).isoformat()

        first = activation.activate(
            self.root, "DRW-9008", 1, actor=SUPERVISOR, at=within_at, ledger=self.store,
        )
        status, stderr = self._run_activate_cli("DRW-9008", 2, boundary_at)

        self.assertEqual(status, 0, stderr)
        self.assertEqual(stderr, "")
        self.assertEqual(first["type"], "drawing.activated")
        self.assertEqual(first["at"], within_at)
        self.assertEqual(self.store.verify(), 4)
        self.assertTrue(activation.is_active(self.root, "DRW-9008", 1))
        self.assertTrue(activation.is_active(self.root, "DRW-9008", 2))
        events = activation.activation_events(self.root)
        self.assertEqual(
            [(event["payload"]["drawing"]["rev"], event["at"]) for event in events],
            [(1, within_at), (2, boundary_at)],
        )

    def test_exact_boundary_with_offset_writes(self) -> None:
        self._register("DRW-9009", 1)
        boundary_shanghai = (self.now + ledger_store.FUTURE_AT_TOLERANCE).astimezone(SHANGHAI).isoformat()

        status, stderr = self._run_activate_cli("DRW-9009", 1, boundary_shanghai)
        self.assertEqual(status, 0, stderr)
        self.assertEqual(stderr, "")
        events = activation.activation_events(self.root)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["at"], boundary_shanghai)

        before_segment = self.store.path.read_bytes()
        before_head = self.store.head_path.read_bytes()
        repeated = activation.activate(
            self.root, "DRW-9009", 1, actor=SUPERVISOR, at=boundary_shanghai, ledger=self.store,
        )
        self.assertEqual(repeated, events[0])
        self.assertEqual(self.store.path.read_bytes(), before_segment)
        self.assertEqual(self.store.head_path.read_bytes(), before_head)

    def test_foundation_active_rejects_explicit_at_before_clock(self) -> None:
        self._register("DRW-9011", 1)
        self.store.append("drawing.activated", SUPERVISOR, {"kind": "drawing", "id": "DRW-0064"},
                          {"drawing": {"id": "DRW-0064", "rev": 1}}, at=self.now.isoformat())
        reads = []
        def injected_clock():
            reads.append(True)
            return self.now
        with patch.object(clock, "utc_now", side_effect=AssertionError("unexpected global wall clock")):
            with self.assertRaises(activation.ActivationError) as caught:
                activation.activate(self.root, "DRW-9011", 1, actor=SUPERVISOR, at=self.now.isoformat(), ledger=self.store, now=injected_clock)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(reads, [])

    def test_activate_uses_central_write_tx(self) -> None:
        self._register("DRW-9010", 1)
        with patch.object(self.store, "write_tx", wraps=self.store.write_tx) as spy:
            event = activation.activate(self.root, "DRW-9010", 1, actor=SUPERVISOR, at=self.now.isoformat(), ledger=self.store)
        self.assertEqual(event["type"], "drawing.activated")
        self.assertEqual(spy.call_args.args[0], "drawing.activate")

    def test_beyond_tolerance_rejected(self) -> None:
        self._register("DRW-9008", 1)
        before_segment = self.store.path.read_bytes()
        before_head = self.store.head_path.read_bytes()
        beyond_at = (self.now + ledger_store.FUTURE_AT_TOLERANCE + timedelta(microseconds=1)).isoformat()

        status, stderr = self._run_activate_cli("DRW-9008", 1, beyond_at)
        self.assertEqual(status, 2, stderr)
        self.assertTrue(stderr.startswith("E_FIELD_OUT_OF_RANGE:"), stderr)
        self.assertIn("future tolerance", stderr)
        self.assertEqual(self.store.path.read_bytes(), before_segment)
        self.assertEqual(self.store.head_path.read_bytes(), before_head)
        self.assertFalse(activation.is_active(self.root, "DRW-9008", 1))

        # The authoritative tolerance guard runs inside the single ledger lock and uses the injected clock once.
        locked_reads = []
        real_locked = ledger_store.Ledger.locked
        @contextmanager
        def track_lock(inst):
            with real_locked(inst):
                locked_reads.append(inst._owns_lock())
                yield
        with (
            patch.object(clock, "utc_now", side_effect=AssertionError("unexpected global wall clock")),
            patch.object(ledger_store.Ledger, "locked", track_lock),
            patch.object(ledger_store.Ledger, "append", side_effect=AssertionError("must reject before append")),
            self.assertRaises(activation.ActivationError) as caught,
        ):
            activation.activate(
                self.root, "DRW-9008", 1, actor=SUPERVISOR, at=beyond_at,
                ledger=self.store, now=lambda: self.now,
            )
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn("future tolerance", caught.exception.detail)
        self.assertEqual(locked_reads, [True, True])
        self.assertEqual(self.store.path.read_bytes(), before_segment)
        self.assertEqual(self.store.head_path.read_bytes(), before_head)

        # Missing timezone offset remains rejected with zero writes.
        naive_at = self.now.replace(tzinfo=None).isoformat()
        naive_status, naive_stderr = self._run_activate_cli("DRW-9008", 1, naive_at)
        self.assertEqual(naive_status, 2, naive_stderr)
        self.assertTrue(naive_stderr.startswith("E_FIELD_OUT_OF_RANGE:"), naive_stderr)
        self.assertEqual(self.store.path.read_bytes(), before_segment)
        self.assertEqual(self.store.head_path.read_bytes(), before_head)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
