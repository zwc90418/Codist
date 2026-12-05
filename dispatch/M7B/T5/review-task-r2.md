# M7B T5-FIX1 只读复审任务（r2，针对 r1 的 9 P1 + 1 P2 闭环核验）

你是只读静态评审员。**严禁修改任何文件，严禁运行测试套件（`unittest` 等会超时挂死）**；可只读检查仓库内文件与单条轻量只读命令。

## 1. 背景与待核验写集

- 基线：`HEAD = d29dbcc`（M7B T4 已提交）；本轮 T5-FIX1 写集仅测试侧（零生产文件改动）：
  - `tests/gate_remedies.py`（681 行）
  - `tests/fixtures/emitted-codes.json`（369 行，363 码）
  - `tests/test_gate_liveness.py`（2219 行）
  - `tests/test_six_ac_tightening_e2e.py`（822 行）
  - 验收收据：`dispatch/M7B/T5/full-suite.out`、`dispatch/M7B/T5/liveness-report.json`、`dispatch/M7B/T5/liveness-summary.json`
- 禁区确认：未触碰 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、`scripts/**`、`src/codist/**`。
- 前置评审：`dispatch/M7B/T5/review/codex-r1.md`（P0=0 P1=9 P2=1 P3=0，fail）。

## 2. r1 的 10 条 Finding 与本轮逐条修法（请逐条打开文件核实）

| 编号 | r1 问题 | 本轮修法与核验位置 |
|---|---|---|
| **P1-1** | AST 扫描漏掉写在错误消息开头的真实 CLI 拒绝码（如 `E_FAIL_ON_UNKNOWN`、`E_FAIL_ON_EMPTY`） | `tests/gate_remedies.py:21-52` 新增 `MESSAGE_CODE_PREFIX`（匹配非文档串常量及 `ast.JoinedStr` 首段常量的 `CODE:` 前缀）。扫描全集由 407 增至 **419**（新增 12 个真实产出码：`BLOCK_ROUTE_MISMATCH`, `E_CHANNEL_CONFIG`, `E_CONFIRMATION_MISMATCH`, `E_CONFIRM_REQUIRED`, `E_DISPATCH_MULTI_ARTIFACT`, `E_DISPATCH_NO_STAGE`, `E_FAIL_ON_EMPTY`, `E_FAIL_ON_UNKNOWN`, `E_INPUT`, `E_LEDGER`, `E_LEDGER_EMPTY`, `E_SCAFFOLD`），三划分 `30 / 26 / 363` 互斥且并集=419。回归：`tests/test_gate_liveness.py::test_scanner_catches_message_prefixed_codes`（实跑 `codist.prd check --fail-on E_MADE_UP`）。 |
| **P1-2** | `E_PLACEHOLDER_MISSING` 误归为 `EDIT_CANDIDATE`，逃过跃迁覆盖断言 | 从 `tests/fixtures/emitted-codes.json` 移出，迁入 `tests/gate_remedies.py` `STATE_GATES["E_PLACEHOLDER_MISSING"]`（归属 F5）。在 `tests/test_gate_liveness.py::_run_f5` 新增 `F5b_placeholder_missing`：触发 `codist.arch check --placeholder` 报 `E_PLACEHOLDER_MISSING`，**不改候选文件一字节**（前后逐字节比对 `candidate_bytes_before`），落匹配摘要占位 + `review_placeholder check` + `arch register` + `arch check --placeholder` 清零。 |
| **P1-3** | `BLOCK_REVIEW_WAIVER` 仅写 `review waive --root {root}` 缺必填参数；多条 `BLOCK_*` 用只读 `flow check --ladder` | `tests/gate_remedies.py:98-186` 全部 8 条 `BLOCK_*` 均改为完整参数的可执行操作员决定命令（零 `flow check --ladder`、零纯只读 `ledger verify`）：`BLOCK_REVIEW_WAIVER`/`BLOCK_VERDICT_CONFLICT` 补全 `--type/--artifact-id/--revision/--expires-at/--authorization/--reason/--at`；`BLOCK_AMEND_BUDGET` 用 `drawing close`；`BLOCK_AUTH_REQUIRED` 用 `drawing reopen --approved-by operator`；`BLOCK_SCOPE_CHANGE` 用 `drawing amend --reason scope`；`BLOCK_REQUIREMENT_CONFLICT` 用 `prd confirm --by operator --authorized-by ... --resign`；`BLOCK_CONFIRM_REQUIRED` 用 `doctor --rules --confirmed`；`BLOCK_LEDGER_UNRECOVERABLE` 用 `ledger recover` + verify。回归：`test_human_decision_remedies_are_executable_not_readonly_diagnostics` 在隔离根实跑全部 8 条并断言 exit 0。 |
| **P1-4** | 实跑状态变更在声明序列之外（F2 `task.accepted`、F6 清例外）；`E_ARCH_CLOCK_READ`/`E_RUN_DEBT_EXPIRED` 各自 argv 未实跑校验 | `tests/gate_remedies.py` `_state()` 显式拆分 `state_changes`（非 CLI 必要状态变更）、`remedy`（变更 CLI）、`verify`（复验 CLI）。`tests/test_gate_liveness.py` 引入 `TransitionStep(kind, label, action, codes, cmd_refs, state_refs)` 与覆盖追踪器：1) `state_change` 必须已在对应码的 `state_changes` 声明；2) 22 个可执行 `STATE_GATES` 码的**每一条** `remedy` 与 `verify` 均被逐码渲染并实跑 exit 0（覆盖断言核对索引集合相等）；3) F6 拆分 5 步逐个清例外（活跃集 5→4→3→2→1→0）并分别渲染实跑 5 个码各自的 `verify` CLI。回归：`test_corrupted_remedy_argv_is_detected` 给 `E_ARCH_CLOCK_READ` 和 `E_RUN_DEBT_EXPIRED` 塞入 `--bogus-p1-4-flag`，断言 F6 实跑失败。 |
| **P1-5** | 探针失败（空 stdout / 非法 JSON / `E_INPUT` exit 3）静默返回空集而判绿 | `tests/test_gate_liveness.py` 新增 `ProbeError`、`_parse_json_codes`、`_probe_cli_json_result`、`_probe_cli_text_result`：退出码不在 `allowed_exit_codes`（如 `E_INPUT` 的 exit 3）、空 stdout、坏 JSON、或非 0 退出却无码一律抛 `ProbeError`，绝不静默返回 `set()`。F1–F9 全部 CLI 探针均已切换。回归：`test_probe_rejects_unparseable_or_input_error_output` 直接喂 `(3, "", "E_INPUT: missing file")` 等 7 组坏输出，断言均抛 `ProbeError`。 |
| **P1-6** | F7 删的是 `arch/REGISTRY.json` 而非注册快照，从未触发 `E_ARCH_SNAPSHOT_MISSING` / `E_ARCH_SNAPSHOT_HASH` | `tests/test_gate_liveness.py::_run_f7`（F7b）：在隔离根中定位真实注册快照 `arch/ARCH-0001.rev3.md`，1) 删除真快照并删 `arch/REGISTRY.json`，执行 `arch rebuild` 断言非 0 且含 `E_ARCH_SNAPSHOT_MISSING`、未写 `REGISTRY.json`，恢复原始字节后 `arch rebuild` 退 0；2) 篡改真快照字节触发 `E_ARCH_SNAPSHOT_HASH` 且未写 `REGISTRY.json`，恢复原始字节后 `arch rebuild` 退 0。 |
| **P1-7** | “已收口且被收紧老图不追溯”未演练（未写 `drawing.closed`，且用字符串查 `stale_drawings` 对象数组） | `tests/test_six_ac_tightening_e2e.py::verify_closed_historical_non_retroactivity`（由 `test_closed_affected_drawings_exempted_as_historical` 与 `test_c6` 共同调用）：在隔离根中对四张受影响图（DRW-0001/0002/0005/0014）先落真实 CLI `codist.drawing close`（断言账本含 4 条 `drawing.closed`），再升 PRD rev2 收紧六 AC + `impact_cone record`，跑 `codist.prd_revision scan --json` 退 0，**按 `item["drawing_id"]`** 核对 `stale_drawings == []`、`historical` 精确为四张图且 `closure == "drawing.closed"`，无关图 DRW-0099 不在二者中且派工放行。阶段二在途图则核对未收口时 4 图按 `drawing_id` 进入 `stale_drawings`、对齐收口后归零。（注：`drawing_checks.py:1948` 的 `REOPEN_TASK_KINDS={"repair","fix-only"}` 在禁区外且 0 余量，故将「已收口老图不追溯」与「在途图 align 收口」拆为前后两个隔离根阶段。） |
| **P1-8** | AC-81（缺 4 字段/解析门/运行器白名单/替换账本事件/收口计数）与 AC-48（缺事件类型/错误码漂移检查）缺少行为级证据 | `tests/test_six_ac_tightening_e2e.py::_write_tightened_implementations_and_tests` 补全六条收紧的完整行为级实现与正反例测试：AC-48 `check_skill_enums` 校验命令 + 判定值（含 `merged`）+ 事件类型 + 错误码四维漂移，四类负例均被拒；AC-81 `process_substitution` 校验 `ac_id/original_cmd/actual_cmd/reason` 四字段缺一按 `E_AC_NOT_EXECUTED`、复用 `classify_ac_cmd` 解析门与 `unittest` 运行器白名单（拒 `pytest` 与 shell 注入）、写入 `ac.command_substituted` 账本事件、`closure_substitution_summary` 统计替换条数；AC-08/69/70/111 亦同步补齐完整正反例。 |
| **P1-9** | 旧 `full-suite.out` 有 2 个失败（含 `test_current_segment_references_have_explicit_repository_allowlist`），缺当前写集收据 | 已重跑全量并覆盖写入 `dispatch/M7B/T5/full-suite.out`：`Ran 3454 tests in 1292.629s`，`FAILED (failures=1, skipped=3)`，唯一失败是获准的 M6 已知红 `test_m6_check_adds_no_prd_resigned_to_copy_ledger`（`E_ARCH_MODULE_UNMAPPED: src/codist/alignment.py`），无第二个失败。 |
| **P2-1** | F9 阻塞态调 `milestones.arch_gate_report()` 却记为 `codist.milestones confirm` | `tests/test_gate_liveness.py::_run_f9`（F9d/F9e）：纯函数探针准确标注 `milestones.arch_gate_report`，并在解除前各自执行一次阻塞态真实 CLI `codist.milestones confirm ... --json`（断言 exit 2 且命中 `E_MS_ARCH_HOLD` / `E_MS_ARCH_STALE`），由此真实 CLI 观测记入 `codist.milestones confirm`。 |

## 3. 本轮实跑收据摘要

- `unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace -v` → **exit 0**（26 tests OK）
- `codist.arch check arch/ARCH-0001.md` → **exit 0**
- `codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` → **exit 0**
- `unittest discover -s tests -t .` → `Ran 3454 tests in 1292.629s` / `FAILED (failures=1, skipped=3)`（仅唯一允许的 M6 已知红，详见 `dispatch/M7B/T5/full-suite.out`）
- 全码统计（见 `dispatch/M7B/T5/liveness-summary.json`）：`scanned=419`，`STATE_GATES=30`（8 `human_decision_only` + 22 executable），`CORRUPT_ENV=26`，`EDIT_CANDIDATE=363`；F1–F9 全部 `final_active=[]`、`override_count=0`。

## 4. 评审输出要求

1. 逐条核验上述 **9 P1 + 1 P2** 是否均已真实闭环（直接读对应代码行与收据文件，不轻信摘要）。
2. 按规则：本轮新发现的问题若非上述 10 项未闭环，只作 **P2 advisory**（须附可复现输入），不阻断。
3. 末尾必须严格输出两行：
   ```
   P0=<n> P1=<n> P2=<n> P3=<n>
   CONCLUSION: pass|fail
   ```
