"""T02：冷启动恢复、唯一写者、幂等与只读校验的离线收据。"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import ledger_store
from codist.canonical import canonical_bytes
from codist.ledger_core import CapabilityError, allowed_roles
from codist.ledger_store import HEAD_SCHEMA, Ledger
from tests.test_ledger_split import fixed_events, seed, write_events

ledger = importlib.import_module("codist.ledger")


class RecoverTest(unittest.TestCase):
    def setUp(self) -> None:
        self.assertTrue(callable(getattr(ledger_store, "recover", None)), "ledger_store.recover 尚未实现")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.directory = self.root / "ledger"
        self.head_path = self.directory / "HEAD.json"
        self.current = self.directory / "current.jsonl"
        self.records = fixed_events(6)
        for offset in range(0, 6, 2):
            write_events(self.directory / f"archive/segment-{offset + 1:06d}.jsonl", self.records[offset:offset + 2])
        self.current.touch()
        self.head = {
            "schema": HEAD_SCHEMA, "segment": "archive/segment-000005.jsonl",
            "first_seq": 1, "last_seq": 6, "last_hash": self.records[-1]["hash"],
        }
        self.write_head(self.head)

    def write_head(self, head: dict) -> None:
        self.head_path.write_bytes(canonical_bytes(head) + b"\n")

    def snapshot(self) -> dict[str, bytes]:
        return {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in self.root.rglob("*") if path.is_file() and path.name != ".lock"
        }

    def cli(self, command: str = "recover") -> tuple[int, str]:
        error = io.StringIO()
        args = [command] + (["--full"] if command == "verify" else [])
        with contextlib.redirect_stderr(error), contextlib.redirect_stdout(io.StringIO()):
            result = ledger.main(args + ["--root", str(self.root)])
        return result, error.getvalue()

    def assert_refused(self, *details: str, command: str = "recover") -> None:
        before = self.snapshot()
        result, error = self.cli(command)
        self.assertEqual(result, 2)
        self.assertTrue(error.splitlines()[0].startswith("E_SEGMENT_TAMPERED:"), error)
        for detail in details:
            self.assertIn(detail, error.splitlines()[0])
        self.assertEqual(self.snapshot(), before, "拒绝路径不得修缓存或事件段")

    def test_healthy_ledger_is_unchanged(self) -> None:
        before = self.snapshot()
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(Ledger(self.root).events(), self.records)
        self.assertEqual(self.snapshot(), before)

    def test_deleted_head_is_rebuilt_without_event(self) -> None:
        self.head_path.unlink()
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(json.loads(self.head_path.read_bytes()), self.head)
        self.assertEqual(Ledger(self.root).events(), self.records)

    def test_invalid_or_old_head_is_cache_miss(self) -> None:
        invalid = [
            b"{broken", b"[]", b"\xff", b'{"seq":6,"hash":"old"}',
            canonical_bytes(dict(self.head, schema="old")),
            canonical_bytes(dict(self.head, last_hash="invalid")),
            canonical_bytes(dict(self.head, last_seq=True)),
            canonical_bytes(dict(self.head, first_seq=7)),
            canonical_bytes(dict(self.head, segment="../outside.jsonl")),
        ]
        for raw in invalid:
            with self.subTest(raw=raw):
                self.head_path.write_bytes(raw)
                self.assertEqual(self.cli(), (0, ""))
                self.assertEqual(json.loads(self.head_path.read_bytes()), self.head)
                self.assertEqual(Ledger(self.root).events(), self.records)

    def test_head_behind_chain_is_rebuilt_without_event(self) -> None:
        self.write_head(dict(self.head, last_seq=4, last_hash=self.records[3]["hash"], segment="archive/segment-000003.jsonl"))
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(json.loads(self.head_path.read_bytes()), self.head)
        self.assertEqual(Ledger(self.root).events(), self.records)

    def test_both_head_sequences_inside_chain_are_allowed(self) -> None:
        self.write_head(dict(self.head, first_seq=2, last_seq=4, last_hash=self.records[3]["hash"]))
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(json.loads(self.head_path.read_bytes()), self.head)
        self.assertEqual(Ledger(self.root).events(), self.records)

    def test_stale_head_segment_is_rebuilt_from_chain(self) -> None:
        self.write_head(dict(self.head, segment="archive/segment-000009.jsonl"))
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(json.loads(self.head_path.read_bytes()), self.head)
        self.assertEqual(Ledger(self.root).events(), self.records)

    def test_mismatched_hash_emits_once_with_exact_actor_and_payload(self) -> None:
        self.write_head(dict(self.head, last_hash="f" * 64))
        archives = {p.name: p.read_bytes() for p in (self.directory / "archive").iterdir()}
        self.assertEqual(self.cli(), (0, ""))
        events = Ledger(self.root).events()
        self.assertEqual(events[:-1], self.records)
        event = events[-1]
        self.assertEqual(event["type"], "system.recovered")
        self.assertEqual(event["actor"], {"role": "validator", "id": "codist.ledger"})
        self.assertEqual(event["payload"], {"head_seq": 6, "head_last_hash": "f" * 64, "chain_len": 6})
        self.assertEqual((event["seq"], event["prev_hash"]), (7, self.records[-1]["hash"]))
        before = self.snapshot()
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(Ledger(self.root).verify(), 7)
        self.assertEqual({p.name: p.read_bytes() for p in (self.directory / "archive").iterdir()}, archives)

    def test_in_range_stale_sequence_with_wrong_hash_emits_once(self) -> None:
        self.write_head(dict(self.head, last_seq=4, last_hash="f" * 64))
        self.assertEqual(self.cli(), (0, ""))
        events = Ledger(self.root).events()
        self.assertEqual(len(events), 7)
        self.assertEqual(events[-1]["payload"], {"head_seq": 4, "head_last_hash": "f" * 64, "chain_len": 6})
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(Ledger(self.root).events(), events)

    def test_existing_recovery_event_deduplicates_repeated_bad_head(self) -> None:
        bad_head = dict(self.head, last_hash="f" * 64)
        self.write_head(bad_head)
        self.assertEqual(self.cli(), (0, ""))
        events = Ledger(self.root).events()
        self.write_head(bad_head)
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(Ledger(self.root).events(), events)
        self.assertEqual(Ledger(self.root).verify(), 7)

    def test_recovery_event_survives_failure_to_update_head(self) -> None:
        self.write_head(dict(self.head, last_hash="f" * 64))
        write_head = Ledger._write_head

        def fail_after_append(store, head):
            if b'"system.recovered"' in self.current.read_bytes():
                raise OSError("模拟事件 fsync 后、HEAD 更新前崩溃")
            return write_head(store, head)

        with mock.patch.object(Ledger, "_write_head", fail_after_append):
            with self.assertRaises(OSError):
                ledger_store.recover(self.root)
        self.assertEqual(self.cli(), (0, ""))
        events = Ledger(self.root).events()
        self.assertEqual(len(events), 7)
        self.assertEqual(sum(event["type"] == "system.recovered" for event in events), 1)
        self.assertEqual(Ledger(self.root).verify(), 7)

    def test_deleted_tail_archive_is_rejected(self) -> None:
        (self.directory / self.head["segment"]).unlink()
        self.assert_refused("HEAD.json", "seq=6")

    def test_deleted_first_archive_is_rejected(self) -> None:
        (self.directory / "archive/segment-000001.jsonl").unlink()
        self.assert_refused("archive/segment-000003.jsonl", "seq=1", "3")

    def test_deleted_middle_archive_is_rejected(self) -> None:
        (self.directory / "archive/segment-000003.jsonl").unlink()
        self.assert_refused("archive/segment-000005.jsonl", "seq=3", "5")

    def test_modified_middle_payload_is_rejected(self) -> None:
        changed = json.loads(json.dumps(self.records[2:4]))
        changed[0]["payload"]["title"] = "篡改"
        write_events(self.directory / "archive/segment-000003.jsonl", changed)
        self.assert_refused("archive/segment-000003.jsonl", "seq=3")

    def test_duplicate_archive_identity_is_rejected(self) -> None:
        write_events(self.directory / "archive/segment-0000001.jsonl", self.records[:2])
        self.assert_refused("archive/segment-0000001.jsonl")

    def test_hash_chain_is_checked_even_with_missing_head(self) -> None:
        self.head_path.unlink()
        changed = json.loads(json.dumps(self.records[2:4]))
        changed[0]["prev_hash"] = "f" * 64
        write_events(self.directory / "archive/segment-000003.jsonl", changed)
        self.assert_refused("archive/segment-000003.jsonl", "seq=3")

    def test_head_sequences_outside_chain_are_rejected(self) -> None:
        self.write_head(dict(self.head, last_seq=7))
        self.assert_refused("HEAD.json", "seq=7")
        self.write_head(dict(self.head, first_seq=7, last_seq=8))
        self.assert_refused("HEAD.json")

    def test_missing_current_is_recreated_without_event_or_archive_changes(self) -> None:
        self.current.unlink()
        before = self.snapshot()
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(self.current.read_bytes(), b"")
        self.assertEqual(self.snapshot(), before | {"ledger/current.jsonl": b""})
        self.assertEqual(Ledger(self.root).events(), self.records)

    def test_missing_current_and_head_are_rebuilt_without_event(self) -> None:
        self.current.unlink()
        self.head_path.unlink()
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(self.current.read_bytes(), b"")
        self.assertEqual(json.loads(self.head_path.read_bytes()), self.head)
        self.assertEqual(Ledger(self.root).events(), self.records)

    def test_missing_current_does_not_hide_deleted_tail(self) -> None:
        self.current.unlink()
        (self.directory / self.head["segment"]).unlink()
        self.assert_refused("HEAD.json")
        self.assertFalse(self.current.exists())

    def test_missing_current_does_not_hide_payload_tampering(self) -> None:
        self.current.unlink()
        self.test_modified_middle_payload_is_rejected()
        self.assertFalse(self.current.exists())

    def test_missing_current_and_wrong_hash_emit_one_recovery(self) -> None:
        self.current.unlink()
        self.write_head(dict(self.head, last_hash="f" * 64))
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(len(Ledger(self.root).events()), 7)
        self.assertEqual(self.cli(), (0, ""))
        self.assertEqual(Ledger(self.root).verify(), 7)

    def test_no_ledger_is_missing_and_is_not_created(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                result = ledger.main(["recover", "--root", str(root)])
            self.assertEqual(result, 2)
            self.assertTrue(error.getvalue().splitlines()[0].startswith("E_LEDGER_MISSING:"))
            self.assertFalse((root / "ledger").exists())

    def test_empty_ledger_only_creates_current_without_head(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / "ledger"
            directory.mkdir()
            ledger_store.recover(root)
            self.assertEqual((directory / "current.jsonl").read_bytes(), b"")
            self.assertFalse((directory / "HEAD.json").exists())
            self.assertEqual(Ledger(root).events(), [])

    def test_empty_chain_with_nonempty_head_is_rejected(self) -> None:
        for path in (self.directory / "archive").iterdir():
            path.unlink()
        self.assert_refused("HEAD.json")


class RecoveryCapabilityTest(unittest.TestCase):
    def test_only_validator_has_recovery_capability(self) -> None:
        self.assertEqual(allowed_roles("system.recovered"), frozenset({"validator"}))

    def test_validator_append_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            records = seed(root)
            event = Ledger(root).append(
                "system.recovered", {"role": "validator", "id": "codist.ledger"},
                {"kind": "system", "id": "ledger"},
                {"head_seq": 3, "head_last_hash": "f" * 64, "chain_len": 3},
            )
            self.assertEqual(Ledger(root).events(), records + [event])
            self.assertEqual(Ledger(root).verify(), 4)

    def test_worker_and_system_append_are_denied_and_recorded(self) -> None:
        for role in ("worker", "system"):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                with self.assertRaises(CapabilityError) as caught:
                    Ledger(root).append(
                        "system.recovered", {"role": role, "id": "caller"},
                        {"kind": "system", "id": "ledger"},
                        {"head_seq": 3, "head_last_hash": "f" * 64, "chain_len": 3},
                    )
                self.assertEqual(caught.exception.code, "E_CAPABILITY")
                events = Ledger(root).events()
                self.assertEqual([event["type"] for event in events], ["capability.denied"])
                self.assertEqual(events[0]["payload"]["attempted_type"], "system.recovered")


class RecoveryVerifyReceiptTest(unittest.TestCase):
    def verify_refusal(self, mutate, *details: str) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            records = seed(root, split=True)
            mutate(root, records)
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                result = ledger.main(["verify", "--full", "--root", str(root)])
            self.assertEqual(result, 2)
            self.assertTrue(error.getvalue().splitlines()[0].startswith("E_SEGMENT_TAMPERED:"))
            for detail in details:
                self.assertIn(detail, error.getvalue().splitlines()[0])
            self.assertEqual({p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)

    def test_verify_names_tampered_archive_and_sequence_without_writes(self) -> None:
        def tamper(root, records):
            records[1]["payload"]["title"] = "篡改"
            write_events(root / "ledger/archive/segment-000001.jsonl", records[:2])
        self.verify_refusal(tamper, "archive/segment-000001.jsonl", "seq=2")

    def test_verify_names_expected_and_actual_sequence_for_missing_archive(self) -> None:
        self.verify_refusal(
            lambda root, _: (root / "ledger/archive/segment-000001.jsonl").unlink(),
            "current.jsonl", "seq=1", "实际为 3",
        )


if __name__ == "__main__":
    unittest.main()
