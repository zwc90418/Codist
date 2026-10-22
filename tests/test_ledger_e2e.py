"""T03：真实子进程串联切段、全量校验、健康恢复与进度派生。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_ledger_split import HEAD_SCHEMA, fixed_events, write_events


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path("tests/fixtures")
PROGRESS = Path("docs/PROGRESS.md")


class LedgerE2ETest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp")
        for directory in ("prd", "drawings", "docs", "ledger"):
            shutil.copytree(ROOT / directory, self.root / directory, ignore=ignore)
        for name in ("replay", "tampered"):
            # 复制夹具的其它输入；账本由固定事件重建，不继承可变的切段状态。
            shutil.copytree(
                ROOT / FIXTURES / name, self.root / FIXTURES / name,
                ignore=shutil.ignore_patterns("ledger", ".lock", "*.tmp"),
            )
        self.replay = self.root / FIXTURES / "replay"
        self.tampered = self.root / FIXTURES / "tampered"
        # plan 与前三条命令读取同一条链，证明空 current 后仍能消费归档事件。
        for directory in ("prd", "drawings", "docs"):
            shutil.copytree(self.root / directory, self.replay / directory, ignore=ignore)

    def seed(self, root: Path, events: list[dict], *, empty_current: bool) -> None:
        directory = root / "ledger"
        split = len(events) if empty_current else len(events) - 1
        write_events(directory / "archive/segment-000001.jsonl", events[:split])
        write_events(directory / "current.jsonl", events[split:])
        head = {
            "schema": HEAD_SCHEMA,
            "segment": "archive/segment-000001.jsonl" if empty_current else "current.jsonl",
            "first_seq": 1, "last_seq": events[-1]["seq"], "last_hash": events[-1]["hash"],
        }
        (directory / "HEAD.json").write_text(
            json.dumps(head) + "\n", encoding="utf-8", newline="\n",
        )

    def event_snapshot(self) -> dict[str, list[dict]]:
        # 直接只读 JSONL，包含所有归档段，不让消费者的缓存重建影响观察结果。
        snapshot = {}
        for name, root in (("repository", self.root), ("replay", self.replay),
                           ("tampered", self.tampered)):
            directory = root / "ledger"
            paths = sorted((directory / "archive").glob("*.jsonl"))
            paths.append(directory / "current.jsonl")
            snapshot[name] = [
                json.loads(line)
                for path in paths
                for line in path.read_text(encoding="utf-8").splitlines()
            ]
        return snapshot

    def assert_preserved(self, before: dict[str, list[dict]]) -> dict[str, list[dict]]:
        after = self.event_snapshot()
        for name, events in before.items():
            with self.subTest(ledger=name):
                self.assertGreaterEqual(len(after[name]), len(events), "事件数不得减少")
                self.assertEqual(after[name][:len(events)], events, "既有事件不得改写或丢失")
                self.assertEqual(
                    sum(event["type"] == "system.recovered" for event in after[name]),
                    sum(event["type"] == "system.recovered" for event in events),
                    "健康链不得新增 system.recovered",
                )
        return after

    def cli(self, module: str, *arguments: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [sys.executable, "-m", module, *arguments],
            cwd=ROOT,
            env=dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8"),
            capture_output=True, text=True, encoding="utf-8", timeout=60, check=False,
        )
        self.assertNotIn("Traceback", result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def assert_success(self, result: subprocess.CompletedProcess[str], stdout: str = "") -> None:
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "", "成功路径不应输出拒绝码")
        self.assertEqual(result.stdout.splitlines(), [stdout] if stdout else [])

    def exercise_chain(self, *, empty_current: bool) -> None:
        records = fixed_events()
        self.seed(self.replay, records, empty_current=empty_current)
        tampered = fixed_events()
        tampered[1]["payload"]["title"] = "篡改归档事件但保留原哈希"
        self.seed(self.tampered, tampered, empty_current=False)
        before = self.event_snapshot()
        self.assertEqual(before["replay"], records)
        self.assertEqual(sum(event["type"] == "system.recovered" for event in records), 0)
        repository_ledger = {
            path.relative_to(self.root / "ledger"): path.read_bytes()
            for path in (self.root / "ledger").rglob("*") if path.is_file()
        }

        # 固定夹具与仓库进度不同，只在临时根中预生成，再按合同顺序执行四条命令。
        self.assert_success(
            self.cli("codist.plan", "--write", "--root", str(self.replay)),
            f"已写入 {PROGRESS}",
        )
        before = self.assert_preserved(before)
        progress = (self.replay / PROGRESS).read_bytes()
        current = self.replay / "ledger/current.jsonl"
        current_bytes = current.read_bytes()
        archive = self.replay / "ledger/archive"
        original_archives = {path.name: path.read_bytes() for path in archive.glob("*.jsonl")}
        expected_archives = dict(original_archives)
        if not empty_current:
            expected_archives["segment-000003.jsonl"] = current_bytes
        commands = (
            ("codist.ledger", ("rotate", "--force"), ""),
            ("codist.ledger", ("verify", "--full"), ""),
            ("codist.ledger", ("recover",), ""),
            ("codist.plan", ("--check",), f"{PROGRESS} 与派生结果一致"),
        )
        for module, arguments, stdout in commands:
            with self.subTest(command=(module, *arguments), empty_current=empty_current):
                self.assert_success(self.cli(module, *arguments, "--root", str(self.replay)), stdout)
                before = self.assert_preserved(before)
                self.assertEqual(current.read_bytes(), b"")
                archives = {path.name: path.read_bytes() for path in archive.glob("*.jsonl")}
                self.assertEqual(archives, expected_archives, "空段幂等；非空段必须真实归档")
                self.assertEqual((self.replay / PROGRESS).read_bytes(), progress)

        tampered_files = {
            path.relative_to(self.tampered): path.read_bytes()
            for path in self.tampered.rglob("*") if path.is_file()
        }
        refused = self.cli("codist.ledger", "verify", "--full", "--root", str(self.tampered))
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertEqual(refused.stdout, "")
        lines = refused.stderr.splitlines()
        self.assertTrue(lines, "拒绝必须带码")
        self.assertTrue(lines[0].startswith("E_SEGMENT_TAMPERED: "), lines[0])
        self.assertIn("archive/segment-000001.jsonl", lines[0])
        self.assertIn("seq=2", lines[0])
        self.assert_preserved(before)
        self.assertEqual(
            {path.relative_to(self.tampered): path.read_bytes()
             for path in self.tampered.rglob("*") if path.is_file()},
            tampered_files, "篡改拒绝不得写盘",
        )
        self.assertEqual(
            {path.relative_to(self.root / "ledger"): path.read_bytes()
             for path in (self.root / "ledger").rglob("*") if path.is_file()},
            repository_ledger, "仓库账本副本也不得被命令误写",
        )

    def test_nonempty_current_rotates_without_losing_events(self) -> None:
        self.exercise_chain(empty_current=False)

    def test_empty_current_is_idempotent_without_extra_recovery(self) -> None:
        self.exercise_chain(empty_current=True)


if __name__ == "__main__":
    unittest.main()
