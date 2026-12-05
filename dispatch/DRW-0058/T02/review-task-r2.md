# 代码复审（R2）：DRW-0058 rev1 / T02「红绿断言配对、编写期负例阻断与 replay-basis 退役」

你是独立只读代码评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、调查、PRD、R1 评审（`dispatch/DRW-0058/T02/astra-r1.md`）与测试，输出可复核结论。

## 权威对照

- `drawings/DRW-0058.md` 的 T02 块：C-03…C-05、D-08…D-14、`must_not`、`done_when`。
- `dispatch/M10/investigation-gate-consistency.md`：A3 判据以此为准（**不许退回运行时 test-id 采集 / `-c` 包装 / 模块名猜包含**）。
- `prd/PRD-0001.md` 的 REQ-195 / AC-221 c3/c4/c5。
- 写集：`src/codist/gate_pairing.py`（新）、`closure_model.py`、`drawing_checks.py`、`plan_inputs.py`、`closure.py`、`tests/test_m10_gate_consistency.py`、`tests/test_closure_replay_basis.py`。
- 行数与 T01 (`f86a2317`) 净额：`gate_pairing ≤400`、`closure_model ≤936`（相对 T01 922 净增 ≤+3）、`drawing_checks ≤2362`（净增 ≤+4）、`plan_inputs ≤172`（净减 -58）、`closure ≤1512`（相对 T01 1503 净减 -1）。
- `review*.py`、`supervisor*.py`、`ledger_shapes.py`、`ledger_store.py` 禁改；不新增事件类型/队列 schema。

## R1 遗留项（F01–F13）逐项复核 + 全量回归核查

请逐项核实 `dispatch/DRW-0058/T02/astra-r1.md` 的 F01–F13 是否真实关闭，且未引入新 P0/P1/P2 缺陷：

1. **F01**：`narrow_assertion_key` 是否仅对可识别的单一精确 unittest/pytest 方法发键，对 `{python} -m compileall tests/`、普通脚本、`-c` 等未知命令一律返回 `None`，且 C-03/C-04 均有回归断言。
2. **F02**：`pair_red_green` 与 `closure_model` 是否彻底移除 `allow_legacy_unannotated`；`CURRENT_POLICY_ID`（含 `policy_columns.current`）对 `@1–@6` 无红收据任务是否报 `E_MILESTONE_NOT_READY`；`closure._collect_fixed` 的 `l1_task_policies` 仅对未钉当前策略的 `@1–@6` 历史图路由 `LEGACY_POLICY_ID`（保既有 `@2` 收口夹具兼容且不掩盖 `policy_columns.current` 缺口），是否存在绕过风险。
3. **F03**：`receipt_binding` 与 `closure._collect_red_evidence` 是否严格从已验证账本（`basis` 或 `dispatch.requested`+`dispatch.ended`+`done.json` 信封+当时 `drawing.validated`）绑定 `(drawing_rev, drawing_hash, dispatch_id, receipt_sha256)`，不再采信任务目录自报 `dispatch_id` 或将当前任务版本/哈希套到旧收据上。
4. **F04**：是否用绑定收据的 `artifact.hash` 核对 `code-bundle.json` 原始字节并将同一份已核对字节传给 `worker_receipt._verify_red_evidence`；换束是否拒绝。
5. **F05**：是否按任务合同步骤位置 `gate_index` 定位 receipt gate，并以 `(did, rec_sha, gate_index)` 与 `(did, rec_sha, ev_path, out_sha)` 双键防重复消费。
6. **F06**：`_run_evidence` 是否对参与配对的绿步骤绕过命令缓存并产出独立 `exec_id`，`pair_red_green` 是否拒绝复用红步或其它绿步的 `exec_id`。
7. **F07**：`_command_receipt` / `runner_output_passed` 是否对原生 `unittest` 与 `pytest` 核实真实通过结果，阻断 `pytest` `1 skipped` 退出 0 与 `unittest` skip。
8. **F08**：`check_authoring_negatives` 是否在 `is_test_runner_command` 之前拦截 `wiring[].negative` 复用本图 `intent=red` 红探针（含 `expect_exit=0`）。
9. **F09**：编写期是否要求红绿两端均进入 `done_when.evidence`；当前策略是否通过 `check_pinned_red_refs` 核对 `basis.red_refs` 全部进入红绿配对判定。
10. **F10**：C-04 正例是否为完整签名 `@7` 候选并断言 `list/full` 零阻断 finding。
11. **F11**：正式 `closure._collect` 与 `confirm` 复核是否通过 `_closure_tree` 统一排除 `docs/closure/replay-basis/` 且零读取归档。
12. **F12**：`{"gates": 1}` 等畸形收据是否不再抛 `TypeError` 中断收口，只给该任务记缺口。
13. **F13**：五个源码文件绝对行数与相对 T01 (`f86a2317`) 净额是否全部达标；写集/禁改/T01 c1/c2 断言是否完整无损。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`；有 P0/P1/P2 即 fail（P2 也请列出）。
2. `P0=N P1=N P2=N P3=N`。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`；无则 0。
4. 简要逐项标注 F01–F13 复核状态（closed / open）与“测试证据范围”。
5. 静态不可证的，明确写「静态不可证」。
