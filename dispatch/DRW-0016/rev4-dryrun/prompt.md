# 任务：DRW-0016 rev4 的干跑（只读，不改任何文件）

你是本仓库的施工干跑者，**没有出图上下文**。本轮只读：**除下面这一个文件外不许写任何文件**——
把干跑报告写到 `dispatch/DRW-0016/rev4-dryrun/report.md`（目录不存在就建），同时在回复正文里给出同样内容。
REQ-44 要求图纸签署前有一次这样的干跑。

## 0 环境

- 仓库根 `F:\codist`；解释器 `py`，命令前设 `$env:PYTHONPATH='src'` 与 `$env:PYTHONIOENCODING='utf-8'`。
- 你可以跑**只读**命令：`py -m codist.drawing check <file> --stage list`、`py -m codist.prd check ...`、
  `py -m unittest tests.<模块>.<类>`（单类可以，别跑全量套件）、`py -m codist.closure check --milestone M5C`。
- 不许改文件、不许 `git` 写操作、不许跑 `discover` 全量套件（会挂几分钟）。

## 1 你要读的东西

1. `drawings/DRW-0016.md`（当前 **rev3**，`@7`，12 个任务、44 步、22 REQ / 22 AC、98 条 case）
2. `prd/PRD-0001.md` 里被它认领的部分：REQ-108…115、REQ-116、REQ-127…139，以及
   AC-132（**rev31 刚改过：c5=缺三轴的 @1 必须被拒、新增 c6=合法 @2 带 pass-with-notes 可注册**）、
   AC-139、AC-140、**AC-141**（REQ-115 的第二条 AC，rev3 漏认领）
3. `arch/ARCH-0001.md`（rev17，只换 pin）、`docs/MILESTONES.draft.md`（rev22）

## 2 下一版（rev4）计划做的 7 处改动，请逐条判断

| # | 改动 | 目的 |
|---|---|---|
| 1 | 图级与 12 个任务的 `traces.prd` 全部钉到 **rev31**，`architecture.arch` 钉到 **rev17** | 跟上游事实 |
| 2 | `scope.ac_refs` 加 **AC-141**，T01 的 `traces.ac_refs` 也加 | rev3 漏认领（REQ-115 的第二条 AC 没进 scope 与任务） |
| 3 | T01 新增一步 **C-05**：`{python} -m unittest tests.test_m5b_checks.ManualPolicy`，intent=green，expect 点名 AC-141/c1…c5 | 让 AC-141 有施工证据 |
| 4 | T01 的 **C-01** 命令从 `closure check --milestone M6` 改成 `closure check --milestone M5C` | 现在这条是**自指**：M6 收口时 `closure check --milestone M6` 不能把自己的收口当证据，会被 `self_skipped` 并永久留一条缺口 |
| 5 | T02 的 **C-01** expect 从 c1…c5 改成 **c1…c6**，`do` 文案点明 c5=缺轴拒绝、c6=带债注册 | 跟上 rev31 的新 case |
| 6 | §5「已知边界」删掉 AC-132/c5 的债段，改写成本轮的两处调整（C-01 去自指、AC-141 认领） | 图纸事实与正文一致 |
| 7 | 12 条横切 AC（AC-22/26/27/28/40/41/42/43/46/47/48/73）不并入本图，由新图 DRW-0019 承接 | 本图已 12 任务/44 步，再翻倍会让每轮评审变贵 |

## 3 请回答这五件事（这就是干跑产物）

1. **任务边界**：rev4 的 12 个任务各自「做什么 / 不做什么」是否还清楚？第 3 条把 AC-141 放进 T01 是否
   越界（T01 的原职责是 cases 契约与逐条执行，AC-141 是 command/manual 边界）？
2. **判据映射**：第 3、4、5 条改动之后，T01/T02 的 `expected`、`done_when.evidence/fail` 是否需要跟着改？
   若要改，指出具体要改哪几条，否则会留下「判据没覆盖新步」的洞。
3. **可执行性**：`{python} -m unittest tests.test_m5b_checks.ManualPolicy` 现在跑是什么结果？
   `tests.test_m5b_checks` 里到底有没有 `ManualPolicy` 这个类？如果实现要新写，写进已存在的测试文件
   会不会被 `E_CREATED_COVERAGE` 的方法级 AST 判据挡住（读 `src/codist/drawing_checks.py` 里
   `check_created_coverage` 的实现回答，不要猜）？
4. **缺口**：rev3 里还有哪些地方与 PRD rev31 / ARCH rev17 已经不一致（例如正文里写死的 rev 号、case 计数、
   「c1…c5」这类文字）？逐条列出文件与行号。
5. **风险**：第 4 条把 C-01 指到 M5C，会让 M6 的收口依赖 M5C 的收口判据（M5C 现在 `closure check`
   退 0、缺口 0）。你认为这是可接受的证据替代，还是应该造一个沙箱里程碑夹具？给一个明确建议与理由。

## 4 输出格式

直接回复，标题固定为 `# DRW-0016 rev4 干跑报告`，然后四节：
`## 1 结论`（3–5 行，含「rev4 能不能签」）、`## 2 任务边界`、`## 3 判据与可执行性`、
`## 4 缺口与风险`（每条带文件:行号）。不要写文件，不要提交。
