# b9-r11 · 八个回归模块复跑通过

| 项 | 修复 |
|---|---|
| A | 修订事务把锁内日期通过 `run_debt_day` 传给 full 校验。调用方显式传入的 `now` 与 `today` 仍做一致性校验。日期回归同时核对 RUN-DEBT 实际判定日和 rev2 注册事件时点。 [修订入口](../../../src/codist/drawing.py#L807) · [日期判据](../../../tests/test_registration_transaction.py#L124) |
| B | `confirm` 先在事务中读取已验证事件，再取 PRD 上下文。为 busy 测试补上账本路径，使注入的 `LedgerBusy` 真正从事件读取处抛出。断言覆盖读取接缝、PRD 判定未执行、退出 4 和 `E_LEDGER_BUSY`。 [确认入口](../../../src/codist/milestones.py#L784) · [退出码判据](../../../tests/test_ledger_busy.py#L48) |
| C | `fixture_append` 在写字节前调用生产账本共用的 `effective_arch_registration`，同一 ARCH 版本异载荷仍报 `E_LEDGER_SCHEMA`。 [夹具校验](../../../tests/registration_support.py#L31) |
| D | `slice_digest` 和 `supervisor_authority` 的四类注册种子迁到 `fixture_append`。扫描发现的同类种子也迁移了，涉及 activation、drawing 和 milestones 三个探针，以及 `ledger_query`、`worker_contract.L1BudgetContract`、`m10_debt` 的夹具。 [切片种子](../../../tests/test_slice_digest.py#L261) · [督导种子](../../../tests/test_supervisor_authority.py#L2333) |
| E | `E_REVIEW_RECORD_MISSING` 的快照按 `terminal_rows()` 锁定为 `评审报告 / T04` 及完整修正提示。恢复 `OTHER_CODES` 共享对象，将两条新增终态码放入权威码表。三个 b9 新码显式计入增量，保留旧集合的 51/275 条计数、原 SHA-256 和精确比对。 [共享码表](../../../src/codist/codes.py#L146) · [旧集合与元数据判据](../../../tests/test_gate_decoupling.py#L877) |
| F | 隔离复制跳过 `.tmp` 和 `run`。回归在根下放入 `.tmp/nested/repo/docs/input.md` 与 `run/x`，断言复制完成、两目录均缺席、普通输入仍在副本中。 [复制入口](../../../src/codist/closure.py#L473) · [隔离回归](../../../tests/test_t12fix_self_closure.py#L121) |

## 指定判据

以下命令依次对应结果表。

```powershell
python -X utf8 -m unittest tests.test_scope_change_log tests.test_task_freeze tests.test_drawing_amend tests.test_drawing_contract
python -X utf8 -m unittest tests.test_t12fix_self_closure tests.test_closure_replay_basis tests.test_closure_idempotent
python -X utf8 -m unittest tests.test_gate_decoupling tests.test_ledger_busy tests.test_m10_provisional tests.test_scope_change_log tests.test_slice_digest tests.test_supervisor_authority tests.test_t12fix_self_closure tests.test_task_freeze
python -X utf8 -m unittest tests.test_run_debt tests.test_registration_transaction tests.test_registration_r4 tests.test_milestones_confirm tests.test_milestones tests.test_audit_impact_grant_gate
python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .
git diff --check
```

| 序号 | 结果 | 输出 |
|---|---|---|
| 1 | 113 例通过，退 0 | [amend](run/b9-r11-01-amend.out) |
| 2 | 34 例通过，退 0 | [closure](run/b9-r11-02-closure.out) |
| 3 | 102 例通过，退 0 | [八模块](run/b9-r11-03-eight.out) |
| 4 | 106 例通过，退 0 | [注册及影响面](run/b9-r11-04-registration.out) |
| 5 | 退 0，报告 `W_ARCH_PLANNED_MATERIALIZED` 和 `W_ARCH_BUDGET_UNCALIBRATED` | [ARCH](run/b9-r11-06-arch.out) |
| 6 | `pass`，退 0 | [图纸](run/b9-r11-07-drawing.out) |
| 7 | 退 0，工作区有既有 CRLF 转换提示 | [diff](run/b9-r11-09-diff-check.out) |

三个迁移探针与真实账本锁测试共 13 例全绿。`amend --apply`、显式越权拒绝、码表相关测试共 44 例全绿。债务模块 25 例全绿。额外跑 `tests.test_ledger_query` 和 `tests.test_worker_contract.L1BudgetContract` 共 11 例，10 例通过，`test_close_projection_no_self_waiver` 仍因 M8 preflight 读取 `arch/ratchet.json` 失败。用 `git archive HEAD` 全树复跑同一用例，在同一断言失败。 [探针及真锁](run/b9-r11-05-probes.out) · [相邻判据](run/b9-r11-05b-neighbors.out) · [债务](run/b9-r11-10-m10-debt.out) · [额外模块](run/b9-r11-scan-neighbors.out) · [HEAD 对照](run/b9-r11-ledger-query-head.out)

## 注册调用扫描

```powershell
rg -n -U '\.append\(\s*(?:event_type\s*=\s*)?[''\x22](arch\.registered|prd\.registered|drawing\.validated|milestones\.confirmed)[''\x22]' src tests -g '*.py'
rg -n -U '\.append\(\s*(event_type|ev_type|event|kind|[\w.]+\.event_type)\b' src tests -g '*.py'
rg -n -U '\b\w+\(\s*[''\x22](arch\.registered|prd\.registered|drawing\.validated|milestones\.confirmed)[''\x22]' src tests -g '*.py'
```

逐条核对接收对象和转发调用链，**裸写注册历史为 0 处**。字面量扫描命中 7 处事务 `tx.append`、3 处刻意触发拒绝的 `Ledger.append`。另有 `test_registration_r4.py` 用变量逐类验证裸写被拒。 [扫描输出](run/b9-r11-08-scan.out)

## 变异证据

每次通过独立 Python 进程加载单处变异，目标用例退 1。随后使用磁盘原源码重跑同一用例，全部退 0。每次前后核对目标源文件 SHA-256 相同。

| 项 | 改坏与命中的判据 | 红 → 恢复 |
|---|---|---|
| A | 改回同时传锁内时点和历史 `today`，`ScopeAmendTest.test_adding_a_requirement_with_a_task_passes` 抛日期冲突。再将 RUN-DEBT 判定日改为调用方日期，日期回归的 `today` 比对失败。 | [日期冲突红](run/b9-r11-mutation-A-red.out) · [绿](run/b9-r11-mutation-A-restored.out) · [判定日红](run/b9-r11-mutation-A-day-red.out) · [绿](run/b9-r11-mutation-A-day-restored.out) |
| B | 将 busy 分支改到出口 2，`test_milestones_returns_4_with_code` 报 `2 != 4`。将 PRD 判定提前到事件读取前，同用例的调用顺序断言失败。 | [出口红](run/b9-r11-mutation-B-exit-red.out) · [绿](run/b9-r11-mutation-B-exit-restored.out) · [顺序红](run/b9-r11-mutation-B-order-red.out) · [绿](run/b9-r11-mutation-B-order-restored.out) |
| C | 删除共用冲突校验，`test_conflicting_payload_for_old_revision_is_rejected` 报 `PayloadSchemaError not raised`。 | [红](run/b9-r11-mutation-C-red.out) · [绿](run/b9-r11-mutation-C-restored.out) |
| D | 切片和督导种子分别改回裸 `Ledger.append`，`SliceDigest.test_c2` 和 `LedgerView.test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt` 均报注册许可 `CapabilityError`。 | [切片红](run/b9-r11-mutation-D-slice-red.out) · [绿](run/b9-r11-mutation-D-slice-restored.out) · [督导红](run/b9-r11-mutation-D-authority-red.out) · [绿](run/b9-r11-mutation-D-authority-restored.out) |
| E | 改坏 `E_REVIEW_RECORD_MISSING` 的 `group` 和 `owner`，`LegacyAndPlanned.test_c4` 在精确行比对处失败。 | [红](run/b9-r11-mutation-E-red.out) · [绿](run/b9-r11-mutation-E-restored.out) |
| F | 从 ignore 删除 `.tmp` 和 `run`，新增回归的两个目录断言均失败。 | [红](run/b9-r11-mutation-F-red.out) · [绿](run/b9-r11-mutation-F-restored.out) |

D 扫描发现的其余夹具也逐个恢复裸写，目标用例均报同一注册许可错误，恢复后通过。 [查询红](run/b9-r11-mutation-D-query-red.out) · [绿](run/b9-r11-mutation-D-query-restored.out) · [worker 红](run/b9-r11-mutation-D-worker-red.out) · [绿](run/b9-r11-mutation-D-worker-restored.out) · [债务红](run/b9-r11-mutation-D-debt-red.out) · [绿](run/b9-r11-mutation-D-debt-restored.out) · [激活探针红](run/b9-r11-mutation-D-activation-probe-red.out) · [绿](run/b9-r11-mutation-D-activation-probe-restored.out) · [图纸探针红](run/b9-r11-mutation-D-drawing-probe-red.out) · [绿](run/b9-r11-mutation-D-drawing-probe-restored.out) · [里程碑探针红](run/b9-r11-mutation-D-milestones-probe-red.out) · [绿](run/b9-r11-mutation-D-milestones-probe-restored.out)

本轮未编辑 `docs/DRAWING-CODES.md`、`tests/test_registration_r4.py`、`tests/test_audit_impact_*.py` 或 `tests/test_arch_v4_gates.py`。Git 操作均为只读。 [证据 SHA-256](run/b9-r11-sha256.txt)

STATUS: done
