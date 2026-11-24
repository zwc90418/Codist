STATUS: done

# M9-FIX-A1 施工报告

## 1. 结论摘要

已完成 3 个测试文件的定点修复（未碰 `src/` 与其他测试文件），5 条指定验收命令全部绿灯通过（`exit=0`）。

## 2. 改动明细

1. `tests/test_prd_consistency.py`（`L32-L40`）：
   - `test_unknown_event_name_is_reported`：将未知事件名样本从 `` `supervisor.handover` `` 替换为 `` `supervisor.improvised` ``，断言保持不动；
   - `test_known_event_name_passes`：在原有 `` `prd.registered` `` 断言之外，增补 `` `supervisor.handover` `` 正向样本校验。
2. `tests/test_prd_register.py`（`L82`）：
   - `test_register_surfaces_requirement_warnings`：将未知事件名样本从 `` `supervisor.handover` `` 替换为 `` `supervisor.improvised` ``，断言保持不动。
3. `tests/test_ledger_handover_event.py`（`L1-L29`、`L77-L85`）：
   - 移除 `from codist import ledger as ledger_cli` 及不再使用的 `contextlib`/`io` 导入，消除对 `tests/test_layers.py::test_no_module_imports_ledger_cli` 的违例；
   - 保留全部 3 条测试方法，在 `test_valid_payload_appends_and_passes_ledger_verify_full` 中改用 `store.verify()`、`ledger_store.verify(root)`、`store.verified_events()`、`ledger_core.verify_events()`、`envelope_report()`、`payload_report()` 验证合法 `supervisor.handover` 事件的追加与全量链/形状校验。

## 3. 验收结果（真实运行输出，5 条全绿）

全部调用记录由执行脚本直接追加写入 `dispatch/M9/FIX-A1/gates.log`：

```text
M9-FIX-A1 | 2026-11-25T03:08:12+08:00 | py -X utf8 -m unittest tests.test_prd_consistency -v | exit=0 | out=run/01-unittest-prd-consistency.out | sha256=93f370b8abec7e995bd2a44f5682798b957244bfc8f357c55ea2ef4587ed9506
M9-FIX-A1 | 2026-11-25T03:08:13+08:00 | py -X utf8 -m unittest tests.test_prd_register -v | exit=0 | out=run/02-unittest-prd-register.out | sha256=201120034ae24edf71bcb1c7f95e46b6cc3a558ea505aba2d21d0ec55b2cf702
M9-FIX-A1 | 2026-11-25T03:08:13+08:00 | py -X utf8 -m unittest tests.test_ledger_handover_event -v | exit=0 | out=run/03-unittest-ledger-handover-event.out | sha256=c62efe41ce235947c008b9c32593defc3dd7af39a6e82e27f712f838a345f030
M9-FIX-A1 | 2026-11-25T03:08:15+08:00 | py -X utf8 -m unittest tests.test_layers -v | exit=0 | out=run/04-unittest-layers.out | sha256=8a47f5ef6e2b7c735520721d48166214247b16bb757cd9a7a6afc5a63913c0f0
M9-FIX-A1 | 2026-11-25T03:08:33+08:00 | py -X utf8 -m unittest tests.test_baseline_gate -v | exit=0 | out=run/05-unittest-baseline-gate.out | sha256=4b184ce7ff9ced3245c1c3b0e5ce3d08aac43c8eb26d58cfac9e8b6ba80913db
```

### 3.1 `py -X utf8 -m unittest tests.test_prd_consistency -v`（`run/01-unittest-prd-consistency.out`）
```text
test_known_event_name_passes (tests.test_prd_consistency.RequirementRefsTest.test_known_event_name_passes) ... ok
test_unknown_event_name_is_reported (tests.test_prd_consistency.RequirementRefsTest.test_unknown_event_name_is_reported) ... ok

----------------------------------------------------------------------
Ran 18 tests in 0.046s

OK
```

### 3.2 `py -X utf8 -m unittest tests.test_prd_register -v`（`run/02-unittest-prd-register.out`）
```text
test_register_surfaces_requirement_warnings (tests.test_prd_register.RegisterTest.test_register_surfaces_requirement_warnings)
注册不因 warning 拒绝，但也不许静默：未知事件名要能从返回值里看见。 ... ok

----------------------------------------------------------------------
Ran 17 tests in 0.763s

OK
```

### 3.3 `py -X utf8 -m unittest tests.test_ledger_handover_event -v`（`run/03-unittest-ledger-handover-event.out`）
```text
test_event_is_registered_in_both_event_types_and_shapes (tests.test_ledger_handover_event.SupervisorHandoverEventTest.test_event_is_registered_in_both_event_types_and_shapes) ... ok
test_missing_to_session_and_invalid_mode_are_refused (tests.test_ledger_handover_event.SupervisorHandoverEventTest.test_missing_to_session_and_invalid_mode_are_refused) ... ok
test_valid_payload_appends_and_passes_ledger_verify_full (tests.test_ledger_handover_event.SupervisorHandoverEventTest.test_valid_payload_appends_and_passes_ledger_verify_full) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.082s

OK
```

### 3.4 `py -X utf8 -m unittest tests.test_layers -v`（`run/04-unittest-layers.out`）
```text
test_no_module_imports_ledger_cli (tests.test_layers.LayersTest.test_no_module_imports_ledger_cli) ... ok

----------------------------------------------------------------------
Ran 7 tests in 1.972s

OK
```

### 3.5 `py -X utf8 -m unittest tests.test_baseline_gate -v`（`run/05-unittest-baseline-gate.out`）
```text
test_baseline_ids_are_present_and_pass (tests.test_baseline_gate.BaselineGateTest.test_baseline_ids_are_present_and_pass) ... ok
test_missing_discovered_id_fails (tests.test_baseline_gate.BaselineGateTest.test_missing_discovered_id_fails) ... ok
test_registered_rename_resolves_explicitly (tests.test_baseline_gate.BaselineGateTest.test_registered_rename_resolves_explicitly) ... ok
test_removed_baseline_line_fails (tests.test_baseline_gate.BaselineGateTest.test_removed_baseline_line_fails) ... ok
test_unregistered_rename_fails (tests.test_baseline_gate.BaselineGateTest.test_unregistered_rename_fails) ... ok

----------------------------------------------------------------------
Ran 5 tests in 17.839s

OK
```

## 4. `git status --porcelain` 与范围核对

本轮实际改动**仅限以下 3 个测试文件 + 本任务 dispatch 产物**（工作区中其余条目均为本轮启动前既有 M9 前序改动/历史未跟踪文件，本轮未碰）：

- 本轮修改：`tests/test_prd_consistency.py`、`tests/test_prd_register.py`、`tests/test_ledger_handover_event.py`
- 本轮产物：`dispatch/M9/FIX-A1/{gates.log, receipt.md, report.md, run/01..05-*.out}`（未碰 `prompt.md`）

`git status --porcelain -- tests/test_prd_consistency.py tests/test_prd_register.py tests/test_ledger_handover_event.py dispatch/M9/FIX-A1/` 对应条目（节选自全量 `git status --porcelain` 实测输出）：

```text
 M tests/test_prd_consistency.py
 M tests/test_prd_register.py
?? dispatch/M9/FIX-A1/
?? tests/test_ledger_handover_event.py
```

全量 `git status --porcelain` 中所有已修改/重命名条目（含本轮前既有 M9 改动，本轮只新增了上述 `test_prd_consistency.py`、`test_prd_register.py` 改动及 `test_ledger_handover_event.py`、`dispatch/M9/FIX-A1/` 产物）：

```text
 M arch/ARCH-0001.md
 M arch/REGISTRY.json
 M dispatch/M8/OPS-LOG.md
 M dispatch/M9/CLAIMS-MIGRATION/migrate-report.json
 M dispatch/M9/SUPERVISOR-STATE.md
 M dispatch/M9/r06_make_placeholder.py
 M docs/MILESTONES.draft.md
 M docs/PROGRESS.md
 M docs/plan.milestones.json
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
 M tests/test_prd_consistency.py
 M tests/test_prd_register.py
 M tests/test_review_debt.py
 M tests/test_review_debt_retro.py
?? dispatch/M9/FIX-A1/
?? tests/test_ledger_handover_event.py
```

（注：未跟踪目录/文件里另有本轮前既有的 `arch/ARCH-0001.rev33.md`、`arch/impacts/...`、`dispatch/C10-*`、`dispatch/DRW-*`、`dispatch/FIX-*`、`dispatch/M8/*`、`dispatch/M9/*`、`prd/PRD-0001.rev39.json`、`reviews/*.placeholder.json`，本轮均未触碰。）

## 5. 禁区核对

- 未碰 `src/codist/`；未碰其他测试文件；未删测试/放宽断言；未跑全量套件；未调用 `codex exec`；未执行任何 Git 写操作。
- 详细行号清单见 `dispatch/M9/FIX-A1/receipt.md`。
