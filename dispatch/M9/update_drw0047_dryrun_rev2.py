"""更新 dispatch/DRW-0047/dry-run.md 到 rev2：换 drawing_hash / at，附 rev2 说明；rev1 原文归档。"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

root = Path(r"F:\codist")
path = root / "dispatch/DRW-0047/dry-run.md"
archive_dir = root / "dispatch/M9/supervisor-runtime-archive"
archive_dir.mkdir(parents=True, exist_ok=True)
archive = archive_dir / "20261129T0953-drw0047-dryrun-rev1.md"
shutil.copyfile(path, archive)

NEW_HASH = "45fc52c5b22d6e04c0e87101aaf08e47e442b081e0363705693bc099633952d8"
AT = "2026-11-29T09:53:47+08:00"

lines = path.read_text(encoding="utf-8").split("\n")
assert lines[0].startswith("drawing_hash:"), lines[0][:40]
assert lines[1].startswith("at:"), lines[1][:40]
lines[0] = f"drawing_hash: {NEW_HASH}"
lines[1] = f"at: {AT}"
note = [
    "",
    "## rev2 说明（spec 收窄，逐条处置不变）",
    "",
    "rev2 只做一件事：把 `T01/X-03` 的退出确认口径收窄成与真实运行边界一致的表述，并由新增的 `T03` 承接；"
    "`T01` 经账本 `task.skipped(superseded, superseded_by=DRW-0047/T03)` 让位，它的 `traces` / `expected` / "
    "`done_when.evidence` 逐字未动。",
    "",
    "收窄理由：旧措辞要求「超时后无残留 runner 线程」，而 `DRW-0045` 起就冻结的既有用例 "
    "`F-02_inproc_hard_timeout_and_close`（`tests/test_review_bridge.py:2935-2954`）要求不看取消信号、阻塞在 "
    "`release_to.wait(timeout=10.0)` 的 runner 在 3 秒内让宿主返回 `timed_out`；CPython 无法强杀阻塞线程，"
    "两条要求互斥。T01 已落地的实现保留双方意图：可取消路径确认退出后才返回终态，非协作 runner 有界返回并"
    "如实披露 `runner_exited=false`、由取消围栏阻断事后发布。新措辞把这个既有语义写成正面要求，不是放宽。",
    "",
    "上面 13 条债的处置与先红后绿安排一条不变；`T03` 另收清评审留下的 `F-04`（限额分支依赖 unittest.mock "
    "内部属性）与 `F-06`（锁内证据核验无读取预算）两条 P2。`F-05`（三处报告夹具迁移）按图纸例外由督导登记，"
    "不改生产校验、不回退夹具。",
    "",
]
path.write_text("\n".join(lines[:2] + note + lines[2:]), encoding="utf-8", newline="\n")
print("dry-run updated:", path, path.stat().st_size, "B")
print("archived rev1 ->", archive)
