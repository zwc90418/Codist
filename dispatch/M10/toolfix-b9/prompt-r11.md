# b9-r11：收掉全仓比对剩下的 8 个回归（5 类根因）

我跑了全仓 302 个模块，并以 `git archive HEAD` 全树为基线逐模块比对。**基线绿、当前红**的 8 个模块归成 5 类，
下面每条都给了定位行与判据。只修这些，别顺手重构。

## A. `amend_file` 的 `now`/`today` 又冲突了（2 个模块）

`tests.test_scope_change_log`（2 errors）、`tests.test_task_freeze`（2 errors）都死在
`drawing.py:796 today = verdict_day(now, today)`：`amend_file` 进事务后把**锁内时点**当 `now` 传下去，
而调用方只给了 `today=2026-11-19` → 冲突抛 `ValueError`。

`check_file` 在 r9 已经改成「调用方 `today` 只当 RUN-DEBT 判定日、`run_debt_day` 单独传」，**把同一形态搬到 amend 链**：

- `_full_findings(...)` 增 `run_debt_day` 形参并透传给 `validate_machine`；
- `amend_findings` 不再把「锁内 `now` + 调用方 `today`」一起交给 `verdict_day`；
- 只读/无事务路径行为不变。

判据：`python -X utf8 -m unittest tests.test_scope_change_log tests.test_task_freeze tests.test_drawing_amend tests.test_drawing_contract` 全绿。

## B. `milestones confirm` 的 LedgerBusy 没传到 exit 4（1 个模块）

`tests.test_ledger_busy.BusyCodeTest.test_milestones_returns_4_with_code`：基线绿，现在 `2 != 4`。
测试把 `codist.milestones.Ledger` 打成 `verified_events`/`append`/`events` 全抛 `LedgerBusy`，期望 CLI 退 **4**（可重试）。
现在退 2，说明有业务拒绝路径抢在 `LedgerBusy` 之前返回。

修法：让 `LedgerBusy` 在任何业务判定之前传播到 CLI 的 4 号出口（`confirm` 里取账本/事件的那一步）。
**不许**把 `LedgerBusy` 吞成 2，也不许改测试的期望码。

## C. 夹具丢了「同版本冲突注册」的拒绝（1 个模块）

`tests.test_m10_provisional.test_conflicting_payload_for_old_revision_is_rejected` 期望 `fixture_append` 抛
`PayloadSchemaError("conflicting ARCH-0001 rev1 registrations")`，现在没抛。真实 `Ledger.append` 会拒（同版本不同内容），
伪造历史也必须拒——否则夹具能造出真实 append 造不出的账本。

修法：`tests/registration_support.fixture_append` 在写字节前补上 `Ledger.append` 的同一道冲突校验（复用它的实现，不要另写一份判断）。

## D. r5 的夹具迁移漏了两个模块（2 个模块）

`tests.test_slice_digest`、`tests.test_supervisor_authority` 仍在裸调 `ledger.append("arch.registered"/"drawing.validated", ...)`
→ `CapabilityError: 注册事件需要本次事务的收据核验许可`。把它们的注册历史种子改走 `fixture_append`。
**顺手全仓扫一遍**：`src/` 与 `tests/` 里还有没有裸 `append` 四类注册事件的地方，报告里给扫描命令与结果（应为 0）。

## E. 码表快照跟随常量（1 个模块）

`tests.test_gate_decoupling.LegacyAndPlanned.test_c4` 拿整张码表元数据做快照，因 `E_REVIEW_RECORD_MISSING` 的
`group`/`owner` 变化而失败。按 `terminal_rows()` 的实际值更新**期望值**；断言结构、条数、精确比对一律不动。

## F. `closure._isolated_root` 复制整仓会递归（1 个模块，我造的坑）

`tests.test_t12fix_self_closure` 报 `RecursionError`：`closure.py:477` 的 `copytree` 只忽略 `.git`/`__pycache__`/`.lock`，
而仓内 `.tmp/`（`.gitignore` 已忽略）被我放过一次仓副本，于是副本里套副本。

修法：`copytree` 的 ignore 增 `.tmp` 与 `run`（与 `.gitignore` 一致；它们是验收/临时产物，不是仓库输入）。
补一例：在根下造 `.tmp/nested/repo/...` 与 `run/x`，断言 `_isolated_root` 的副本里没有它们、且不会递归。

判据：`python -X utf8 -m unittest tests.test_t12fix_self_closure tests.test_closure_replay_basis tests.test_closure_idempotent` 全绿。

## 交回

- 报告写 `dispatch/M10/toolfix-b9/report-r11.md`。结尾 `STATUS: done | blocked`。
- 必跑（除上面各条判据外）：
  ```powershell
  python -X utf8 -m unittest tests.test_gate_decoupling tests.test_ledger_busy tests.test_m10_provisional tests.test_scope_change_log tests.test_slice_digest tests.test_supervisor_authority tests.test_t12fix_self_closure tests.test_task_freeze
  python -X utf8 -m unittest tests.test_run_debt tests.test_registration_transaction tests.test_registration_r4 tests.test_milestones_confirm tests.test_milestones tests.test_audit_impact_grant_gate
  python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .   # 0
  python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .  # pass
  git diff --check   # 0
  ```
- 不许改：`docs/DRAWING-CODES.md`、`tests/test_registration_r4.py`、`tests/test_audit_impact_*.py`、`tests/test_arch_v4_gates.py`。
- 每条都要给变异证据（改坏 → 目标用例变红 → 改回）。
