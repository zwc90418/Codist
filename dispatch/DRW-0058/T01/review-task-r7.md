# 只读独立复审任务（R7）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请复核 R6 报告（`dispatch/DRW-0058/T01/astra-r6.md`）唯一的剩余 P2 是否已彻底闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 397 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 918 行，≤933 / ≤936，-12）
6. `src/codist/closure.py`（实测 1512 行，≤1513，+12）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R6 唯一剩余 P2 修复说明（请逐条核验源码与测试）

R6 指出的问题：仅凭点分名称前缀无法证明显式模块绿灯套件实际收集了红探针（模块级 `load_tests` 会拦截并排除目标用例）；建议改为以绿灯实际收集到的测试 ID 确认包含关系，无证据时 fail-closed 保留缺口，并补上模块 `load_tests` 排除目标的反例。

本次改动完全按此根治（彻底移除所有字符串前缀与文件名启发式）：

1. **纯 domain 策略权威（`src/codist/closure_policy.py`）**：
   - 新增只读收集脚本常量 `UNITTEST_COLLECT_SCRIPT`（使用 Python 原生 `unittest.TestProgram` 完整走 `parseArgs()` + `createTests()`，触发真实的模块/包 `load_tests`、`discover`、`-k` 过滤等逻辑；遇 `_FailedTest`、`testLoader.errors`、非 `TestCase`/`TestSuite` 或 `SystemExit` 一律 `ok = False`；导入期 stdout 重定向至 stderr，仅在 `ok and ids` 时输出排序去重后的 JSON 测试 ID 列表）。
   - 新增纯函数 `unittest_collect_args`、`parse_collected_test_ids`、`collect_id_targets`（仅当任务存在「无精确绿灯配对的修后转绿 unittest 红探针」且有同任务绿灯 unittest 时触发按需收集，不增加普通任务开销）。
   - `_legacy_broad_green_pair`（`src/codist/closure_policy.py:265-279`）仅在红探针与绿灯步骤均干净退出 0（无 `assertions_compromised`/`isolation_violation`/`self_skipped`）、双方都具备非空合法 `collected_test_ids` 且 `red_ids <= green_ids` 时放行历史栏；缺少 `collected_test_ids` 或任一条件不满足一律 fail-closed 返回 `None`。
2. **薄接线（`src/codist/closure_model.py`、`src/codist/closure.py`）**：
   - `closure_model._task_findings` / `l1_closure` 移除 `known_modules`，直接把 `task_results=results` 传给 `closure_policy.evaluate_red_flip`。
   - `closure._l1_inputs` 移除原 `test_modules` 扫描；`closure._run_evidence` 按需调用 `_collect_unittest_ids` 把真实收集到的 `collected_test_ids` 附到对应 `results["tasks"][key]`（不进入 `evidence_entries`，不改变 `evidence_digest` 与 `legacy_evidence_digest`）。
3. **端到端与 fail-closed 回归测试（`tests/test_m10_gate_consistency.py:536-625`）**：
   - 经真实 `closure._run_evidence` + `closure_policy.evaluate_two_columns` 端到端验证 13 组用例：包含 **模块 `load_tests` 仅返回 `test_smoke` 排除目标（`module_load_tests_excludes_target`）**、包 `__init__.py` `load_tests` 阻止递归（`pkg_load_tests_skips_recursion`）、`discover` 错目录/错通配/省 `-t`、`-k` 过滤、`--help`、`-c` 伪入口、含点双文件+非 `test` 前缀方法（均断言历史栏与当前栏都保留缺口），以及真实收集到红探针 ID 的模块/类/`discover` 三个正例（历史通过、当前拒绝）。
   - 另补 4 组单元 fail-closed 断言：缺 `collected_test_ids`、空列表、绿灯 `assertions_compromised=True`、不相交 ID 集合，均断言历史栏与当前栏同时拒绝。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请确认 R6 剩余 P2 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
