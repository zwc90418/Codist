STATUS: done

# M9-ARCH33 施工报告

## 1. 结论摘要

已完成 `ARCH-0001` 升版至 **rev33**（`arch_hash=a9ee91d312f1e7609ed16d94ad9cba28e287dcbe7f42dac2fe3fa34fc75c11c1`）并同步登记账本事件 `supervisor.handover`：

- `arch/ARCH-0001.md`：`revision` `32 → 33`，`prd` 钉 `PRD-0001 rev39`（`35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5`），`confirmation.at` 取本次实测墙钟 `2026-11-25T02:33:13+08:00`；新增组件 `supervisor`（17 个组件）与 12 个 `planned` 模块（150 个模块 = 138 existing + 12 planned）；`target_state` 新增 `M9` 行（M3/M7/M7B/M8 零改动）；文首新增 `## rev33 变更说明` 小节（rev32 及更早小节零改动）；`layers`/`adrs`/`technology`/`build_buy` 零改动、零删除。
- `src/codist/ledger_core.py` & `src/codist/ledger_shapes.py`：在事件闭集、能力表（角色 `validator`）及 `SHAPES` 中登记 `supervisor.handover`，并复用既有 `DISPATCH_OUTCOMES` 枚举判据对 `mode ∈ {"warm", "takeover"}` 生效拒绝。
- `tests/test_ledger_handover_event.py`：新增 3 条离线测试，3/3 OK；同时同步更新 3 个存量 `EVENT_TYPES` 显式棘轮测试（`test_event_payload_shapes.py`、`test_ledger_core_closure.py`、`test_arch_schema_versions.py`）以保持存量全绿不回归。

## 2. 验收结果（真实运行输出）

### 2.1 `arch check`
- 命令：`py -X utf8 -m codist.arch check arch/ARCH-0001.md`
- **Exit code**：`0`
- **Finding 计数**：`0 block / 1 warn`
- 原始输出（`run/01-arch-check.out`）：
  ```text
  W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
  ```
  （无 `E_ARCH_MODULE_UNMAPPED` 或 `E_ARCH_MODULE_GHOST`；12 个 `planned` 模块均被 `target_state` M9 行覆盖且校验通过；此前 `W_ARCH_PRD_BEHIND_CLEAN` 已随 PRD rev39 重钉消除。）

### 2.2 `ledger verify --full`
- 命令：`py -X utf8 -m codist.ledger verify --full`
- **Exit code**：`0`（无报错输出，`run/02-ledger-verify.out` 为 0 字节）

### 2.3 新测试与存量回归测试
- 新测试 `py -X utf8 -m unittest tests.test_ledger_handover_event -v`：**exit 0，3/3 OK（0.082s）**（`run/03-unittest-handover.out`）：
  - `test_event_is_registered_in_both_event_types_and_shapes` ... ok
  - `test_missing_to_session_and_invalid_mode_are_refused` ... ok
  - `test_valid_payload_appends_and_passes_ledger_verify_full` ... ok
- 存量账本与形状回归（仓库真实模块名为 `tests.test_event_payload_shapes`，无 `tests.test_ledger_shapes`）：
  `py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_ledger_core tests.test_ledger_core_closure tests.test_capability_table tests.test_ledger_schema -v`
  → **exit 0，59/59 OK（0.619s）**（`run/04-unittest-ledger-reg.out`）
- 存量 ARCH 棘轮与能力基线回归（仓库真实模块名为 `tests.test_arch_ratchet_anchor`，无 `tests.test_arch_ratchet`）：
  `py -X utf8 -m unittest tests.test_arch_ratchet_anchor tests.test_arch_schema_versions tests.test_code_capability_trace -v`
  → **exit 0，55/55 OK（30.333s）**（`run/05-unittest-arch-cap.out`）

### 2.4 `milestones check docs/MILESTONES.draft.md`（预期未转绿及原因）
- 命令：`py -X utf8 -m codist.milestones check docs/MILESTONES.draft.md`
- **Exit code**：`2`（`run/06-milestones-check.out`）
- 原始输出：
  ```text
  E_MS_PRD_MISMATCH /arch: 三方 pin 不一致：PRD 账本已注册 PRD-0001 rev39（35fdee149a2f…），ARCH 注册事件钉的是 PRD-0001 rev38（5bf82bfa91d9…）
    fix: prd 的 id / rev / hash 必须与已注册的 PRD 一致
  ```
- **客观原因**：`src/codist/milestones.py:553` 的 `_arch_pin_findings` 核对的是账本 `ledger/` 中已注册的 `arch.registered` 事件（当前仍为 rev32）以及 `docs/MILESTONES.draft.md:433-437` 钉住的 `arch.rev=32`。本轮合同明确禁止触碰 `ledger/` 与 `docs/MILESTONES.draft.md`，因此草稿阶段 `milestones check` 必然仍报 `E_MS_PRD_MISMATCH`。待督导完成 `codist.arch register` 注册 rev33 并将 `docs/MILESTONES.draft.md` 的 `arch` pin 更新至 `rev: 33` / `hash: a9ee91d312f1e7609ed16d94ad9cba28e287dcbe7f42dac2fe3fa34fc75c11c1` 后，该门禁即解开为 exit 0。

## 3. 是否动了棘轮（`arch/ratchet*.json`）或能力基线（`docs/capability-baseline.json`）

- **`arch/ratchet*.json`：未动（零修改）**。
  - `src/codist/ledger_core.py`：`978 → 978` 行（上限 978，同轮等量抵消，净增 `0`）。
  - `src/codist/ledger_shapes.py`：`443 → 441` 行（上限 443，净增 `-2`）。
- **`docs/capability-baseline.json`：未动（零修改）**。
  - `tests.test_code_capability_trace` 全绿通过，无新增码表/CLI 枚举项触发重冻。

## 4. 存量事件闭集测试同步说明

由于 `EVENT_TYPES` 由 42 类增至 43 类（新增 `supervisor.handover`），仓库内 3 条显式锁定事件闭集的存量测试自带防静默增删棘轮，已同步做最小机械增补以保证存量不回归：
1. `tests/test_event_payload_shapes.py`：在 `GOOD` 字典补 1 条 `supervisor.handover` 正例（`set(GOOD) == set(EVENT_TYPES)`）；
2. `tests/test_ledger_core_closure.py`：在 `LEGACY_EVENT_TYPES` 差集补 `"supervisor.handover"`；
3. `tests/test_arch_schema_versions.py`：`len(EVENT_TYPES)` 棘轮 `42 → 43` 并补 `assertIn("supervisor.handover", EVENT_TYPES)`。

## 5. 禁区核对与 `git status --porcelain` 全量输出

- 未触碰：`prd/`、`reqdiscuss/`、`drawings/`、`reviews/`、`ledger/`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/capability-baseline.json`、`arch/ratchet*.json`、`.git`。
- 未执行任何 Git 写操作；未跑全量测试套件。
- 详细行号清单见 `dispatch/M9/ARCH33/receipt.md`，门禁哈希日志见 `dispatch/M9/ARCH33/gates.log`。

```text
 M arch/ARCH-0001.md
 M dispatch/M8/OPS-LOG.md
 M dispatch/M9/CLAIMS-MIGRATION/migrate-report.json
 M dispatch/M9/SUPERVISOR-STATE.md
 M docs/MILESTONES.draft.md
 M docs/prd-contract-baseline.json
 M ledger/current.jsonl
 M prd/PRD-0001.md
 M prd/REGISTRY.json
R  dispatch/M9/reqdiscuss-2026-11-24-m9-supervisor.md -> reqdiscuss/codist/2026-11-24-m9-supervisor.md
 M reqdiscuss/codist/claims.json
 M reqdiscuss/codist/coverage.json
 M reviews/REVIEW-DEBT.json
 M src/codist/ledger_core.py
 M src/codist/ledger_shapes.py
 M tests/test_arch_schema_versions.py
 M tests/test_event_payload_shapes.py
 M tests/test_ledger_core_closure.py
?? dispatch/C10-A1/
?? dispatch/C10-ARCH22/
?? dispatch/C10-ARCH23/
?? dispatch/C10-B1/
?? dispatch/C10-D4/
?? dispatch/C10-D5/
?? dispatch/C10-DESIGN/
?? dispatch/C10-KICKOFF/
?? dispatch/C10-M7/ARCH-0001.rev24.baseline.json
?? dispatch/C10-M7/ARCH-0001.rev24.draft.md
?? dispatch/C10-M7/DRW-0021-T01/
?? dispatch/C10-M7/DRW-0021-task-specs.txt
?? dispatch/C10-M7/DRW-0021/
?? dispatch/C10-M7/T02/
?? dispatch/C10-M7/T03/
?? dispatch/C10-M7/T04/
?? dispatch/C10-M7/T05/
?? dispatch/C10-M7/T06/
?? dispatch/C10-M7/apply_rev24.py
?? dispatch/C10-M7/build_rev24.py
?? dispatch/C10-M7/codex-review-rev24.md
?? dispatch/C10-M7/codex-review-rev24b.md
?? dispatch/C10-M7/full-suite-final.out
?? dispatch/C10-M7/full-suite-final2.out
?? dispatch/C10-M7/full-suite-final3.out
?? dispatch/C10-M7/group_failures.py
?? dispatch/C10-M7/make_review_rev24.py
?? dispatch/C10-M7/rev24-meta.json
?? dispatch/C10-M7/review-task-rev24.md
?? dispatch/C10-M7/review-task-rev24b.md
?? dispatch/DRW-0019/T03/run/inspect_arch.py
?? dispatch/DRW-0019/T03/run/inspect_parsers.py
?? dispatch/DRW-0019/T03/run/list_cli.py
?? dispatch/DRW-0019/T03/run/list_codes.py
?? dispatch/DRW-0019/T03/run/make_fixtures.py
?? dispatch/DRW-0019/T03/run/new_surface_block.py.txt
?? dispatch/DRW-0019/T03/run/patch_lexer.py
?? dispatch/DRW-0019/T03/run/patch_lexer10.py
?? dispatch/DRW-0019/T03/run/patch_lexer11.py
?? dispatch/DRW-0019/T03/run/patch_lexer12.py
?? dispatch/DRW-0019/T03/run/patch_lexer2.py
?? dispatch/DRW-0019/T03/run/patch_lexer3.py
?? dispatch/DRW-0019/T03/run/patch_lexer4.py
?? dispatch/DRW-0019/T03/run/patch_lexer5.py
?? dispatch/DRW-0019/T03/run/patch_lexer6.py
?? dispatch/DRW-0019/T03/run/patch_lexer7.py
?? dispatch/DRW-0019/T03/run/patch_lexer8.py
?? dispatch/DRW-0019/T03/run/patch_lexer9.py
?? dispatch/DRW-0019/T03/run/patch_real_parser.py
?? dispatch/DRW-0019/T03/run/patch_real_parser2.py
?? dispatch/DRW-0019/T03/run/patch_surface.py
?? dispatch/DRW-0019/T03/run/patch_surface10.py
?? dispatch/DRW-0019/T03/run/patch_surface2.py
?? dispatch/DRW-0019/T03/run/patch_surface3.py
?? dispatch/DRW-0019/T03/run/patch_surface4.py
?? dispatch/DRW-0019/T03/run/patch_surface5.py
?? dispatch/DRW-0019/T03/run/patch_surface6.py
?? dispatch/DRW-0019/T03/run/patch_surface7.py
?? dispatch/DRW-0019/T03/run/patch_surface8.py
?? dispatch/DRW-0019/T03/run/patch_surface9.py
?? dispatch/DRW-0019/T03/run/patch_tests.py
?? dispatch/DRW-0019/T03/run/patch_tests2.py
?? dispatch/DRW-0019/T03/run/patch_tests3.py
?? dispatch/DRW-0019/T03/run/probe_real_parser.py
?? dispatch/DRW-0019/T03/run/probe_surface.py
?? dispatch/DRW-0019/T03/run/receipt_facts.py
?? dispatch/DRW-0019/T03/run/run_gates.py
?? dispatch/DRW-0019/T03/run/run_steps.py
?? dispatch/DRW-0023/T07/r2-red.out
?? dispatch/DRW-0023/T07/r2-targeted.out
?? dispatch/DRW-0023/T07/r2-worker-final.out
?? dispatch/DRW-0023/T07/review-task-r2.md
?? dispatch/FIX-REVIEW-ENTRY/run/08-full-suite.out
?? dispatch/FIX-REVIEW-ENTRY/run/11-full-suite-final.out
?? dispatch/FIX-SIG-MERGE/run/08-full-suite.out
?? dispatch/M8/ac-shape.txt
?? dispatch/M8/amend-rev10.out
?? dispatch/M8/close-drw0023.out
?? dispatch/M8/commit-msg.txt
?? dispatch/M8/commit-msg2.txt
?? dispatch/M8/commit-msg3.txt
?? dispatch/M8/commit-msg4.txt
?? dispatch/M8/commit-msg5.txt
?? dispatch/M8/failures.txt
?? dispatch/M8/failures2.txt
?? dispatch/M8/full-suite-1.out
?? dispatch/M8/full-suite-2.out
?? dispatch/M8/g12.out
?? dispatch/M8/g12b.out
?? dispatch/M8/head-fails.txt
?? dispatch/M8/m8b-cases.txt
?? dispatch/M8/m8b-reqs.txt
?? dispatch/M8/suite2-fails.txt
?? dispatch/M8/t-channel.out
?? dispatch/M8/t-fail-a.out
?? dispatch/M8/t-fail-b.out
?? dispatch/M8/t-head-realrepo.out
?? dispatch/M8/tests-head-taskstate.out
?? dispatch/M8/tests-m8a-2.out
?? dispatch/M8/tests-m8a.out
?? dispatch/M8/tests-plan.out
?? dispatch/M8/v-arch.out
?? dispatch/M8/v-next-preflight.json
?? dispatch/M8/v-seg.out
?? dispatch/M8/v-segref.out
?? dispatch/M8/v-t01a.out
?? dispatch/M8/v-t01b.out
?? dispatch/M8/v-t01c.out
?? dispatch/M8/v-targeted.out
?? dispatch/M8/v-worker-help.out
?? dispatch/M8/v-worker.out
?? dispatch/M9/ARCH33/
?? dispatch/M9/PRD39/agy-out.md
?? dispatch/M9/PRD39/agy-out.md.done.json
?? dispatch/M9/PRD39/blocked.md
?? dispatch/M9/PRD39/receipt.md
?? dispatch/M9/PRD39/run/
?? dispatch/M9/commit-msg-d1r06.txt
?? dispatch/M9/d3_prd39_review_debt.py
?? dispatch/M9/d3_sync_milestones_draft.py
?? dispatch/M9/ops-log-36.md
?? prd/PRD-0001.rev39.json
?? reviews/PRD-0001.rev39.placeholder.json
?? tests/test_ledger_handover_event.py
```
