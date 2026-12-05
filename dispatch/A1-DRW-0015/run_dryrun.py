"""逐任务逐步骤跑 DRW-0015 rev3 的 38 步，收 cmd/exit/输出摘要。

写盘步骤按派工单只在临时目录/临时副本执行：
- ``codist init`` → 空临时目录；
- ``prd confirm`` / ``claims init --write`` / T08 的写盘 e2e → 临时副本；
- 其余只读命令 → 真实仓库。

``C-08``（全量 discover）由注册副本单独跑，脚本只留占位。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402

OUT = ROOT / "dispatch" / "A1-DRW-0015" / "run" / "dryrun"
WRITE_COPY = Path(tempfile.gettempdir()) / "drw0015-writecopy"

#: 写盘步骤 → 执行环境（其余一律真实仓库只读）。
EMPTY_INIT = {("T03", 1), ("T08", 3)}
WRITE_COPY_STEPS = {("T05", 1), ("T06", 1), ("T08", 5), ("T08", 6), ("T08", 7)}
SKIP: set[tuple[str, int]] = set()


def _env(pythonpath: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(pythonpath)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _prepare_write_copy() -> None:
    if WRITE_COPY.exists():
        shutil.rmtree(WRITE_COPY)
    ignore = shutil.ignore_patterns(".git", ".tmp-*", "__pycache__", "*.pyc")
    shutil.copytree(ROOT, WRITE_COPY, ignore=ignore)


def _run(cmd: str, cwd: Path, pythonpath: Path) -> subprocess.CompletedProcess[str]:
    argv = [sys.executable] + cmd.split()[1:]
    return subprocess.run(
        argv,
        cwd=cwd,
        env=_env(pythonpath),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=900,
        check=False,
    )


def _summary(stdout: str, stderr: str) -> str:
    text = (stdout + "\n" + stderr).strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    keep = []
    for line in lines:
        if line.startswith(("Ran ", "OK", "FAILED", "FAIL:", "ERROR:", "pass", "{")):
            keep.append(line)
        elif len(keep) < 2:
            keep.append(line)
    return " / ".join(keep[:4])[:400]


def main() -> int:
    global WRITE_COPY
    copy_arg = None
    if "--copy" in sys.argv:
        copy_arg = Path(sys.argv[sys.argv.index("--copy") + 1]).resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    block, findings = read_document(ROOT / "drawings" / "DRW-0015.md")
    if findings:
        raise SystemExit(f"drawing parse findings: {findings}")
    if copy_arg is not None:
        WRITE_COPY = copy_arg
    else:
        _prepare_write_copy()
    empty = Path(tempfile.mkdtemp(prefix="drw0015-init-"))
    rows: list[dict] = []
    for task in block["tasks"]:
        task_id = task["task_id"]
        for step in task["steps"]:
            key = (task_id, step["n"])
            cmd = step["run"]["cmd"]
            if key in SKIP:
                rows.append(
                    {
                        "task": task_id,
                        "n": step["n"],
                        "run": step["run"]["id"],
                        "cmd": cmd,
                        "exit": None,
                        "where": "registered-copy",
                        "out": "",
                        "summary": "全量 discover 由注册副本单独跑，见 run/04-full-copy.out",
                    }
                )
                continue
            if key in EMPTY_INIT:
                cwd = Path(tempfile.mkdtemp(prefix="drw0015-init-"))
                where, src = "empty-temp-dir", WRITE_COPY / "src"
            elif copy_arg is not None:
                cwd, where, src = WRITE_COPY, "registered-temp-copy", WRITE_COPY / "src"
            elif key in WRITE_COPY_STEPS:
                cwd, where, src = WRITE_COPY, "temp-copy", WRITE_COPY / "src"
            else:
                cwd, where, src = ROOT, "real-repo-readonly", ROOT / "src"
            result = _run(cmd, cwd, src)
            out_name = f"{task_id}-{step['n']:02d}-{step['run']['id']}.out"
            (OUT / out_name).write_text(
                result.stdout + result.stderr, encoding="utf-8", newline="\n"
            )
            rows.append(
                {
                    "task": task_id,
                    "n": step["n"],
                    "run": step["run"]["id"],
                    "cmd": cmd,
                    "exit": result.returncode,
                    "where": where,
                    "out": f"run/dryrun/{out_name}",
                    "summary": _summary(result.stdout, result.stderr),
                }
            )
            print(f"{task_id}/{step['n']:02d} {step['run']['id']} exit={result.returncode} {where}")
    (OUT / "summary.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    bad = [row for row in rows if row["exit"] not in (0, None)]
    print("rows", len(rows), "bad", len(bad))
    for row in bad:
        print("BAD", row["task"], row["run"], row["exit"], row["summary"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
