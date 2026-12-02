# 只读独立复审任务（R17）：DRW-0058 / T01（R16 唯一剩余 P2 闭环复核）

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**。
请对照 R16 报告（`dispatch/DRW-0058/T01/astra-r16.md`）复核唯一的剩余 P2 是否已闭环，并确认七文件写集内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务（DRW-0056 / DRW-0059）的工作树改动：

1. `src/codist/closure_policy.py`（实测 `splitlines()` 399 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 922 行，≤933 / ≤936，-8）
6. `src/codist/closure.py`（实测 1503 行，≤1513，+3）
7. `tests/test_m10_gate_consistency.py`（实测 947 行，C-01 / C-02 离线测试）

## R16 唯一剩余 P2 修复清单（请核验源码与测试）

- **R16 P2（`evaluate_two_columns` 直传非空 `basis` 复用六键校验，保留合法历史无依据值 `None`）**：
  - `src/codist/closure_policy.py:350-354`：遍历 `bases` 时先校验 `resolve_policy(pid)`（未知策略仍抛 `E_FIELD_OUT_OF_RANGE`），随后对 `basis is not None` 调用 `validate_acceptance_basis(dict(basis))` 并存回规范副本（缺键或畸形 `basis` 立即按 fail-closed 抛 `E_LEDGER_SCHEMA`，历史无依据值 `None` 照常保留为 `legacy@1`、`basis_pinned=False`）。
  - 回归测试 `tests/test_m10_gate_consistency.py:772-793`：**不经过 `extract_task_bases`**，直接调用 `closure_policy.evaluate_two_columns` 对纯绿任务 `DRW-0023/T13` 传入 `{"policy_id": "legacy@1"}` 与 `{"policy_id": "legacy@1", "red_refs": ["C-01"]}`，均断言抛 `PolicyError("E_LEDGER_SCHEMA")`；同步断言直接调用 `closure_policy.evaluate_red_flip` 传入同样缺键依据返回 `gap=True`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请确认 R16 P2 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
