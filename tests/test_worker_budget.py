"""Offline unit tests for codist.worker_budget (D3)."""
from __future__ import annotations

import unittest
from datetime import UTC, date, datetime, timedelta, timezone

from codist import worker_budget
from codist.worker_budget import budget_exceeded, stall_exceeded


class WorkerBudgetTest(unittest.TestCase):
    def test_budget_and_stall_boundary_semantics(self) -> None:
        start = "2026-11-25T00:00:00Z"
        base = datetime(2026, 11, 25, 0, 0, 0, tzinfo=UTC)
        for fn in (budget_exceeded, stall_exceeded):
            with self.subTest(fn=fn.__name__):
                self.assertFalse(fn(start, 60, now=base + timedelta(seconds=59, microseconds=999999)))
                self.assertTrue(fn(start, 60, now=base + timedelta(seconds=60)))
                self.assertTrue(fn(start, 60, now=base + timedelta(seconds=61)))
                self.assertTrue(fn(start, 0, now=base))
                self.assertFalse(fn(start, 0, now=base - timedelta(microseconds=1)))
                self.assertFalse(fn(start, 60, now=base - timedelta(seconds=10)))

    def test_cross_timezone_iso8601_comparison(self) -> None:
        tz_plus8 = timezone(timedelta(hours=8))
        tz_minus5 = timezone(timedelta(hours=-5))
        started = "2026-11-25T08:00:00.500000+08:00"
        exact_now = datetime(2026, 11, 24, 19, 5, 0, 500000, tzinfo=tz_minus5)
        before_now = exact_now - timedelta(microseconds=1)
        self.assertTrue(budget_exceeded(started, 300, now=exact_now))
        self.assertFalse(budget_exceeded(started, 300, now=before_now))
        self.assertTrue(stall_exceeded("2026-11-25T00:00:00+00:00", 120,
                                       now=datetime(2026, 11, 25, 8, 2, 0, tzinfo=tz_plus8)))

    def test_rejects_naive_or_invalid_now(self) -> None:
        started = "2026-11-25T00:00:00Z"
        for bad_now in (
            datetime(2026, 11, 25, 0, 1, 0),
            date(2026, 11, 25),
            "2026-11-25T00:01:00Z",
            None,
        ):
            for fn in (budget_exceeded, stall_exceeded):
                with self.subTest(fn=fn.__name__, now=bad_now):
                    with self.assertRaises(ValueError):
                        fn(started, 60, now=bad_now)  # type: ignore[arg-type]

    def test_rejects_naive_or_invalid_timestamp(self) -> None:
        now = datetime(2026, 11, 25, 0, 1, 0, tzinfo=UTC)
        for bad_stamp in (
            "2026-11-25T00:00:00",
            "2026-11-25",
            "",
            "not-an-iso-timestamp",
            None,
            12345,
        ):
            for fn in (budget_exceeded, stall_exceeded):
                with self.subTest(fn=fn.__name__, stamp=bad_stamp):
                    with self.assertRaises(ValueError):
                        fn(bad_stamp, 60, now=now)  # type: ignore[arg-type]

    def test_rejects_negative_bool_or_non_int_timeout(self) -> None:
        started = "2026-11-25T00:00:00Z"
        now = datetime(2026, 11, 25, 0, 1, 0, tzinfo=UTC)
        for bad_limit in (-1, -100, True, False, 1.5, 0.0, "60", None):
            for fn in (budget_exceeded, stall_exceeded):
                with self.subTest(fn=fn.__name__, limit=bad_limit):
                    with self.assertRaises(ValueError):
                        fn(started, bad_limit, now=now)  # type: ignore[arg-type]

    def test_minimal_public_surface(self) -> None:
        public = {
            name for name, value in vars(worker_budget).items()
            if not name.startswith("_") and getattr(value, "__module__", None) == worker_budget.__name__
        }
        self.assertEqual(public, {"budget_exceeded", "stall_exceeded"})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
