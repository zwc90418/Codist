import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T01 续跑：X-03 是图纸口径缺陷，第二次出现就走 argue

## 本班职责

代码与门禁已经做完了：5 条目标债加首轮 6 条发现全部修完，C-01 到 C-05 全绿，通道文件 1407 行（上限 1415）。
两轮独立基线评审都只卡在同一条：图纸 T01/X-03 字面要求「超时后无残留 runner 线程」，
而既有预置用例 `tests/test_review_bridge.py` 的 F-02 用没有取消接口的 runner，要求 3 秒内必须返回。
这两条在 Python 线程模型下不可能同时成立；图纸的预期断言在派发后冻结，也不能就地改。

## 本轮怎么做

1. 不改实现：现在的行为（有取消接口就取消并等；没有就有界 join 后返回并如实记录是否残留）是对的。
2. 先跑一轮 baseline 评审。若它再次提出「超时必须确认退出、不得有残留线程」这条：
   不要改代码，按 argue 流程提交 `finding.disputed`，理由写清三件事：
   - 既有 F-02 用例（无取消接口的 runner）要求 3 秒内返回，删改它被本图禁写；
   - 图纸的预期断言在派发后冻结，amend 会被 `E_REVISION_DROPS_ACCEPTED` 拒，口径不能就地改；
   - 实现满足两边的意图：可取消时取消并确认退出，不可取消时有界返回并把残留如实写进回执。
   然后按合同停下（`propose_pending` 或 argue 收据），等督导裁决。
3. 若 baseline 提出别的发现，按最小改动修，然后继续轮次。
4. 若 baseline 直接通过（比如评审按意图而不是按字面读），照常写报告收尾。

## 规模与门禁

- 通道文件现在 1407 行、上限 1415：净增不超过 8 行，先腾后增。
- 既有断言不许删、不许放宽；两个只读跑道只跑不改；架构检查必须干净。
- 红证沿用 `dispatch/DRW-0047/T01/run/C-01.out`，不要重新采集。

## 只读引用

- src/codist/review_channel.py
- tests/test_review_bridge.py
- dispatch/DRW-0047/T01/blocked.md
- reviews/D-3f2b6e7feee54935b9455426469d076a.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T01", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T01/task_guidance.md").stat().st_size, "bytes")
