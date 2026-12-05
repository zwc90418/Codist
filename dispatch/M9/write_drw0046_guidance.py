import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0046/T01 施工要点（先修夹具，再修 8 条 P2）

## 本班职责

rev2 已把 `tests/test_supervisor_wake.py` 的读法从「一行不改」改为「夹具适配」。本轮两步走：
**先**把既有离线夹具适配到宿主桥，**再**修图纸里的 8 条 P2。产品判据一条都不许放宽。

## 第一步：夹具适配（本轮新增授权，不是可选项）

现状：`DirectDispatch` 与 `P2Debt` 的假 worker 都在假 `execute` 里直接调用评审入口落 @2 报告，
绕过了宿主桥；而 `DRW-0045` 引入的门要求跑完评审的运行必须有宿主确认，于是这些用例在零改动基线上
21 个失败 + 1 个错误、`P2Debt` 5 个失败。

要做的事：把这两个夹具改成走桥——假 worker 写 `review-request-<N>.json`，等 `review-result-<N>.json`，
再按回执读 @2 报告；断言、用例名、覆盖的 AC 一个都不动。

- 不许为了变绿删断言、跳过用例或放宽宿主确认门；
- 改完先跑 `py -m unittest tests.test_supervisor_wake tests.test_p2_debt_gate`，必须全绿；
- 这一条是本轮的前置条件，不是本任务的验收项。

## 第二步：8 条 P2（图纸原定范围）

`D-24d8b225 F-05/F-06`、`D-ceeceaf8 F-32-01/02/03`、`D-c8f3d106 F-01`、`D-5c37a92c F-01/F-02`：
每条在评审记录里都有再现步骤，先写能复现现状的用例、落红证，再改实现。终态取高按「永久修复优先」，
与既有 `P2-0004` 断言一致。

## 红证与报告的机器形状（照这个来，省一轮）

- 红证文件放在本任务目录的 `run/` 下，文件名以 `.out` 结尾；内容原样保留，不要重写。
- 报告里那一行：**首列只写门禁编号**（例如 `C-01`，不要带括号说明），同一行里恰好一个 `run/*.out`
  路径、一个退出码、一个 64 位十六进制摘要；摘要要与回执里对应门禁一致。
- 红证文件的修改时刻必须早于本轮改动的实现文件；不要改时刻、不要改内容。

## 规模与门禁

- `review.py`、`review_debt.py`、`review_lenses.py` 都在棘轮上限内：先腾后增，不得突破既有上限。
- `src/codist/worker.py`、`src/codist/review_channel.py` 不在本图写集，一行不动；确实需要改就停下来提 propose。
- 回归跑道原样跑；架构检查必须干净。
- 自审走桥，轮次 1 到 3；评审落地后再写报告。

## 只读引用

- tests/test_supervisor_wake.py
- tests/test_p2_debt_gate.py
- src/codist/review.py
- src/codist/review_debt.py
- src/codist/review_lenses.py
- reviews/D-24d8b22554354feb940cf70e3720d4f6.json
- reviews/D-ceeceaf88bb5441ab4a155183bce215a.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0046", "T01", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0046/T01/task_guidance.md").stat().st_size, "bytes")
