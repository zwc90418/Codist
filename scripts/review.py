"""固定评审入口：提示词从文件读、显式关闭 stdin、输出落文件、限时杀进程树、失败重试。

用法：
    python scripts/review.py --prompt-file dispatch/X/review-task-r1.md --out dispatch/X/review/codex-r1.md
    python scripts/review.py --prompt-file P.md --out O.md --model gpt-6.2-sol --timeout 300 --retries 2

退出码：0 = 评审已落盘；2 = 全部尝试失败（挂起 / 非零退出 / 空输出）。

为什么需要它（2026-11-22 观测）：`codex exec` 会把整段过程打到 stdout，实测一次 27KB 提示词的评审
产出约 316KB 流式输出。若父进程把 stdout 收进管道却不及时排空，codex 会阻塞在 write 上——
外部表现为「进程活着、CPU 空闲、一条 socket 都没有、-o 文件 0 字节」，看起来像模型或中继挂了，
其实是被输出管道堵住。本入口把 stdout 重定向到文件、显式关闭 stdin，避免这两种假死；
超时后杀整棵进程树（codex 是 cmd /c 的孙进程，只杀父进程会留孤儿继续占着输出文件）。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_CODEX = "codex"
DEFAULT_MODEL = "gpt-6.2-astra"
STABLE_SECONDS = 20.0


def _codex_argv0() -> list[str]:
    """解析 codex 入口；npm 装的是 .cmd 垫片，Python 不能直接 CreateProcess，要过 cmd /c。"""
    exe = os.environ.get("CODIST_CODEX") or shutil.which(DEFAULT_CODEX) or DEFAULT_CODEX
    return ["cmd", "/c", exe] if exe.lower().endswith((".cmd", ".bat")) else [exe]


def _kill_tree(proc: subprocess.Popen) -> None:
    """codex 是 cmd /c 的孙进程，只杀父进程会留下孤儿继续占着输出文件。"""
    try:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, check=False)
    except OSError:
        pass
    try:
        proc.kill()
    except OSError:
        pass


def _attempt(prompt: str, out: Path, log: Path, model: str, effort: str, repo: str, timeout: float) -> tuple[int, str]:
    out.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "wb") as logf:
        proc = subprocess.Popen(
            [
                *_codex_argv0(), "exec", "--skip-git-repo-check",
                "-m", model, "-c", f'model_reasoning_effort="{effort}"',
                "-s", "read-only", "-C", repo, "-o", str(out), "-",
            ],
            stdin=subprocess.PIPE, stdout=logf, stderr=subprocess.STDOUT,
        )
        try:
            proc.stdin.write(prompt.encode("utf-8"))
            proc.stdin.close()  # 显式 EOF：缺这一步 codex 会一直等提示词，不发请求
        except (BrokenPipeError, OSError):
            pass
        deadline = time.monotonic() + timeout
        last_size, last_change = 0, time.monotonic()
        while True:
            code = proc.poll()
            if code is not None:
                break
            size_now = out.stat().st_size if out.exists() else 0
            if size_now > 0 and size_now != last_size:
                last_size, last_change = size_now, time.monotonic()
            elif size_now > 0 and time.monotonic() - last_change > STABLE_SECONDS:
                _kill_tree(proc)  # 评审已落盘但进程不肯退出：按成功收尾
                proc.wait()
                return 0, f"ok out_bytes={size_now} (proc drained late)"
            if time.monotonic() > deadline:
                _kill_tree(proc)
                proc.wait()
                return 124, f"timeout {int(timeout)}s"
            time.sleep(1.0)
    size = out.stat().st_size if out.exists() else 0
    if code != 0:
        return code, f"exit={code} out_bytes={size}"
    if size == 0:
        return 1, "exit=0 but empty review"
    return 0, f"ok out_bytes={size}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--effort", default="high")
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--retries", type=int, default=2, help="总尝试次数；末次可换 --fallback-model")
    ap.add_argument("--fallback-model", default="")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args(argv)

    prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    out = Path(args.out)
    if out.exists() and out.stat().st_size > 0:
        out.unlink()  # 每次从零开始，避免把旧评审当成新结果
    total = max(1, args.retries)
    for i in range(1, total + 1):
        model = args.model if (i < total or not args.fallback_model) else args.fallback_model
        log = out.with_suffix(f".attempt{i}.log")
        started = time.monotonic()
        code, note = _attempt(prompt, out, log, model, args.effort, args.repo, args.timeout)
        elapsed = int(time.monotonic() - started)
        print(f"[review] attempt {i}/{total} model={model} {note} elapsed={elapsed}s log={log}")
        if code == 0:
            return 0
    print(f"[review] FAILED after {total} attempt(s); see {out.parent}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
