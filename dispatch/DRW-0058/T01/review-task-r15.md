# 只读独立复审任务（R15）：DRW-0058 / T01（按独立调查裁定撤掉运行时采集并修历史坐标）

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**。
请对照 `drawings/DRW-0058.md`（T01 块：`AC-221/c1 + c2`、`D-01…D-07`）与独立调查裁定 `dispatch/M10/investigation-gate-consistency.md`，独立核查本任务写集 7 个文件是否存在 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务（DRW-0056 / DRW-0059）的工作树改动（如 `review_checks.py`、`doc_review.py`、`supervisor_bundle.py`、`milestones.py`、`review_model.py`、`supervisor_wake.py`、`tests/test_supervisor_bundle.py`）：

1. `src/codist/closure_policy.py`（实测 `splitlines()` 396 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 922 行，≤933 / ≤936，-8）
6. `src/codist/closure.py`（实测 1502 行，≤1513，+2）
7. `tests/test_m10_gate_consistency.py`（实测 864 行，C-01 / C-02 离线测试）

## 本轮按独立调查裁定的修复清单（请逐条核验源码与测试）

1. **撤掉运行时 test-id 采集与执行器替换**：
   - `src/codist/closure.py` 的 `_run_command` 已完全撤掉记录临时目录、`CODIST_UNITTEST_RECORD`、`-c UNITTEST_RUN_SCRIPT` 替换与 ID 回读，恢复原生 `-m unittest` 收口路径（既有隔离、超时、退出码与收据不变）。
   - `src/codist/closure_policy.py` 已删除 `UNITTEST_RUN_SCRIPT`、`_valid_test_tag`、`_valid_collected_ids`、`parse_collected_test_record`、`parse_collected_test_ids`、`_legacy_broad_green_pair`，且**没有**改成按模块名猜包含关系。
2. **保留 A1 与双策略两栏分发**：
   - 保留 `build_acceptance_basis`/`validate_acceptance_basis`/`task_accepted_payload`/`resolve_acceptance_basis`、图纸与收据绑定、账本薄接线（`ledger_shapes`/`ledger_core`/`submit`），以及 `resolve_policy`/`evaluate_two_columns`/`format_two_columns`。
3. **修复 `extract_task_bases` 双图号与归属冲突缺陷**：
   - `src/codist/closure_policy.py` 通过 `_single_segment`/`_split_task_coord`/`_accepted_task_key` 先规范化裸 `T01` 与全号 `DRW-0023/T01`，再核对 `object`（含 `kind`/`id`/`rev`）与 `payload`（含 `drawing_id`/`task_id`/`basis.drawing_rev`）归属；任何冲突、无归属或畸形 `basis` 一律拒绝入表，不得当通过证据。
   - `tests/test_m10_gate_consistency.py` 增加 `ledger/current.jsonl` seq 338 真实形状离线回归，覆盖裸号（seq 344）、全号 object+裸 payload（seq 351）、无 `drawing_id` 全号、8 类归属冲突/畸形坐标与真正未受理。
4. **收缩 `evaluate_red_flip` 至有依据规则（不提前拆 `apply_replay_basis`、不扩 c3）**：
   - 永久负例（`expect_code`）在两栏均优先拒绝。
   - 当前栏（`gate-consistency@2`）保持既有「同任务同命令」绿灯配对（含 T01 尚未退役的 `C-01.basis`）。
   - 历史栏（`legacy@1`）无同命令配对时，仅在 `_historical_basis_evidence` 能定位完整合法的 6 键 `legacy@1` 受理 `basis`、且 `drawing_rev`/`drawing_hash` 精确一致、`ev_id in basis["red_refs"]` 且红步本身干净退出 0 时，按历史受理依据放行（`gap=False`），并显式标清 `historical_basis` 与 `red_control_flipped=False` / `pair_id=None`（**不授予「已配对」**）。
   - 无 `basis` 的老任务宽套件、单有 `red_refs`、任意绿步（如 `python -c pass`）、今天的套件包含关系、跨版/哈希变化、受损红步一律报缺口。
5. **测试按「删实现断言、留业务断言」收敛**：
   - 保留 `test_acceptance_pins_basis`（C-01）与 `test_closure_two_columns`（C-02）两个方法名及全部 A1/A2 业务断言（真实入口、未知策略、未受理、跨版、永久负例、不可达 AC、旧三栏、旧摘要、JSON/文本输出）。
   - 删除仅测包装器内部 tag/记录格式/重绑恢复的断言；保留「不相干绿步与今日宽套件不得让历史栏通过」「零用例发现保持原生退出码 5、不得被包装成绿」为黑盒断言；两栏差异正例（`T03`）改用可定位的 `legacy@1` 历史受理依据与真实测试套件，不再用 `python -c pass` 当正例。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条核查上述 5 项与 `AC-221/c1,c2` / 架构纪律（R1–R22），列出任何剩余 P0/P1/P2/P3（含精确文件路径与行号）。
