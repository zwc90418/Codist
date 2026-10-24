# T04 复核：字段认领与注册前八问

> 对象：`dispatch/DRW-0002/T04`（rev14，seq 60）；基线 `3fbc183`（派工时 HEAD）。
> **结论：实现通过；AC-80 / AC-58 有 3 条缺口不能在本轮关闭（2 条合同级、1 条需求级），全部挂 rev15/PRD rev12。**
> 整体审查（codex 第 3 轮）判"不能收"，我复核后把它的 7 条拆成：4 条实现缺陷（本轮修完）、2 条合同级、1 条需求级。

## 1. 独立复跑

| 项 | 结果 |
|---|---|
| `unittest discover` | **596 OK，0 skip**（591 → 596，R2 加了 5 条） |
| `drawing check` DRW-0002 / DRW-0001 | pass / pass |
| `--stage list` | pass（不写盘） |
| `plan --check` / `ledger verify --full` | 0 / 0（事件 60，+0） |
| `scope_drift` 自审（`3fbc183..HEAD`） | **1 条**，且是 C-05 的授权跨任务改动（`tests/test_ownership.py`），其余 0 |
| `dispatch/M1/manual.jsonl` | 12 条、7 字段、全 `open`、`by/at/evidence` 空、AC 集合与 PRD 的 12 条 manual 一致 |

## 2. 我自己的变异测试（不是它的收据）

| 变异 | 结果 |
|---|---|
| 删掉一问 | `E_CHECKLIST_MISSING` |
| 答案留空 | `E_CHECKLIST_MISSING` |
| 指到不存在的 DEC / AC | `E_CHECKLIST_DANGLING` |
| `intent=yellow` | `E_TYPE_MISMATCH`（闭集外值） |
| `intent=red` 但 `expect_exit=0` | `E_RED_EXPECT_ZERO` + `E_RED_NO_EXPECT` |
| `intent=red` + `expect_exit=1` 且无 `expect` | `E_RED_NO_EXPECT`；补 `expect` 后干净 |
| `prerequisite=task_blocked(T01)` / 未知 id | `E_PREREQUISITE_UNKNOWN` |
| `manual.jsonl` 缺字段 / `due` 过期 / `status=pass` 但签名为空 | `E_FIELD_MISSING` / `E_FIELD_OUT_OF_RANGE` / `E_FIELD_OUT_OF_RANGE` |

## 3. codex 第 3 轮 7 条的处置

| # | 条目 | 判定 | 处置 |
|---|---|---|---|
| 4 | `REQ-610` / `DEC-010` 被截成短编号 | 实现缺陷（p2） | **R2 已修**：整串匹配，判 `E_CHECKLIST_DANGLING` |
| 5 | 里程碑表缺失/坏 JSON 时跳过校验 | 实现缺陷（p2） | **R2 已修**：按 `E_PREREQUISITE_UNKNOWN` 拒绝 |
| 6 | `due` 过期只对 open 判 | 实现缺陷（p2） | **R2 已修**：任何 status 都判 |
| 7 | 测试拿实现常量当预期 | 测试口径（p3） | **R2 已修**：golden 字面量 |
| 1 | 八问整套缺席可通过 | **合同级**（p1） | 挂 rev15：新建 `@2` 图至少一套覆盖全图的八问；历史已注册图按明确边界兼容 |
| 2 | 字段认领可被本图自己关掉（`contracts` 开关） | **合同级**（半个 p1） | 挂 rev15：与 #1 一起定"哪些图受 AC-58 约束"，然后删开关 |
| 3 | "每个必填字段"只覆盖一部分（10 个字段没认领） | **需求级**（p1） | 挂 PRD rev12 / 图纸 rev15：补认领或从必填里去掉 |

## 4. 为什么这 3 条不能在本轮关

它们都要求改合同（`drawings/**`）或 PRD，而**新版本注册被门禁锁死到 T09**（六项检查器齐了才能注册新版本）。所以这一批只能攒着，T09 后一次 rev15（+ 可能的 PRD rev12）。这是已经登记过的结构约束（`T01/review.md` §3、inventory #17）。

## 5. 挂账（新增）

| # | 事项 | 到期 |
|---|---|---|
| G-29 | 八问与字段认领的**适用面**（哪类图必须回答；整套缺席怎么办） | rev15 |
| G-30 | `(TOP_REQUIRED ∪ TASK_REQUIRED)` 里 10 个字段（`forbidden`、`touches` 等）没有 REQ 认领 | PRD rev12 或 rev15 |
| G-31 | AC-79「没有记录时注册被拒」仍无判据（原计划"交八问兜住"**不成立**：八问本身可缺席） | rev15 |

## 6. 对 T05 的约束

1. 检查器签名 `check(block, findings, root)`；`prd_revision#check_milestone` 要按三参写。
2. 码名以 `docs/DRAWING-CODES.md` 为准；`E_MILESTONE_*` 已在表里。
3. 收据带 `scope_drift` 自审（基线=派工时 HEAD）。
4. 不许动共享夹具、`drawing.py`、`tests/test_check_registry.py`。
5. 若 `check_milestone` 需要判"钉旧版 PRD 的已注册图仍通过"（AC-54），必须用隔离副本，别在真仓库造 PRD rev2。
