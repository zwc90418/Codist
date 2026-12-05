# DRW-0058/T03 施工合同（禁止写集口径，无允许写集）

本班职责：按图纸 `drawings/DRW-0058.md` 的 **T03 段**逐条落地。`steps[].run` 里的 `C-06 / C-07 / C-08` 就是验收命令，
`AC-228/c1..c3` 就是判据原文。只做这一段，不顺手改别的。

前置：`T01/T02/T04` 已受理；`DRW-0056` 已关图，`DRW-0058` 已激活 `T03`；PRD 钉 `rev52`（`hash 8b10072b…`）。
开工先跑 `{python} -m codist.next`、`git log -1`、`git status --porcelain` 自查。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
E:\python\python.exe -X utf8 -m unittest <模块>
```

解释器一律 `E:\python\python.exe -X utf8`（本机没有 `py` 启动器，裸 `python` 不保证是同一个）。命令文本里仍写 `{python}`。

## 1. 写权口径（REQ-161 / AC-187：**只给禁止写集，不给允许写集**）

**允许**：除下面禁止写集之外的任何路径——新建模块、拆业务代码、补测试夹具、修受影响的既有用例，都不需要先问，
也不需要它们在 `declarations` 里出现过。图纸的 `declarations.writes` 只用于**影响面评审**，不作允许写集拦截。

**禁止写集（硬，违反即拒收）**

| 路径 | 为什么 |
|---|---|
| `ledger/**`（含 `HEAD.json`、`.lock`） | 账本只许工具写 |
| `arch/**`（含 `REGISTRY.json`、`ratchet*.json`、`impacts/**`） | 架构制品 |
| `drawings/*.md`（正本）、`drawings/*.json`、`drawings/REGISTRY.json` | 图纸机器块只许校验器写 |
| `reviews/**`、`OWNERS.json`、`.codist/agents.json` | 评审与授权面 |
| `docs/plan.milestones.json`、`docs/PROGRESS.md` | 生成物 |
| `src/codist/review*.py` | 并行图 DRW-0056 的写集，**本任务不得碰** |

## 2. 交付物（照图纸，别扩，别缩）

| # | 路径 | 形状 |
|---|---|---|
| D-15 | `src/codist/cross_dispatch_prior.py`（新建） | service 模块 ≤400 行：**只读**扫描同任务已落盘报告与已验证派发事件；工具确定性判定「最近一份报告」；拒绝显式指定更早报告（`E_FIELD_OUT_OF_RANGE`）与跳过中间轮次（`E_REVIEW_RECORD_STALE`）；**零改写报告正文** |
| D-16 | `src/codist/dispatch.py` | 791 → **≤799**（净增 ≤+8）：暴露薄入口 `select_cross_dispatch_prior`，委托给新模块 |
| D-17 | `src/codist/submit.py` | 719 → **≤726**（净增 ≤+6）：薄接入 `verify_prior_continuity`，只读核验；**不改** `code` 三栏与 `exits[]` 语义 |
| D-18 | `tests/test_m10_cross_dispatch.py`（新建） | 离线测试，逐条覆盖 c1/c2/c3 正反例与「只读不变性」 |

## 3. 语义（AC-228 原文）

- **c1**：新派发接受**同一任务最近一份已落盘报告**作为 delta 前报。绑定四元组必须精确：`(报告路径, report_sha256, dispatch_id, round)`；判定由**工具**做，不由调用方说；已落盘报告**零字节改动**；`code` 三栏与 `exits[]` 语义不变。
- **c2**：显式指定同任务**更早**的一份报告 → 拒绝，码 `E_FIELD_OUT_OF_RANGE`，消息里要点出工具判定的最近报告。零报告写入。
- **c3**：跳过应承接的中间轮次 → 拒绝，码 `E_REVIEW_RECORD_STALE`。两种都要覆盖：① 同一派发内跳轮；② 跨派发跳过已落盘的中间派发轮次。已落盘报告只读不变。

「已落盘报告」与「已验证派发事件」的既有形态由你从 `src/codist/dispatch.py`（`DispatchSpec`、`dispatch_id`、`round`、`write_excerpt`）与 `dispatch/**` 的真实目录读出来；不要发明新格式，也不要新增账本事件类型。

## 4. 判据（三条命令，测试名写死）

```powershell
E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report
E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report
E:\python\python.exe -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round
```

三条都必须 exit 0。测试必须在**隔离根**里造真实报告与事件（`TemporaryDirectory` + 真实文件字节），不许 mock 掉选报告的那一层。

## 5. 必须有反例，且每条都要能变红

每个判据都要有「把守卫改坏 → 该测试变红 → 改回」的变异证据，报告里给命令与红名：

- 把「工具判定最近」改成「取调用方给的路径」→ c2 测试必须红；
- 把连续性校验整段注掉 → c3 测试必须红；
- 把 `report_sha256` 绑定去掉 → c1 测试必须红（改一个字节的副本必须被发现）。

## 6. 纪律

- 不许 git `commit/add/stash`；Git 只读。
- 不许削弱任何既有断言（禁 `skipTest`/`expectedFailure`/删断言/精确比对改 `assertTrue`）。
- 行数：新模块 ≤400；`dispatch.py` ≤799；`submit.py` ≤726；其它文件不得因本任务增长。
- 收尾自检：`E:\python\python.exe -X utf8 -m codist.drawing check drawings/DRW-0058.md --stage full --root .` 必须 `pass`；`git diff --check` 必须 0。
- 报告写 `dispatch/DRW-0058/T03/report.md`（**不要**写 `-o` 指定的那个路径，B21 已踩过）。结尾给 `STATUS: done | blocked`；blocked 时只写「哪条规则挡住哪个文件」，不自行改判据。
