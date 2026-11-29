import json
import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import supervisor_preview

TEXT = """# DRW-0045/T01 最后一轮（剩 1 P1 + 2 P2）

## 本班职责

上一轮把四条目标项全部核销（原 F-02/F-04/F-07/F-12 已过评审核销），本轮只收第 3 轮剩下的 3 条：
F-08（P1）、F-02（P2）、F-03（P2）。九门已绿的部分不要重做，不扩写集，不放宽门禁。

## 裁决：F-08 冷恢复一律 fail-closed

宿主确认只在当前宿主会话的内存里成立。**冷恢复（宿主进程重启、内存状态丢失）不得把 worker 可写
目录里的回执当成宿主确认**：一律判为不可用于收口，该轮按未完成处理，由 worker 重新投递本轮请求。

- 不要新增宿主私有存储，不扩写集，不改主控运行目录与账本目录下的任何东西。
- 优先**删掉**冷恢复信任路径：删除「可写目录回执转为已确认」的分支以及只为它服务的扫描与摘要核对代码。
  能删就删，删出来的行数还能补后面两条。
- 用例：清空内存状态模拟宿主重启后，磁盘上留一份完成回执与报告，收口必须拒绝；同时 worker 侧能收到
  与之匹配的、可区分的「需重投」回执，而不是一直等。

## 另外两条

1. **F-02（P2）非法重投的目标路径**：请求校验失败选拒绝回执的目标文件名时，同时查该轮是否已有可用的
   主回执（报告里说的一行改动）。用例覆盖：冷重建未收录该轮 + 缺字段重投。
2. **F-03（P2）配额耗尽后的通知与改写**：已经通知过的轮次，改写请求时覆盖写它自己那一份拒绝回执
   （每轮单份、文件数有界）；不同轮次各自通知、不互相挤占。用例覆盖：轮次上限之外再改写，worker
   仍能拿到与该次改写匹配的拒绝回执。

## 规模与门禁

- 通道文件现在 **1414/1415** 行：本轮净增不超过 1 行；按上面的删除优先，最好做到净减。腾行不得删判据。
- worker 与提示词两个文件保持不超过 400 行，净增为 0。
- 先红后绿：每条先落红证再改实现，红证必须早于实现文件。
- 回归跑道原样跑，一条断言都不改；架构检查必须干净。
- 自审仍走桥的新流程，轮次 1 到 3。**这是自动重派的最后一次**：本轮若仍以未收敛收尾，阶梯会按 K=2
  自动封锁并停下等人工裁决。所以宁可少改，也不许为了让评审好看而放宽任何判据；真的改不动就把卡点
  写清楚，停下。

## 只读引用

- src/codist/review_channel.py
- src/codist/worker.py
- src/codist/worker_prompt.py
- tests/test_review_bridge.py
- reviews/D-fc610a4d6cc545d8ac37ac73e903b4e5-r3.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0045", "T01", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0045/T01/task_guidance.md").stat().st_size, "bytes")
