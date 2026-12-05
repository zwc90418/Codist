"""M9-CHANNEL-ROBUST: 真探针的错误分类、组内重试与脱敏留证。"""

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from codist import channel_probe


class FakeClock:
    def __init__(self, step: float = 0.5) -> None:
        self.now, self.step, self.sleeps = 0.0, step, []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    def advance(self, seconds: float) -> None:
        self.now += seconds


def probe_with(responses, *, clock: FakeClock | None = None):
    """Run probe_with_retries over a canned attempt sequence; attempts take 0.5s each."""
    clock = clock or FakeClock()
    queue, calls = list(responses), []

    def attempt():
        calls.append(1)
        clock.advance(clock.step)
        value = queue.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    return channel_probe.probe_with_retries(attempt, sleep=clock.sleep, clock=clock), calls, clock


class Classifier(unittest.TestCase):
    def test_transient_cases(self):
        for exit_code, stderr in (
            (1, 'Eligibility check failed: Get "https://x/userinfo": EOF'),
            (1, "read: connection reset by peer"),
            (1, "request timed out after 45s"),
            (None, "dial tcp: lookup api.example.invalid: no such host"),
            (1, "HTTP 503 Service Unavailable"),
            (1, "429 Too Many Requests"),
            (1, "something odd happened"),  # 判不出来按 transient
        ):
            with self.subTest(stderr=stderr):
                self.assertEqual(channel_probe.classify_probe_error(exit_code, stderr), "transient")

    def test_terminal_cases(self):
        for exit_code, stderr in (
            (127, "codex: command not found"),
            (1, "no such file or directory: agy"),
            (1, "401 Unauthorized"),
            (1, "403 Forbidden: invalid api key"),
            (1, "model not found: gpt-6"),
            (1, "404 Not Found"),
            (1, "sandbox denied: ExecutionPolicy UnauthorizedAccess"),
        ):
            with self.subTest(stderr=stderr):
                self.assertEqual(channel_probe.classify_probe_error(exit_code, stderr), "terminal")

    def test_5xx_wins_over_a_secondary_not_found_phrase(self):
        self.assertEqual(channel_probe.classify_probe_error(1, "503 upstream not found"), "transient")


class Retry(unittest.TestCase):
    def test_constants(self):
        self.assertEqual((channel_probe.PROBE_RETRIES, channel_probe.PROBE_BACKOFF_S), (2, (3, 10)))
        self.assertEqual((channel_probe.PROBE_TIMEOUT_S, channel_probe.PROBE_WALL_S), (45, 180))

    def test_success_on_first_attempt(self):
        summary, calls, clock = probe_with([{"ok": True}])
        self.assertEqual(summary, {"ok": True, "reason": "", "latency_ms": 500, "attempts": 1, "class": ""})
        self.assertEqual((len(calls), clock.sleeps), (1, []))

    def test_transient_then_success_waits_three_seconds(self):
        summary, calls, clock = probe_with([{"ok": False, "exit_code": 1, "stderr": "connection reset"}, {"ok": True}])
        self.assertTrue(summary["ok"])
        self.assertEqual((summary["attempts"], summary["class"], len(calls)), (2, "", 2))
        self.assertEqual(clock.sleeps, [3])

    def test_terminal_is_not_retried(self):
        summary, calls, clock = probe_with([{"ok": False, "exit_code": 1, "stderr": "401 Unauthorized"}])
        self.assertEqual((summary["ok"], summary["reason"], summary["attempts"], summary["class"]),
                         (False, "terminal:auth", 1, "terminal"))
        self.assertEqual((len(calls), clock.sleeps), (1, []))

    def test_three_transients_exhaust_with_three_and_ten_second_backoff(self):
        summary, calls, clock = probe_with([{"ok": False, "exit_code": 1, "stderr": "request timed out"}] * 3)
        self.assertEqual((summary["ok"], summary["reason"], summary["attempts"], summary["class"]),
                         (False, "transient_exhausted:timeout", 3, "transient"))
        self.assertEqual((len(calls), clock.sleeps), (3, [3, 10]))

    def test_server_errors_report_a_server_reason(self):
        summary, _, _ = probe_with([{"ok": False, "exit_code": 1, "stderr": "503 Service Unavailable"}] * 3)
        self.assertEqual(summary["reason"], "transient_exhausted:server")
        terminal, _, _ = probe_with([{"ok": False, "exit_code": 1, "stderr": "403 Forbidden"}] * 3)
        self.assertEqual(terminal["reason"], "terminal:auth")

    def test_undecidable_and_exceptions_are_transient(self):
        summary, _, clock = probe_with([{"ok": False}, RuntimeError("boom"), {"ok": True}])
        self.assertTrue(summary["ok"])
        self.assertEqual(clock.sleeps, [3, 10])
        exhausted, _, _ = probe_with([{"ok": False}, "not-a-mapping", 7])
        self.assertEqual((exhausted["ok"], exhausted["reason"]), (False, "transient_exhausted:unknown"))

    def test_wall_clock_stops_further_attempts(self):
        clock = FakeClock(step=200.0)
        summary, calls, _ = probe_with([{"ok": False, "stderr": "request timed out"}] * 3, clock=clock)
        self.assertEqual((summary["ok"], summary["attempts"], len(calls)), (False, 1, 1))
        self.assertEqual(clock.sleeps, [])


class Logging(unittest.TestCase):
    def test_redact_excerpt(self):
        home = str(Path.home())
        out = channel_probe.redact_excerpt(f"token sk-abcdefgh12345678 at {home}/repo/a.py " + "x" * 300)
        self.assertNotIn("sk-abcdefgh12345678", out)
        self.assertNotIn(home, out)
        self.assertGreater(len(out), 0)
        self.assertLessEqual(len(out), 200)
        self.assertIn("~", out)

    def test_record_probe_appends_required_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run" / "channel-probes.jsonl"
            channel_probe.record_probe(path, channel="agy", model="中文模型", group_id="g" * 64, attempt=1,
                                       verdict="failed", exit_code=1, latency_ms=12, excerpt="401 Unauthorized")
            channel_probe.record_probe(path, channel="agy", model="中文模型", group_id="g" * 64, attempt=2,
                                       verdict="ok", exit_code=0, latency_ms=7, excerpt="")
            raw = path.read_text(encoding="utf-8")
            self.assertIn("中文模型", raw)  # ensure_ascii=False：中文原样留证
            rows = [json.loads(line) for line in raw.splitlines()]
            self.assertEqual([row["class"] for row in rows], ["terminal", ""])
            self.assertEqual(set(rows[0]), {"at", "channel", "model", "group_id", "attempt", "class",
                                            "latency_ms", "verdict", "excerpt"})
            self.assertEqual((rows[0]["verdict"], rows[0]["attempt"], rows[0]["latency_ms"]), ("failed", 1, 12))
            self.assertTrue(datetime.fromisoformat(rows[0]["at"]).tzinfo is not None)

    def test_record_probe_never_raises_on_unwritable_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "blocker"
            blocker.write_text("x", encoding="utf-8")
            channel_probe.record_probe(blocker / "run" / "channel-probes.jsonl", channel="agy", model="m",
                                       group_id="g", attempt=1, verdict="ok", exit_code=0, latency_ms=1, excerpt="")


if __name__ == "__main__":
    unittest.main()
