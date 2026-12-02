"""X-09 的真实持锁收据（rev24）：一个子进程真持锁，写入口必须退 4，``ledger rotate`` 退 2。

跟 ``test_ledger_busy`` 的区别：那边用 mock 造 ``LedgerBusy``，只能证明"接住了这个异常"；
这里用另一个进程真的锁住 ``ledger/.lock``，证明"锁真的会传播到写入口"。

实测口径（2026-10-25，真持锁）：
- ``drawing check`` / ``plan --check`` / ``plan --write`` / ``milestones confirm`` → **4**，首行 ``E_LEDGER_BUSY``；
- ``ledger rotate --force`` → **2**，同样点名 ``E_LEDGER_BUSY``；
- ``prd check``（已注册版的重复校验）与 ``ledger verify`` 是只读面 → **0**，它们不抢锁。
  这是实测事实，rev24 的 X-09 按它改写，不再声称"四个入口全 4"。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}

HOLDER = r"""
import os, sys, time
from pathlib import Path

root = Path(sys.argv[1])
flag = Path(sys.argv[2])
lock = root / "ledger" / ".lock"
lock.parent.mkdir(parents=True, exist_ok=True)
fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)
if os.fstat(fd).st_size == 0:
    os.write(fd, b"\0")
os.lseek(fd, 0, os.SEEK_SET)
if os.name == "nt":
    import msvcrt
    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
else:
    import fcntl
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
flag.write_text("locked", encoding="utf-8")
time.sleep(120)
"""


class RealLockTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        for name in ("prd", "docs", "drawings", "arch"):
            shutil.copytree(ROOT / name, self.root / name)
        (self.root / "ledger").mkdir()
        shutil.copy(ROOT / "ledger" / "current.jsonl", self.root / "ledger" / "current.jsonl")
        self.flag = Path(self.tmp.name) / "locked.flag"
        self.holder: subprocess.Popen[bytes] | None = None

    def start_holder(self) -> None:
        self.holder = subprocess.Popen(
            [sys.executable, "-c", HOLDER, str(self.root), str(self.flag)],
            cwd=str(self.root), env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 20
        while time.time() < deadline:
            if self.flag.exists():
                return
            if self.holder.poll() is not None:
                self.fail("持锁子进程提前退出")
            time.sleep(0.05)
        self.fail("20 秒内没拿到锁")

    def stop_holder(self) -> None:
        if self.holder is not None:
            self.holder.kill()
            self.holder.wait(timeout=10)
            self.holder = None

    def tearDown(self) -> None:
        self.stop_holder()

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        done = subprocess.run(
            [sys.executable, "-m", *args, "--root", str(self.root)],
            cwd=str(self.root), env=ENV, capture_output=True, text=True,
            encoding="utf-8", timeout=180)
        return done.returncode, done.stdout or "", done.stderr or ""

    def test_write_entries_exit_4_under_real_lock(self) -> None:
        self.start_holder()
        cases = {
            "drawing": ("codist.drawing", "register", "drawings/DRW-0001.md"),
            "plan-check": ("codist.plan", "--check"),
            "plan-write": ("codist.plan", "--write"),
            "milestones-confirm": ("codist.milestones", "confirm", "docs/MILESTONES.draft.md"),
        }
        for name, args in cases.items():
            with self.subTest(entry=name):
                code, _out, err = self.run_cli(*args)
                self.assertEqual(code, 4, f"{name}: {err[:200]}")
                self.assertTrue(err.splitlines() and err.splitlines()[0].startswith("E_LEDGER_BUSY"),
                                f"{name} 的 stderr 首行不是 E_LEDGER_BUSY：{err[:200]}")

    def test_read_only_entries_do_not_take_the_lock(self) -> None:
        """只读面不吃锁：``prd check`` 在真实持锁下仍必须 exit 0。

        AC-141 的契约债由 R1 棘轮基线降级为 warn（E_PRD_CONTRACT_DEBT），
        **不能**因此退 4 或报 ``E_LEDGER_BUSY``；``ledger verify --full`` 仍必须 0。
        """
        self.start_holder()
        code, out, err = self.run_cli("codist.prd", "check", "prd/PRD-0001.md")
        self.assertEqual(code, 0, err[:200])
        self.assertIn("E_PRD_CONTRACT_DEBT", out)
        self.assertNotIn("E_AC_UNVERIFIABLE", out)
        self.assertNotIn("E_LEDGER_BUSY", err)
        code, _out, err = self.run_cli("codist.ledger", "verify", "--full")
        self.assertEqual(code, 0, err[:200])
        self.assertNotIn("E_LEDGER_BUSY", err)

    def test_ledger_rotate_exits_2_with_the_code(self) -> None:
        self.start_holder()
        code, _out, err = self.run_cli("codist.ledger", "rotate", "--force")
        self.assertEqual(code, 2, err[:200])
        self.assertTrue(err.splitlines() and err.splitlines()[0].startswith("E_LEDGER_BUSY"), err[:200])

    def test_drawing_check_reads_without_writing_under_real_lock(self) -> None:
        self.start_holder()
        ledger = self.root / "ledger"
        def snapshot():
            return {path.relative_to(ledger): path.read_bytes() for path in ledger.rglob("*")
                    if path.is_file() and path.name != ".lock"}

        before = snapshot()
        args = ("codist.drawing", "check", "drawings/DRW-0001.md")
        locked = self.run_cli(*args)
        self.assertIn(locked[0], (0, 2), locked)
        self.assertNotIn("E_LEDGER_BUSY", locked[2])
        self.assertNotIn("E_SEGMENT_TAMPERED", locked[2])
        self.assertEqual(snapshot(), before)
        self.stop_holder()
        self.assertEqual(locked, self.run_cli(*args))
        self.assertEqual(snapshot(), before)

    def test_rotate_succeeds_after_release(self) -> None:
        self.start_holder()
        self.assertEqual(self.run_cli("codist.ledger", "rotate", "--force")[0], 2)
        self.stop_holder()
        code, _out, err = self.run_cli("codist.ledger", "rotate", "--force")
        self.assertEqual(code, 0, err[:300])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
