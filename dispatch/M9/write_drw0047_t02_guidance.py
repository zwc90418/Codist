import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T02 重派：两处基线回归已并入你的写集

## 你的 propose(repair) 采纳

零改动基线的两组红测都核实了，确实不修就过不了 C-07、C-08、C-10、C-11。图纸已升到 rev3：这两处修复现在
**在你的声明写集里**，不必再申请。

## 一、基线回归 A：`src/codist/review_channel.py` 取组口径

- 现象：legacy `reviewers.json` 与仓库根下的 agents 配置并存时，`_allowed_groups` 取的是后者的组，
  而 `probe()` 报的是 `reviewers.json` 的 kind（`fixture`）。两者不一致 → 合法代码评审被判
  `malformed_report` → wake 套件 25 失败 2 错误、p2 债跑道 5 失败。
- 要求：让 `_allowed_groups` 与 `probe()` 用同一优先级（legacy 存在时以 legacy 的 `kind`、`provider`、`model` 为准），
  只改这一处判断，不要新增开关、不要动回执字段。桥模块当前 1402 行、上限 1415，**净增必须 ≤0**。
- 这条改的是 T03 已验收的模块：只允许改取组口径这一处，别碰其它逻辑与既有断言。

## 二、基线回归 B：`tests/test_supervisor_preview.py:407`

- 现象：该断言仍要求 DRW-0045 之前的自评审指引文案，而 `src/codist/worker_prompt.py` 已改成宿主执行自评审。
- 要求：**只把这一条断言的字面量同步成新文案**（例如包含 `Self-review is host-executed` 与
  `review-request-<round>.json`），断言条数、检查意图、其它断言一律不动；不许删、不许放宽。
- 这是本图记在案的一处例外，理由写进回执：文案是 DRW-0045 有意改的，测试字面量滞后。

## 三、然后回到 T02 原定流程

两处基线转绿后，按原计划先红后绿把 8 条督导面债清完：
`supervisor_authority` 的 F-11、`supervisor.py` 的 F-12 与冷接管、`supervisor_adhoc` 的冻结停机与有界审计与投影降级、
`next` 的读图有界；每条债都要有能失败的新用例与证据。

## 四、边界

- `src/codist/supervisor.py` 当前 400 行、上限 400：净增必须为 0，用替换既有分支的方式改。
- 本图禁写的两个督导模块（唤醒与预检）一个字都不能改。
- 四条只读回归跑道里，除上面点名的那一条断言行以外，其它一律只跑不改。
- 先红后绿；红证落在本任务目录的 `run/` 下，且必须早于被改实现文件的最后修改时间。
- 自评审走宿主桥；报告只在评审落地后写；每个门禁行首列只写门禁编号，同行恰好一个证据文件、一个退出码、一个 sha256。
- 不做 Git 写操作，不改账本、图纸、评审记录、队列或注册确认。
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T02", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T02/task_guidance.md").stat().st_size, "bytes")
