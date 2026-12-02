# 只读独立复审任务（R5）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R4 报告（`dispatch/DRW-0058/T01/astra-r4.md`）列出的 4 条 P2 是否已全部闭环。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 397 行，≤400，纯 domain 层无盘 IO）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 920 行，≤933 / ≤936，-10）
6. `src/codist/closure.py`（实测 1509 行，≤1513，+9）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R4 剩余 4 条 P2 逐条修复清单（请逐条核验源码与测试）

1. **R4 P2-1（Discovery 包可达性校验：`__init__.py` 链必须完整）**：
   - `closure._l1_inputs`（service 层）收录 `tests/**/*.py`（含 `__init__.py`）作为纯数据 `inputs["test_modules"]`；`closure_policy._resolve_target_module` 仍禁止将 `__init__.py` 解析为叶子测试模块。
   - `closure_policy._discover_covers_module` 强制校验目标模块路径的每一级父包目录（`range(1, len(mod_parts))`）都在 `known_modules` 中存在规范 `<pkg>.__init__ -> <pkg>/__init__.py`；若子目录缺 `__init__.py`（如 `tests/sub/test_probe.py` 无 `tests/sub/__init__.py`），`discover -s tests -t .` 保留缺口。
2. **R4 P2-2（省略 `-t` 时按实际 `start` 推导默认 `top`，不误判为绑定仓根 `.`）**：
   - `_unittest_parse` 将 `opts["t"]` 初始化为 `None`；`_discover_covers_module` 按 `opts["t"] if opts["t"] is not None else start` 推导实际 `top`，并要求 `_safe_rel_dir(effective_top) == []`。
   - 反例 `discover -s tests`（省略 `-t`）已加入测试，断言历史栏保留缺口。
3. **R4 P2-3（拒绝反斜杠路径，消除 POSIX 平台歧义）**：
   - `_safe_rel_dir` 直接拒绝含 `"\\"` 的路径（与绝对路径、`:`、`..` 一并 fail-closed）；`_resolve_target_module` 亦对模块路径校验 `_safe_rel_dir(rel)`。
   - 反例 `discover -s tests\pkg -t .` 已加入测试，断言历史栏保留缺口；合法 POSIX 写法 `discover -s tests/pkg -t .` 历史通过、当前仍拒。
4. **R4 P2-4（非 `test` 前缀方法不可被类/模块/discover 默认套件视为覆盖）**：
   - `_resolve_target_module` 对 `len(rest) == 2`（`<mod>.<Class>.<method>`）强制要求 `rest[1].startswith("test")`（匹配 Python `unittest.TestLoader.testMethodPrefix == "test"`）；非 `test` 前缀方法（如 `tests.test_alpha.Case.check_bug`）无法被类套件 `tests.test_alpha.Case` 或模块套件 `tests.test_alpha` 覆盖。
   - 反例 `tests.test_alpha.Case.check_bug` 对 `tests.test_alpha.Case` 与 `tests.test_alpha` 均已加入测试并断言历史栏保留缺口。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R4 四条 P2 的闭环状态，并报告是否仍有任何 P0/P1/P2/P3。
