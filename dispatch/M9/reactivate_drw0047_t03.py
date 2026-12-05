"""T03 第二轮激活：首轮被宿主侧审计假阳性判 failed，本轮只补报告。

现象：首轮 dispatch D-76b40da9 的收尾审计 `denylist.json` 里 `changes` 为空，但有 5 条 WinError 5，
指向测试快照留下的临时目录（codex 沙箱受限 DACL）。`worker._protected` 用 os.walk 扫整仓，
`_verify` 把「扫不动」当违规，于是判 BLOCK_WORKER_DENYLIST。那 5 个目录已移出仓库，复查 errors 归零。
实现与评审都已完成：评审 reviews/D-76b40da9….json = pass-with-notes，仅 1 条 P3。
"""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import ledger_store  # noqa: E402

TZ = ZoneInfo("Asia/Shanghai")
CAP = "operator@2026-11-29:f01-spec-narrow#DRW47"
root = Path(".").resolve()
at = datetime.now(TZ).isoformat(timespec="seconds")
ledger = ledger_store.Ledger(root)
payload = {
    "task_id": "T03",
    "drawing_id": "DRW-0047",
    "capability_ref": CAP,
    "reason": (
        "首轮 dispatch D-76b40da9f6604aadbdda1a5d683cfdd7 判 failed 属宿主侧审计假阳性：denylist 回执的 changes 为空，"
        "errors 是 5 个测试快照临时目录的 WinError 5（不可读目录被 os.walk 记为错误）。实现与评审均已完成"
        "（评审 pass-with-notes，仅 1 条 P3），本轮重新激活只为补 report.md 与 ready_to_accept，不改实现。"
    ),
}
actor = {"id": "codist.supervisor", "role": "supervisor"}
obj = {"kind": "task", "id": "DRW-0047/T03"}
with ledger.locked():
    row = ledger.append("task.activated", actor, obj, payload, at=at, locked=True)
print(row["seq"], row["type"], row["at"])
