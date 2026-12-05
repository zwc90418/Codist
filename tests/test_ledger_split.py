"""T01：跨段读取、切段、HEAD 与带码拒绝的对抗收据。"""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist.canonical import canonical_bytes, sha256_hex


HEAD_SCHEMA = "codist/ledger-head@1"


def fixed_events(count: int = 3) -> list[dict]:
    events = []
    previous = "0" * 64
    for seq in range(1, count + 1):
        event = {
            "v": 1, "seq": seq, "event_id": f"fixture-{seq:06d}",
            "type": "prd.registered", "at": "2026-10-20T00:00:00.000Z",
            "actor": {"role": "validator", "id": "codist.prd"},
            "object": {"kind": "prd", "id": "PRD-0001", "rev": seq},
            "cause_seq": None, "prev_hash": previous,
            "payload": {
                "prd_id": "PRD-0001", "revision": seq,
                "prd_hash": str(seq) * 64, "digest": "b" * 64,
                "title": "固定注册夹具", "req_count": 1, "ac_count": 1,
                "confirmed_by": "operator", "confirmed_at": "2026-10-20T00:00:00.000Z",
            },
        }
        event["hash"] = sha256_hex(canonical_bytes(event))
        previous = event["hash"]
        events.append(event)
    return events


def write_events(path: Path, events: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(canonical_bytes(event) + b"\n" for event in events))


def seed(root: Path, *, split: bool = False) -> list[dict]:
    events = fixed_events()
    directory = root / "ledger"
    write_events(directory / "current.jsonl", events[2:] if split else events)
    if split:
        write_events(directory / "archive/segment-000001.jsonl", events[:2])
    head = {
        "schema": HEAD_SCHEMA, "segment": "current.jsonl",
        "first_seq": 1, "last_seq": 3, "last_hash": events[-1]["hash"],
    }
    (directory / "HEAD.json").write_bytes(canonical_bytes(head) + b"\n")
    return events


class SplitTest(unittest.TestCase):
    def setUp(self) -> None:
        # 先检查能力是否存在：红灯是断言失败，不是导入失败。
        for module, symbols in (
            ("ledger_store", ("rotate", "events", "last", "verify")),
            ("ledger_core", ("verify_chain",)),
        ):
            self.assertIsNotNone(
                importlib.util.find_spec(f"codist.{module}"),
                f"{module}.{ '/'.join(symbols) } 尚未实现",
            )
            loaded = importlib.import_module(f"codist.{module}")
            for symbol in symbols:
                self.assertTrue(callable(getattr(loaded, symbol, None)), f"{module}.{symbol} 尚未实现")
        self.store = importlib.import_module("codist.ledger_store")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def cli(self, argv: list[str]) -> tuple[int, str]:
        main = importlib.import_module("codist.ledger").main
        error = io.StringIO()
        with contextlib.redirect_stderr(error), contextlib.redirect_stdout(io.StringIO()):
            result = main(argv + ["--root", str(self.root)])
        return result, error.getvalue()

    def test_cross_segment_reads_and_last(self) -> None:
        expected = seed(self.root, split=True)
        self.assertEqual(self.store.events(self.root), expected)
        self.assertEqual(self.store.last(self.root), expected[-1])
        self.assertEqual(self.store.verify(self.root), 3)

    def test_rotate_preserves_bytes_and_tail_then_is_idempotent(self) -> None:
        expected = seed(self.root)
        directory = self.root / "ledger"
        original = (directory / "current.jsonl").read_bytes()
        before = json.loads((directory / "HEAD.json").read_bytes())
        self.assertEqual(self.cli(["rotate", "--force"]), (0, ""))
        archive = directory / "archive/segment-000001.jsonl"
        self.assertEqual(archive.read_bytes(), original)
        self.assertEqual((directory / "current.jsonl").read_bytes(), b"")
        head_bytes = (directory / "HEAD.json").read_bytes()
        head = json.loads(head_bytes)
        self.assertEqual(set(head), {"schema", "segment", "first_seq", "last_seq", "last_hash"})
        self.assertEqual(head["segment"], "archive/segment-000001.jsonl")
        self.assertEqual((head["last_seq"], head["last_hash"]), (before["last_seq"], before["last_hash"]))
        self.assertEqual(head_bytes, canonical_bytes(head) + b"\n")
        self.assertEqual(self.store.last(self.root), expected[-1])
        self.assertEqual(self.cli(["rotate", "--force"]), (0, ""))
        self.assertEqual(list((directory / "archive").iterdir()), [archive])
        self.assertEqual((directory / "HEAD.json").read_bytes(), head_bytes)

    def test_append_after_rotate_continues_chain(self) -> None:
        expected = seed(self.root)
        self.store.rotate(self.root)
        event = self.store.Ledger(self.root).append(
            "loop.started", {"role": "supervisor", "id": "sup"},
            {"kind": "system", "id": "loop"}, {"degraded": False},
        )
        self.assertEqual(event["seq"], 4)
        self.assertEqual(event["prev_hash"], expected[-1]["hash"])
        head = json.loads((self.root / "ledger/HEAD.json").read_bytes())
        self.assertEqual((head["segment"], head["first_seq"]), ("current.jsonl", 1))
        self.assertEqual(self.store.verify(self.root), 4)

    def test_two_rotations_preserve_global_head_and_cache_hit(self) -> None:
        expected = seed(self.root)
        ledger = self.store.Ledger(self.root)
        for first_seq in (1, 4):
            with self.subTest(segment_first_seq=first_seq):
                before = json.loads(ledger.head_path.read_bytes())
                self.assertTrue(ledger.rotate())
                head = json.loads(ledger.head_path.read_bytes())
                self.assertEqual(head["first_seq"], 1)
                self.assertEqual(head["last_seq"], expected[-1]["seq"])
                self.assertEqual(head["last_hash"], expected[-1]["hash"])
                self.assertEqual(head["segment"], f"archive/segment-{first_seq:06d}.jsonl")
                for key in ("first_seq", "last_seq", "last_hash"):
                    self.assertEqual(head[key], before[key])
                self.assertEqual(ledger.verify(), len(expected))
                with mock.patch.object(ledger, "_scan", side_effect=AssertionError("HEAD 命中不应全量扫描")):
                    self.assertEqual(ledger.last(), expected[-1])
                if first_seq == 1:
                    expected.append(ledger.append(
                        "loop.started", {"role": "supervisor", "id": "sup"},
                        {"kind": "system", "id": "loop"}, {"degraded": False},
                    ))

    def test_segment_local_head_first_seq_is_rebuilt_as_global(self) -> None:
        expected = seed(self.root, split=True)
        ledger = self.store.Ledger(self.root)
        head = json.loads(ledger.head_path.read_bytes())
        head["first_seq"] = 3
        ledger.head_path.write_bytes(canonical_bytes(head) + b"\n")
        self.assertEqual(ledger.last(), expected[-1])
        self.assertEqual(json.loads(ledger.head_path.read_bytes())["first_seq"], 1)
        self.assertEqual(ledger.verify(), 3)

    def test_stale_archived_head_rebuilds_before_last_and_append(self) -> None:
        expected = fixed_events(4)
        directory = self.root / "ledger"
        write_events(directory / "archive/segment-000001.jsonl", expected[:2])
        write_events(directory / "archive/segment-000003.jsonl", expected[2:])
        write_events(directory / "current.jsonl", [])
        head = {
            "schema": HEAD_SCHEMA, "segment": "archive/segment-000001.jsonl",
            "first_seq": 1, "last_seq": 2, "last_hash": expected[1]["hash"],
        }
        (directory / "HEAD.json").write_bytes(canonical_bytes(head) + b"\n")
        ledger = self.store.Ledger(self.root)
        self.assertEqual(ledger.last(), expected[-1])
        rebuilt = json.loads(ledger.head_path.read_bytes())
        self.assertEqual(rebuilt, {
            "schema": HEAD_SCHEMA, "segment": "archive/segment-000003.jsonl",
            "first_seq": 1, "last_seq": 4, "last_hash": expected[-1]["hash"],
        })
        event = ledger.append(
            "loop.started", {"role": "supervisor", "id": "sup"},
            {"kind": "system", "id": "loop"}, {"degraded": False},
        )
        self.assertEqual(event["seq"], 5)
        self.assertEqual(event["prev_hash"], expected[-1]["hash"])
        self.assertEqual(ledger.verify(), 5)

    def test_missing_ledger_is_empty_for_read_only(self) -> None:
        self.assertEqual(self.store.events(self.root), [])
        self.assertIsNone(self.store.last(self.root))
        self.assertFalse((self.root / "ledger").exists())
        for command in (["rotate", "--force"], ["verify", "--full"]):
            result, error = self.cli(command)
            self.assertEqual(result, 2)
            self.assertTrue(error.splitlines()[0].startswith("E_LEDGER_MISSING:"))
            self.assertFalse((self.root / "ledger").exists())

    def test_missing_current_is_not_recreated(self) -> None:
        seed(self.root)
        current = self.root / "ledger/current.jsonl"
        current.unlink()
        for command in (["rotate", "--force"], ["verify", "--full"]):
            result, error = self.cli(command)
            self.assertEqual(result, 2)
            self.assertTrue(error.startswith("E_LEDGER_MISSING:"))
            self.assertFalse(current.exists())
        with self.assertRaises(self.store.LedgerError) as caught:
            self.store.events(self.root)
        self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")

    def test_empty_current_does_not_create_head(self) -> None:
        write_events(self.root / "ledger/current.jsonl", [])
        self.assertEqual(self.cli(["rotate", "--force"]), (0, ""))
        self.assertFalse((self.root / "ledger/HEAD.json").exists())
        self.assertFalse((self.root / "ledger/archive").exists())

    def test_append_to_empty_current_with_stale_head_uses_global_first_seq(self) -> None:
        directory = self.root / "ledger"
        write_events(directory / "current.jsonl", [])
        stale = {
            "schema": HEAD_SCHEMA, "segment": "current.jsonl",
            "first_seq": 3, "last_seq": 3, "last_hash": "f" * 64,
        }
        (directory / "HEAD.json").write_bytes(canonical_bytes(stale) + b"\n")
        event = self.store.Ledger(self.root).append(
            "loop.started", {"role": "supervisor", "id": "sup"},
            {"kind": "system", "id": "loop"}, {"degraded": False},
        )
        self.assertEqual(event["seq"], 1)
        head = json.loads((directory / "HEAD.json").read_bytes())
        self.assertEqual((head["first_seq"], head["last_seq"]), (1, 1))
        self.assertEqual(self.store.verify(self.root), 1)

    def test_old_or_incomplete_head_rebuilt_without_event(self) -> None:
        expected = seed(self.root)
        directory = self.root / "ledger"
        before = (directory / "current.jsonl").read_bytes()
        for old in ({"seg": 1, "head_hash": expected[-1]["hash"], "snapshot_seq": 0}, {"schema": HEAD_SCHEMA}):
            with self.subTest(old=old):
                (directory / "HEAD.json").write_bytes(canonical_bytes(old) + b"\n")
                self.assertEqual(self.store.last(self.root), expected[-1])
                head = json.loads((directory / "HEAD.json").read_bytes())
                self.assertEqual(set(head), {"schema", "segment", "first_seq", "last_seq", "last_hash"})
                self.assertEqual(head["last_hash"], expected[-1]["hash"])
                self.assertEqual((directory / "current.jsonl").read_bytes(), before)

    def test_verify_is_read_only_even_with_missing_head(self) -> None:
        seed(self.root, split=True)
        (self.root / "ledger/HEAD.json").unlink()
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(self.cli(["verify", "--full"]), (0, ""))
        after = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(after, before)

    def test_read_does_not_validate_hash_chain(self) -> None:
        expected = seed(self.root, split=True)
        expected[0]["prev_hash"] = "f" * 64
        write_events(self.root / "ledger/archive/segment-000001.jsonl", expected[:2])
        self.assertEqual(self.store.events(self.root), expected)
        result, error = self.cli(["verify", "--full"])
        self.assertEqual(result, 2)
        self.assertTrue(error.startswith("E_SEGMENT_TAMPERED:"))
        self.assertIn("archive/segment-000001.jsonl", error.splitlines()[0])
        self.assertIn("seq=1", error.splitlines()[0])

    def test_chain_break_inside_current_names_segment_and_seq(self) -> None:
        expected = seed(self.root)
        expected[1]["prev_hash"] = "f" * 64
        write_events(self.root / "ledger/current.jsonl", expected)
        result, error = self.cli(["verify", "--full"])
        self.assertEqual(result, 2)
        self.assertTrue(error.startswith("E_SEGMENT_TAMPERED:"))
        self.assertIn("current.jsonl", error.splitlines()[0])
        self.assertIn("seq=2", error.splitlines()[0])

    def test_chain_break_across_segments(self) -> None:
        expected = seed(self.root, split=True)
        expected[-1]["prev_hash"] = "f" * 64
        write_events(self.root / "ledger/current.jsonl", expected[-1:])
        result, error = self.cli(["verify", "--full"])
        self.assertEqual(result, 2)
        self.assertTrue(error.startswith("E_SEGMENT_TAMPERED:"))
        self.assertIn("current.jsonl seq=3", error)

    def test_valid_head_with_wrong_hash_is_rejected_by_verify(self) -> None:
        seed(self.root)
        path = self.root / "ledger/HEAD.json"
        head = json.loads(path.read_bytes())
        head["last_hash"] = "f" * 64
        path.write_bytes(canonical_bytes(head) + b"\n")
        result, error = self.cli(["verify", "--full"])
        self.assertEqual(result, 2)
        self.assertTrue(error.startswith("E_HEAD_MISMATCH:"))
        self.assertIn("current.jsonl seq=3", error)

    def test_head_cannot_escape_ledger(self) -> None:
        seed(self.root)
        path = self.root / "ledger/HEAD.json"
        head = json.loads(path.read_bytes())
        head["segment"] = "../outside.jsonl"
        path.write_bytes(canonical_bytes(head) + b"\n")
        result, error = self.cli(["verify", "--full"])
        self.assertEqual(result, 2)
        self.assertTrue(error.startswith("E_HEAD_MISMATCH:"))

    def test_unknown_code_is_not_silently_accepted(self) -> None:
        codes = importlib.import_module("codist.ledger_codes")
        with self.assertRaises(KeyError):
            codes.spec("E_USAGE")


class LedgerUsageTest(unittest.TestCase):
    """用法错误是退出 3 且首行 E_USAGE，与校验拒绝的退出 2 区分开（C-09/C-10）。

    rev29 的 ``@7`` 迁移把它们从「CLI 负例步骤」改成真断言：绿灯步骤的
    ``run.expect_exit`` 必须是 0，负例本身留在 ``architecture.wiring`` 的
    ``negative``（W-01/W-03 逐条绑 E_USAGE）。
    """

    def cli(self, argv: list[str]) -> tuple[int, str]:
        main = importlib.import_module("codist.ledger").main
        error = io.StringIO()
        with contextlib.redirect_stderr(error), contextlib.redirect_stdout(io.StringIO()):
            result = main(argv)
        return result, error.getvalue()

    def test_missing_subcommand_is_usage_error(self) -> None:
        result, error = self.cli([])
        self.assertEqual(result, 3, error)
        self.assertTrue(error.startswith("E_USAGE:"), error)

    def test_unknown_flag_is_usage_error(self) -> None:
        result, error = self.cli(["verify", "--full", "--bogus"])
        self.assertEqual(result, 3, error)
        self.assertTrue(error.startswith("E_USAGE:"), error)


if __name__ == "__main__":
    unittest.main()
