# 只读独立复审任务（R13）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R12 报告（`dispatch/DRW-0058/T01/astra-r12.md`）列出的 2 条 P2 是否已全部闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 399 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 921 行，≤933 / ≤936，-9）
6. `src/codist/closure.py`（实测 1513 行，≤1513，+13）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R12 两条 P2 逐条修复清单（请逐条核验源码与测试）

1. **R12 P2-1（改为在 `_callTestMethod` 调用期取样，不再在 `addSuccess` 晚于清理阶段反推）**：
   - `src/codist/closure_policy.py:31-33`（`UNITTEST_RUN_SCRIPT`）：
     - 包装 `unittest.TestCase._callTestMethod` 为 `_hook(self, m)`：在测试方法实际调用前（早于 `tearDown` 与 `addCleanup`）直接对传入的 `m` 调用 `_tag(self, m)` 并写入 `called[id(self)]`（异常兜底置 `None`，不改变原方法调用与退出码）。
     - `_Res.startTest` 先清除旧键 `called.pop(id(t), None)`；`_Res.addSuccess` 仅提交 `called.pop(id(t), None)`，绝不在清理后再从实例反推；为 `None` 时置 `partial = True`。
   - 回归测试 `tests/test_m10_gate_consistency.py:682-688, 842-855`：`rebind_cleanup.py` 将 `inst.test_bug = inst.test_smoke` 并通过 `addCleanup` 在清理阶段删除实例属性恢复绑定；断言两次退出 `0`、`rebind_cleanup` 不产出 `collected_test_ids`、历史栏与当前栏均拒配。
2. **R12 P2-2（`FunctionTestCase` 核对调用期实际执行的 `m` 为原生 `unittest.FunctionTestCase.runTest`）**：
   - `src/codist/closure_policy.py:31` 在 `isinstance(t, unittest.FunctionTestCase)` 分支直接校验即将执行的 `m` 满足 `inspect.ismethod(m) and m.__self__ is t and m.__func__ is unittest.FunctionTestCase.runTest`；实例把自身 `runTest` 重绑为其它函数时立即返回 `None`。
   - 回归测试 `tests/test_m10_gate_consistency.py:689-694, 857-870`：`ftc_inst_rebind_b.py` 构造 `RepoFuncCase(test_bug)` 并将 `inst.runTest = lambda: None`；断言两次均退出 `0`、`ftc_inst_rebind_b` 不产出 `collected_test_ids`、历史栏与当前栏均拒配。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R12 两条 P2 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
