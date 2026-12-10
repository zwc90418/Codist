# DRW-0064/T01 rev3 r12 修补记录

派工 `D-e502bdb462ef42f9a0d4bc06db1489e8`，运行 `57feccff2b7c4a88b67bf6c39fe6c334`，追踪 REQ-210 / AC-236。

| Finding | 实现 | 修补 | 回归与原始输出 |
|---|---|---|---|
| F-01 | [supervisor_loop.py:345](../../../src/codist/supervisor_loop.py#L345) | 在锁外读取信封并探测进程。锁内按写者有效时刻重取可见前缀、判断到期并追加。回拨时零追加，到期后预算为 120 秒。 | [test_ledger_time_view.py:1269](../../../tests/test_ledger_time_view.py#L1269) · [F-01.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-01.out) · 退出 0 |
| F-02 | [ledger_task_event.py:40](../../../scripts/ledger_task_event.py#L40) | 脚本保留预览。生效前后都拒绝直接写入 task.accepted。 | [test_m10_rituals.py:136](../../../tests/test_m10_rituals.py#L136) · [F-02.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-02.out) · 退出 0 |
| F-03 | [supervisor.py:230](../../../src/codist/supervisor.py#L230) · [supervisor_lease.py:241](../../../src/codist/supervisor_lease.py#L241) | 租约预检核对身份。新裁决在锁内读取一次默认或注入时钟。重放沿用既有裁决时刻，拒绝审计的历史时刻按需取得。 | [test_ledger_time_view.py:861](../../../tests/test_ledger_time_view.py#L861) · [test_ledger_time_view.py:796](../../../tests/test_ledger_time_view.py#L796) · [F-03.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-03.out) · 退出 0 |
| F-04 | [supervisor_authority.py:147](../../../src/codist/supervisor_authority.py#L147) | 按序号撤销命中的 grant，其他图纸的共享授权仍可用。PRD 历史回退按对象和版本识别撤销。 | [test_ledger_time_view.py:958](../../../tests/test_ledger_time_view.py#L958) · [test_ledger_time_view.py:934](../../../tests/test_ledger_time_view.py#L934) · [F-04.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-04.out) · 退出 0 |
| F-05 | [supervisor_adhoc.py:312](../../../src/codist/supervisor_adhoc.py#L312) | 生效前探测后读钟，倒序即拒绝，并保留旧写链结束时区偏移。生效后由锁内有效时刻盖章。 | [test_ledger_time_view.py:245](../../../tests/test_ledger_time_view.py#L245) · [test_ledger_time_view.py:290](../../../tests/test_ledger_time_view.py#L290) · [F-05.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-05.out) · 退出 0 |
| F-06 | [supervisor_wake.py:387](../../../src/codist/supervisor_wake.py#L387) | 首次 requested 追加前失败时回收准备物，同一 PreparedRun 可重试。事件持久化后 HEAD 写入失败时保留准备物供恢复。 | [test_ledger_time_view.py:393](../../../tests/test_ledger_time_view.py#L393) · [test_ledger_time_view.py:420](../../../tests/test_ledger_time_view.py#L420) · [F-06.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-06.out) · 退出 0 |
| F-07 | [ledger_time_view.py:107](../../../src/codist/ledger_time_view.py#L107) · [supervisor_resume.py:84](../../../src/codist/supervisor_resume.py#L84) | AST 门覆盖 ==、!= 和 operator.eq/ne。裁决恢复的时刻等价比较归时间模块，序列化记录身份继续逐字比较。 | [test_ledger_time_view.py:1250](../../../tests/test_ledger_time_view.py#L1250) · [F-07.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-07.out) · 退出 0 |
| F-08 | [closure.py:1449](../../../src/codist/closure.py#L1449) | 收口 CLI 对历史无时区时间报告 E_FIELD_OUT_OF_RANGE、/ledger/at 和修法，退出 3 且零追加。裁决 CLI 保留原错误消息。 | [test_ledger_time_view.py:564](../../../tests/test_ledger_time_view.py#L564) · [F-08.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-08.out) · 退出 0 |

F-01 在上一轮官方评审留存源码上复现提前记 ended，退出 1。最终代码在有效时刻达到 10:02 后才记录 ended。 [r11-baseline-F-01.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/r11-baseline-F-01.out) · [F-01.out](../../../run/workers/57feccff2b7c4a88b67bf6c39fe6c334/F-01.out)

注册门禁、写集与扩展兼容对照见 [施工收据](receipt.md)。
