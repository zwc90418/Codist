# M4 收口路线（2026-11-06，督导）

> 目标：把 M4 推到 `closure check --milestone M4` 可收口，并写 `milestone.closed`。
> 授权：operator 2026-11-06T00:35 委托督导代签 ARCH / 里程碑 / 图纸（`dispatch/M4/operator-auth.md`）。
> 方法：每轮一个施工会话 + codex 只读评审（`gpt-6-astra` / `high` / `P0=0 P1=0`）；督导复核、写账本、提交。

## 0 M4 判据（收口时逐条核对）

| # | 判据 | 机器证据 |
|---|---|---|
| 1 | M4 的 12 条 REQ 全部有已注册图纸与任务证据：REQ-72、91–101 | `closure check --milestone M4` → `gaps:[]` |
| 2 | 17 条 AC（AC-91、110–125）的 verify 测试真实存在且通过 | 各测试模块 + `docs/closure/M4.json` |
| 3 | 设计链顺序成立：ARCH 已注册且签字 → 里程碑确认引用它 → 图纸 pin 它 | `arch check` / `milestones check` / `drawing check --stage list` 全 0 |
| 4 | 影响面三档 × 四通道 × 制品类型矩阵、占位正反例、回滚/快照/层/签字 | AC-110…125 测试 + codex |
| 5 | 评审占位可枚举；历史评审债务有 owner/到期 | `reviews/*.placeholder.json`、`reviews/REVIEW-DEBT.json` |
| 6 | 整轮离线可复跑 | `closure check` + 全量 `unittest discover`（0 skip） |
| 7 | 收口后 `event_digest_matches:true`、`gaps:[]` | `closure confirm --milestone M4` |
| 8 | codex 无未处置 P0/P1；文档（TODO/HANDOFF/设计）同步 | `dispatch/M4/A6/codex.md`、提交 |

## 1 轮次

| 轮 | 内容 | 交付物 | 账本预算 | 状态 |
|---|---|---|---|---|
| **A2** | M4.2 设计链契约：`arch@3`/`plan-milestones@2`/`impact@1`/`placeholder@1`；ARCH rev4 候选；影响面/占位/债务记录；16 个 AC 测试 | `dispatch/M4/A2/**`、`src/**`、`tests/**`、`arch/impacts/**`、`reviews/**` | 施工侧 0；督导 **+2**（`arch.registered` rev4、`milestones.confirmed` rev10） | 已完成（`9340847`） |
| **A3** | 欠账清理：夹具隔离 (b)（扩 `closure._needs_isolation`）+ `#39` 通用判据（machine run 不得只绑 `--help`/裸模块）+ 3 条存量枚举豁免（`drawings/RUN-DEBT.json`）；**0 事件** | `src/codist/{closure,drawing_task,drawing_codes,drawing_checks,drawing,run_debt}.py`、`docs/DRAWING-CODES.md`、测试 | 0 | 已完成（`16d479b`；2104 tests） |
| **A4** | M4 图纸 1–2 张（`@6`，pin ARCH rev4），覆盖 12 REQ/17 AC；用 `baseline` 任务记录 A2 已交付行为，另设集成/收口任务；`docs/closure/M4.json` 草案；补 `tests/test_artifact_review.py`（AC-91） | `drawings/DRW-001{4,5}.md`、`dispatch/M4/A4/**`、`docs/closure/M4.json` | 督导 **+1..2**（每图 `drawing.validated`） | 已完成（`8b4ce6d`；DRW-0014 seq173） |
| **A5** | M4 任务施工/证据：逐任务跑 `expected` 命令、写 receipt、修缺口；codex 评审 | `dispatch/DRW-0014/T0*/receipt.md`、`dispatch/M4/A5/**` | 0（图纸不动） | 已完成（`aec724d`；8 份收据，42/42 exit 0） |
| **A6** | M4 收口：`closure check` 修 gap → `closure confirm M4`；codex 复核；文档同步；提交 | `dispatch/M4/A6/**`、`docs/closure/M4.json`、`docs/{TODO,HANDOFF_TWO_MACHINES}.md` | **+1**（`milestone.closed`；若需重收口另计） | 已完成（`8b4ce6d`；seq174） |

实际总账本：**176**（170 + A2 的 2 + A4 的 1 + A6 的 1 + A3/A7 后证据漂移两次重收口 2）；每轮开工前按实测重报。

## 2 轮次交接约定（每轮都适用）

1. worker **不写真实账本、不提交 Git、不改已注册产物**；注册/确认/提交由督导做。
2. worker 必须自己跑 codex 到 `P0=0 / P1=0`；收据 `codex.md` + 轮次存档；配额 403 停。
3. 每轮 `report.md` 必须能让督导逐条复跑；不得用“声明”代替命令输出。
4. 督导复核顺序：`git diff` 逐文件 → 关键命令复跑 → 账本行数 → 候选提升 → 注册 → 全门禁 → 全量测试 → 提交。
5. 代签引用：`operator@2026-11-06T00:35+08:00:authorize-M4-close#delegate-sign`；每次在 `dispatch/M4/dispatch.md` 记对象/revision/hash/seq。

## 3 已知取舍（不藏）

1. **A2 的施工早于 M4 图纸**：本轮是“先补契约、后补图纸”，M4 图纸会用 `baseline` 任务如实记录既有行为，并在 A6 收口记录里写明；不把 A2 伪装成图纸任务。
2. **M2/M3 的 `event_digest_matches:false`**：append-only 的预期行为，**不重收口**（M4 收口后 M3 也不再是最新）。
3. **ARCH rev4 只增不删**：保证 6 张 `@6` 旧图在生效点豁免下不变红；如 rev4 必须删/改模块，先报 blocked。
4. **历史评审债务不冒充已评审**：12 张图、ARCH rev3、PRD rev19 的未评审项进 `REVIEW-DEBT.json`，M5 补审。
5. **夹具隔离选择 (b)**：0 事件、不改图纸；代价是 `closure` 证据摘要可能变化，A3 收据要给出改前/改后 digest 对比。
6. **AC-91 的 `tests/test_artifact_review.py` 目前不存在**：A4 补；若不补，M4 收口缺一条 AC。

## 4 数字基线（每轮更新）

| 项 | 收口实测（2026-11-06） |
|---|---|
| 账本 | **176**（seq171 ARCH rev4、seq172 plan rev10、seq173 DRW-0014、seq174 `milestone.closed`、seq175/176 两次重收口） |
| PRD | rev19（101 REQ / 125 AC） |
| 计划 | rev10（`@2`） |
| ARCH | rev4（`@3`，pin PRD rev19） |
| 测试 | **2104**（A3 后；A5b 复跑同为 2104） |
| 图 | **13 张**（7 张 `@6`：DRW-0001/0002/0003/0011/0012/0013/0014） |
