import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T01 收口轮：只修 F-02，F-01 留给督导裁决

## 本班职责

三轮评审后剩两条 P1 与两条 P2。本轮只做一件代码改动：修 **F-02**（桥的报告判据比代码评审消费者更宽松）。
其余三条按下面的口径处置，不要扩大改动面。

## 一、F-02（P1，必须修）

桥在发布 `completed` 之前，必须用 `review_report.verify_run_evidence` 校验当轮报告指向的运行证据：
当轮评审运行目录里的 code-bundle.json、sources 下按摘要命名的副本，以及前轮的 candidate.json。缺一项就不能标 `completed`。
通道文件现在 1410 行、上限 1415：净增不超过 5 行，先腾后增，腾行不得删判据。

## 二、F-01（P1，不修代码，留给督导裁决）

理由已经确认过三次：既有 F-02 用例（无取消接口的 runner，3 秒内必须返回）与本图 X-03 的字面要求
不可兼得，而 X-03 在派发后冻结、既有断言又被本图禁写。实现保持现状（可取消就取消并确认，不可取消就有界
返回并记录 `runner_exited=False` 与取消围栏）。

**本轮允许在 F-01 仍为 open 的情况下照常写报告并发布 `ready_to_accept`**：报告里把 F-01 标为待裁决，
写明三点反证与证据路径。验收时由督导落裁决，不占你的轮次。

## 三、F-04、F-05（P2，本轮不动）

- F-04（包装过的生产者分支没立即终止）：接受验收后按债务处理，不要现在改。
- F-05（三处旧测试的桩报告改用 `_valid_stub_report`）：这是 X-02 强制校验后的必要夹具适配，
  本图已授权最小迁移、零删减断言；但本轮不再动这三处，保持现状即可。

## 四、门禁与收尾

- 先红后绿：F-02 先补能失败的用例，再改实现；红证落在本任务目录的 `run/` 下。
- 回归跑道只跑不改；架构检查必须干净；既有断言不许删、不许放宽。
- 自审仍走桥，轮次 1 到 3；报告在评审落地后写，红证行首列只写门禁编号。
- 若本轮再出现新的 P0/P1（不含 F-01），照常修；修不动就停下写清卡点。

## 只读引用

- src/codist/review_channel.py
- tests/test_review_bridge.py
- dispatch/DRW-0047/T01/blocked.md
- reviews/D-9982b2ee25854494b81afebbd50b8692-r3.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T01", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T01/task_guidance.md").stat().st_size, "bytes")
