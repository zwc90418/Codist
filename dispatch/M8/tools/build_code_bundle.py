"""派工侧产束器：跑本地硬门禁，把退出码写进 ``code_facts``，再产 ``code-bundle.json``。

这是 AC-18/c3「预筛收据」的**生产接缝**：`review run` 只读并校验，不负责跑门禁；
收据由产束方（派工侧）落进 ``code_facts.arch_check.exit`` 与 ``code_facts.tests.exit``。

用法：
    py -X utf8 dispatch/M8/tools/build_code_bundle.py \
        --drawing DRW-0024 --task T02 \
        --changed src/codist/review_lenses.py,tests/test_review_lenses.py \
        --diff dispatch/DRW-0024/T02/task.diff \
        --tests-cmd "py -X utf8 -m unittest tests.test_review_lenses.ReviewLenses"

``--diff`` 指向本任务的原始 diff 文件（必须先存在）；``--changed`` 是本任务真实改动的仓库相对路径。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from codist import code_bundle  # noqa: E402


def run(cmd: str, *, cwd: Path) -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(cmd, shell=True, cwd=cwd, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    tail = proc.stdout.decode("utf-8", "replace").strip().splitlines()[-3:]
    print(f"[bundle] exit={proc.returncode} cmd={cmd}")
    for line in tail:
        print(f"          {line}")
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(REPO))
    ap.add_argument("--drawing", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--changed", required=True, help="逗号分隔的仓库相对路径")
    ap.add_argument("--diff", required=True, help="本任务原始 diff 的仓库相对路径")
    ap.add_argument("--tests-cmd", default="", help="本任务点名的回归命令；空则记 exit 0 且注明未跑")
    ap.add_argument("--arch-cmd", default="py -X utf8 -m codist.arch check arch/ARCH-0001.md")
    ap.add_argument("--declared", default="", help="逗号分隔的声明路径；缺省由图纸 declarations 推出")
    ap.add_argument("--at", default="")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    arch_exit = run(args.arch_cmd, cwd=root)
    tests_exit = run(args.tests_cmd, cwd=root) if args.tests_cmd else 0
    changed = [item.strip() for item in args.changed.split(",") if item.strip()]
    if args.declared:
        declared = [item.strip() for item in args.declared.split(",") if item.strip()]
    else:
        from codist import drawing_inputs
        block = drawing_inputs.read_repo_drawing(root, args.drawing)
        task = next((t for t in block.get("tasks") or [] if t.get("task_id") == args.task), None)
        if task is None:
            raise SystemExit(f"图纸里没有任务 {args.drawing}/{args.task}")
        decl = task.get("declarations") or {}
        declared = [entry["path"] for key in ("created", "modified")
                    for entry in (decl.get(key) or []) if isinstance(entry, dict) and entry.get("path")]
    at = args.at or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    facts = {"diff_path": args.diff, "arch_check": {"exit": arch_exit},
             "tests": {"exit": tests_exit, "cmd": args.tests_cmd or None}}
    bundle = code_bundle.build_bundle(root, args.drawing, args.task, changed, declared, facts, at)
    target = root / code_bundle.task_path(f"{args.drawing}/{args.task}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bundle.to_bytes())
    print(json.dumps({"bundle": target.relative_to(root).as_posix(), "arch_exit": arch_exit,
                      "tests_exit": tests_exit, "changed": len(changed), "declared": len(declared)},
                     ensure_ascii=False))
    return 0 if arch_exit == 0 and tests_exit == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
