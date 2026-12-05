"""记录操作员授权：DRW-0047 rev2 收窄 T01/X-03 的退出确认口径（operator@2026-11-29:f01-spec-narrow#DRW47）。

授权事实（2026-11-29 会话内口头授权，原话「授权，做吧」）：
- 收窄后的口径：硬超时/关闭先发取消信号；可杀路径（生产子进程树）与响应取消的 runner 必须确认退出后
  才返回终态；非协作 in-process runner 在有界宽限后返回并如实披露 runner_exited=false，由取消围栏阻断
  事后发布，不得洗成成功。
- 它不是放宽：既有冻结用例 F-02_inproc_hard_timeout_and_close 本来就断言这个语义；生产路径
  （worker.py:328 -> HostReview.for_run -> 子进程树）从不注入 in-process runner。
"""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import ledger_store  # noqa: E402

TZ = ZoneInfo("Asia/Shanghai")
CAP = "operator@2026-11-29:f01-spec-narrow#DRW47"
REASON = (
    "操作员授权把 DRW-0047/T01 的 X-03 退出确认口径收窄为：硬超时/关闭先发取消信号；可杀路径（生产子进程树）"
    "与响应取消的 in-process runner 必须确认退出后才返回终态；对已声明取消但不响应的非协作 runner，"
    "宿主在有界宽限后返回、回执如实带 runner_exited=false 并写明原因、取消围栏阻断事后发布、不得洗成成功。"
    "理由：旧措辞「超时后无残留 runner 线程」与 DRW-0045 起冻结的既有用例 F-02_inproc_hard_timeout_and_close"
    "（tests/test_review_bridge.py:2935-2954 要求 3 秒内有界返回 timed_out）在 CPython 下互斥；生产路径"
    "（worker.py:328 -> HostReview.for_run -> 可杀子进程树）从不注入 in-process runner，该残留线程只存在于测试替身。"
    "承载方式：DRW-0047 rev2 新增 T03（fix-only）承接该口径，T01 经 task.skipped(superseded) 让位，"
    "T01 的 traces/expected/done_when.evidence 逐字未动。"
)

root = Path(".").resolve()
at = datetime.now(TZ).isoformat(timespec="seconds")
ledger = ledger_store.Ledger(root)
payload = {
    "capability_ref": CAP,
    "reason": REASON,
    "scope": {"drawing_id": "DRW-0047", "revision": 2},
}
actor = {"id": "operator", "role": "supervisor"}
obj = {"kind": "drawing", "id": "DRW-0047", "rev": 2}
with ledger.locked():
    row = ledger.append("operator.override", actor, obj, payload, at=at, locked=True)
print(row["seq"], row["type"], row["at"])
