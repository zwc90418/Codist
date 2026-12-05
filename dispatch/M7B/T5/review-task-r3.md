# M7B T5-FIX1 只读复审任务（r3，针对 r2 残留 3 P1 + 1 P2 advisory 复核）

你是只读静态评审员。**严禁修改任何文件，严禁运行测试套件（`unittest` 等会超时挂死）**；可只读检查仓库内文件。

## 1. 背景与写集

- 基线：`HEAD = d29dbcc`。
- 上轮（`dispatch/M7B/T5/review/codex-r2.md`）结论：`P0=0 P1=3 P2=1 P3=0`（fail）。原 r1 的 7 项（P1-1、P1-2、P1-3、P1-6、P1-7、P1-9、P2-1）均已闭环；仅剩 3 条 P1（P1-4、P1-5、P1-8）+ 1 条 P2 advisory。
- 本轮新增修改文件（均在允许写集内，含允许生产文件 `src/codist/closure.py`，净增 **-3 行**：1439 → 1436，低于 1440 上限）：
  - `src/codist/closure.py`（1436 行，较基线 -3 行）
  - `tests/gate_remedies.py`
  - `tests/fixtures/emitted-codes.json`（未变，363 码）
  - `tests/test_gate_liveness.py`
  - `tests/test_six_ac_tightening_e2e.py`
  - 刷新后的收据：`dispatch/M7B/T5/full-suite.out`、`dispatch/M7B/T5/liveness-report.json`、`dispatch/M7B/T5/liveness-summary.json`

## 2. r2 残留 3 P1 + 1 P2 advisory 的逐条修法（请直接读代码与收据核实）

| 编号 | r2 指出的具体反例 | 本轮修法与核验位置 |
|---|---|---|
| **P1-4** | F7a 写 ARCH rev3 传 `state_refs=()`，随后两条变更 CLI 手写 argv、无 `cmd_refs`；空引用不会失败。 | 1. `tests/gate_remedies.py`：`_state()` 新增 `alt_state_changes` / `alt_remedy`，在 `STATE_GATES["E_IMPACT_HOLD"]` 显式声明 `alt_state_changes=["prepare_claiming_arch_file"]` 与 `alt_remedy=[arch register ..., impact_cone record ...]`。<br>2. `tests/test_gate_liveness.py::_prove_transition`：强制 `state_change` 步 `step.state_refs` 非空、`remedy_cli`/`verify_cli` 步 `step.cmd_refs` 非空（缺绑定直接失败）；同时校验 `cmd_refs` 索引合法并写入 coverage。<br>3. `tests/test_gate_liveness.py::_run_f7`（F7a）：两条 CLI 均经 `_render_section(gr.STATE_GATES, "E_IMPACT_HOLD", "alt_remedy", f7_params)` 渲染，三步分别绑定 `("E_IMPACT_HOLD", "prepare_claiming_arch_file")`、`("E_IMPACT_HOLD", "alt_remedy", 0)`、`("E_IMPACT_HOLD", "alt_remedy", 1)`。<br>4. `run_liveness_report` 覆盖断言同时核对 `alt_remedy` 与 `alt_state_changes` 逐条实跑；`dispatch/M7B/T5/liveness-report.json` F7a 已记录非空 `state_changes` 与 `cmd_refs`。<br>5. 回归：`test_corrupted_remedy_argv_is_detected` 新增直接传空 `state_refs=()` 与空 `cmd_refs=()` 给 `_prove_transition` 的负例，均断言抛 `AssertionError`。 |
| **P1-5** | F9 空账本探针允许退出码 `(0, 2, 3)` 后只保留 `E_LEDGER_EMPTY`，导致 `(3, "", "E_INPUT: missing file")` 过滤后变空集而不抛 `ProbeError`。 | 1. `tests/test_gate_liveness.py::_probe_cli_text_result` / `_probe_cli_text` 新增 `exit_code_requires: dict[int, set[str]] | None`：当 `rc in exit_code_requires` 且解析出的码与预期集合无交集时立即抛 `ProbeError`。<br>2. `_run_f9` 的 `probe_ledger_empty` 显式传 `exit_code_requires={3: {"E_LEDGER_EMPTY"}, 2: {"E_PROGRESS_MISSING", "E_PROGRESS_STALE"}}`。<br>3. 回归：`test_probe_rejects_unparseable_or_input_error_output` 直接把 `(3, "", "E_INPUT: missing file")` 喂给这组 F9 实际配置并断言抛 `ProbeError`，同时验证 `(3, "", "E_LEDGER_EMPTY: ...")` 正常返回 `{"E_LEDGER_EMPTY"}`。 |
| **P1-8** | AC-81 仅向 Python 列表 `append`，未从隔离仓 `Ledger(root).verified_events()` 回读，也未由真实收口报告给出对应计数。 | 1. `src/codist/closure.py:1068-1074`（在允许生产写集内，且通过折叠换行实现净增 -3 行，总行 1436/1440）：`counts` 新增 `command_substitutions`，直接统计 `events`（`Ledger(root).verified_events()`）中 `type=="note.recorded"`、`payload.kind=="command_substitution"`、`object.kind=="ac"` 且 `object.id in ac_ids` 的条目数。<br>2. `tests/test_six_ac_tightening_e2e.py`：`mod_trace.process_substitution(root, decl, existing_targets)` 校验四字段与解析门/白名单后，通过真实 `Ledger(root).append("note.recorded", {"role": "worker", "id": "codist.trace"}, {"kind": "ac", "id": ac_id}, {"note_id": ..., "kind": "command_substitution", "affects_current": False, "text": json.dumps(...)})` 入账；被拒替换不写账本。<br>3. `run_six_ac_e2e` 步骤 7b–8：先对隔离仓 `root` 试跑两条被拒替换（`pytest` 运行器与空 `reason`），实跑 `codist.closure check --milestone M1 --json` 断言 `counts["command_substitutions"] == 0`；再写入合法 `AC-81` 替换，直接从 `Ledger(root).verified_events()` 回读校验事件与全部四字段并跑 `codist.ledger verify --full` 退 0；随后实跑 `codist.closure check` 与 `codist.closure confirm`（M1/M2），断言真实收口报告给出 `M1: command_substitutions == 1`、`M2: command_substitutions == 0`。 |
| **r2 P2 advisory** | 第二阶段在途根对齐收口后未再次 `prd_revision scan`。 | `tests/test_six_ac_tightening_e2e.py::run_six_ac_e2e` 在第二阶段 M1/M2 `closure confirm` 后，对同一个阶段二在途根再次执行 `codist.prd_revision scan --root <root> --json`，断言 exit 0 且 `[item["drawing_id"] for item in scan["stale_drawings"]] == []`，并存入返回值 `open_stale_after_align` 由 `test_c6` 断言为空。 |

## 3. 本轮最新实跑收据（修改 `closure.py` 后全量重跑）

- `unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace -v` → **exit 0**（26 tests OK）
- `codist.arch check arch/ARCH-0001.md` → **exit 0**（`closure.py` 1436/1440，`W_ARCH_PLANNED_MATERIALIZED` 仅预期告警）
- `codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` → **exit 0**
- `unittest discover -s tests -t .`（见刷新后的 `dispatch/M7B/T5/full-suite.out`）→ `Ran 3454 tests in 1132.752s` / `FAILED (failures=1, skipped=3)`（唯一失败仍为获准的 M6 已知红 `test_m6_check_adds_no_prd_resigned_to_copy_ledger`）
- `dispatch/M7B/T5/liveness-summary.json`：`scanned=419`，`30 / 26 / 363`，F1–F9 全零 override 且终态活跃集全空。

## 4. 评审输出要求

1. 逐条核验 r2 残留的 **P1-4、P1-5、P1-8** 及 **P2 advisory** 是否均已闭环，并确认 `src/codist/closure.py` 最小改动未破坏既有契约/余量，且原已闭环 7 项无回退。
2. 末尾必须严格输出两行：
   ```
   P0=<n> P1=<n> P2=<n> P3=<n>
   CONCLUSION: pass|fail
   ```
