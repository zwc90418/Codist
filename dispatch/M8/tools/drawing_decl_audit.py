"""把「图纸声明的写集」和「每个任务实际提交的文件」逐条对齐。

用法：
    py -X utf8 dispatch/M8/tools/drawing_decl_audit.py <drawing-id> [--rev N]

输出三组：undeclared（实际改了但没声明）、phantom（声明了但没改，created 除外）、ok。
只读 Git 与图纸，不写任何文件。任务 → 提交靠提交信息里的 `<task_id> 施工` 认领。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def machine_block(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"```codist-drawing\s*\n(.*?)\n```", text, re.S)
    if not m:
        raise SystemExit(f"{path}: 找不到 codist-drawing 机器块")
    return json.loads(m.group(1))


def git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=False)
    if out.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} 失败: {out.stderr.decode('utf-8', 'replace')}")
    return out.stdout.decode("utf-8", "replace")


def commits_by_task(drawing: str) -> dict[str, list[str]]:
    log = git("log", "--format=%H%x09%s")
    found: dict[str, list[str]] = {}
    for line in log.splitlines():
        if "\t" not in line:
            continue
        sha, subject = line.split("\t", 1)
        m = re.match(r"^(T\d\d)\s+施工", subject.strip().lstrip("\ufeff"))
        if m:
            found.setdefault(m.group(1), []).append(sha)
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("drawing")
    ap.add_argument("--rev", type=int, default=0)
    args = ap.parse_args()

    doc = ROOT / "drawings" / f"{args.drawing}.md"
    block = machine_block(doc)
    tasks = block.get("tasks") or []
    commits = commits_by_task(args.drawing)
    rc = 0
    for task in tasks:
        tid = task["task_id"]
        decl = task.get("declarations") or {}
        created = {e["path"] for e in decl.get("created") or []}
        modified = {e["path"] for e in decl.get("modified") or []}
        shas = commits.get(tid) or []
        if not shas:
            print(f"{tid}: 未找到施工提交（跳过）")
            continue
        actual: set[str] = set()
        for sha in shas:
            for line in git("show", "--name-only", "--pretty=format:", sha).splitlines():
                line = line.strip()
                if line and not line.startswith("dispatch/"):
                    actual.add(line)
        undeclared = sorted(actual - created - modified)
        phantom = sorted((created | modified) - actual)
        print(f"{tid}: commits={len(shas)} actual={len(actual)} declared={len(created | modified)}")
        for path in undeclared:
            print(f"  UNDECLARED {path}")
        for path in phantom:
            print(f"  PHANTOM    {path}")
        if undeclared:
            rc = 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
