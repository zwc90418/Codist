# 裁定二（督导，2026-11-25T09:05+08:00）：8 条红的处置

你的第二轮 `PROPOSE: repair` 成立。按下面办，**不要再问**。

## 1. capability baseline（授权你改）

- 允许改：`docs/capability-baseline.json`（补 4 条：`cli:codist.supervisor`、`cli:codist.supervisor#opt:--json`、
  `#opt:--project`、`#opt:--root`；`ratchet.total` 459 → 463）、
  `tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST`、
  `tests/test_capability_claim_binding.py` 的计数与摘要。
- `claimed_by` 一律写 **`infrastructure:DRW-0025/T01`**，`owner=supervisor`，`due=2026-12-31`。
- **不许**顺手改别的条目、不许降低 `ratchet` 语义（只许把新能力加进去，已有条目一个不动）。

## 2. gate 三分类（授权你改）

- 允许改：`tests/gate_remedies.py` 的 `STATE_GATES` / `CORRUPT_ENV`、`tests/fixtures/emitted-codes.json`
  以及必要的 `tests/test_gate_liveness.py` 冻结摘要。
- 5 个码的分类原则：`E_SUPERVISOR_ALREADY_RUNNING`、`E_SUPERVISOR_QUEUE_INVALID`、
  `E_SUPERVISOR_QUEUE_CYCLE`、`E_SUPERVISOR_WAKE_INVALID`、`E_SUPERVISOR_BUDGET_ACTION`
  都是**输入/状态类拒绝**（不是环境损坏）→ 按现有三分类里"可修复的输入/状态"那一类登记；
  每个都要能落到一条可执行 `fix`。分类拿不准的，按现有同类码照抄并在报告里点名你参照了哪个码。

## 3. ARCH 那条（`E_ARCH_MODULE_UNMAPPED`）：**不要动**

`supervisor.py` / `supervisor_config.py` 在 ARCH rev34 是 `planned`，转正 + 棘轮重冻属 **M9 收口批**，
提前出 rev35 会把已注册的 DRW-0025 的 `arch` pin 顶旧（要连带 amend 图纸），代价大于收益。
**你现在只做 1 和 2**，然后把全量套件重跑一次，把**剩余红的精确名单**（测试名 + 失败断言原文）
写进 `dispatch/DRW-0025/T01/blocked.md`。如果只剩 ARCH 这一类，就明确写
`剩余红: <n> 条，全部属 E_ARCH_MODULE_UNMAPPED 类别（M9 收口批处理）`。

## 4. 报告

- 若重跑后**全绿**：写 `report.md`（`STATUS: done`）。
- 若只剩 ARCH 类红：**照旧不写 `report.md`**，把 `blocked.md` 更新成最终态（含剩余清单）。
  督导会决定"先提交 T01 代码 + 把这批红挂到收口批"还是"提前出 ARCH rev35"，**不用你决定**。

## 5. 时间纪律

你已经跑了 6 轮评审 + 4 次全量套件（每次约 22 分钟）。**本轮只允许再跑一次全量**。
若这最后一次仍有非 ARCH 类的红，直接停手写 `blocked.md`，不要开始第 2 次修复循环——把红单交给督导。
