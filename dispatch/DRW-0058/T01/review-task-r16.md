# 只读独立复审任务（R16）：DRW-0058 / T01（R15 4 条 P2 + 2 条 P3 闭环复核）

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**。
请对照 R15 报告（`dispatch/DRW-0058/T01/astra-r15.md`）逐条复核 4 条 P2 与 2 条 P3 是否全部闭环，并确认七文件写集内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务（DRW-0056 / DRW-0059）的工作树改动：

1. `src/codist/closure_policy.py`（实测 `splitlines()` 400 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 922 行，≤933 / ≤936，-8）
6. `src/codist/closure.py`（实测 1503 行，≤1513，+3）
7. `tests/test_m10_gate_consistency.py`（实测 926 行，C-01 / C-02 离线测试）

## R15 4 条 P2 + 2 条 P3 逐条修复清单（请逐条核验源码与测试）

1. **R15 P2-1（`extract_task_bases` 复用六键校验拒绝畸形 `basis`）**：
   - `src/codist/closure_policy.py:249-250`：`extract_task_bases` 在写入 `bases[key]` 前检查 `not isinstance(raw_basis, Mapping) or acceptance_basis_violations(dict(raw_basis))`，畸形依据（如仅含 `{"policy_id": "legacy@1"}`）一律拒绝入表。
   - 回归测试 `tests/test_m10_gate_consistency.py:573-623`：纯绿任务 `DRW-0023/T13` 携带缺键 `basis={"policy_id": "legacy@1"}`，断言被 `extract_task_bases` 丢弃且在 `evaluate_two_columns` 中记入 `unaccepted_tasks`（不标为 `accepted=True` / `ok=True`）。
2. **R15 P2-2（坐标严格正则校验，拒绝尾空白与非法路径片段）**：
   - `src/codist/closure_policy.py:27, 200-206`：定义 `_DRW_ID = r"DRW-[0-9]+\Z"`、`_TASK_ID = r"T[0-9]+\Z"`、`_QUAL_TASK = r"(DRW-[0-9]+)/(T[0-9]+)\Z"`，`_drawing_id` 与 `_split_task_coord` 不做 `.strip()` 修剪，只接受严格合法的裸号或全号。
   - 回归测试 `tests/test_m10_gate_consistency.py:575-623`：`DRW-0023/T14`（`payload.task_id="T14 "` 尾空白）与 `DRW-0023/..` 均被 `extract_task_bases` 拒绝，纯绿 `T14` 记入 `unaccepted_tasks`。
3. **R15 P2-3（授予同命令配对前先拒绝受损红步与受损/缺失绿步）**：
   - `src/codist/closure_policy.py:257-259, 290-297`：`_result_clean_zero` 要求 `_is_int(actual_exit) and actual_exit == 0` 且非 `assertions_compromised`/`isolation_violation`/`self_skipped`；`_eval_red_flip` 在 `_exact_green_pair` 之前先校验红步 `subject` 具备干净退出 0 记录，并在命中同命令绿步时同步校验配对绿步 `pair_key` 同样具备干净退出 0 记录，否则报缺口。
   - 回归测试 `tests/test_m10_gate_consistency.py:795-816`：同命令红绿对中红步受损（`compromised_red_same_cmd`）与绿步受损（`compromised_green_same_cmd`）两栏均报缺口且 `red_control_flipped == []`。
4. **R15 P2-4（历史依据与配对分支均要求 `task_results` 中真实存在干净退出 0 记录）**：
   - `src/codist/closure_policy.py:275, 290-291`：`_historical_basis_evidence` 与 `_eval_red_flip` 均要求 `isinstance(task_results, Mapping) and _result_clean_zero(task_results.get(subject))`，不再把空/缺失 `task_results` 视作干净。
   - 回归测试 `tests/test_m10_gate_consistency.py:817-830`：直接调用 `closure_policy.evaluate_red_flip` 传入合法同版 `legacy@1` 依据、`actual=0` 与 `task_results=None/{}`（含历史依据与同命令配对两条路径），均返回 `gap=True` 且无 `historical_basis`。
5. **R15 P3-1（`_l1_inputs` 每图计算一次 `drawing_hash`）**：
   - `src/codist/closure.py:201, 227`：将 `block_hash = drawing_schema.drawing_hash(block)` 提至每张图的任务循环外。
6. **R15 P3-2（旧摘要兼容断言走真实核对入口）**：
   - `tests/test_m10_gate_consistency.py:510-523`：断言 `data["legacy_digest"] == closure_model.legacy_evidence_digest(data["entries"])`、`historical_digest_basis(..., "legacy") == "legacy"`，并经 `closure._public` 核实历史 `milestone.closed` 携带该旧摘要时 `event_digest_matches is True` 且 `event_digest_basis == "legacy"`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认上述 6 项的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
