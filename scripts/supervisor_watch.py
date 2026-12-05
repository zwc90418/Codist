"""启动常驻督导并等唤醒：一条命令，进程退出 = 收到唤醒。

为什么有这个入口：`codist.supervisor run` 在推出唤醒包后会自行 `request_stop()` 退出。
如果督导进程是被「独立进程」起的（`Start-Process`、`.NET Process.Start`、`start /b` 等），
宿主根本不知道它什么时候停，agent 也就永远等不到「后台任务已结束」这条唤醒通知
（2026-11-26 实测：49 分钟无人值守，worker 跑完 `propose_pending`，agent 两手空空）。

正确用法——**挂成受管后台任务**（宿主在进程退出时会通知 agent）：

    py -X utf8 scripts/supervisor_watch.py            # 默认 3600s
    py -X utf8 scripts/supervisor_watch.py --timeout-s 7200

退出码：
    0 = 有唤醒包（stdout 打印该包 JSON，供 agent 直接判 trigger）
    1 = 等待超时（无唤醒包）
    2 = 督导进程异常退出且盘上没有**新**唤醒包（stderr 给退出码，stdout 打印尾部日志路径）

上一轮遗留的 `run/supervisor/wake_packet.json` 不算唤醒：启动时先记下它，只有内容变化才认。
（2026-11-27 实测：没清遗留包时，新起的督导 25 秒内被误判为「已唤醒」并杀掉，R7 根本没派工。）

本脚本不写账本、不写图纸、不派工；它只做「起督导 + 等唤醒」两件事。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codist import supervisor_wake  # noqa: E402

WAKE_PATH = ROOT / "run/supervisor/wake_packet.json"


def _read_packet() -> dict | None:
    try:
        raw = WAKE_PATH.read_bytes()
    except OSError:
        return None
    if not raw.strip():
        return None
    try:
        packet = json.loads(raw)
    except ValueError:
        return None
    return packet if isinstance(packet, dict) and packet.get("schema") == "codist/supervisor-wake@1" else None


def _stop(child: subprocess.Popen[bytes], grace_s: float = 15.0) -> None:
    if child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=grace_s)
    except subprocess.TimeoutExpired:
        child.kill()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--timeout-s", type=float, default=3600.0)
    parser.add_argument("--json", action="store_true", help="只打印唤醒包 JSON（默认行为，保留兼容）")
    args = parser.parse_args(argv)

    env = dict(os.environ)
    env.setdefault("PYTHONPATH", str(ROOT / "src"))
    env["CODIST_LIVE_PROBE"] = "1"  # 督导派工选组走真探针（M9-CHANNEL-ROBUST）；只加这一个键
    stale = _read_packet()  # 上一轮遗留的包不算唤醒：先记下来，只有内容变化才是新包
    log_dir = ROOT / "run/supervisor"
    log_dir.mkdir(parents=True, exist_ok=True)
    with open(log_dir / "last-run.out", "ab") as out, open(log_dir / "last-run.err", "ab") as err:
        child = subprocess.Popen(
            [sys.executable, "-X", "utf8", "-m", "codist.supervisor", "run", "--json"],
            cwd=str(ROOT),
            env=env,
            stdout=out,
            stderr=err,
        )
        print(f"supervisor pid={child.pid}", file=sys.stderr, flush=True)
        return _watch(child, stale, args.timeout_s)


def _watch(child: subprocess.Popen[bytes], stale: dict | None, timeout_s: float) -> int:
    deadline = time.monotonic() + max(1.0, timeout_s)
    while True:
        packet = _read_packet()
        if packet is not None and packet != stale:
            _stop(child)
            print(json.dumps(packet, ensure_ascii=False, sort_keys=True))
            return 0
        code = child.poll()
        if code is not None:
            packet = _read_packet()
            if packet is not None and packet != stale:
                print(json.dumps(packet, ensure_ascii=False, sort_keys=True))
                return 0
            print(f"supervisor exited rc={code}; no new wake packet; tail of run/supervisor/last-run.err follows",
                  file=sys.stderr)
            with suppress(OSError):
                tail = (ROOT / "run/supervisor/last-run.err").read_text(encoding="utf-8", errors="replace")[-1200:]
                print(tail, file=sys.stderr)
            return 2
        if time.monotonic() >= deadline:
            _stop(child)
            print("timeout: no wake packet", file=sys.stderr)
            return 1
        time.sleep(0.5)


if __name__ == "__main__":
    raise SystemExit(main())
