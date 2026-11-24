
## 40. M9a 出图：DRW-0025 注册（2026-11-25T07:20+08:00）

### 40.1 从草稿到注册（六步，每步都有门禁）

| 步 | 动作 | 结果 |
|---|---|---|
| 1 | 把 `dispatch/M9/DRAW-M9A/DRW-0025.draft.md` 的 pin 升到 PRD rev40 / ARCH rev34 | 7 处 `"rev": 39`→40、1 处 `"revision": 33`→34、10 处 hash、正文表两行；其余字节不动 |
| 2 | 写成 `drawings/DRW-0025.md`，跑 `check --stage list` | **11 × `E_AC_CASE_UNPROVEN` + 17 × `E_AC_NOT_EXECUTED`**：草稿是照 rev39 的 AC 写的，rev40 重写了 AC-198…207 的 `criterion`/`cases`（30→46 案、命令也变了） |
| 3 | 派 `DRAW-M9A-FIX` worker（独立 DSH 会话，`deepseek-flash/high`）按 AC 文本重排归属并逐 case 对齐命令 | AC-198 主责 T03（c2/c3/c4/c6 属对账）、AC-202 主责 T06；19 个 case 的 `expected.run` 逐字对齐；两类 block 归零 |
| 4 | 写干跑记录 `dispatch/DRW-0025/dry-run.md`（`drawing_hash` 全 64 hex + 带时区 `at:` + 4 条缺口逐条处置） | `E_DRY_RUN_*` 归零 |
| 5 | 补 `confirmation`（绑 `drawing_hash=bfc7db20…`）+ 占位 `reviews/DRW-0025.rev1.placeholder.json` | `E_PLACEHOLDER_MISSING` 归零；`--stage list` **0 条 E** |
| 6 | `check --stage full` | `drawing.validated` **seq 425**，`drawings/REGISTRY.json` 收录；产物 `drawings/DRW-0025.rev1.json` 与 `drawings/archive/DRW-0025.rev1.md` |

**worker 的一处诚实反驳值得记**：我在任务书里要求"每个 AC 只由一个 task 认领"，它回来说**做不到**——
`drawing_graph.check_traces` 要求每个 task 至少 1 个 `ac_ref`，而 6 个任务只有 4 条 AC，鸽笼原理下至少 2 条 AC
必须双认领；它保留了最小双认领（T02/T03、T01/T06），但把"证全每个 case"的责任唯一落到下游（T03/T06），
上游只写"由下游收口"而**不写假执行**。这比硬凑一 AC 一 task 更对——记下来，下张图（M9b，6 条 AC / 6 任务）同样适用。

### 40.2 注册触发的连锁（都是"只能加宽"）

- `review_debt` 立刻要求登记：`E_REVIEW_DEBT_COVERAGE 已注册图纸 DRW-0025 不在债务清单里` → 债 **33 → 34**、未清 **7 → 8**
  （`DRW-0025 rev1` 占位，due 2026-12-31，并入 M9 收口批）。
- `codist.impact check` 立刻报 `E_IMPACT_PRD_FLOOR`：DRW-0025 钉了 (PRD rev40, ARCH rev34)，于是进入该对的**候选影响集**，
  而 `affected.drawings=[]`、`affected.modules=[]` 低于候选 → 按工具口径**只能加宽**。
  重记的是**新 revision**：`arch/impacts/PRD-0001.rev40__ARCH-0001.rev34.r2.json`（revision 2，level 仍 minor，
  affected 变成 `drawings=[DRW-0025]`、`modules=[supervisor, supervisor_budget, supervisor_config,
  supervisor_loop, supervisor_queue, supervisor_reconcile, supervisor_wake]`）。r1 保留为历史，不覆盖。
- `codist.plan --check` 报 `E_PROGRESS_STALE`（图进了派生表）→ `plan --write` 重生成 `docs/PROGRESS.md`。

**教训**：**注册一张图 = 一次影响面事件**。以后先把 impact 记录的 `affected` 写成"含本次要注册的图纸"，
省一轮 `E_IMPACT_PRD_FLOOR` 重记；但"只能加宽"意味着**先记窄再补宽是允许的**，反过来不行。

### 40.3 下一步

`dispatch/DRW-0025/T01…T06` 逐任务派工（独立 DSH 会话），验收看 `report.md` + 证据文件，代码评审 `P0/P1=0`；
六任务完工后 `closure check --milestone M9`，再出 M9b（`DRW-0026`）。
