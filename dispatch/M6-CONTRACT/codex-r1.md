P0：无。

P1：无。

P2：无。

P3：

- 评审环境无法执行 `py -c`：`py.exe` 存在，但返回 `No installed Python found`。因此我未运行测试套件；基线的独立静态核对与已落盘证据一致。
- `dispatch/M6-CONTRACT/run/01-prd-check.out` 显示 117 条 `E_PRD_CONTRACT_DEBT`、73 条既有 `E_AC_UNREACHABLE`、0 block、exit 0。
- `run/03-baseline-tests.out`：12 tests OK；`run/04-manual-policy.out`：5 tests OK；`run/05-unittest-all.out`：2604 tests OK。以上仅读取既有收据，未重新执行。

核对结果：

- **基线一一对应：通过。** `docs/prd-contract-baseline.json` 共 57 条：`manual_fields` 30、`two_criteria` 12、`readonly_command` 15；落盘 PRD 输出的 117 条债务 finding 与这些 `(ac_id, rule)` 集合一致，无 stale、无新增。
- **新增即阻断：通过。** [`prd_contract_baseline.py:152-159`](F:/codist/src/codist/prd_contract_baseline.py:152) 只按 `(ac_id, rule)` 命中才转为 `E_PRD_CONTRACT_DEBT`；未命中 finding 原样保留 `E_AC_UNVERIFIABLE`。没有按 AC、里程碑或 severity 放行，也没有解析 message。
- **规则来源：通过。** [`closure_model.py:380-387`](F:/codist/src/codist/closure_model.py:380) 由判据直接写入 `rule`；基线模块消费该字段。
- **只读能力表：通过。** 本轮 diff 没有新增放行。`plan --check` 仍被拒绝：[`plan.py:53-57`](F:/codist/src/codist/plan.py:53) 获取锁，锁实现使用 `O_CREAT`（[`ledger_store.py:420`](F:/codist/src/codist/ledger_store.py:420)）；ManualPolicy 的拒绝断言仍在 [`test_m5b_checks.py:1835`](F:/codist/tests/test_m5b_checks.py:1835)。drawing full、rotate、recover、init、prd confirm、claims init --write 均按源码写盘证据进入基线。
- **due/owner/reason：通过。** 57 条均有非空字段；AC-40/43/46/47 为 `2026-11-30`，其余为 `2026-12-31`。`evaluate(..., today=...)` 通过参数接收日期（[`prd_contract_baseline.py:116-124`](F:/codist/src/codist/prd_contract_baseline.py:116)），CLI 传 `date.today()`（[`prd.py:632-638`](F:/codist/src/codist/prd.py:632)），测试使用固定日期。
- **过期与 pin/stale/shape：通过。** 相关码均在本地 `BASELINE_CODES`，只有 `E_PRD_CONTRACT_DEBT` 是 warn；其余为 block。测试覆盖 pin、stale、shape、overdue。
- **测试改回：通过。** 五个指定文件均断言真实 PRD 默认 exit 0，并保留债务 warning 形状；`test_plan_segments.py` 保留 `plan --check` 的单条 policy block，与未放行决定一致。`ManualPolicy` 五个测试未修改。
- **码表位置：通过，属可接受过渡。** 新码未加入 `codist.codes.CODES`，避免违反本轮写入范围及 `docs/PRD.draft.md` 同步约束；当前由 `BASELINE_CODES` 形成独立闭集。
- **`_baseline_applies`：通过。** 仅 `<root>/prd/` 内文件套用项目基线，外部夹具不会被错误 PIN；注册位 PRD 升版仍会因 hash/revision 不符产生 `E_PRD_BASELINE_PIN`。

结论：P0/P1/P2 = 0/0/0。