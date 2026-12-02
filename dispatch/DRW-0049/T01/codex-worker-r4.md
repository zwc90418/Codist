里程碑继承语义已在追加和回放两端生效。`M10A` 授权下，省略 `milestone` 的分配可取得额度；显式标为 `M10B` 的分配仍会被拒绝。

四组验证全绿：三组测试分别通过 18、43、54 项，均为 0 failures；`arch check` 返回 `findings: []`。没有改 `tests/test_m10_grant.py`。

唯一未按要求落地的是判据位置：两端仍共用 `src/codist/ledger_core.py:230` 的同一判据。迁入 `arch_headroom` 会违反现行分层并引入循环依赖，需要先确认新的分层方案。回执已写入 `dispatch/DRW-0049/T01/report-r4.md:1`。