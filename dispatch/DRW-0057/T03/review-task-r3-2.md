# 独立复审任务：DRW-0057 / T03 r3 第 2 轮（针对 `astra-r3.md` 四条 finding 的修复复核）

## 评审角色与边界（必须遵守）
- **只读评审**：只读仓库文件（含 `git --no-replace-objects show`、文件修改时间查询等只读命令），**不得修改任何文件，不得运行测试套件或子进程收口命令**。
- 结论首行必须给出 `VERDICT: pass` 或 `VERDICT: fail`，次行给出 `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`。

## 必读对照材料
1. 上一轮评审原文：`dispatch/DRW-0057/T03/astra-r3.md`（P0=0, P1=2, P2=2）
2. 本轮修改后的三份许可文件：
   - `src/codist/closure_debt.py`（实测 428 行，≤ 430 且 ≤ 450）
   - `tests/test_m10_debt.py`（实测 649 行，≤ 650）
   - `docs/M10A-debt-reconciliation.md`（57 行）
3. 参照：`dispatch/DRW-0057/T03/astra-r2.md` §CHECKED（关于共享工作树中其他任务未提交改动的归属口径）

## 针对 `astra-r3.md` 4 条 Finding 的逐条复核清单

### 1. [r3 P1-1] 写集归属核验（请核对文件 `LastWriteTime` / `stat`）
- 本仓处于 M10A 多任务并行未提交工作树（施工合同明令 worker「不 Git」，且禁止 `reset/checkout/clean` 覆盖他人改动），`git status` 中的 `plan_inputs.py`（T03 r1/r2，LastWriteTime `2026-11-30 22:46:49`）、`closure.py`（T05/T14，`2026-12-01 15:24:40`）、`evidence_waiver.py`（T05，`2026-12-01 12:41:27`）、`ledger/current.jsonl`（督导派工前，`2026-12-01 16:12:34`）、`prd/PRD-0001.md`（`2026-11-30 19:29:25`）以及 `drawings/`、`arch/`、`reviews/` 均为 **T03 r3 启动（`2026-12-01 16:12:42-05:00`）之前**其他已完成任务与督导写入的存量工作树状态，T03 r3 全程未触碰其中任何字节（与 `astra-r2.md:25` 的归属判据一致）。
- 请直接用只读 `stat` / `Get-Item` 核对上述文件与本轮写集三文件（`closure_debt.py`、`test_m10_debt.py`、`M10A-debt-reconciliation.md`）的修改时间，确认 T03 r3 本轮没有越界写入任何非许可文件。

### 2. [r3 P1-2] C-10 机器码不再被改写
- `src/codist/closure_debt.py` `check()` 中，`prd_check_exit != 0` 时解析 `prd check` stdout 的 JSON 列表，提取所有 `severity == "block"` 且含有效 `code` 的 finding，**原样保留真实机器码**（如 `E_PRD_BASELINE_OVERDUE`）写入 `report["findings"]`，仅在非 JSON 或无 block 条目时回退 `E_FIELD_OUT_OF_RANGE`。
- `tests/test_m10_debt.py` `test_prd_check_green_at_close` 改为直接断言 `{f["code"] for f in result["findings"] if f["subject"] == "prd/PRD-0001.md"}` 包含 `"E_PRD_BASELINE_OVERDUE"`，不再用 `str(findings)` 子串蒙混。

### 3. [r3 P2-1] 46 条历史占位逐键覆核
- `tests/test_m10_debt.py` `test_each_due_debt_disposed` 构造全部 46 个独立占位键集合 `all_hist_keys`（`DRW-0001`…`DRW-0046`）：
  - 修改全部 46 条 `reason` 后，断言命中 `"REQ-187"` 的 `subject` 集合**精确等于全部 46 键**；
  - 将全部 46 条的 `due` 同时写入临时冻结快照（严格 46 条占位）与活表为 `"2026-02-30"`（无 REQ-187 漂移遮挡），断言命中 `"day is out of range"` 的 `subject` 集合**精确等于全部 46 键**。

### 4. [r3 P2-2] 受理链独立性变异证据
- `test_prd_same_debt_red_to_green_rejects_neighbor_and_shortcuts` 与 `test_vacuous_or_substituted_command_cannot_clear_run_debt` 均显式传入 `accepted=False`，并在调用 `self.verify()` 前断言 `self.ledger.verified_events()` 中**不存在任何 `task.accepted` 或 `review.received` 事件**，验证真实 PRD 契约债与已注册非空洞 `run_debt` 命令在不依赖任何受理链时均可经现场核验 `cleared`；同时 `test_each_due_debt_disposed` 保留 `accepted=True` 造假反例，证明双角色事件齐全但缺陷未修时仍 `blocked`。

## 期望输出格式
1. `VERDICT: pass|fail`
2. `COUNTS: P0=... P1=... P2=... P3=...`
3. `FINDINGS`（若无写 `none`）
4. `RECHECK`（逐条核销 r3 的 4 条 finding、核对最终行数与无回归）
