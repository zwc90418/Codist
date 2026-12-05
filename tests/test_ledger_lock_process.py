"""跨进程写锁：真起两个进程，不靠 mock。

收据面（REQ-169 的并发一致性）：

1. 子进程持有 ``Ledger(root).locked()`` 时，父进程 ``append`` 必须得到
   ``E_LEDGER_BUSY``，且账本字节没被写坏（``verify`` 仍等于原条数）；
2. 子进程正常退出后，父进程 ``append`` 成功、``verify`` 递增；
3. 子进程被 ``terminate()`` 杀死后，OS 释放锁，父进程能继续写 —— 不残留死锁。

子进程用 ``sys.executable -c`` 起真进程；父进程等 ``locked`` 行有 10s 上限，
子进程收尾也有 10s 上限，任何一步超时都失败而不是挂死 CI。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from codist.ledger_core import LedgerBusy
from codist.ledger_store import Ledger

from tests.support import ROOT

#: 子进程脚本：拿到写锁后打印 ``locked``，再睡指定秒数（不读 stdin、不依赖 cwd）。
CHILD = """
import sys
import time

from codist.ledger_store import Ledger

ledger = Ledger(sys.argv[1])
with ledger.locked():
    print("locked", flush=True)
    time.sleep(float(sys.argv[2]))
"""

WAIT_SECONDS = 10.0
LIVE_SECONDS = 30.0


def _loop_payload() -> dict:
    """一条合法 ``loop.started``；锁测试只关心事件条数，不关心内容。"""
    return {"degraded": False}


class LedgerLockProcessTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        Ledger(self.root).append(
            "loop.started",
            {"role": "supervisor", "id": "sup"},
            {"kind": "system", "id": "loop"},
            _loop_payload(),
        )
        self.procs: list[subprocess.Popen[str]] = []
        self.addCleanup(self._kill_all)

    # ---------------------------------------------------------------- 辅助

    def _env(self) -> dict[str, str]:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        # 不继承外部 PYTHONPATH：测试进程与子进程都从仓库 src 导入同一份代码。
        env["PYTHONPATH"] = str(ROOT / "src")
        return env

    def _kill_all(self) -> None:
        for proc in self.procs:
            if proc.poll() is None:
                proc.kill()
            try:
                proc.wait(timeout=WAIT_SECONDS)
            except subprocess.TimeoutExpired:
                pass
            for stream in (proc.stdout, proc.stderr):
                if stream is not None:
                    stream.close()

    def _start_holder(self, seconds: float) -> subprocess.Popen[str]:
        proc = subprocess.Popen(
            [sys.executable, "-c", CHILD, str(self.root), str(seconds)],
            cwd=ROOT,
            env=self._env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self.procs.append(proc)
        self._wait_locked(proc)
        return proc

    def _wait_locked(self, proc: subprocess.Popen[str]) -> None:
        """等子进程打印 ``locked``；10s 不出现就杀进程并失败（不许挂死）。"""
        box: dict[str, str] = {}

        def read() -> None:
            assert proc.stdout is not None
            box["line"] = proc.stdout.readline()

        thread = threading.Thread(target=read, daemon=True)
        thread.start()
        thread.join(WAIT_SECONDS)
        if thread.is_alive():
            proc.kill()
            self.fail(f"子进程 {WAIT_SECONDS:.0f}s 内没有打印 locked")
        line = box.get("line", "")
        if line.strip() != "locked":
            stderr = proc.stderr.read() if proc.stderr is not None else ""
            self.fail(f"子进程没有确认持锁：stdout={line!r} stderr={stderr!r}")

    def _wait_exit(self, proc: subprocess.Popen[str]) -> int:
        try:
            return proc.wait(timeout=WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            proc.kill()
            self.fail(f"子进程 {WAIT_SECONDS:.0f}s 内没有退出")

    def _append(self) -> dict:
        return Ledger(self.root).append(
            "loop.started",
            {"role": "supervisor", "id": "sup"},
            {"kind": "system", "id": "loop"},
            _loop_payload(),
        )

    def _verify_full_cli(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "codist.ledger", "verify", "--full",
             "--root", str(self.root)],
            cwd=ROOT,
            env=self._env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=WAIT_SECONDS,
            check=False,
        )

    # ---------------------------------------------------------------- 收据

    def test_busy_while_other_process_holds_the_lock(self) -> None:
        proc = self._start_holder(2.0)
        with self.assertRaises(LedgerBusy) as caught:
            self._append()
        self.assertEqual(caught.exception.code, "E_LEDGER_BUSY")
        # 被拒的写不得留下半条事件：原账本仍是 1 条、链仍可校验。
        self.assertEqual(Ledger(self.root).verify(), 1)

        self.assertEqual(self._wait_exit(proc), 0)
        self.assertEqual(self._append()["seq"], 2)
        self.assertEqual(Ledger(self.root).verify(), 2)
        verified = self._verify_full_cli()
        self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)

    def test_killed_holder_releases_the_os_lock(self) -> None:
        proc = self._start_holder(LIVE_SECONDS)
        with self.assertRaises(LedgerBusy):
            self._append()

        proc.terminate()
        self._wait_exit(proc)

        # TerminateProcess 后文件锁由 OS 释放；给调度器一点时间，但上限 5s。
        deadline = time.monotonic() + 5.0
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                event = self._append()
                break
            except LedgerBusy as exc:  # pragma: no cover - 只在释放延迟时重试
                last_error = exc
                time.sleep(0.05)
        else:  # pragma: no cover - 正常平台不会走到
            self.fail(f"子进程被杀后锁没有释放：{last_error}")

        self.assertEqual(event["seq"], 2, "死锁残留会挡掉重启后的第一次写")
        self.assertEqual(Ledger(self.root).verify(), 2)
        verified = self._verify_full_cli()
        self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)


if __name__ == "__main__":
    unittest.main()
