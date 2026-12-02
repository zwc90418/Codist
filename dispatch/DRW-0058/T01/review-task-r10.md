# 只读独立复审任务（R10）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R9 报告（`dispatch/DRW-0058/T01/astra-r9.md`）列出的 2 条 P2 与 1 条 P3 是否已全部闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 399 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 921 行，≤933 / ≤936，-9）
6. `src/codist/closure.py`（实测 1513 行，≤1513，+13）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R9 全部三项（2 P2 + 1 P3）逐条修复清单（请逐条核验源码与测试）

1. **R9 P2-1（实现 `runTest` 且继承默认 `id` 的普通 `TestCase` 不再抛 `AttributeError`，保留退出码 0 且不产出 ID）**：
   - `src/codist/closure_policy.py:31-32`（`_tag` 与 `_Res.addSuccess`）：
     - 移除不存在的 `unittest.TestCase.runTest` 引用，对 `mname == 'runTest'` 直接返回 `None`；同时校验 `cls.run is unittest.TestCase.run` 与 `getattr(cls, '_callTestMethod', None) is getattr(unittest.TestCase, '_callTestMethod', None)`。
     - `_Res.addSuccess` 用 `try: tag = _tag(t) / except Exception: tag = None` 兜底，保证任何内省失败都不会从 `addSuccess` 逸出而改变原退出码。
     - 遇到不可识别用例时标记 `partial = True` 而非丢弃整套件的合法 ID：若全部不可识别（`passed == []`）则不落盘记录文件；若为混合套件，红探针侧因 `collected_test_ids_partial=True` 被 `_legacy_broad_green_pair` 拒配（`src/codist/closure_policy.py:279`），绿灯侧仍保留已确证通过的其余测试 ID（不影响 `discover` 覆盖其它合法红探针）。
   - 回归测试 `tests/test_m10_gate_consistency.py:630-633, 707-727`：验证 `tests.test_runtest_case` 原生与包装均退出 `0` 且包装不产出 `collected_test_ids`；另验证混合红探针 `tests.test_alpha.Case.test_bug tests.test_runtest_case` 标记 `collected_test_ids_partial=True` 且历史/当前两栏均拒绝配对。
2. **R9 P2-2（`FunctionTestCase` 子类覆写 `runTest`/`run`/`_callTestMethod` 不记 ID、历史栏不得配对）**：
   - `src/codist/closure_policy.py:31` 在 `isinstance(t, unittest.FunctionTestCase)` 分支要求 `cls.runTest is unittest.FunctionTestCase.runTest`（叠加外层 `cls.run` 与 `_callTestMethod` 原生性校验），覆写 `runTest` 的子类一律返回 `None`。
   - 回归测试 `tests/test_m10_gate_consistency.py:634-646, 729-743`：两个 `FunctionTestCase` 子类 `SubA`/`SubB` 传入同一回调 `shared_cb` 并各自覆写 `runTest`，断言两次均退出 `0`、均不产出 `collected_test_ids`、历史栏与当前栏均拒绝配对。
3. **R9 P3（`argv[0]` 对照断言两端退出码相等且完整选例恰为 `{test_bug}`）**：
   - `tests/test_m10_gate_consistency.py:745-755` 对照原生 `python -m unittest -v tests.test_argv0_lt` 与包装 `closure._run_evidence`：断言 `wrap_argv0["actual_exit"] == native_done.returncode == 0`、原生输出含 `Ran 1 test` 与 `test_bug` 且不含 `test_smoke`、包装端 `len(collected_test_ids) == 1` 且恰为 `::tests.test_argv0_lt.Case.test_bug`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R9 全部三项（2 P2 + 1 P3）的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
