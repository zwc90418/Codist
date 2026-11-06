"""A5 补记复跑：把 DRW-0014 的 42 条 task evidence 在真实工作树上逐条重跑。

口径与收口一致：用 ``codist.closure`` 自己的归一化函数算 output/content sha256
（时间与用例数会被抹掉），这样本次复跑能和 ``docs/closure/M4.json`` 里记录的
``output_sha256`` / ``content_sha256`` 直接对齐；同时记录**原始** stdout/stderr
的 sha256，作为“这一跑真的跑了”的独立凭证。

只读约束：每条命令前后各取一次 ``git status --porcelain``，一旦变化立即停下并把
``mutated`` 记成 True（调用方据此写 blocked.md），不继续跑后面的命令。

用法::

    py -3 dispatch/M4/A5/rerun_evidence.py            # 全部 42 条
    py -3 dispatch/M4/A5/rerun_evidence.py --task T01 # 单任务
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import closure  # noqa: E402  （复用收口的归一化口径）

CLOSURE = ROOT / "docs" / "closure" / "M4.json"
LOGS = Path(__file__).resolve().parent / "logs"
TASKS = [f"T0{i}" for i in range(1, 9)]
DEFAULT_TIMEOUT = 900
TIMEOUTS = {"{python} -m unittest discover -s tests -t .": 3600}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_status() -> str:
    done = subprocess.run(
        ["git", "status", "--porcelain"], cwd=str(ROOT),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    return done.stdout.decode("utf-8", "replace").strip()


def short(text: str, limit: int = 3) -> tuple[list[str], list[str]]:
    lines = [line for line in text.replace("\r\n", "\n").split("\n") if line.strip()]
    return lines[:limit], lines[-limit:]


def run_one(item: dict, timeout: int) -> dict:
    cmd = item["cmd"]
    argv = closure._argv(cmd)
    env = closure._env(ROOT)
    started = time.time()
    before = git_status()
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            done = subprocess.run(argv, cwd=str(ROOT), env=env, stdout=out,
                                  stderr=err, timeout=timeout, check=False)
            code, error = done.returncode, None
        except subprocess.TimeoutExpired:
            code, error = None, "timeout"
        out.seek(0)
        err.seek(0)
        stdout_bytes, stderr_bytes = out.read(), err.read()
    elapsed = time.time() - started
    after = git_status()
    stable, content = closure._output_shas(stdout_bytes, stderr_bytes, ROOT)
    text_out = stdout_bytes.decode("utf-8", "replace")
    text_err = stderr_bytes.decode("utf-8", "replace")
    head, tail = short(text_out + "\n" + text_err)
    return {
        "task": item["task"],
        "id": item["id"],
        "cmd": cmd,
        "argv": argv,
        "expect_exit": item["expect_exit"],
        "closure_actual_exit": item["actual_exit"],
        "closure_output_sha256": item["output_sha256"],
        "closure_content_sha256": item["content_sha256"],
        "rerun_exit": code,
        "error": error,
        "duration_s": round(elapsed, 2),
        "output_sha256": stable,
        "content_sha256": content,
        "raw_stdout_sha256": sha256_hex(stdout_bytes),
        "raw_stderr_sha256": sha256_hex(stderr_bytes),
        "raw_combined_sha256": sha256_hex(
            stdout_bytes + b"\n--stderr--\n" + stderr_bytes),
        "stdout_bytes": len(stdout_bytes),
        "stderr_bytes": len(stderr_bytes),
        "head": head,
        "tail": tail,
        "git_status_before": before,
        "git_status_after": after,
        "mutated": before != after,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(started)),
    }


def fmt_log(records: list[dict], head_line: str) -> str:
    lines = [head_line, ""]
    for rec in records:
        ok_exit = rec["rerun_exit"] == rec["expect_exit"]
        ok_out = rec["output_sha256"] == rec["closure_output_sha256"]
        ok_content = rec["content_sha256"] == rec["closure_content_sha256"]
        lines += [
            f"=== {rec['task']} {rec['id']} ===",
            f"cmd         : {rec['cmd']}",
            f"argv        : {' '.join(rec['argv'])}",
            f"expect_exit : {rec['expect_exit']}   closure.actual_exit : "
            f"{rec['closure_actual_exit']}",
            f"rerun_exit  : {rec['rerun_exit']}   "
            f"[{'OK' if ok_exit else 'MISMATCH'}]   duration {rec['duration_s']}s"
            + (f"   error={rec['error']}" if rec["error"] else ""),
            f"started_at  : {rec.get('started_at', '?')}",
            f"closure.output_sha256  : {rec['closure_output_sha256']}",
            f"rerun  .output_sha256  : {rec['output_sha256']}   "
            f"[{'MATCH' if ok_out else 'DIFF'}]",
            f"closure.content_sha256 : {rec['closure_content_sha256']}",
            f"rerun  .content_sha256 : {rec['content_sha256']}   "
            f"[{'MATCH' if ok_content else 'DIFF'}]",
            f"raw stdout sha256      : {rec['raw_stdout_sha256']} ({rec['stdout_bytes']} B)",
            f"raw stderr sha256      : {rec['raw_stderr_sha256']} ({rec['stderr_bytes']} B)",
            f"raw combined sha256    : {rec['raw_combined_sha256']}",
            f"git status before      : {rec['git_status_before'] or '<clean>'}",
            f"git status after       : {rec['git_status_after'] or '<clean>'}",
            "head:",
            *[f"  | {line}" for line in rec["head"]],
            "tail:",
            *[f"  | {line}" for line in rec["tail"]],
            "",
        ]
    total = len(records)
    exits = sum(1 for rec in records if rec["rerun_exit"] == rec["expect_exit"])
    outs = sum(1 for rec in records if rec["output_sha256"] == rec["closure_output_sha256"])
    contents = sum(
        1 for rec in records if rec["content_sha256"] == rec["closure_content_sha256"])
    lines += [
        f"汇总：{total} 条；exit 与 closure 一致 {exits}/{total}；"
        f"归一化 output hash 一致 {outs}/{total}；content hash 一致 {contents}/{total}；"
        f"工作树变动 {sum(1 for rec in records if rec['mutated'])} 条。",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DRW-0014 task evidence 复跑")
    parser.add_argument("--task", action="append", choices=TASKS,
                        help="只跑指定任务（可重复）")
    parser.add_argument("--render-only", action="store_true",
                        help="不重跑：按 logs/summary.json 的同一次运行记录重排日志文本")
    args = parser.parse_args(argv)

    if args.render_only:
        data = json.loads((LOGS / "summary.json").read_text(encoding="utf-8"))
        for task in TASKS:
            records = [rec for rec in data["records"] if rec["task"] == task]
            head_line = (
                f"# A5 补记复跑（post-hoc，2026-11-06） {task}\n"
                f"# 仓库 F:\\codist   HEAD {data['head']}   started {data['started_at']}\n"
                f"# 工作树起始状态：{data['tree_before'] or '<clean>'}\n"
                f"# 逐条 started_at 是该条命令的实际启动时刻（同一次运行，未重跑）。\n"
            )
            (LOGS / f"{task}.log").write_text(
                fmt_log(records, head_line), encoding="utf-8")
            print(f"re-rendered logs/{task}.log ({len(records)} 条)")
        return 0

    document = json.loads(CLOSURE.read_text(encoding="utf-8"))
    evidence = [item for item in document["evidence"]
                if item.get("drawing") == "DRW-0014"]
    evidence.sort(key=lambda item: (item["task"], item["id"]))
    wanted = set(args.task) if args.task else set(TASKS)
    LOGS.mkdir(parents=True, exist_ok=True)

    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
                          stdout=subprocess.PIPE, text=True, check=False).stdout.strip()
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime())
    tree_before = git_status()
    summary: list[dict] = []
    aborted = False

    for task in TASKS:
        if task not in wanted:
            continue
        records: list[dict] = []
        head_line = (
            f"# A5 补记复跑（post-hoc，2026-11-06） {task}\n"
            f"# 仓库 F:\\codist   HEAD {head}   started {stamp}\n"
            f"# 工作树起始状态：{tree_before or '<clean>'}\n"
            f"# 逐条 started_at 是该条命令的实际启动时刻。\n"
            f"# 复跑方式：py -3 dispatch/M4/A5/rerun_evidence.py --task {task}\n"
        )
        for item in evidence:
            if item["task"] != task:
                continue
            timeout = TIMEOUTS.get(item["cmd"], DEFAULT_TIMEOUT)
            print(f"[{task} {item['id']}] {item['cmd']} ...", flush=True)
            rec = run_one(item, timeout)
            print(f"    exit={rec['rerun_exit']} out_hash_ok="
                  f"{rec['output_sha256'] == rec['closure_output_sha256']}", flush=True)
            records.append(rec)
            summary.append(rec)
            if rec["mutated"]:
                aborted = True
                records.append({"task": task, "id": "ABORT",
                                "note": "工作树在命令后发生变化，按 §0.4 停止"})
                break
        (LOGS / f"{task}.log").write_text(
            fmt_log(records, head_line), encoding="utf-8")
        if aborted:
            break

    (LOGS / "summary.json").write_text(
        json.dumps({"head": head, "started_at": stamp, "tree_before": tree_before,
                    "tree_after": git_status(), "mutated": aborted,
                    "records": summary}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"完成 {len(summary)} 条；工作树变动={aborted}")
    return 1 if aborted else 0


if __name__ == "__main__":
    raise SystemExit(main())
