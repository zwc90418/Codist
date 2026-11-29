import json
import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import supervisor_preview

TEXT = """# DRW-0045/T01 收尾轮要点（剩 2 P1 + 2 P2）

## 本班职责

上一轮跑满 3 轮自审上限，报告已写清 4 条剩余项与各自下一步。本轮是新派工（新 dispatch，轮次从 1 重新计），
只做这 4 条；九门与回归已绿的部分不要重做，不放宽门禁，不扩写集。上一轮的 5 条已核销，不要回头改。

## 逐条要做的事

1. **F-02（P1，R20）执行配置在准备阶段就固定**：现在准备阶段只存公开摘要，完整执行摘要在建桥时才第一次
   计算，准备与建桥之间若命令行漂移，漂移后的配置会被当成基准。改成准备阶段就固定完整执行摘要并交给桥的
   构造入口；桥启动前用同一摘要复核，漂移即拒绝启动并写失败回执（原因可区分）。用例：准备之后改命令行，
   必须被拒且不启动评审进程。
2. **F-04（P1）轮次状态必须先落盘**：第 2 轮及以后启动前，轮次状态文件必须同步落盘；写失败就直接拒绝
   启动并写失败回执，不能让磁盘停留在上一轮，否则收口会选中同一派发更早的已完成报告。用例：写失败且内存
   状态丢失，收口仍必须拒绝更早的报告。
3. **F-07（P2，R21）受理范围要有界且能推进**：现在只探测目录前若干项，轮次上限调大后靠后的轮次可能永远
   扫不到。改成跨轮询推进有界游标（每轮最多看固定条数、偏移前进），或把轮次上限与扫描范围显式对齐；
   两者都要保证任何合法轮次在有限次轮询内被看见。用例：轮次上限大于 32 时，第 33 轮仍被受理。
4. **F-12（P2）配置漂移按结构化原因回执**：隔离执行子进程抛配置漂移时，没有把结构化原因写进结果，主进程
   把它归成输入不完整。改成子进程在抛出前写入结构化原因，主进程按该原因映射为配置漂移类的拒绝回执。
   用例断言这两类原因在回执里可区分。

## 规模与门禁

- `src/codist/review_channel.py` 现在 **1414/1415** 行：本轮净增最多 1 行，先腾后增；腾行不得删任何判据。
- `src/codist/worker.py`、`src/codist/worker_prompt.py` 保持不超过 400 行，净增为 0。
- 先红后绿：每条都要先有能复现现状的用例、落红证，再改实现；红证必须早于实现文件。
- 回归跑道原样跑，一条断言都不改；架构检查必须干净。
- 自审仍走桥的新流程，轮次 1 到 3。这是关键项的**最后一次尝试**：F-02 与 F-04 若第 3 轮仍未核销，
  不要反复重构，直接在报告里写清卡在哪一步、已试过哪几种做法，停下等裁决。
- 评审落地后再写报告；逐条写红证与绿证路径、以及最后一轮结论。

## 只读引用

- src/codist/review_channel.py
- src/codist/worker.py
- src/codist/worker_prompt.py
- tests/test_review_bridge.py
- reviews/D-2e4cb68790e54f4599581d83794d79b7-r3.json
- reviews/D-2e4cb68790e54f4599581d83794d79b7-r2.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0045", "T01", TEXT, now=now)
print(receipt)
path = root / "dispatch" / "DRW-0045" / "T01" / "task_guidance.md"
print("written:", path.stat().st_size, "bytes")
