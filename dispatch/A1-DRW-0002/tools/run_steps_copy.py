"""Dry-run DRW-0002 steps with hard timeouts, tree-kill and resume support.

Policy (supervisor 2026-11-17): a dry-run step is only the single command written in the
drawing. Full-suite ``unittest discover`` steps are deferred to the supervisor after
registration; they are not executed here. Every child gets stdin=DEVNULL and a hard
120s timeout. On timeout the whole process tree is killed (``taskkill /T`` on Windows,
process group kill on POSIX). Child output goes to temporary **files**, never pipes, so
there is no reader-thread lock that can block the runner after a timeout. The step is
recorded as ``exit=timeout`` and the runner continues; it returns non-zero if any step
is bad.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document  # noqa: E402

OUT = ROOT / "dispatch" / "A1-DRW-0002" / "run" / "dryrun"
OUT.mkdir(parents=True, exist_ok=True)
PY = sys.executable
TIMEOUT = 120
DISCOVER = "unittest discover"
WINDOWS = os.name == "nt"


def text_of(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


def kill_tree(proc: subprocess.Popen[object]) -> str:
    """Kill the shell and descendants; return a truthful status string.

    `killed` = whole tree confirmed killed.
    `direct-killed` = only the direct process was killed; descendants may survive.
    `kill-failed` = neither path confirmed termination.
    """
    try:
        if WINDOWS:
            done = subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=15,
            )
            if done.returncode == 0:
                return "killed"
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            return "killed"
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        proc.kill()
        return "direct-killed (descendants may survive)"
    except OSError:
        return "kill-failed"


def run_bounded(cmd: str) -> tuple[object, str, str, float]:
    """Run one command with stdin DEVNULL and a hard timeout.

    Output is redirected to temporary files (not PIPE): there is no background reader
    thread and therefore no buffered-stream lock that can outlive a killed shell.
    """
    began = time.time()
    popen_kwargs: dict[str, object] = {
        "cwd": ROOT,
        "shell": True,
        "stdin": subprocess.DEVNULL,
    }
    if WINDOWS:
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True
    with tempfile.TemporaryFile() as stdout_file, tempfile.TemporaryFile() as stderr_file:
        proc = subprocess.Popen(  # type: ignore[arg-type]
            cmd.replace("{python}", PY),
            stdout=stdout_file,
            stderr=stderr_file,
            **popen_kwargs,
        )
        timeout_note = ""
        try:
            proc.wait(timeout=TIMEOUT)
            exit_value: object = proc.returncode
        except subprocess.TimeoutExpired:
            kill_status = kill_tree(proc)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
            exit_value = "timeout"
            timeout_note = f"\n[runner] TIMEOUT after {TIMEOUT}s; process tree {kill_status}"
        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout = stdout_file.read().decode("utf-8", "replace")
        stderr = stderr_file.read().decode("utf-8", "replace") + timeout_note
    return exit_value, stdout, stderr, round(time.time() - began, 1)


def refresh_progress() -> tuple[object, str]:
    try:
        code, stdout, stderr, _ = run_bounded(f"{PY} -m codist.plan --write")
        return code, (stdout + stderr).strip()
    except Exception as exc:  # noqa: BLE001 - runner must not die on refresh
        return "timeout", f"{type(exc).__name__}: {exc}"


def existing_exit(path: Path) -> int | None:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    match = re.search(r"^EXIT: (-?\d+)$", text, re.M)
    return int(match.group(1)) if match else None


def write_out(path: Path, cmd: str, exit_value: object, stdout: str, stderr: str) -> None:
    path.write_text(
        f"CMD: {cmd}\nEXIT: {exit_value}\n\nSTDOUT:\n{stdout}\n\nSTDERR:\n{stderr}\n",
        encoding="utf-8",
    )


def main() -> int:
    block, _ = read_document(str(ROOT / "drawings" / "DRW-0002.md"))
    results = []
    started = time.time()
    for task in block["tasks"]:
        task_id = task["task_id"]
        for step in task["steps"]:
            run = step["run"]
            run_id = run["id"]
            cmd = run["cmd"]
            path = OUT / f"{task_id}-{run_id}.out"
            if DISCOVER in cmd:
                reason = (
                    "DEFERRED: 全量套件由督导在注册后跑；干跑不执行 unittest discover"
                )
                write_out(path, cmd, "deferred", reason, "")
                results.append(
                    {
                        "task": task_id,
                        "run": run_id,
                        "cmd": cmd,
                        "expect_exit": run["expect_exit"],
                        "exit": "deferred",
                        "seconds": 0,
                        "summary": [reason],
                    }
                )
                print(f"[defer] {task_id}/{run_id}", flush=True)
                continue
            reused = existing_exit(path)
            if reused is not None:
                prior = path.read_text(encoding="utf-8", errors="replace")
                results.append(
                    {
                        "task": task_id,
                        "run": run_id,
                        "cmd": cmd,
                        "expect_exit": run["expect_exit"],
                        "exit": reused,
                        "seconds": 0,
                        "summary": prior.splitlines()[-3:],
                    }
                )
                print(f"[reuse {reused}] {task_id}/{run_id}", flush=True)
                continue
            code, text = refresh_progress()
            if code != 0:
                print(f"[plan-write {code}] {text[:120]}", flush=True)
            exit_value, stdout, stderr, elapsed = run_bounded(cmd)
            write_out(path, cmd, exit_value, stdout, stderr)
            results.append(
                {
                    "task": task_id,
                    "run": run_id,
                    "cmd": cmd,
                    "expect_exit": run["expect_exit"],
                    "exit": exit_value,
                    "seconds": elapsed,
                    "summary": (stdout or stderr).strip().splitlines()[:3],
                }
            )
            print(f"[{exit_value}] {task_id}/{run_id} ({elapsed}s)", flush=True)
    payload = {
        "mode": "resume",
        "timeout_s": TIMEOUT,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(started)),
        "elapsed_s": round(time.time() - started, 1),
        "results": results,
    }
    (OUT / "resume-results.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    bad = [
        item
        for item in results
        if item["exit"] not in (item["expect_exit"], "deferred")
    ]
    print("DONE", len(results), "bad", len(bad), f"{payload['elapsed_s']}s", flush=True)
    for item in bad:
        print(
            "BAD", item["task"], item["run"], "exit", item["exit"],
            "want", item["expect_exit"], flush=True,
        )
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
