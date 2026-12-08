# DRW-0064/T01 rev3 r19 修补记录

派工 D-b1ceccb9b73f402396042d3c63d1c593，运行 d95b13dd1a4b45c996165f3c3efdddb9。REQ-210 / AC-236。

| 发现 | 修补与验证 | 实现与回归 | 修复前 / 修复后退出码 |
|---|---|---|---|
| F-01 | 记录、注册和关图的豁免复核按锁内时刻检查人工验收原始 at。同日回拨到记录前时零追加，等时通过。 | [drawing.py:1128](../../../src/codist/drawing.py#L1128) · [drawing.py:1139](../../../src/codist/drawing.py#L1139) · [drawing.py:1167](../../../src/codist/drawing.py#L1167) · [test_ledger_time_view.py:2691](../../../tests/test_ledger_time_view.py#L2691) · [test_ledger_time_view.py:2711](../../../tests/test_ledger_time_view.py#L2711) | [baseline-F-01.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-01.out) 1 · [baseline-F-01-record.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-01-record.out) 1 / [F-01.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/F-01.out) 0 |
| F-02 | 确认时由锁内有效时间判定评审债豁免。准备点已过期但锁内仍有效的豁免可通过，关图 hold 仍可在证据执行前由锁内复核阻断。 | [closure.py:1395](../../../src/codist/closure.py#L1395) · [test_ledger_time_view.py:2727](../../../tests/test_ledger_time_view.py#L2727) | [baseline-F-02.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-02.out) 1 / [F-02.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/F-02.out) 0 |
| F-03 | 冷启动以连续可见前缀规划。物理后缀中的同派发 ended 或 reconciled 仅否决重复写入，等到终态可见后，该派发从在途中移除。 | [supervisor_loop.py:332](../../../src/codist/supervisor_loop.py#L332) · [supervisor_reconcile.py:344](../../../src/codist/supervisor_reconcile.py#L344) · [test_ledger_time_view.py:2760](../../../tests/test_ledger_time_view.py#L2760) | [baseline-F-03.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-03.out) 1 / [F-03.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/F-03.out) 0 |
| F-04 | 生命周期脚本保留 completed dry-run，写入请求退出 2，并提示使用带 worker 收据和门禁的督导提交入口。 | [ledger_task_event.py:20](../../../scripts/ledger_task_event.py#L20) · [test_ledger_time_view.py:2797](../../../tests/test_ledger_time_view.py#L2797) | [baseline-F-04.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-04.out) 1 / [F-04.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/F-04.out) 0 |
| F-05 | AST 门将生成式 next 的时间值传递到比较表达式，同时保留独立 seq 比较。 | [test_ledger_time_view.py:51](../../../tests/test_ledger_time_view.py#L51) · [test_ledger_time_view.py:2814](../../../tests/test_ledger_time_view.py#L2814) | [baseline-F-05.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-05.out) 1 / [F-05.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/F-05.out) 0 |
| F-06 | 锁外执行 align 的后备证据并保存结果，锁内复核只读取已有结果。缺结果的命令项继续阻断。 | [closure.py:880](../../../src/codist/closure.py#L880) · [closure.py:1156](../../../src/codist/closure.py#L1156) · [test_ledger_time_view.py:2828](../../../tests/test_ledger_time_view.py#L2828) | [baseline-F-06.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-06.out) 1 / [F-06.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/F-06.out) 0 |
| F-07 | grant list 将无时区历史事件报告为 E_FIELD_OUT_OF_RANGE，输出 /ledger/at 和修法，退出 1。 | [grant.py:211](../../../src/codist/grant.py#L211) · [test_ledger_time_view.py:2866](../../../tests/test_ledger_time_view.py#L2866) | [baseline-F-07.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/baseline-F-07.out) 1 / [F-07.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/F-07.out) 0 |

## 兼容核对

- 冷启动对账兼容组通过 6 项。架构检查退出 0，保留 planned 模块与预算待校准的原有告警。[compat-reconcile.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/compat-reconcile.out) · [arch-check.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/arch-check.out)
- 常驻、临时派工、授权、收口与账本五组的失败项与 r18 相同。授权组包括三处仍按原始时间判断撤销的旧断言。[r19-compatibility.json](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/r19-compatibility.json)
- 扩展对账与对齐组合共 37 项，其中对齐组 3 项失败。在仓外使用 r18 官方受审源码重跑，复现相同三项及相同断言。[compat-focused.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/compat-focused.out) · [compat-focused-baseline.out](../../../run/workers/d95b13dd1a4b45c996165f3c3efdddb9/compat-focused-baseline.out)

上一轮官方 HostReview 结论 fail，P0=0、P1=4、P2=3。本轮交督导重建代码包并复审。 [官方评审](../../../reviews/D-ea318c512ab34623b3461b8a10d14cf4.json)
