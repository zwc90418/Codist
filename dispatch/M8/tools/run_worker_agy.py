"""agy 通道的派工器（与 ``run_worker.py`` 同样的用法，默认模型 gemini-4-neon-high）。

为什么不复用 ``run_worker.py``：它是 ``codex exec`` 专用的（``--output-last-message`` 等）。
为什么不复用 ``codist.channel_adapter`` 的 agy 配方：那条配方在 agy 1.5.14 上是坏的——
它把 ``--print`` 当成无值开关，实际 agy 要求 ``--print=<提示词>``，于是提示词被当成多余参数丢掉
（已记为 ``M8-AGY-ADAPTER-ARGV`` 债）。这里按 agy 的真实接口直接调。

用法：
    py -X utf8 dispatch/M8/tools/run_worker_agy.py --prompt-file <p.md> --out <report.md> \
        --model gemini-4-neon-high --effort high --timeout 7200 [--mode accept-edits|plan]

退出码：0 = 已落盘；2 = 失败（超时/非零退出/空输出）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_MODEL = "gemini-4-neon-high"
DEFAULT_AGY = "agy"


def _write_done(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    tmp.replace(path)


def _argv(args, prompt: str) -> list[str]:
    argv = [
        args.agy, "--output-format", "text",
        "--model", args.model, "--effort", args.effort,
        "--mode", args.mode,
        "--print-timeout", f"{int(args.timeout)}s",
    ]
    # headless print 模式下没有它，需要 command 权限的工具会被自动拒绝（且 agy 仍退出 0）
    if not args.no_permission_bypass:
        argv.append("--dangerously-skip-permissions")
    argv.append(f"--print={prompt}")
    return argv


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="run_worker_agy")
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True, help="回执落盘路径")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--effort", default="high", choices=("low", "medium", "high", "xhigh", "max"))
    ap.add_argument("--mode", default="accept-edits", choices=("accept-edits", "auto", "plan"))
    ap.add_argument("--agy", default=DEFAULT_AGY)
    ap.add_argument("--cwd", default=".")
    ap.add_argument("--no-permission-bypass", action="store_true",
                    help="不传 --dangerously-skip-permissions（只读自查用）")
    ap.add_argument("--timeout", type=float, default=7200.0)
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    log = out.with_suffix(out.suffix + ".log")
    done = out.with_suffix(out.suffix + ".done.json")
    for path in (out, done):
        path.unlink(missing_ok=True)

    prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    prompt_sha = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    started = time.monotonic()
    with open(log, "wb") as logf:
        proc = subprocess.Popen(_argv(args, prompt), cwd=args.cwd,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            captured, _ = proc.communicate(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            captured, _ = proc.communicate()
            code, note = 124, f"timeout {int(args.timeout)}s"
        else:
            code = proc.returncode
            note = f"exit={code}"
        logf.write(captured or b"")
    text = (captured or b"").decode("utf-8", "replace")
    denied = re.search(r"no output produced.*auto-denied|required the \"command\" permission", text)
    if denied and code == 0:
        code, note = 2, "tool permission auto-denied (agy exited 0 without doing the work)"
    elif code == 0 and text.strip():
        out.write_text(text, encoding="utf-8", newline="\n")
        code, note = 0, f"ok out_bytes={len(text.encode('utf-8'))}"
    elif code == 0:
        code, note = 2, "empty output"
    elapsed = int(time.monotonic() - started)
    _write_done(done, {
        "schema": "codist/worker-run@1",
        "exit": code,
        "note": note,
        "channel": "agy",
        "model": args.model,
        "effort": args.effort,
        "mode": args.mode,
        "elapsed_s": elapsed,
        "prompt_file": Path(args.prompt_file).as_posix(),
        "prompt_sha256": prompt_sha,
        "report": out.as_posix(),
        "log": log.as_posix(),
        "out_bytes": out.stat().st_size if out.exists() else 0,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    print(f"[agy] {note} elapsed={elapsed}s model={args.model} done={done.as_posix()}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
