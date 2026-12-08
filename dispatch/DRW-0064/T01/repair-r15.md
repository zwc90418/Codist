# DRW-0064/T01 rev3 r15 修补记录

派工 D-559138bde6304c938b821546d806b8eb，运行 38d02a1ea11e4f11b6fd932330a1ac09。REQ-210 / AC-236。

| Finding | 实现 | 修补 | 回归 |
|---|---|---|---|
| F-01 | [worker_runtime.py:187](../../../src/codist/worker_runtime.py#L187) · [supervisor_wake.py:283](../../../src/codist/supervisor_wake.py#L283) | 原收据与信封先按哈希和身份核验。完成耗时与信封一致后，从真实 dispatch.started 和 dispatch.ended 生成提交所用收据。定向回归覆盖消费延迟、Z/+00:00、冷启动及用错误耗时重签信封的拒绝。 | [test_ledger_time_view.py:1784](../../../tests/test_ledger_time_view.py#L1784) · [F-01.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/F-01.out) · 退出 0 |
| F-02 | [supervisor_preview.py:373](../../../src/codist/supervisor_preview.py#L373) · [supervisor_preview.py:384](../../../src/codist/supervisor_preview.py#L384) | 自定义派工在写锁内按有效时刻依次复核 pin 和关图。回拨下已关图时，账本、HEAD 和 prompt 无新增，放行时收据采用落账时间。 | [test_ledger_time_view.py:1873](../../../tests/test_ledger_time_view.py#L1873) · [F-02.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/F-02.out) · 退出 0 |
| F-03 | [supervisor_wake.py:259](../../../src/codist/supervisor_wake.py#L259) · [supervisor_wake.py:250](../../../src/codist/supervisor_wake.py#L250) | 常驻 tick 回拨至 requested 之前时，从同一写锁的有效前缀恢复请求绑定。消费后从 ended 可见的前缀取回请求，保留信封摘要和真实结束原因。 | [test_ledger_time_view.py:1920](../../../tests/test_ledger_time_view.py#L1920) · [F-03.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/F-03.out) · 退出 0 |
| F-04 | [supervisor_adhoc.py:308](../../../src/codist/supervisor_adhoc.py#L308) | 临时写任务在写锁内按有效时刻重新读取主任务生命周期和预算。发现冲突时拒绝 requested 和 started，恢复 drained 状态，worker 调用为零。 | [test_ledger_time_view.py:1958](../../../tests/test_ledger_time_view.py#L1958) · [F-04.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/F-04.out) · 退出 0 |
| F-05 | [test_ledger_time_view.py:111](../../../tests/test_ledger_time_view.py#L111) | AST 检查追踪普通 for 和推导式从前缀时间迭代器解包出的有效时刻。普通 seq 比较和调用唯一时间模块的写法通过。 | [test_ledger_time_view.py:2017](../../../tests/test_ledger_time_view.py#L2017) · [F-05.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/F-05.out) · 退出 0 |
| F-06 | [_ledger_recover.py:51](../../../src/codist/_ledger_recover.py#L51) · [supervisor_wake.py:390](../../../src/codist/supervisor_wake.py#L390) | 轮转后当前段为空时，从物理归档链尾核对前驱哈希。首次 requested 失败后，清理本轮 prompt、inflight 和签名准备物，同一 run 可重试。已落盘但 fsync 或 HEAD 失败时保留准备物。 | [test_ledger_time_view.py:2031](../../../tests/test_ledger_time_view.py#L2031) · [F-06.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/F-06.out) · 退出 0 |

## 兼容回归

收据、账本轮转和恢复、自定义派工定向兼容共 64 项通过。 [compat-isolated-receipt-rotation-preview.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/compat-isolated-receipt-rotation-preview.out)

扩展常驻、临时派工和派工链复现 r14 的 80 条失败记录。派工链另有一次 stdout/stderr 到达顺序断言失败，该用例单独复跑通过。 [r15-compat-comparison.json](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/r15-compat-comparison.json) · [compat-dispatch.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/compat-dispatch.out) · [compat-spool-retry.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/compat-spool-retry.out)

真实账本缓存副本用例因副本缺少 ARCH-0001.rev57.md 而失败，使用 r15 前的恢复实现作对照得到同一错误。 [compat-receipt-rotation-preview.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/compat-receipt-rotation-preview.out) · [compat-cache-pre-r15.out](../../../run/workers/38d02a1ea11e4f11b6fd932330a1ac09/compat-cache-pre-r15.out)

## 复审

上一轮正式 HostReview 为 fail，P0=0、P1=4、P2=2。r15 代码包重建和官方复审由督导执行。 [上一轮官方评审](../../../reviews/D-7fca4f9482324c2cac5700cd618c4b75.json)

门禁命令、输出 SHA-256 和写集见 [施工收据](receipt.md)。
