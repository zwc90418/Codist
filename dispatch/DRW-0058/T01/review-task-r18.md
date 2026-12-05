# 只读独立复审任务（R18）：DRW-0058 / T01（R17 唯一剩余 P3 闭环复核）

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**。
请对照 R17 报告（`dispatch/DRW-0058/T01/astra-r17.md`）复核唯一的剩余 P3 是否已闭环，并确认七文件写集内是否已达 `P0=0, P1=0, P2=0, P3=0`。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务（DRW-0056 / DRW-0059）的工作树改动：

1. `src/codist/closure_policy.py`（实测 `splitlines()` 400 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 922 行，≤933 / ≤936，-8）
6. `src/codist/closure.py`（实测 1503 行，≤1513，+3）
7. `tests/test_m10_gate_consistency.py`（实测 949 行，C-01 / C-02 离线测试）

## R17 唯一剩余 P3 修复清单（请核验源码与测试）

- **R17 P3（`evaluate_two_columns` 区分 `policy_id` 键缺失/非 dict 报 `E_LEDGER_SCHEMA` 与值未知报 `E_FIELD_OUT_OF_RANGE`）**：
  - `src/codist/closure_policy.py:349-354`：`basis is None` 保留历史无依据 `legacy@1`；仅当 `isinstance(basis, Mapping) and "policy_id" in basis` 时先调 `resolve_policy(basis["policy_id"])`（未知策略值仍报 `E_FIELD_OUT_OF_RANGE`），否则直接进 `validate_acceptance_basis(...)`（缺少 `policy_id` 键、缺其余键或非 dict 统一报 `E_LEDGER_SCHEMA`）。
  - 回归测试 `tests/test_m10_gate_consistency.py:772-795`：直调 `evaluate_two_columns` 新增 `{"red_refs": ["C-01"]}`（缺 `policy_id` 键）与 `"not-a-dict"` 两条反例，均断言抛 `PolicyError("E_LEDGER_SCHEMA")`，且原有未知 `policy_id` 值反例（`tests/test_m10_gate_consistency.py:880-900`）仍断言抛 `E_FIELD_OUT_OF_RANGE`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请确认 R17 P3 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
