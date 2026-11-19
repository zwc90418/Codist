"""锁定 closure 公共入口的时钟校验和账本写入边界。"""

import contextlib
import io
import tempfile
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from codist import closure
from tests.test_milestone_close import build_root, events


NAIVE_NOW = "2026-11-18T20:00:00"
OFFSET_NOW = "2026-11-18T20:00:00+08:00"
UTC_NOW = "2026-11-18T12:00:00Z"
INVALID_CLOCKS = (NAIVE_NOW, datetime(2026, 11, 18, 12, tzinfo=timezone.utc), 0)


class ClosureClockTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.root = build_root(temporary)
        self.output = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.errors = self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def test_check_rejects_naive_clock_before_gate_without_writing(self) -> None:
        before = len(events(self.root))
        for now in INVALID_CLOCKS:
            with (
                self.subTest(now=now),
                patch.object(closure, "_review_debt_gate", return_value=2) as gate,
            ):
                with self.assertRaisesRegex(ValueError, "时区"):
                    closure.check("M1", self.root, now=now)
                gate.assert_not_called()
                self.assertEqual(len(events(self.root)), before)

    def test_confirm_rejects_naive_clock_before_gate_without_writing(self) -> None:
        before = len(events(self.root))
        for now in INVALID_CLOCKS:
            with (
                self.subTest(now=now),
                patch.object(closure, "_review_debt_gate", return_value=2) as gate,
            ):
                with self.assertRaisesRegex(ValueError, "时区"):
                    closure.confirm("M1", self.root, now=now)
                gate.assert_not_called()
                self.assertEqual(len(events(self.root)), before)

    def test_check_accepts_explicit_offset(self) -> None:
        code = closure.check("M1", self.root, now=OFFSET_NOW)
        self.assertEqual(code, 0, self.output.getvalue() + self.errors.getvalue())

    def test_confirm_accepts_explicit_offset_and_appends_one_event(self) -> None:
        before = len(events(self.root))
        code = closure.confirm("M1", self.root, now=OFFSET_NOW)
        self.assertEqual(code, 0, self.output.getvalue() + self.errors.getvalue())
        self.assertEqual(len(events(self.root)), before + 1)

    def test_check_accepts_utc_z(self) -> None:
        code = closure.check("M1", self.root, now=UTC_NOW)
        self.assertEqual(code, 0, self.output.getvalue() + self.errors.getvalue())

    def test_check_rejects_malformed_or_empty_clock(self) -> None:
        for now in ("不是时间", "", " "):
            with self.subTest(now=now), self.assertRaises(ValueError):
                closure.check("M1", self.root, now=now)
