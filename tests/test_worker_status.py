from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from codist import worker_status


class WorkerStatus(unittest.TestCase):
    def setUp(self):
        home = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(home)}))
        self.run_dir = home / "run" / "run-1"
        self.status_path = self.run_dir / "status.json"
        self.stream_path = self.run_dir / "stream.log"
        self.now = datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=8)))

    def make_run(self):
        return worker_status.WorkerRunStatus(
            self.run_dir, run_id="run-1", task_id="T03", worker_type="code",
            channel="fake", model="fixture", now=lambda: self.now,
        )

    def assert_status(self, phase, size, *, round_number=0):
        status = worker_status.read_status(self.run_dir)
        self.assertEqual(json.loads(self.status_path.read_bytes()), {
            "run_id": "run-1", "task_id": "T03", "worker_type": "code",
            "channel": "fake", "model": "fixture", "phase": phase,
            "self_review_round": round_number, "started_at": "2026-01-01T00:00:00+08:00",
            "updated_at": self.now.isoformat(), "stream_bytes": size,
            "last_activity": self.now.isoformat(),
        })
        self.assertEqual((status.phase, status.stream_bytes), (phase, size))
        self.now += timedelta(seconds=1)

    def test_atomic_status_tracks_stream_and_phase(self):
        original_replace = worker_status._replace_status
        generations = []

        def check_swap(source, target):
            self.assertEqual(Path(target), self.status_path)
            self.assertEqual(Path(source).parent, self.status_path.parent)
            previous = self.status_path.read_bytes() if self.status_path.exists() else None
            self.assertEqual(previous, generations[-1] if generations else None)
            snapshot = Path(source).read_bytes()
            self.assertEqual(json.loads(snapshot)["stream_bytes"], self.stream_path.stat().st_size)
            original_replace(source, target)
            generations.append(snapshot)

        chunks = (b"output one\n", "第二段\n".encode())

        def fake_channel():
            yield chunks[0]
            self.assertEqual(self.stream_path.read_bytes(), chunks[0])
            self.assert_status("execution", len(chunks[0]))
            yield chunks[1]
            self.assertEqual(self.stream_path.read_bytes(), b"".join(chunks))
            self.assert_status("execution", sum(map(len, chunks)))

        with patch.object(worker_status, "_replace_status", side_effect=check_swap):
            run = self.make_run()
            self.assert_status("startup", 0)
            with worker_status._open_status(self.status_path) as in_flight:
                run.set_phase(worker_status.Phase.EXECUTION)
                self.assertEqual(json.loads(in_flight.read())["phase"], "startup")
            self.assert_status("execution", 0)
            for chunk in fake_channel():
                run.append(chunk)
            size = sum(map(len, chunks))
            run.set_phase(worker_status.Phase.SELF_REVIEW, self_review_round=1)
            self.assert_status("self_review", size, round_number=1)
            run.set_phase(worker_status.Phase.SELF_REVIEW, self_review_round=2)
            self.assert_status("self_review", size, round_number=2)
            run.set_phase(worker_status.Phase.FINALIZING)
            self.assert_status("finalizing", size, round_number=2)
        self.assertEqual(len(generations), 7)
        self.assertCountEqual(self.run_dir.iterdir(), [self.status_path, self.stream_path])

        watch = worker_status.StatusWatch(self.run_dir)
        watch.poll(max_bytes=64)
        snapshot = self.status_path.read_bytes()

        def fail_swap(source, target):
            self.assertEqual(self.stream_path.stat().st_size, size + len(b"retry"))
            self.assertEqual(watch.poll(max_bytes=64), worker_status.WatchUpdate(None, b""))
            raise OSError("swap failed")

        with patch.object(worker_status, "_replace_status", side_effect=fail_swap):
            with self.assertRaisesRegex(OSError, "swap failed"):
                run.append(b"retry")
        self.assertEqual(self.status_path.read_bytes(), snapshot)
        self.assertEqual(self.stream_path.read_bytes(), b"".join(chunks))
        run.append(b"retry")
        update = watch.poll(max_bytes=64)
        self.assertEqual(update.appended, b"retry")
        self.assertEqual(update.status.stream_bytes, size + len(b"retry"))
        self.assertEqual(self.stream_path.read_bytes(), b"".join(chunks) + b"retry")

        original_open = Path.open

        @contextmanager
        def failing_close(path, mode="r", *args, **kwargs):
            with original_open(path, mode, *args, **kwargs) as stream:
                self.assertEqual((path, mode), (self.stream_path, "r+b"))
                yield stream
            raise OSError("stream close failed")

        snapshot = self.status_path.read_bytes()
        with patch.object(Path, "open", new=failing_close):
            with self.assertRaisesRegex(OSError, "stream close failed"):
                run.append(b"close retry")
        self.assertEqual(self.status_path.read_bytes(), snapshot)
        self.assertEqual(self.stream_path.read_bytes(), b"".join(chunks) + b"retry")
        self.assertEqual(watch.poll(max_bytes=64), worker_status.WatchUpdate(None, b""))
        run.append(b"close retry")
        update = watch.poll(max_bytes=64)
        self.assertEqual(update.appended, b"close retry")
        self.assertEqual(self.stream_path.read_bytes(), b"".join(chunks) + b"retryclose retry")

        original_temporary = worker_status.NamedTemporaryFile

        @contextmanager
        def failing_temporary(**kwargs):
            with original_temporary(**kwargs) as temporary:
                temporary.write(b'{"partial":')
                failing = Mock()
                failing.name = temporary.name
                failing.write.side_effect = OSError("temp write failed")
                yield failing

        snapshot = self.status_path.read_bytes()
        with patch.object(worker_status, "NamedTemporaryFile", side_effect=failing_temporary):
            with self.assertRaisesRegex(OSError, "temp write failed"):
                run.set_phase(worker_status.Phase.FINALIZING)
        self.assertEqual(self.status_path.read_bytes(), snapshot)
        self.assertCountEqual(self.run_dir.iterdir(), [self.status_path, self.stream_path])

        self.stream_path.unlink()
        status = worker_status.read_status(self.run_dir)
        self.assertEqual((status.phase, status.stream_bytes),
                         (worker_status.Phase.FINALIZING, size + len(b"retryclose retry")))
        self.assertEqual(list(self.run_dir.iterdir()), [self.status_path])

    def test_watch_only_reads_appended_bytes(self):
        early_watch = worker_status.StatusWatch(self.run_dir)
        self.assertEqual(early_watch.poll(max_bytes=8), worker_status.WatchUpdate(None, b""))
        run = self.make_run()
        self.assertEqual(early_watch.poll(max_bytes=8).status.phase, worker_status.Phase.STARTUP)
        run.set_phase(worker_status.Phase.EXECUTION)
        history = b"\xff not JSON\n" * 100_000
        run.append(history)
        prior = self.status_path.stat()
        os.utime(self.status_path, ns=(prior.st_atime_ns, prior.st_mtime_ns + 60_000_000_000))
        prior = self.status_path.stat()

        opens = []
        reads = []
        during_read = []
        original_open = Path.open

        class ObservedRead:
            def __init__(self, stream):
                self.stream = stream

            def __enter__(self):
                return self

            def __exit__(self, *_error):
                self.stream.close()

            def seek(self, offset):
                return self.stream.seek(offset)

            def read(self, amount):
                reads.append((self.stream.tell(), amount))
                if during_read:
                    during_read.pop()()
                return self.stream.read(amount)

        def observed_open(path, mode="r", *args, **kwargs):
            if path == self.stream_path and mode == "rb":
                self.assertEqual(kwargs.get("buffering"), 0)
                opens.append(path)
                return ObservedRead(original_open(path, mode, *args, **kwargs))
            return original_open(path, mode, *args, **kwargs)

        with (patch.object(Path, "open", new=observed_open),
              patch.object(worker_status, "_read_snapshot", wraps=worker_status._read_snapshot) as query):
            watch = worker_status.StatusWatch(self.run_dir)
            self.assertEqual(watch.poll(max_bytes=4).appended, b"")
            self.assertEqual(watch.poll(max_bytes=4), worker_status.WatchUpdate(None, b""))
            self.assertEqual(opens, [])
            query.assert_called_once_with(self.run_dir)

            initial_mtime = self.stream_path.stat().st_mtime_ns
            self.now += timedelta(seconds=1)
            run.append(b"123456")
            self.assertEqual(self.status_path.stat().st_size, prior.st_size)
            self.assertGreater(self.status_path.stat().st_mtime_ns, prior.st_mtime_ns)
            os.utime(self.stream_path, ns=(initial_mtime, initial_mtime))
            head = watch.poll(max_bytes=4)
            self.assertEqual(head.status.stream_bytes, len(history) + 6)
            self.assertEqual(head.appended, b"1234")
            self.assertEqual(watch.poll(max_bytes=4), worker_status.WatchUpdate(None, b"56"))

            self.now += timedelta(seconds=1)
            run.set_phase(worker_status.Phase.SELF_REVIEW, self_review_round=1)
            review = watch.poll(max_bytes=4)
            self.assertEqual((review.status.phase, review.status.self_review_round), ("self_review", 1))
            self.assertEqual(review.appended, b"")
            os.utime(self.stream_path, ns=(initial_mtime, initial_mtime + 1_000_000_000))
            self.assertEqual(watch.poll(max_bytes=4), worker_status.WatchUpdate(None, b""))
            self.assertEqual(opens, [self.stream_path, self.stream_path])
            self.assertEqual(reads, [(len(history), 4), (len(history) + 4, 2)])
            self.assertEqual(query.call_count, 3)

            snapshot = self.status_path.read_bytes()
            with self.assertRaises(worker_status.StatusInputError) as rejected:
                run.set_phase("not-a-phase")
            self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(self.status_path.read_bytes(), snapshot)
            self.assertCountEqual(self.run_dir.iterdir(), [self.status_path, self.stream_path])
            self.assertEqual(watch.poll(max_bytes=4), worker_status.WatchUpdate(None, b""))

        run.append(b"first")
        during_read.append(lambda: run.append(b"second"))
        with patch.object(Path, "open", new=observed_open):
            first = watch.poll(max_bytes=64)
            self.assertEqual(first.status.stream_bytes, len(history) + len(b"123456first"))
            self.assertEqual(first.appended, b"first")
            self.assertEqual(watch.poll(max_bytes=64).appended, b"second")
            self.assertEqual(watch.poll(max_bytes=64), worker_status.WatchUpdate(None, b""))
        offset = len(history) + len(b"123456")
        self.assertEqual(reads[-2:], [(offset, len(b"first")), (offset + len(b"first"), len(b"second"))])
        self.assertEqual(len(opens), 4)

        read_snapshot = worker_status._read_snapshot

        def publish_before_open(run_dir):
            run.set_phase(worker_status.Phase.FINALIZING)
            return read_snapshot(run_dir)

        run.set_phase(worker_status.Phase.EXECUTION)
        with patch.object(worker_status, "_read_snapshot", side_effect=publish_before_open) as query:
            self.assertEqual(watch.poll(max_bytes=64).status.phase, worker_status.Phase.FINALIZING)
            self.assertEqual(watch.poll(max_bytes=64), worker_status.WatchUpdate(None, b""))
            query.assert_called_once_with(self.run_dir)
