# 代码自评审任务（L1-BUDGET Round 3 — 终审）

你是只读代码评审员（不要跑完整测试套件，不要修改任何文件）。请针对 Round 2（`dispatch/M9/L1-BUDGET/review-r2.md`）列出的全部 3 条 P2 逐条复审确认清零。

## Round 2 三条 P2 的修复说明

1. **[P2-a] 完整 `deferred` 列表严格比对 + L2 条目形状校验（R5 / R15）**：
   - `src/codist/worker.py` 的 `_prepare` 已先校验 `l2_def` 是非空列表且每条为 `dict` 且 `type(drawing_id) is str`、`type(task_id) is str`（避免缺 `task_id` 抛 `KeyError`，统一转 `BLOCK_WORKER_CONTEXT`）；完整列表改用 `canonical_bytes(l1_def) == canonical_bytes(l2_def)` 比对（杜绝 `1 == True == 1.0`）；摘要态同时校验 `l1_def["tasks"]` 为 `list[str]`。
   - `tests/test_worker_contract.py` 已补负例：`revision: True`、`revision: 1.0` 篡改完整 `deferred` 列表，以及 `L2.deferred` 缺 `task_id` 的畸形条目，均抛 `WorkerError("BLOCK_WORKER_CONTEXT", ...)`。
2. **[P2-b] `_context` 移到尾哈希复核之后（R6 / R18）**：
   - `src/codist/worker.py` 的 `_prepare` 保留初始路由校验、`build_tier(1)`、1024 字节硬门、`build_tier(2)`，随后先做尾哈希漂移复核与 L1/L2 `deferred` 核对，再调用 `_context(root, route, facts, l1_obj)`。
   - `tests/test_worker_contract.py` 已补时序负例：在 `collect_facts` 与 `build_tier(1)` 之间切换激活任务（T01 → T02），明确报 `BLOCK_WORKER_CONTEXT`（`ledger changed`）而非 `BLOCK_ROUTE_MISMATCH`。
3. **[P2-c] C-01 探针同步严格解析实际 `prepared.prompt`（R15 / R22）**：
   - `dispatch/M9/L1-BUDGET/run/c01_probe.py` 已改为直接从 `prepared.prompt` 解析 `L1:` 与 `Authority:` 段，逐任务精确断言 `active_drawing`（id+rev）、`milestone`、`pins`（完整 prd/arch pin 含 rev/hash）、`current_task`（id/state/title）和完整 `forbidden` 列表，并已重跑生成 `dispatch/M9/L1-BUDGET/run/c01.out`。

## 请核查

- `src/codist/ledger_view.py`（397/400）、`src/codist/worker.py`（399/400）、`src/codist/worker_prompt.py`（0 diff）
- `tests/test_worker_contract.py`（`L1BudgetContract`）
- `dispatch/M9/L1-BUDGET/run/c01_probe.py`、`c01.out`、`c02.out`、`c03.out`
- 确认上述 3 条 P2 全部清零、无新引入 P0/P1/P2（C-04 预存 `docs/PROGRESS.md` 过期与待跑 C-05 同 Round 2 口径，不计代码 P1）。

## 输出格式

- **VERDICT**: `PASS`（P0=0, P1=0, P2=0）或 `NEEDS_FIX`
- **COUNTS**: `P0=<n>, P1=<n>, P2=<n>, Note=<n>`
- **FINDINGS**: 若仍有问题逐条列出。
