import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T01 续跑：代码已完成，只差一轮干净基线评审

## 本班职责

上一轮已经把 5 条目标债（`D-512b3c0c` F-01…F-05）和首轮评审的 6 条发现（F-01…F-06）全部修完，
门禁 C-01…C-05 全绿、`review_channel.py` 1407/1415 行、只读回归跑道零改动全绿。唯一没过的是
第二轮 delta 评审：评审者把新阻塞项标在本次 diff 未改动的行号上，被结构门拒收，两路通道都没出报告。

本轮**不要重做已经完成的实现**，只做一件事：在干净基线上跑一轮完整评审，按它的发现修到通过。

## 具体要求

1. 先跑 `py -m unittest tests.test_review_bridge` 确认现状仍绿；红证沿用上一轮的
   `dispatch/DRW-0047/T01/run/C-01.out`（已落在任务目录、字节与运行目录一致），不要重新采集。
2. `task.diff` 仍要包含未跟踪的 `tests/test_review_bridge.py` 的完整补丁（上一轮的 F-06 就是这条），
   保证评审看到的是生产文件与测试文件的完整改动。
3. 自审按桥的新流程：**第一轮用 baseline**（不带 `--prior-review`），之后轮次才做 delta；
   轮次上限 3。上一轮的报告没有落盘，所以本轮从第 1 轮重新计。
4. 若 baseline 提出新发现，按最小改动修，不改已通过的行为；若发现与既有断言冲突，停下写清卡点。
5. 报告在评审落地后写；红证行的形状照旧：首列只写门禁编号、同行一个 `run/*.out`、一个退出码、一个 sha256。

## 规模与门禁

- `review_channel.py` 现在 1407/1415 行：净增不超过 8 行，先腾后增。
- 既有 `tests/test_review_bridge.py` 的断言不许删、不许放宽。
- 回归跑道 `tests/test_review_channel.py`、`tests/test_m6_review.py` 只跑不改。
- 架构检查必须干净。

## 只读引用

- src/codist/review_channel.py
- tests/test_review_bridge.py
- dispatch/DRW-0047/T01/blocked.md
- dispatch/DRW-0047/T01/run/C-01.out
- reviews/D-59e04c48c1c346d08bdc23706004bc15.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T01", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T01/task_guidance.md").stat().st_size, "bytes")
