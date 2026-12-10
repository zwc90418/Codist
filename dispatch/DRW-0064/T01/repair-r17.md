# DRW-0064/T01 rev3 r17 修补记录

派工 D-d213ef86790f4c76a84a739194888f22，运行 8b8df07f123c4823a988f570f91b3ba3。REQ-210 / AC-236。

| 发现 | 实现 | 回归 | 上一轮 / 本轮退出码 |
|---|---|---|---|
| F-01 | [closure.py:1145](../../../src/codist/closure.py#L1145)。将锁内时间上限传给教学复核。夹具中的 M10C 教学记录在 10:02 被拒，账本和 HEAD 字节保持一致，10:03 等时放行。 | [test_ledger_time_view.py:2271](../../../tests/test_ledger_time_view.py#L2271) | [baseline-F-01.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-F-01.out) 1 / [F-01.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/F-01.out) 0 |
| F-02 | [supervisor_wake.py:277](../../../src/codist/supervisor_wake.py#L277)。常驻按锁内有效时刻取可见前缀并分类。覆盖 tick 偏晚后时钟回拨、P1/P2 豁免状态、相同时间盖章和过期零追加。 | [test_ledger_time_view.py:421](../../../tests/test_ledger_time_view.py#L421) | [baseline-F-02.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-F-02.out) 1 / [F-02.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/F-02.out) 0 |
| F-03 | [drawing.py:1160](../../../src/codist/drawing.py#L1160)。准备阶段只查可见前缀，锁内按记录的前缀时间复核 waiver_seq。覆盖注册入口与关图入口拒绝隐藏豁免，以及到达屏障时刻后成功关图。 | [test_ledger_time_view.py:2321](../../../tests/test_ledger_time_view.py#L2321) | [baseline-F-03.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-F-03.out) 1 / [F-03.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/F-03.out) 0 |
| F-04 | [supervisor_adhoc.py:248](../../../src/codist/supervisor_adhoc.py#L248)。只落 requested 时保留 running、原派工身份和审计材料。故障后换进程、沿用原 run ID，补写一次 started，拒绝改变 run ID 的重试。 | [test_ledger_time_view.py:2355](../../../tests/test_ledger_time_view.py#L2355) | [baseline-F-04.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-F-04.out) 1 / [F-04.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/F-04.out) 0 |
| F-05 | [test_ledger_time_view.py:111](../../../tests/test_ledger_time_view.py#L111)。AST 检查跟踪 list、tuple、iter 和 reversed 包装后的迭代器绑定。测试同时覆盖循环、推导式和合法 seq 比较。 | [test_ledger_time_view.py:2408](../../../tests/test_ledger_time_view.py#L2408) | [baseline-F-05.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-F-05.out) 1 / [F-05.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/F-05.out) 0 |
| F-06 | [supervisor_authority.py:147](../../../src/codist/supervisor_authority.py#L147)。授权查询和裁决共用撤销目标解析。两个历史候选均保留，随后用明确 seq 只撤销指定对象。 | [test_ledger_time_view.py:2419](../../../tests/test_ledger_time_view.py#L2419) | [baseline-F-06.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-F-06.out) 1 / [F-06.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/F-06.out) 0 |

## 兼容验证

46 项定向兼容通过。架构检查退出 0，保留模块已落盘但登记仍为 planned、预算尚未校准两项告警。[compat-focused.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/compat-focused.out) · [arch-check.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/arch-check.out)

以下扩展组在本轮和上一轮快照均退出 1。用经过 SHA-256 校验的官方代码包源码做隔离复跑，并对照测试方法及子用例名称。两次失败清单逐项一致。 [逐项对照](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/r17-compatibility.json)

- 常驻督导与离线评审夹具 · 28 项。[compat-wake.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/compat-wake.out) · [baseline-compat-wake.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-compat-wake.out)
- 临时派工 · 2 项。[compat-adhoc.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/compat-adhoc.out) · [baseline-compat-adhoc.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-compat-adhoc.out)
- 授权与裁决 · 3 项。[compat-grants.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/compat-grants.out) · [baseline-compat-grants.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-compat-grants.out)
- 豁免、教学与收口 · 5 项。[compat-closure.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/compat-closure.out) · [baseline-compat-closure.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-compat-closure.out)
- 账本恢复、读取与段扫描 · 2 项。[compat-ledger.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/compat-ledger.out) · [baseline-compat-ledger.out](../../../run/workers/8b8df07f123c4823a988f570f91b3ba3/baseline-compat-ledger.out)

## 官方复审

上一轮官方 HostReview 结论 fail，P0=0、P1=3、P2=3。修补后的代码包与官方复审由督导接续。 [上一轮 HostReview](../../../reviews/D-993d32c5e3fc4576b8b9f9c42784d226.json)
