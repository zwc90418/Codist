"""通用派工产物生成器：给任意任务补 code.diff + code-bundle.json。

背景：`src/codist/code_bundle.py:build_bundle` 全仓零调用方，而
`src/codist/review_channel.py:970` 的宿主自评审要求 `dispatch/<task>/code-bundle.json`。
缺它时 worker 只能落 `propose_pending`。本脚本按图纸声明的写集补这份派工产物。

用法（仓库根）：
    py -X utf8 dispatch/M10/make-bundle.py --task DRW-0048/T02 [--check] [--write]

写集来源：`drawings/<DRW>.md` 机器块中该任务 `declarations.created` + `declarations.modified[].path`，
再并入该任务 `deliverables[].name` 里已存在的仓库路径。只取**已存在**的文件；缺失的跳过并打印。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import code_bundle  # noqa: E402


def drawing_block(drawing_id: str) -> dict:
    text = (ROOT / "drawings" / f"{drawing_id}.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    if not match:
        raise SystemExit(f"machine block not found in drawings/{drawing_id}.md")
    return json.loads(match.group(1))


def declared_paths(block: dict, task_id: str) -> list[str]:
    task = next((item for item in block["tasks"] if item.get("task_id") == task_id), None)
    if task is None:
        raise SystemExit(f"task {task_id} not found in drawing")
    decl = task.get("declarations") or {}
    paths: list[str] = []
    for value in decl.get("created") or ():
        if isinstance(value, str):
            paths.append(value)
    for item in decl.get("modified") or ():
        if isinstance(item, dict) and isinstance(item.get("path"), str):
            paths.append(item["path"])
    for item in task.get("deliverables") or ():
        name = item.get("name") if isinstance(item, dict) else None
        if isinstance(name, str) and "/" in name and not name.startswith("dispatch/"):
            paths.append(name)
    ordered = sorted({p for p in paths})
    return ordered


def tracked(relative: str) -> bool:
    out = subprocess.run(["git", "ls-files", "--error-unmatch", relative], cwd=ROOT, capture_output=True, text=True)
    return out.returncode == 0


def unified_addition(relative: str) -> str:
    text = (ROOT / relative).read_text(encoding="utf-8")
    body = "".join(f"+{line}\n" for line in text.splitlines())
    return (f"diff --git a/{relative} b/{relative}\nnew file mode 100644\n"
            f"--- /dev/null\n+++ b/{relative}\n@@ -0,0 +1,{len(text.splitlines())} @@\n{body}")


def build_diff(paths: list[str]) -> str:
    parts: list[str] = []
    for relative in paths:
        if tracked(relative):
            out = subprocess.run(["git", "diff", "--", relative], cwd=ROOT, capture_output=True, text=True)
            chunk = out.stdout.rstrip("\n")
            if chunk:
                parts.append(chunk)
        else:
            parts.append(unified_addition(relative))
    if not parts:
        raise SystemExit("empty diff: refusing to write a bundle that binds nothing")
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", required=True, help="DRW-xxxx/Txx")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true", help="默认只预览")
    args = parser.parse_args(argv)

    drawing_id, task_id = args.task.split("/", 1)
    manifest_rel = code_bundle.task_path(args.task)
    if args.check:
        bundle, binding = code_bundle.verify_bundle(ROOT, manifest_rel)
        print(json.dumps({"ok": True, "task": bundle.task, "files": len(bundle.files),
                          "diff_hash": bundle.diff_hash, "bundle_sha256": binding.sha256,
                          "bundle_bytes": binding.bytes_len}, ensure_ascii=False, indent=2))
        return 0

    block = drawing_block(drawing_id)
    declared = declared_paths(block, task_id)
    present = [p for p in declared if (ROOT / p).is_file()]
    missing = [p for p in declared if p not in present]
    if not present:
        raise SystemExit(f"none of the declared paths exist yet: {declared}")

    diff_rel = f"dispatch/{args.task}/code.diff"
    payload = {
        "task": args.task, "declared": declared, "present": present, "missing": missing,
        "diff_path": diff_rel, "manifest": manifest_rel,
    }
    if not args.write:
        print(json.dumps({**payload, "preview": True}, ensure_ascii=False, indent=2))
        return 0

    (ROOT / diff_rel).write_text(build_diff(present), encoding="utf-8", newline="\n")
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    bundle = code_bundle.build_bundle(
        ROOT, drawing_id, task_id, changed=present, declared=declared,
        code_facts={"diff_path": diff_rel, "task": args.task,
                    "note": "由 dispatch/M10/make-bundle.py 生成；code_bundle.build_bundle 尚无派工侧调用方"},
        at=at,
    )
    (ROOT / manifest_rel).write_bytes(bundle.to_bytes())
    verified, binding = code_bundle.verify_bundle(ROOT, manifest_rel)
    print(json.dumps({**payload, "at": at, "files": len(verified.files), "diff_hash": verified.diff_hash,
                      "bundle_sha256": binding.sha256, "bundle_bytes": binding.bytes_len}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
