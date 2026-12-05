import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import Mock, patch

from codist import worker_notifier


_TERMINAL_STATES = (
    "ready_to_accept",
    "max_rounds_reached",
    "argue_pending",
    "propose_pending",
    "channel_deferred",
    "failed",
    "timed_out",
)


def _expected(state: str, *, has_artifacts: bool = True) -> dict:
    return {
        "run_id": f"test-{state}",
        "terminal_state": state,
        "duration_s": 1.25,
        "receipt_path": "artifacts/receipt.json" if has_artifacts else None,
        "report_path": "artifacts/report.md" if has_artifacts else None,
        "suggested_action": "supervisor to inspect",
    }


class WorkerNotifier(unittest.TestCase):
    def test_all_terminal_states_use_atomic_inbox(self):
        with TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            for state in _TERMINAL_STATES:
                with self.subTest(state=state):
                    expected = _expected(state)
                    envelope = worker_notifier.DoneEnvelope(**expected)
                    target = run_dir / "inbox" / f"{envelope.run_id}.done.json"
                    link = os.link

                    def publish(source, destination):
                        self.assertEqual(destination, target)
                        self.assertEqual(source.parent, target.parent)
                        self.assertFalse(target.exists(), "final name visible before atomic publication")
                        self.assertEqual(json.loads(source.read_bytes()), expected)
                        link(source, destination)

                    def receive(delivered):
                        self.assertIs(delivered, envelope)
                        self.assertEqual(json.loads(target.read_bytes()), expected)

                    callback = Mock(side_effect=receive)
                    with patch.object(worker_notifier.os, "link", side_effect=publish) as publication:
                        self.assertEqual(worker_notifier.deliver(run_dir, envelope, callback), target)
                        publication.assert_called_once()
                    with self.assertRaises(worker_notifier.NotificationConflictError):
                        worker_notifier.deliver(run_dir, replace(envelope), callback)
                    callback.assert_called_once_with(envelope)
                    self.assertEqual(json.loads(target.read_bytes()), expected)
            self.assertEqual(len(list((run_dir / "inbox").iterdir())), len(_TERMINAL_STATES))

    def test_no_callback_does_not_block(self):
        with TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            inbox = run_dir / "inbox"
            with (
                patch("subprocess.Popen", side_effect=AssertionError("started a command without a callback")) as launch,
                patch("threading.Thread.start", side_effect=AssertionError("started a background delivery")) as start,
                patch("time.sleep", side_effect=AssertionError("waited without a callback")) as sleep,
            ):
                for state in _TERMINAL_STATES:
                    with self.subTest(state=state):
                        expected = _expected(state, has_artifacts=state not in {"failed", "timed_out"})
                        envelope = worker_notifier.DoneEnvelope(**expected)
                        target = inbox / f"{envelope.run_id}.done.json"
                        self.assertEqual(worker_notifier.deliver(run_dir, envelope), target)
                        self.assertEqual(json.loads(target.read_bytes()), expected)
                launch.assert_not_called()
                start.assert_not_called()
                sleep.assert_not_called()

            before = {path.name: path.read_bytes() for path in inbox.iterdir()}
            invalid = worker_notifier.DoneEnvelope(**_expected("running"))
            callback = Mock()
            with self.assertRaises(worker_notifier.NotificationInputError) as rejection:
                worker_notifier.deliver(run_dir, invalid, callback)
            self.assertEqual(rejection.exception.code, "E_FIELD_OUT_OF_RANGE")
            callback.assert_not_called()
            self.assertEqual({path.name: path.read_bytes() for path in inbox.iterdir()}, before)

            completed = worker_notifier.DoneEnvelope(**_expected("ready_to_accept"))
            with self.assertRaises(worker_notifier.NotificationConflictError):
                worker_notifier.deliver(run_dir, completed, callback)
            callback.assert_not_called()
            self.assertEqual({path.name: path.read_bytes() for path in inbox.iterdir()}, before)

    def test_failed_publication_leaves_neither_envelope_nor_callback(self):
        with TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            envelope = worker_notifier.DoneEnvelope(**_expected("failed"))
            callback = Mock()
            with patch.object(worker_notifier.os, "link", side_effect=OSError("publish failed")):
                with self.assertRaisesRegex(OSError, "publish failed"):
                    worker_notifier.deliver(run_dir, envelope, callback)
            callback.assert_not_called()
            self.assertEqual(list((run_dir / "inbox").iterdir()), [])

    def test_callback_error_keeps_envelope_and_cannot_be_acknowledged_by_retry(self):
        with TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            expected = _expected("argue_pending")
            envelope = worker_notifier.DoneEnvelope(**expected)
            target = run_dir / "inbox" / f"{envelope.run_id}.done.json"

            def receive(delivered):
                self.assertIs(delivered, envelope)
                self.assertEqual(json.loads(target.read_bytes()), expected)
                raise RuntimeError("callback failed")

            callback = Mock(side_effect=receive)
            with self.assertRaisesRegex(RuntimeError, "callback failed"):
                worker_notifier.deliver(run_dir, envelope, callback)
            with self.assertRaises(worker_notifier.NotificationConflictError):
                worker_notifier.deliver(run_dir, envelope, callback)
            callback.assert_called_once_with(envelope)
            self.assertEqual(json.loads(target.read_bytes()), expected)
            self.assertEqual(list(target.parent.iterdir()), [target])

    def test_run_id_cannot_alias_a_portable_filename(self):
        with TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            envelope = worker_notifier.DoneEnvelope(**_expected("failed"))
            callback = Mock()
            for invalid in (envelope.run_id.upper(), "../escape", "con"):
                with self.subTest(run_id=invalid), self.assertRaises(worker_notifier.NotificationInputError):
                    worker_notifier.deliver(run_dir, replace(envelope, run_id=invalid), callback)
            callback.assert_not_called()
            self.assertFalse(run_dir.exists())
            target = worker_notifier.deliver(run_dir, envelope, callback)
            self.assertEqual(target.name, f"{envelope.run_id}.done.json")
            callback.assert_called_once_with(envelope)

    def test_cleanup_error_does_not_hide_delivery_failures(self):
        with TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            expected = _expected("argue_pending")
            envelope = worker_notifier.DoneEnvelope(**expected)
            callback_error = RuntimeError("callback failed")
            callback = Mock(side_effect=callback_error)
            with patch.object(Path, "unlink", side_effect=PermissionError("cleanup failed")):
                with self.assertRaises(RuntimeError) as delivery:
                    worker_notifier.deliver(run_dir, envelope, callback)
                with self.assertRaises(worker_notifier.NotificationConflictError) as conflict:
                    worker_notifier.deliver(run_dir, envelope, callback)
            self.assertIs(delivery.exception, callback_error)
            for error in (delivery.exception, conflict.exception):
                self.assertTrue(any("cleanup failed" in note for note in error.__notes__))
            callback.assert_called_once_with(envelope)
            target = run_dir / "inbox" / f"{envelope.run_id}.done.json"
            self.assertEqual(json.loads(target.read_bytes()), expected)

    def test_concurrent_replay_does_not_redeliver_or_overwrite(self):
        with TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            envelope = worker_notifier.DoneEnvelope(**_expected("ready_to_accept"))
            callback = Mock()
            barrier = Barrier(2, timeout=5)
            link = os.link

            def publish(source, target):
                barrier.wait()
                link(source, target)

            with patch.object(worker_notifier.os, "link", side_effect=publish):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    attempts = [pool.submit(worker_notifier.deliver, run_dir, envelope, callback) for _ in range(2)]
                    errors = [attempt.exception() for attempt in attempts]
                    self.assertEqual(errors.count(None), 1)
                    self.assertIsInstance(next(error for error in errors if error is not None),
                                          worker_notifier.NotificationConflictError)
                    target = attempts[errors.index(None)].result()
            with self.assertRaises(worker_notifier.NotificationConflictError):
                worker_notifier.deliver(run_dir, replace(envelope, duration_s=4), callback)
            callback.assert_called_once_with(envelope)
            self.assertEqual(json.loads(target.read_bytes()), _expected("ready_to_accept"))


if __name__ == "__main__":
    unittest.main()
