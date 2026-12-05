import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T03 收口轮：口径已收窄，只收两条 P2

## 本班职责

`T01` 已按旧口径落地五条桥修复并留下完整证据，本轮不重做那五条，只做两件事：
收掉评审留下的 `F-04` 与 `F-06`，并把整条桥套件跑回全绿。

## 一、起点（不要重做）

- `T01` 的五条修复已经在工作树里：同字节重投的显式拒绝回执、`completed` 前的 rubric 结构校验、
  32 MiB 边收边停、冷恢复回执改建议 propose、取消与有界返回。
- 退出确认的口径已经由图纸 rev2 收窄：可杀路径与响应取消的 runner 必须确认退出后才返回终态；
  非协作 runner 在有界宽限后返回，回执如实带 `runner_exited=False` 并写明原因，取消围栏阻断它事后发布。
  这就是现状，不要改回"必须等到线程退出"。
- 别改动那五条的既有断言；桥套件里已有它们的新增用例。

## 二、F-04（P2，要修）

快照生产路径现在按 `unittest.mock` 的内部属性（`_mock_wraps` 一类）切换分支，转发型替身能让真实生产者
先跑完再检查字节上限。改成不依赖测试替身内部结构：无论 `subprocess.run` 是否被替换，越限都在写满临时
目录之前被拒绝，并且仍走既有的 `OSError` 拒绝类。
如果某条既有用例把替身打在会被新路径绕过的点上，只改替身落点、断言逐字不动，并在回执里逐条说明。

## 三、F-06（P2，要修）

请求锁内的最终证据核验（轮内束、各 changed 源码快照、前轮报告）现在是无界读取。给它加累计读取预算
或等价时限，超限按既有拒绝类收尾，不要读到内存里再判。

## 四、行数预算（硬约束）

桥模块现在 1410 行，上限 1415 行，并且本轮净增必须为零或负：先腾后增，腾掉的行只能来自被判定为缺陷的
分支，不得为了凑行删断言。超了就先腾再跑。

## 五、F-05 是已登记的图纸例外（不要动）

三处旧测试的报告夹具迁移到 `_valid_stub_report` 是结构校验强制后的必要适配，本图已登记为图纸例外。
不要回退生产校验，也不要把夹具改回两字段。

## 六、证据与收据

- 先红后绿：先加两条会失败的用例（转发型替身下的限额、锁内的读取预算），红证落在本任务目录的 `run/` 下。
- 红证必须早于所有被改实现文件的最后修改时间；不要事后补采。
- 报告里每个门禁行首列只写门禁编号，同一行恰好一个证据文件、一个退出码、一个 sha256。
- 回归跑道只跑不改；架构检查必须干净；既有断言不许删、不许放宽。

## 只读引用

- src/codist/review_channel.py
- tests/test_review_bridge.py
- dispatch/DRW-0047/T01/blocked.md
- reviews/D-7affa6f3df354a07bd91af4c2b3df562-r2.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T03", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T03/task_guidance.md").stat().st_size, "bytes")
