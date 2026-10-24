"""D-18 的收据：.gitignore 的锁文件规则只剩覆盖者，且跑一次 rotate 不弄脏树。

判据是两条可复跑的事实：
1. ``git check-ignore`` 对根账本与夹具账本的锁文件都命中同一行（``**/ledger/*.lock``）；
2. 在临时副本里跑一次 ``rotate --force``，`.lock` 不会变成未跟踪文件。

第 2 条在临时副本里做——它要真的写盘，不能在真仓库上跑。
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORE = ROOT / ".gitignore"


def check_ignore(path: Path, cwd: Path | None = None) -> tuple[int, str]:
    done = subprocess.run(["git", "check-ignore", "-v", "--no-index", path.as_posix()],
                          cwd=cwd or ROOT, capture_output=True, text=True)
    return done.returncode, done.stdout.strip()


class GitignoreLockRuleTest(unittest.TestCase):
    def test_only_one_lock_rule_remains(self) -> None:
        lines = [line.strip() for line in IGNORE.read_text(encoding="utf-8").splitlines()
                 if "*.lock" in line]
        self.assertEqual(lines, ["**/ledger/*.lock"])

    def test_covering_rule_matches_both_ledgers(self) -> None:
        for relative in ("ledger/.lock", "tests/fixtures/replay/ledger/.lock"):
            with self.subTest(relative=relative):
                code, output = check_ignore(ROOT / relative)
                self.assertEqual(code, 0, output)
                self.assertIn("**/ledger/*.lock", output)

    def test_rotate_leaves_no_untracked_lock(self) -> None:
        """临时副本里造一个真锁文件，确认它被忽略；不在真仓库上跑 rotate。"""
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "repo"
            copy.mkdir()
            shutil.copy(IGNORE, copy / ".gitignore")
            (copy / "ledger").mkdir()
            (copy / "ledger" / ".lock").write_text("1", encoding="utf-8")
            (copy / "tests/fixtures/replay/ledger").mkdir(parents=True)
            (copy / "tests/fixtures/replay/ledger" / ".lock").write_text("1", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=copy, check=True)
            for relative in ("ledger/.lock", "tests/fixtures/replay/ledger/.lock"):
                with self.subTest(relative=relative):
                    code, output = check_ignore(Path(relative), cwd=copy)
                    self.assertEqual(code, 0, output)
            # 对照：去掉覆盖者之后，夹具锁文件不再被忽略——证明这条规则不是装饰。
            (copy / ".gitignore").write_text("ledger/*.lock\n", encoding="utf-8")
            self.assertEqual(check_ignore(Path("ledger/.lock"), cwd=copy)[0], 0)
            code, _ = check_ignore(Path("tests/fixtures/replay/ledger/.lock"), cwd=copy)
            self.assertNotEqual(code, 0, "撤掉覆盖者后夹具锁文件应当不再被忽略")

    def test_real_rotate_archives_a_segment_and_keeps_lock_ignored(self) -> None:
        """真跑一次 rotate：退出 0、归档段出现、``ledger/.lock`` 仍被忽略。"""
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "repo"
            (copy / "ledger").mkdir(parents=True)
            shutil.copy(IGNORE, copy / ".gitignore")
            shutil.copy(ROOT / "ledger" / "current.jsonl", copy / "ledger" / "current.jsonl")
            subprocess.run(["git", "init", "-q"], cwd=copy, check=True)
            env = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
            before = sum(1 for line in (copy / "ledger/current.jsonl").read_text(encoding="utf-8").splitlines()
                         if line.strip())
            done = subprocess.run(
                [sys.executable, "-m", "codist.ledger", "rotate", "--force", "--root", str(copy)],
                cwd=copy, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            archive = sorted((copy / "ledger" / "archive").glob("segment-*.jsonl"))
            self.assertTrue(archive, "rotate 必须留下归档段")
            archived = sum(1 for line in archive[-1].read_text(encoding="utf-8").splitlines() if line.strip())
            self.assertEqual(archived, before, "归档段必须覆盖原来的全部事件")
            code, _ = check_ignore(Path("ledger/.lock"), cwd=copy)
            self.assertEqual(code, 0, "rotate 之后锁文件仍必须被忽略")
            status = subprocess.run(["git", "status", "--porcelain"], cwd=copy,
                                    capture_output=True, text=True)
            self.assertNotIn(".lock", status.stdout, "锁文件不得以未跟踪身份出现在 status 里")


if __name__ == "__main__":
    unittest.main()
