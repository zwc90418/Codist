# 只读独立复审任务（R14）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R13 报告（`dispatch/DRW-0058/T01/astra-r13.md`）列出的 2 条 P2 是否已全部闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 398 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 922 行，≤933 / ≤936，-9）
6. `src/codist/closure.py`（实测 1513 行，≤1513，+13）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R13 两条 P2 逐条修复清单（请逐条核验源码与测试）

1. **R13 P2-1（加载测试模块前快照全部原生 unittest 方法引用，抵抗类级 monkeypatch）**：
   - `src/codist/closure_policy.py:31-32`（`UNITTEST_RUN_SCRIPT`）在启动 `TestProgram` 前预先绑定 `_tc_run, _tc_id, _ftc_rt, _orig = unittest.TestCase.run, unittest.TestCase.id, unittest.FunctionTestCase.runTest, unittest.TestCase._callTestMethod`；`_tag(t, m)` 一律对照快照引用 `_tc_run`/`_tc_id`/`_ftc_rt`，即使测试模块在导入期替换 `unittest.FunctionTestCase.runTest` 也无法通过校验。
   - 回归测试 `tests/test_m10_gate_consistency.py:698-703, 880-892`：`ftc_monkeypatch_b.py` 在导入期执行 `unittest.FunctionTestCase.runTest = lambda self: None` 并包装 `fn_a.test_bug`，断言两次均退出 `0`、`ftc_monkeypatch_b` 不产出 `collected_test_ids`、历史栏与当前栏均拒配。
2. **R13 P2-2（`basis.red_refs` 承接严格校验当前图纸 `drawing_rev` 与 `drawing_hash` 与 `basis` 完全一致，杜绝跨版同 ID 改命令背书）**：
   - `src/codist/closure.py:225-227`（`_l1_inputs`）在每个任务条目附带当前图纸的 `"drawing_rev": block.get("revision")` 与 `"drawing_hash": drawing_schema.drawing_hash(block)`。
   - `src/codist/closure_model.py:316-318`（`_task_findings`）将 `drawing_rev` 与 `drawing_hash` 透传给 `closure_policy.evaluate_red_flip`。
   - `src/codist/closure_policy.py:303-307`（`_eval_red_flip`）仅在 `same_drw`（`basis["drawing_rev"] == drawing_rev` 且 `basis["drawing_hash"] == drawing_hash` 且均为合法类型/64 位哈希）成立时，才允许 `basis.red_refs` 在 `legacy@1` 下承接红探针；跨版、哈希变化或缺少版本/哈希证明时一律 fail-closed 保留缺口。
   - 回归测试 `tests/test_m10_gate_consistency.py:894-916`：将夹具图纸升版至 rev2，保留 `T03` 步骤 ID `C-01` 但更改其命令（`{python} -c print(1)`，与 `C-02` 不同），账本仍保留 rev1 的 `task.accepted.basis`（`legacy@1` + `red_refs=["C-01"]`）；经真实 `closure._collect_fixed` 断言 `T03` 在历史栏与当前栏均不通过。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R13 两条 P2 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
