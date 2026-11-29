"""裁决 DRW-0047/T01 的 F-01（verdict=dismissed）：规格文字缺陷，不是实现缺陷。

依据（三点，均已核对）：
1. 图纸 T01/X-03 要求「超时后无残留 runner 线程」；
2. 既有预置用例 tests/test_review_bridge.py 的 F-02（无取消接口的双参 runner，阻塞 10s）
   要求 3 秒内必须返回 timed_out；CPython 不能强杀阻塞线程 → 两者不可兼得；
3. X-03 的预期断言在派发后冻结（amend 被 E_REVISION_DROPS_ACCEPTED 拒），既有断言又被本图禁写。

实现保留双方意图：可取消 runner 取消并确认退出（runner_exited=True）；不可取消 runner 有界返回，
并如实记录 runner_exited=False、启用取消围栏阻断后续通道调用与迟到报告。
"""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import ledger_store  # noqa: E402

TZ = ZoneInfo("Asia/Shanghai")
REVIEW_ID = "D-7affa6f3df354a07bd91af4c2b3df562-r2"
REPORT_SHA = "0481658d6525768e68ad56dce7c389b184a2467b86971067d7f695f33b0e3ad3"
REASON = (
    "F-01 判为规格文字缺陷、不是实现缺陷：图纸 T01/X-03 要求超时后无残留 runner 线程，"
    "而既有预置用例 tests/test_review_bridge.py 的 F-02（无取消接口的双参 runner，阻塞 10 秒）"
    "要求 3 秒内必须返回 timed_out；CPython 无法强杀阻塞线程，两者不可兼得。"
    "且 X-03 的预期断言在派发后冻结（amend 被 E_REVISION_DROPS_ACCEPTED 拒），既有断言又被本图禁写。"
    "实现保留双方意图：可取消 runner 取消并确认退出（runner_exited=True）；不可取消 runner 有界返回，"
    "并如实记录 runner_exited=False 且启用取消围栏。证据：dispatch/DRW-0047/T01/blocked.md。"
)

root = Path(".").resolve()
at = datetime.now(TZ).isoformat(timespec="seconds")
ledger = ledger_store.Ledger(root)
payload = {
    "adjudicator": "supervisor",
    "fid": "F-01",
    "reason": REASON,
    "report_sha256": REPORT_SHA,
    "review_id": REVIEW_ID,
    "verdict": "dismissed",
}
actor = {"id": "codist.supervisor", "role": "reviewer"}
obj = {"kind": "review", "id": REVIEW_ID}
with ledger.locked():
    row = ledger.append("finding.adjudicated", actor, obj, payload, at=at, locked=True)
print(row["seq"], row["type"], row["at"])
