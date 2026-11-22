"""督导本地 worker 运行器（M8 夜间值守临时工具，不进 src/）。

与 scripts/review.py 同一套防假死配方：提示词从文件读、stdin 写毕即关、stdout/stderr
流式落盘（不接管道）、超时杀整棵进程树、`-o` 落最后消息。差别只有三点：
  1. sandbox 可选（worker 需要写权限，缺省 danger-full-access）；
  2. 缺省模型 gpt-6.2-sol（worker），effort=high；
  3. 结束时原子写一份极小回执 `<out>.done.json`，供督导用 mtime/size 廉价轮询。

用法：
    python dispatch/M8/tools/run_worker.py --prompt-file <p.md> --out <run/report.md>

退出码：0 = 已落盘；2 = 失败（挂起/非零退出/空输出）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_MODEL = "gpt-6.2-sol"
DEFAULT_CODEX = "codex"
STABLE_SECONDS = 30.0


def _argv0() -> list[str]:
    exe = os.environ.get("CODIST_CODEX") or shutil.which(DEFAULT_CODEX) or DEFAULT_CODEX
    return ["cmd", "/c", exe] if exe.lower().endswith((".cmd", ".bat")) else [exe]


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            capture_output=True, check=False,
        )
    except OSError:
        pass
    try:
        proc.kill()
    except OSError:
        pass


def _write_done(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
                   encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _attempt(prompt: str, out: Path, log: Path, args) -> tuple[int, str]:
    out.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    with open(log, "wb") as logf:
        proc = subprocess.Popen(
            [
                *_argv0(), "exec", "--skip-git-repo-check",
                "-m", args.model, "-c", f'model_reasoning_effort="{args.effort}"',
                "-s", args.sandbox, "-C", args.repo, "-o", str(out), "-",
            ],
            stdin=subprocess.PIPE, stdout=logf, stderr=subprocess.STDOUT,
        )
        try:
            proc.stdin.write(prompt.encode("utf-8"))
            proc.stdin.close()
        except (BrokenPipeError, OSError):
            pass
        deadline = time.monotonic() + args.timeout
        last_size, last_change = 0, time.monotonic()
        while True:
            code = proc.poll()
            if code is not None:
                break
            size_now = out.stat().st_size if out.exists() else 0
            if size_now > 0 and size_now != last_size:
                last_size, last_change = size_now, time.monotonic()
            elif size_now > 0 and time.monotonic() - last_change > STABLE_SECONDS:
                _kill_tree(proc)
                proc.wait()
                return 0, f"ok out_bytes={size_now} (proc drained late)"
            if time.monotonic() > deadline:
                _kill_tree(proc)
                proc.wait()
                return 124, f"timeout {int(args.timeout)}s"
            time.sleep(1.0)
    size = out.stat().st_size if out.exists() else 0
    if code != 0:
        return code, f"exit={code} out_bytes={size}"
    if size == 0:
        return 1, "exit=0 but empty report"
    return 0, f"ok out_bytes={size}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True, help="worker 回执落盘路径")
    ap.add_argument("--log", default="", help="流式日志，缺省 <out>.log")
    ap.add_argument("--done", default="", help="完成回执，缺省 <out>.done.json")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--effort", default="high")
    ap.add_argument("--sandbox", default="danger-full-access")
    ap.add_argument("--timeout", type=float, default=7200.0)
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[3]))
    args = ap.parse_args(argv)

    out = Path(args.out)
    log = Path(args.log) if args.log else out.with_suffix(out.suffix + ".log")
    done = Path(args.done) if args.done else out.with_suffix(out.suffix + ".done.json")
    prompt_bytes = Path(args.prompt_file).read_bytes()
    prompt = prompt_bytes.decode("utf-8")
    started = time.monotonic()
    code, note = _attempt(prompt, out, log, args)
    elapsed = int(time.monotonic() - started)
    payload = {
        "schema": "codist/worker-run@1",
        "exit": code,
        "note": note,
        "elapsed_s": elapsed,
        "model": args.model,
        "effort": args.effort,
        "sandbox": args.sandbox,
        "prompt_file": str(Path(args.prompt_file).as_posix()),
        "prompt_sha256": hashlib.sha256(prompt_bytes).hexdigest(),
        "report": str(out.as_posix()),
        "log": str(log.as_posix()),
        "out_bytes": out.stat().st_size if out.exists() else 0,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    _write_done(done, payload)
    print(f"[worker] {note} elapsed={elapsed}s model={args.model} done={done}")
    return 0 if code == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
