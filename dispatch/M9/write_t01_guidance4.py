import json
import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import supervisor_preview

TEXT = """# DRW-0045/T01 第二次介入后的收口轮（剩 2 P1 + 2 P2）

## 本班职责

上一轮把三条目标项全部核销，基线又检出 7 条、三轮后剩 4 条。本轮**只做这 4 条**，
并且有三条硬限制：不改架构、不加新机制、不新增持久化；净行数不超过 0（先删后改）；
评审若在本轮新代码里再提新问题，按同样规则能删就删，不要为它扩建机制。

## 四条

1. **F-10（P1，回归，约 1 行）**：上一轮修的 delta 基线包装器写成 `ps or expected_sha`，
   会盖掉回读更早祖先时传入的显式摘要，导致三轮链被拿第 1 轮报告比第 2 轮摘要。
   改成显式摘要优先；补一条三轮完整 delta 链必须通过的用例。
2. **F-02（P1，R20）裁决**：桥只信任派发时固定下来的命令参数，并封死「参数加载工作区代码」的入口。
   在既有的路径与模块检查之外：拒绝 `--flag=值` 形式中值落在工作区内的参数；拒绝 `-c`、`--eval`、
   `--script` 这类会执行代码的开关；对无法识别的开关按「可能加载代码」处理——宁可拒绝启动评审、
   写一条可区分的失败回执，也不放行。**不改通道配置语义、不改配置文件、不加白名单文件。**
3. **F-11（P2，R18）**：进程内 runner 不再在请求期替换类或模块属性；改成模块加载时安装一次、
   按线程或按调用上下文分发。测试覆盖两个派发交叠时互不串用、结束后不留包装器。
4. **F-12（P2，R21）**：活跃计数递减后若条目数仍超过上限，在同一把锁内淘汰已无活跃引用的条目；
   补一条「257 个实例高峰后回落到上限内」的用例。

## 规模与门禁

- 通道文件现在 **1413/1415** 行：净增不超过 2 行，且必须先用删除换出来。腾行不许删判据。
- worker 与提示词两个文件保持不超过 400 行，净增 0。
- 先红后绿；红证必须早于实现文件。
- 回归跑道原样跑；架构检查必须干净。
- 自审走桥，轮次 1 到 3。
- **红线**：某条 P1 若无法在「不放宽判据、不新增存储、不扩写集」的前提下收口，写清卡点停下，
  不许为了评审好看删断言或改判。这是介入后的最后一次自动重派，再超就转人工封锁。

## 只读引用

- src/codist/review_channel.py
- src/codist/worker.py
- src/codist/worker_prompt.py
- tests/test_review_bridge.py
- reviews/D-978f6b59194f46f8be60688ad5481fc1-r3.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0045", "T01", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0045/T01/task_guidance.md").stat().st_size, "bytes")
