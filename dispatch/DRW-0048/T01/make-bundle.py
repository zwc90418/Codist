"""生成 T01 的 code.diff 与 code-bundle.json（派工侧机器产物，不改生产代码）。

背景：`src/codist/code_bundle.py:build_bundle` 全仓**零调用方**，而
`src/codist/review_channel.py:970` 的宿主评审要求 `dispatch/<task>/code-bundle.json`；
缺它时 worker 的自评审 `review-result-1.json` 返回 `E_FIELD_MISSING / input_incomplete`，
worker 只能落 `propose_pending`。本脚本按 T01 声明写集补这份派工产物。

用法（仓库根，先设 PYTHONPATH=src）：
    py -X utf8 dispatch/DRW-0048/T01/make-bundle.py [--check]
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import code_bundle  # noqa: E402

TASK = "DRW-0048/T01"
DRAWING, TASK_ID = "DRW-0048", "T01"
PATHS = (
    "src/codist/arch_ratchet.py",
    "src/codist/grant.py",
    "src/codist/ledger_shapes.py",
    "tests/test_m10_grant.py",
)
DIFF_REL = f"dispatch/{TASK}/code.diff"


def tracked(relative: str) -> bool:
    out = subprocess.run(["git", "ls-files", "--error-unmatch", relative], cwd=ROOT,
                         capture_output=True, text=True)
    return out.returncode == 0


def unified_addition(relative: str) -> str:
    text = (ROOT / relative).read_text(encoding="utf-8")
    body = "".join(f"+{line}\n" for line in text.splitlines())
    return (f"diff --git a/{relative} b/{relative}\nnew file mode 100644\n"
            f"--- /dev/null\n+++ b/{relative}\n@@ -0,0 +1,{len(text.splitlines())} @@\n{body}")


def build_diff() -> str:
    parts: list[str] = []
    for relative in PATHS:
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


def main() -> int:
    diff_path = ROOT / DIFF_REL
    bundle_path = ROOT / code_bundle.task_path(TASK)
    if "--check" in sys.argv[1:]:
        bundle, binding = code_bundle.verify_bundle(ROOT, code_bundle.task_path(TASK))
        print(json.dumps({"ok": True, "task": bundle.task, "files": len(bundle.files),
                          "diff_hash": bundle.diff_hash, "bundle_sha256": binding.sha256,
                          "bundle_bytes": binding.bytes_len}, ensure_ascii=False, indent=2))
        return 0
    diff_path.write_text(build_diff(), encoding="utf-8", newline="\n")
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    bundle = code_bundle.build_bundle(
        ROOT, DRAWING, TASK_ID, changed=PATHS, declared=PATHS,
        code_facts={"diff_path": DIFF_REL, "task": TASK,
                    "note": "T01 声明写集与任务 diff；由督导侧补派工产物（code_bundle.build_bundle 无调用方）"},
        at=at,
    )
    bundle_path.write_bytes(bundle.to_bytes())
    verified, binding = code_bundle.verify_bundle(ROOT, code_bundle.task_path(TASK))
    print(json.dumps({"ok": True, "at": at, "task": verified.task, "files": len(verified.files),
                      "diff_hash": verified.diff_hash, "bundle_sha256": binding.sha256,
                      "bundle_bytes": binding.bytes_len, "diff_path": DIFF_REL}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
