"""REQ-10 / AC-15：note 格式、原子发布、mtime/size 轮询、唤醒与 5 秒接手。

全部用例离线、无墙钟：``post`` 的 ``at`` 与 ``handoff`` 的 ``now`` 都是显式注入；
「5 秒内接手」用假时钟证明，不 sleep、不取真实时间。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import note

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "note-inbox"
POSTED = "2026-11-05T00:00:00.000Z"


class RootCase(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def make_note(self, note_id: str = "N-0001", *, affects: bool = True,
                  at: str = POSTED, kind: str = "risk", text: str = "有歧义") -> note.Note:
        return note.Note(note_id, at, kind, affects, text)


class NoteAuthorityTest(unittest.TestCase):
    def test_declared_authorities_are_real_symbols(self) -> None:
        from codist import flow

        for module, names in (
            (note, ("post", "poll", "handoff")),
            (flow, ("note_post", "note_poll")),
        ):
            for name in names:
                with self.subTest(module=module.__name__, name=name):
                    self.assertTrue(callable(getattr(module, name, None)))


class NoteFormatTest(RootCase):
    def test_posted_file_is_stable_json(self) -> None:
        posted = note.post(self.root, self.make_note())
        data = json.loads(posted.read_text(encoding="utf-8"))
        self.assertEqual(
            data,
            {
                "schema": note.SCHEMA,
                "note_id": "N-0001",
                "at": POSTED,
                "kind": "risk",
                "affects_current": True,
                "text": "有歧义",
            },
        )
        self.assertEqual(posted.name, "note-N-0001.json")
        self.assertEqual(list((self.root / "inbox").glob(".tmp-*")), [])

    def test_invalid_notes_are_rejected(self) -> None:
        cases = (
            note.Note("bad-id", POSTED, "risk", True, "x"),
            note.Note("N-0001", POSTED, "banana", True, "x"),
            note.Note("N-0001", POSTED, "risk", "yes", "x"),
            note.Note("N-0001", POSTED, "risk", True, "   "),
            note.Note("N-0001", "2026-11-05T00:00:00", "risk", True, "x"),
        )
        for candidate in cases:
            with self.subTest(candidate=candidate), self.assertRaises(note.NoteError):
                note.post(self.root, candidate)

    def test_duplicate_note_id_is_not_overwritten(self) -> None:
        note.post(self.root, self.make_note(text="first"))
        with self.assertRaises(note.NoteError) as caught:
            note.post(self.root, self.make_note(text="second"))
        self.assertEqual(caught.exception.kind, "conflict")
        data = json.loads((self.root / "inbox" / "note-N-0001.json").read_text(
            encoding="utf-8"))
        self.assertEqual(data["text"], "first")

    def test_oversize_note_is_rejected_at_post(self) -> None:
        with self.assertRaises(note.NoteError) as caught:
            note.post(self.root, self.make_note(text="x" * note.MAX_NOTE_BYTES))
        self.assertEqual(caught.exception.kind, "invalid_input")
        self.assertFalse((self.root / "inbox" / "note-N-0001.json").exists())

    def test_note_from_dict_rejects_missing_or_extra_fields(self) -> None:
        good = self.make_note().as_dict()
        for mutate in (
            lambda item: item.pop("text"),
            lambda item: item.update(extra=1),
            lambda item: item.update(schema="codist/note@9"),
        ):
            data = dict(good)
            mutate(data)
            with self.subTest(data=data), self.assertRaises(note.NoteError):
                note.note_from_dict(data)

    def test_post_does_not_overwrite_on_a_race(self) -> None:
        inbox = self.root / "inbox"
        inbox.mkdir()
        target = inbox / "note-N-0001.json"
        target.write_text('{"owner": "other writer"}', encoding="utf-8")
        with mock.patch.object(Path, "exists", return_value=False):
            with self.assertRaises(note.NoteError) as caught:
                note.post(self.root, self.make_note())
        self.assertEqual(caught.exception.kind, "conflict")
        self.assertEqual(target.read_text(encoding="utf-8"), '{"owner": "other writer"}')
        self.assertEqual(list(inbox.glob(".tmp-*")), [])


class NotePollTest(RootCase):
    def test_first_poll_reports_note_and_wakes(self) -> None:
        note.post(self.root, self.make_note())
        result = note.poll(self.root)
        self.assertEqual([item.note_id for item in result.notes], ["N-0001"])
        self.assertEqual([item.note_id for item in result.wake], ["N-0001"])
        self.assertEqual(result.skipped, ())
        self.assertEqual(result.scanned, 1)
        self.assertEqual([row["note_id"] for row in note.pending(self.root)], ["N-0001"])

    def test_second_poll_does_not_repeat_old_entries(self) -> None:
        note.post(self.root, self.make_note())
        note.poll(self.root)
        second = note.poll(self.root)
        self.assertEqual(second.notes, ())
        self.assertEqual(second.wake, ())
        self.assertEqual(second.scanned, 1, "scan 仍要 stat，但不得重复上报")

    def test_unchanged_note_is_not_opened_again(self) -> None:
        note.post(self.root, self.make_note())
        with mock.patch.object(note, "_load_note", wraps=note._load_note) as loader:
            note.poll(self.root)
            self.assertEqual(loader.call_count, 1)
            note.poll(self.root)
            self.assertEqual(loader.call_count, 1, "mtime/size 未变时不得整文件解析")

    def test_affects_current_false_does_not_wake_or_queue(self) -> None:
        note.post(self.root, self.make_note(affects=False))
        result = note.poll(self.root)
        self.assertEqual(len(result.notes), 1)
        self.assertEqual(result.wake, ())
        self.assertEqual(note.pending(self.root), ())
        self.assertIsNone(note.handoff(self.root, "2026-11-05T00:00:01.000Z"))

    def test_oversize_note_is_stat_only(self) -> None:
        inbox = self.root / "inbox"
        inbox.mkdir()
        (inbox / "note-N-BIG.json").write_bytes(b"x" * 4096)
        with mock.patch.object(note, "_load_note",
                               side_effect=AssertionError("超大文件不得整读")):
            result = note.poll(self.root, max_bytes=64)
        self.assertEqual(result.notes, ())
        self.assertEqual([item.reason for item in result.skipped], ["oversize"])
        # 水位已记，第二次轮询不再重复上报、也不重新 stat+parse
        self.assertEqual(note.poll(self.root, max_bytes=64).skipped, ())

    def test_invalid_json_is_reported_once(self) -> None:
        inbox = self.root / "inbox"
        inbox.mkdir()
        (inbox / "note-N-BAD.json").write_text('{"schema": "codist/note@1"}',
                                                encoding="utf-8")
        first = note.poll(self.root)
        self.assertEqual([item.reason for item in first.skipped], ["invalid"])
        self.assertEqual(first.wake, ())
        self.assertEqual(note.poll(self.root).skipped, ())

    def test_temp_files_are_ignored(self) -> None:
        inbox = self.root / "inbox"
        inbox.mkdir()
        (inbox / ".tmp-note-N-0001.json").write_text(
            json.dumps(self.make_note().as_dict()), encoding="utf-8")
        result = note.poll(self.root)
        self.assertEqual(result.scanned, 0)
        self.assertEqual(result.notes, ())

    def test_added_note_is_reported_after_first_poll(self) -> None:
        note.post(self.root, self.make_note("N-0001"))
        note.poll(self.root)
        note.post(self.root, self.make_note("N-0002", affects=False, text="第二个"))
        second = note.poll(self.root)
        self.assertEqual([item.note_id for item in second.notes], ["N-0002"])
        self.assertEqual(second.wake, ())

    def test_transient_read_error_is_retried_not_swallowed(self) -> None:
        note.post(self.root, self.make_note())
        real = note._load_note
        calls: list[str] = []

        def flaky(path, name):
            calls.append(name)
            if len(calls) == 1:
                raise OSError("sharing violation")
            return real(path, name)

        with mock.patch.object(note, "_load_note", side_effect=flaky):
            first = note.poll(self.root)
            self.assertEqual([item.reason for item in first.skipped], ["io"])
            second = note.poll(self.root)
        self.assertEqual([item.note_id for item in second.notes], ["N-0001"])

    def test_bad_max_bytes_is_rejected(self) -> None:
        for value in (0, -1, True, "64"):
            with self.subTest(value=value), self.assertRaises(note.NoteError):
                note.poll(self.root, max_bytes=value)


class NoteHandoffTest(RootCase):
    def test_handoff_within_five_seconds(self) -> None:
        note.post(self.root, self.make_note())
        note.poll(self.root)
        result = note.handoff(self.root, "2026-11-05T00:00:05.000Z")
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.note_id, "N-0001")
        self.assertEqual(result.posted_at, POSTED)
        self.assertEqual(result.latency_s, 5.0)
        self.assertTrue(result.within_5s)
        self.assertEqual(note.pending(self.root), ())
        line = (self.root / note.HANDOFF_LOG).read_text(encoding="utf-8").strip()
        record = json.loads(line)
        self.assertEqual(set(record), {"schema", "note_id", "posted_at", "handed_off_at"})
        self.assertNotIn("latency", record)
        self.assertNotIn("duration", record)

    def test_handoff_after_five_seconds_is_late_but_still_recorded(self) -> None:
        note.post(self.root, self.make_note())
        note.poll(self.root)
        result = note.handoff(self.root, "2026-11-05T00:00:05.001Z")
        assert result is not None
        self.assertFalse(result.within_5s)
        self.assertAlmostEqual(result.latency_s, 5.001, places=6)

    def test_second_handoff_returns_none(self) -> None:
        note.post(self.root, self.make_note())
        self.assertIsNotNone(note.handoff(self.root, "2026-11-05T00:00:01.000Z"))
        self.assertIsNone(note.handoff(self.root, "2026-11-05T00:00:02.000Z"))

    def test_handoff_with_empty_inbox_returns_none(self) -> None:
        self.assertIsNone(note.handoff(self.root, POSTED))

    def test_claimed_note_is_not_handed_off_twice(self) -> None:
        note.post(self.root, self.make_note())
        note.poll(self.root)
        claims = self.root / note.CLAIMS
        claims.mkdir()
        (claims / "N-0001.claim").write_text("other supervisor\n", encoding="utf-8")
        self.assertIsNone(note.handoff(self.root, "2026-11-05T00:00:01.000Z"))
        self.assertEqual(note.pending(self.root), ())
        self.assertFalse((self.root / note.HANDOFF_LOG).exists())

    def test_concurrent_handoff_hands_off_exactly_once(self) -> None:
        import threading
        from concurrent.futures import ThreadPoolExecutor

        note.post(self.root, self.make_note())
        note.poll(self.root)
        barrier = threading.Barrier(2)

        def take():
            barrier.wait(timeout=5)
            return note.handoff(self.root, "2026-11-05T00:00:01.000Z")

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: take(), range(2)))
        handed = [item for item in results if item is not None]
        self.assertEqual(len(handed), 1, results)
        lines = (self.root / note.HANDOFF_LOG).read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)

    def test_handoff_log_failure_does_not_lose_the_note(self) -> None:
        note.post(self.root, self.make_note())
        note.poll(self.root)
        real_open = Path.open

        def guarded(path, *args, **kwargs):
            if path.name == note.HANDOFF_LOG:
                raise PermissionError("sharing violation")
            return real_open(path, *args, **kwargs)

        with mock.patch.object(Path, "open", guarded):
            result = note.handoff(self.root, "2026-11-05T00:00:01.000Z")
        self.assertIsNotNone(result, "claim 已是接手事实，日志失败不应让接手失败")
        self.assertTrue((self.root / note.CLAIMS / "N-0001.claim").is_file())
        self.assertEqual(note.pending(self.root), ())
        self.assertIsNone(note.handoff(self.root, "2026-11-05T00:00:02.000Z"))

    def test_new_wake_during_handoff_is_preserved(self) -> None:
        note.post(self.root, self.make_note())
        note.poll(self.root)
        newcomer = note.Note("N-0002", POSTED, "risk", True, "并发新增")
        real_claim = note._claim

        def claim_with_new(root, note_id, posted_at, now):
            claimed = real_claim(root, note_id, posted_at, now)
            if claimed:
                note._merge_wake(root, (newcomer,))
            return claimed

        with mock.patch.object(note, "_claim", side_effect=claim_with_new):
            result = note.handoff(self.root, "2026-11-05T00:00:01.000Z")
        self.assertIsNotNone(result)
        self.assertEqual([row["note_id"] for row in note.pending(self.root)], ["N-0002"])

    def test_handoff_before_post_is_time_inversion(self) -> None:
        note.post(self.root, self.make_note())
        with self.assertRaises(note.NoteError):
            note.handoff(self.root, "2026-11-04T23:59:59.000Z")

    def test_worker_keeps_running_while_note_waits(self) -> None:
        steps: list[str] = []

        def worker_step(name: str) -> str:
            steps.append(name)
            if name == "step-1":
                note.post(self.root, self.make_note())
            return name

        self.assertEqual([worker_step("step-1"), worker_step("step-2")],
                         ["step-1", "step-2"])
        self.assertEqual(steps, ["step-1", "step-2"])
        self.assertEqual(note.pending(self.root), (), "post 不负责接手，也不阻塞下一步")
        self.assertIsNotNone(note.handoff(self.root, "2026-11-05T00:00:03.000Z"))


class NoteAtomicPublishTest(RootCase):
    def test_publish_uses_temp_then_exclusive_link(self) -> None:
        real_link = os.link
        calls: list[tuple[str, str]] = []

        def link(source, destination):
            calls.append((Path(source).name, Path(destination).name))
            return real_link(source, destination)

        with mock.patch.object(note.os, "link", side_effect=link):
            posted = note.post(self.root, self.make_note())
        self.assertEqual(len(calls), 1)
        temporary_name, final_name = calls[0]
        self.assertTrue(temporary_name.startswith(".tmp-"), temporary_name)
        self.assertEqual(final_name, posted.name)
        json.loads(posted.read_text(encoding="utf-8"))
        self.assertEqual(list((self.root / "inbox").glob(".tmp-*")), [])

    def test_reader_never_sees_partial_note(self) -> None:
        seen: list[dict] = []
        real_link = os.link

        def link(source, destination):
            # 发布点之前，inbox 里只有临时文件；发布点之后才出现完整 JSON。
            self.assertFalse(Path(destination).exists())
            real_link(source, destination)
            seen.append(json.loads(Path(destination).read_text(encoding="utf-8")))
            return None

        with mock.patch.object(note.os, "link", side_effect=link):
            note.post(self.root, self.make_note())
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0]["note_id"], "N-0001")
        self.assertEqual(list((self.root / "inbox").glob(".tmp-*")), [])


def run_flow(*arguments: str) -> subprocess.CompletedProcess[str]:
    environment = dict(
        os.environ,
        PYTHONPATH=str(ROOT / "src"),
        PYTHONIOENCODING="utf-8",
        PYTHONDONTWRITEBYTECODE="1",
    )
    return subprocess.run(
        [sys.executable, "-m", "codist.flow", *arguments],
        cwd=ROOT, env=environment, capture_output=True, text=True,
        encoding="utf-8", timeout=60, check=False,
    )


class NoteCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "root"
        shutil.copytree(
            FIXTURE, self.root,
            ignore=shutil.ignore_patterns("inbox", "inbox.*", "__pycache__"),
        )

    def test_post_poll_round_trip_and_module_handoff(self) -> None:
        posted = run_flow(
            "note", "post", "--affects-current", "--root", str(self.root),
            "--note-id", "N-CLI-0001", "--at", POSTED, "--text", "e2e note",
        )
        self.assertEqual(posted.returncode, 0, posted.stdout + posted.stderr)
        self.assertIn("affects_current=true", posted.stdout)

        first = run_flow("note", "poll", "--once", "--root", str(self.root), "--json")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        payload = json.loads(first.stdout)
        self.assertEqual(payload["notes"], ["N-CLI-0001"])
        self.assertEqual(payload["wake"], ["N-CLI-0001"])
        self.assertEqual(payload["scanned"], 1)

        second = run_flow("note", "poll", "--once", "--root", str(self.root), "--json")
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertEqual(json.loads(second.stdout)["notes"], [])

        handoff = note.handoff(self.root, "2026-11-05T00:00:05.000Z")
        self.assertIsNotNone(handoff)
        assert handoff is not None
        self.assertEqual(handoff.note_id, "N-CLI-0001")
        self.assertEqual(handoff.latency_s, 5.0)
        self.assertTrue(handoff.within_5s)

    def test_bad_kind_and_flag_are_rejected(self) -> None:
        bad_kind = run_flow("note", "post", "--kind", "banana", "--root", str(self.root))
        self.assertEqual(bad_kind.returncode, 2)
        self.assertIn("note:", bad_kind.stderr)
        self.assertNotIn("Traceback", bad_kind.stderr)

        bad_flag = run_flow("note", "poll", "--bogus")
        self.assertEqual(bad_flag.returncode, 2)
        self.assertIn("E_USAGE", bad_flag.stderr)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
