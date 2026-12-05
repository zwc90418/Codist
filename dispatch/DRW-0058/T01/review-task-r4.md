# 只读独立复审任务（R4）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R3 报告（`dispatch/DRW-0058/T01/astra-r3.md`）中仅剩的 4 条 P2（历史栏套件覆盖误判路径）是否已全部彻底闭环，且未引入新缺陷或越界改动。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 397 行，≤400，纯 domain 层无盘 IO）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 920 行，≤933 / ≤936，-10）
6. `src/codist/closure.py`（实测 1509 行，≤1513，+9）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R3 剩余 4 条 P2 逐条修复清单（请逐条核验源码与测试）

1. **R3 P2-1（验证命令入口必须是 `{python} -m unittest ...`）**：
   - `closure_policy._unittest_parse` 改为严格要求 `len(tokens) >= 3 and tokens[0] == "{python}" and tokens[1] == "-m" and tokens[2] == "unittest"`，不再从任意位置搜索 `unittest`。
   - 反例 `{python} -c pass unittest tests.test_alpha` 已加入 `test_closure_two_columns`，断言历史栏保留缺口。
2. **R3 P2-2（基于可核实模块路径区分包与模块，无法核实时 fail-closed）**：
   - `closure._l1_inputs`（service 层）收集 `tests/**/*.py`（排除 `__init__.py`）形成纯字典 `inputs["test_modules"]`（`dotted_mod -> repo_rel_posix_path`），经 `closure_model.l1_closure` 透传给 `closure_policy._legacy_broad_green_pair`（domain 层仍保持零盘 IO）。
   - `closure_policy._resolve_target_module` 从 `known_modules` 解析真实 `.py` 模块路径并限制后缀 ≤2 段；无可核实模块表或解析失败时 fail-closed 返回 `None`。
   - `_discover_covers_module` 对真实模块文件名 `mod_parts[-1]` 匹配 `-p` 模式；反例 `tests.test_group.check_inner.Case`（`tests/test_group/check_inner.py`）配 `discover -s tests -t . -p test*.py` 及缺 `test_modules` 用例均已加入测试并断言历史栏保留缺口。
3. **R3 P2-3（归一化前拒绝未绑定仓根的绝对路径与 `..`）**：
   - 新增 `_safe_rel_dir(raw)`：归一化前直接拒绝空串、`/`/`\`/`~` 开头、含 `:`（盘符）或含 `..` 的路径；`_discover_covers_module` 要求 `top_parts == []`（仓根 `.`）且 `start_parts` 是 `mod_path` 的仓内相对目录前缀。
   - 反例 `discover -s /tests -t /` 已加入测试，断言历史栏保留缺口。
4. **R3 P2-4（非 discover 分支要求可核实的模块或测试类包含关系，拒绝裸包名前缀）**：
   - `_legacy_broad_green_pair` 非 discover 分支改为要求 `(p == mod_name or p.startswith(mod_name + ".")) and target.startswith(p + ".")`，其中 `mod_name` 必须是 `known_modules` 里非 `__init__.py` 的已核实模块。
   - 反例 `{python} -m unittest tests`（裸包前缀）已加入测试，断言历史栏保留缺口；合法模块覆盖 `{python} -m unittest tests.test_alpha` 历史栏通过、当前栏仍拒。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R3 四条 P2 的闭环状态，并报告是否仍有任何 P0/P1/P2/P3。
