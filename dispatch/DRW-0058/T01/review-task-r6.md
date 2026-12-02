# 只读独立复审任务（R6）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R5 报告（`dispatch/DRW-0058/T01/astra-r5.md`）列出的 2 条 P2 是否已全部闭环，并确认是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 377 行，≤400，纯 domain 层无盘 IO）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 920 行，≤933 / ≤936，-10）
6. `src/codist/closure.py`（实测 1510 行，≤1513，+10）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R5 剩余 2 条 P2 逐条修复清单（请逐条核验源码与测试）

1. **R5 P2-1（Discovery 无法静态证明 `load_tests` 递归 → fail-closed 退出宽套件配对）**：
   - `src/codist/closure_policy.py:215-225`（`_unittest_targets`）直接拒绝 `discover`（`tokens[3] == "discover"` 返回 `None`），删除了原 `_discover_covers_module` 启发式。
   - `src/codist/closure_policy.py:247-259`（`_legacy_broad_green_pair`）仅接受 `{python} -m unittest <dotted targets>` 的显式模块/类包含；无法静态证明递归的 `discover` 一律 fail-closed 保留缺口。
   - `tests/test_m10_gate_consistency.py:544-549` 覆盖 `discover_unprovable_recursion` 等全量 discover 反例，均断言历史栏与当前栏都保留缺口；`556-557` 保留 `covering_module` 与 `covering_class` 两个正例（历史通过、当前拒绝）。
2. **R5 P2-4（拒绝文件名与点分模块名不能逐段对应的候选，消除双文件点名绕过）**：
   - `src/codist/closure.py:263-265`（`_l1_inputs`）只收录 `p.name != "__init__.py"` 且 `all(seg.isidentifier() for seg in parts)` 的测试文件，从源头过滤掉 `tests/test_alpha.Case.py` 这类含点非标识符文件名。
   - `src/codist/closure_policy.py:232-241`（`_resolve_target_module`）对 `known_modules[mod]` 同时强制校验 `rel.endswith(".py")`、非 `__init__.py`、`_safe_rel_dir(rel[:-3]) == parts[:cut]` 且 `all(seg.isidentifier() for seg in rel_parts)`；即便调用方直接注入 `"tests.test_alpha.Case": "tests/test_alpha.Case.py"` 也会被逐段对应校验拒收，无法绕过 `len(rest) == 2` 的 `test` 前缀检查。
   - `tests/test_m10_gate_consistency.py:539,554` 覆盖 `known_mods` 双文件反例 `non_test_prefix_method_class_dual_file`；`586-596` 覆盖真实落盘文件 `tests/test_demo_mod.DemoCase.py` 经 `closure._l1_inputs` 扫描后不被收入 `test_modules`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R5 两条 P2 的闭环状态，并报告是否仍有任何 P0/P1/P2/P3。
