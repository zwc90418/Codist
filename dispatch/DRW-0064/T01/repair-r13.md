# DRW-0064/T01 rev3 r13 修补记录

派工 `D-6ec838bcaeba4dd48e2113fdbcac75e2`，运行 `27823324eabe4aa0a9d95c71a8882fe7`。REQ-210 / AC-236。

| Finding | 实现 | 修补 | 回归 |
|---|---|---|---|
| F-01 | [supervisor_wake.py:319](../../../src/codist/supervisor_wake.py#L319) · [review_debt.py:1743](../../../src/codist/review_debt.py#L1743) | 验收先复核证据和账本漂移，再用写锁的 gate_time 复核豁免。过期 P1 或缺 P2 交接零追加，交接有效时写债并以同刻盖章。 | [test_ledger_time_view.py:379](../../../tests/test_ledger_time_view.py#L379) · [F-01.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/F-01.out) · 退出 0 |
| F-02 | [evidence_waiver.py:221](../../../src/codist/evidence_waiver.py#L221) · [ledger_time_view.py:91](../../../src/codist/ledger_time_view.py#L91) | 完整前缀保留无关事件形成的时间上界。性质评审原始时刻早于到期、有效时刻等于到期时拒绝。 | [test_ledger_time_view.py:718](../../../tests/test_ledger_time_view.py#L718) · [F-02.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/F-02.out) · 退出 0 |
| F-03 | [review.py:1868](../../../src/codist/review.py#L1868) · [test_ledger_time_view.py:83](../../../tests/test_ledger_time_view.py#L83) · [worker_runtime.py:126](../../../src/codist/worker_runtime.py#L126) | 只按完整可见前缀内的有效时刻计算争议超期。AST 追踪推导式和时长属性，派工时长的倒序判断也委托时间模块。 | [test_ledger_time_view.py:839](../../../tests/test_ledger_time_view.py#L839) · [test_ledger_time_view.py:857](../../../tests/test_ledger_time_view.py#L857) · [F-03.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/F-03.out) · 退出 0 |
| F-04 | [supervisor_wake.py:390](../../../src/codist/supervisor_wake.py#L390) · [_ledger_recover.py:51](../../../src/codist/_ledger_recover.py#L51) | 仅在当前段尾能确认仍是已知前驱时清理。flush 后 fsync 失败、段尾不可读或 HEAD 写入失败均保留恢复材料。 | [test_ledger_time_view.py:511](../../../tests/test_ledger_time_view.py#L511) · [F-04.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/F-04.out) · 退出 0 |
| F-05 | [ledger_task_event.py:59](../../../scripts/ledger_task_event.py#L59) | 历史时间无时区时返回 E_FIELD_OUT_OF_RANGE、/ledger/at 和修法，退出 2，账本和 HEAD 零改动。 | [test_ledger_time_view.py:701](../../../tests/test_ledger_time_view.py#L701) · [F-05.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/F-05.out) · 退出 0 |

r13 六个新增方法在旧实现上重现问题，定向红测退出 1。[r13-before-unittest.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/r13-before-unittest.out)

扩展相容测试有四项失败。豁免套件中的两项授权错误和一项 HEAD 错误在载入 r12 的三个相关模块后原样复现，恢复源码的 SHA-256 与官方 bundle 一致。HEAD 缓存全仓副本用例另因临时夹具缺 `arch/ARCH-0001.rev57.md` 在 seq 1522 失败，回放 r12 恢复类也得到同一错误。[compat-review-waiver.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/compat-review-waiver.out) · [r12-baseline-compat-waiver.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/r12-baseline-compat-waiver.out) · [compat-ledger.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/compat-ledger.out) · [r12-baseline-compat-ledger.out](../../../run/workers/27823324eabe4aa0a9d95c71a8882fe7/r12-baseline-compat-ledger.out)

注册门禁、写集、证据哈希和评审交接见 [施工收据](receipt.md)。
