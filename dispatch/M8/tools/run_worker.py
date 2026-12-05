"""督导本地 worker 运行器（M8 夜间值守临时工具，不进 src/）。

与 scripts/review.py 同一套防假死配方：提示词从文件读、stdin 写毕即关、stdout/stderr
流式落盘（不接管道）、超时杀整棵进程树、`-o` 落最后消息。差别只有三点：
  1. sandbox 可选（worker 需要写权限，缺省 danger-full-access）；
  2. 缺省模型 gpt-6.2-sol（worker），effort=high；
  3. 结束时原子写一份极小回执 `<out>.done.json`，供督导用 mtime/size 廉价轮询。

用法：
    python dispatch/M8/tools/run_worker.py --prompt-file <p.md> --out <run/report.md>

退出码：0 = 已落盘；2 = 预检拦截或 worker 失败（挂起/非零退出/空输出）。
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

from codist.next import preflight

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
    with open(log, "ab") as logf:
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
    ap.add_argument("--skip-preflight", metavar="理由", help="跳过预检并把理由记入完成回执")
    args = ap.parse_args(argv)
    skip_reason = args.skip_preflight.strip() if args.skip_preflight is not None else None
    if skip_reason == "":
        ap.error("--skip-preflight 必须给非空理由")

    out = Path(args.out)
    log = Path(args.log) if args.log else out.with_suffix(out.suffix + ".log")
    done = Path(args.done) if args.done else out.with_suffix(out.suffix + ".done.json")
    prompt_path = Path(args.prompt_file)
    if len({path.resolve() for path in (prompt_path, out, log, done)}) != 4:
        ap.error("prompt、out、log、done 必须是不同路径")
    done.unlink(missing_ok=True)
    out.unlink(missing_ok=True)
    started = time.monotonic()
    prompt_bytes = None
    try:
        prompt_bytes = prompt_path.read_bytes()
        prompt = prompt_bytes.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        receipt = {"ok": False, "task": None, "route": {}, "warns": [], "blocks": [
            {"code": "E_FIELD_OUT_OF_RANGE", "message": f"读不到 UTF-8 prompt：{exc}", "path": prompt_path.as_posix()}]}
        if skip_reason is not None:
            receipt["skip_requested"] = skip_reason
    else:
        receipt = ({"skipped": True, "reason": skip_reason} if skip_reason is not None
                   else preflight(prompt_path, args.repo, text=prompt))
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("[preflight] " + json.dumps(receipt, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    if receipt.get("skipped") or receipt.get("ok"):
        try:
            code, note = _attempt(prompt, out, log, args)
        except OSError as exc:
            code, note = 2, f"worker launch failed: {exc}"
    else:
        code, note = 2, "preflight blocked; channel not started"
    elapsed = int(time.monotonic() - started)
    payload = {
        "schema": "codist/worker-run@1",
        "exit": code,
        "note": note,
        "preflight": receipt,
        "elapsed_s": elapsed,
        "model": args.model,
        "effort": args.effort,
        "sandbox": args.sandbox,
        "prompt_file": str(Path(args.prompt_file).as_posix()),
        "prompt_sha256": hashlib.sha256(prompt_bytes).hexdigest() if prompt_bytes is not None else None,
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
