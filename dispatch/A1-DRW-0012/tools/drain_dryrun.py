"""Dry-run 执行器：在 %TEMP% 副本里逐条真跑 19 个步骤与 23 条接线命令。

- 每条命令前把可变夹具从**真仓库**（只读源）复位进副本，避免跨命令污染；
  C-05 例外：它必须在 C-04 的 close 之后跑，才复现验收顺序。
- 输出逐条落 ``run/dryrun/<id>.out`` / ``run/negatives/<id>.out``，汇总落 ``run/dryrun/summary.json``。
- 真仓库的 tests/ 一个字节都不改：命令全部在副本里跑。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("F:/codist")
COPY = Path(os.environ["TEMP"]) / "d12-dry"
OUT = REPO / "dispatch" / "A1-DRW-0012" / "run"
MUTABLE = (
    "tests/fixtures/amend-cycle",
    "tests/fixtures/scope-change",
    "tests/fixtures/close-cycle",
    "dispatch/M3/B1b",
)
CODE_RE = re.compile(r"\b([EW]_[A-Z0-9_]+)\b")
BLOCK_RE = re.compile(r"```codist-drawing\n(.*?)\n```", re.S)


def restore() -> None:
    for relative in MUTABLE:
        source = REPO / relative
        target = COPY / relative
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)


def run(command: str) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(COPY / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        command.replace("{python}", sys.executable),
        cwd=COPY,
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    body = (result.stdout or "") + (result.stderr or "")
    return result.returncode, body


def codes(body: str) -> list[str]:
    found: list[str] = []
    for match in CODE_RE.findall(body):
        if match not in found:
            found.append(match)
    return found


def summary_line(body: str, limit: int = 160) -> str:
    for line in body.splitlines():
        if line.strip():
            return line.strip()[:limit]
    return "(no output)"


def steps() -> list[tuple[str, str, str, int]]:
    text = (REPO / "drawings" / "DRW-0012.md").read_text(encoding="utf-8")
    block = json.loads(BLOCK_RE.search(text).group(1))
    result: list[tuple[str, str, str, int]] = []
    for task in block["tasks"]:
        for step in task["steps"]:
            result.append(
                (
                    task["task_id"],
                    step["run"]["id"],
                    step["run"]["cmd"],
                    step["run"]["expect_exit"],
                )
            )
    return result


def negatives() -> list[tuple[str, str, str, int]]:
    text = (REPO / "drawings" / "DRW-0012.md").read_text(encoding="utf-8")
    block = json.loads(BLOCK_RE.search(text).group(1))
    result: list[tuple[str, str, str, int]] = []
    for edge in block["architecture"]["wiring"]:
        negative = edge["negative"]
        result.append(
            (edge["id"], "negative", negative["cmd"], negative["expect_exit"])
        )
    return result


def main() -> int:
    (OUT / "dryrun").mkdir(parents=True, exist_ok=True)
    (OUT / "negatives").mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []

    planned = steps()
    assert len(planned) == 19, len(planned)
    for index, (task_id, run_id, command, expect) in enumerate(planned, start=1):
        # C-05 必须在 C-04 的 close 之后跑（验收顺序）；其余命令前一律复位夹具。
        if not (task_id == "T06" and run_id == "C-05"):
            restore()
        code, body = run(command)
        (OUT / "dryrun" / f"{index:02d}-{task_id}-{run_id}.out").write_text(
            f"$ {command}\nexit={code}\n{body}", encoding="utf-8"
        )
        rows.append(
            {
                "n": index,
                "task": task_id,
                "run": run_id,
                "cmd": command,
                "expect": expect,
                "exit": code,
                "codes": codes(body),
                "first": summary_line(body),
            }
        )
        print(f"{index:02d} {task_id}/{run_id} exit={code} expect={expect}")

    negative_rows: list[dict[str, object]] = []
    for edge_id, _kind, command, expect in negatives():
        restore()
        code, body = run(command)
        (OUT / "negatives" / f"{edge_id}.out").write_text(
            f"$ {command}\nexit={code}\n{body}", encoding="utf-8"
        )
        negative_rows.append(
            {
                "id": edge_id,
                "cmd": command,
                "expect": expect,
                "exit": code,
                "codes": codes(body),
                "first": summary_line(body),
            }
        )
        print(f"{edge_id} exit={code} expect={expect}")

    (OUT / "dryrun" / "summary.json").write_text(
        json.dumps({"steps": rows, "negatives": negative_rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    bad = [row for row in rows if row["exit"] != row["expect"]]
    bad += [row for row in negative_rows if row["exit"] != row["expect"]]
    print("mismatches:", len(bad))
    for row in bad:
        print("  ", row["n"] if "n" in row else row["id"], row["exit"], row["expect"], row["cmd"])
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
