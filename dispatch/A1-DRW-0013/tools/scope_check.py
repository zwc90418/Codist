"""只读写出工区范围对照：本 worker 的写路径 vs 仓库其它改动/未跟踪文件。

输出分类，不修改任何文件。用法：
  py dispatch/A1-DRW-0013/tools/scope_check.py > dispatch/A1-DRW-0013/run/git-status.out
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ALLOWED = (
    "drawings/DRW-0013.md",
    "dispatch/DRW-0013/dry-run.md",
    "dispatch/A1-DRW-0013/",
    "reviews/DRW-0013.rev2.review.json",
)


def main() -> None:
    out = subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    lines = [line for line in out.stdout.splitlines() if line.strip()]
    ours: list[str] = []
    other: list[str] = []
    for line in lines:
        path = line[3:].strip().strip('"')
        if any(path == item or path.startswith(item) for item in ALLOWED):
            ours.append(line)
        else:
            other.append(line)
    print("# git status --porcelain（本轮完成时；只读）")
    print(f"# total={len(lines)} allowed_prefix_hits={len(ours)} other={len(other)}")
    print("")
    print("[allowed]")
    for line in ours:
        print(line)
    print("")
    print("[other]（其它任务/督导的改动或未跟踪文件；不归因于本 worker）")
    for line in other:
        print(line)
    print("")
    ledger = ROOT / "ledger" / "current.jsonl"
    print(f"# ledger/current.jsonl mtime_ns={ledger.stat().st_mtime_ns} size={ledger.stat().st_size}")
    events = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event.get("seq") == 271:
            events.append(event)
    for event in events:
        payload = event.get("payload") or {}
        print(f"# seq271 type={event.get('type')} at={event.get('at')} "
              f"scope={json.dumps(payload.get('scope'), ensure_ascii=False, sort_keys=True)}")
    raise SystemExit(0)


if __name__ == "__main__":
    main()
