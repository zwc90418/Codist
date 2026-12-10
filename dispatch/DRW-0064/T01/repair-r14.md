# DRW-0064/T01 rev3 r14 修补记录

派工 `D-7fca4f9482324c2cac5700cd618c4b75`，运行 `16c1c6e497ca4384b211865cd1e805b7`。REQ-210 / AC-236。

| Finding | 实现 | 修补 | 回归 |
|---|---|---|---|
| F-01 | [supervisor_wake.py:259](../../../src/codist/supervisor_wake.py#L259) · [supervisor_wake.py:250](../../../src/codist/supervisor_wake.py#L250) | 常驻信封在写锁中按同一个有效时刻核对最短时长、计算 ended 并盖章。回拨时延后追加，达到 120 秒时落账。 | [test_ledger_time_view.py:1539](../../../tests/test_ledger_time_view.py#L1539) · [F-01.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/F-01.out) · 退出 0 |
| F-02 | [supervisor.py:261](../../../src/codist/supervisor.py#L261) · [supervisor.py:373](../../../src/codist/supervisor.py#L373) | 显式收敛入口与常驻守卫在写锁中按有效时刻判定。回拨重试识别已阻塞任务，账本和 HEAD 字节一致。 | [test_ledger_time_view.py:1571](../../../tests/test_ledger_time_view.py#L1571) · [F-02.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/F-02.out) · 退出 0 |
| F-03 | [evidence_waiver.py:262](../../../src/codist/evidence_waiver.py#L262) | 从完整可见前缀选取注册和豁免。早期收口保留缺口，到达前缀边界后应用有效豁免。 | [test_ledger_time_view.py:1628](../../../tests/test_ledger_time_view.py#L1628) · [F-03.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/F-03.out) · 退出 0 |
| F-04 | [supervisor_adhoc.py:264](../../../src/codist/supervisor_adhoc.py#L264) · [supervisor_adhoc.py:337](../../../src/codist/supervisor_adhoc.py#L337) | 两个默认构造路径都把注入时钟传给 Ledger。锁内读数回拨至 10:00、前驱为 10:02 时，三个派工事件都盖章 10:02。 | [test_ledger_time_view.py:1670](../../../tests/test_ledger_time_view.py#L1670) · [F-04.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/F-04.out) · 退出 0 |
| F-05 | [dispatch.py:782](../../../src/codist/dispatch.py#L782) | activate 捕获历史事件时刻错误，报告 E_FIELD_OUT_OF_RANGE 和 /ledger/at，退出 2，账本和 HEAD 字节一致。 | [test_ledger_time_view.py:1701](../../../tests/test_ledger_time_view.py#L1701) · [F-05.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/F-05.out) · 退出 0 |
| F-06 | [test_ledger_time_view.py:51](../../../tests/test_ledger_time_view.py#L51) | AST 门追踪 Unix 时间戳以及时区和时间元组转换，验证脚本反例并保留日历日期与单调秒表正例。 | [test_ledger_time_view.py:1722](../../../tests/test_ledger_time_view.py#L1722) · [F-06.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/F-06.out) · 退出 0 |
| F-07 | [supervisor_wake.py:387](../../../src/codist/supervisor_wake.py#L387) · [supervisor_loop.py:308](../../../src/codist/supervisor_loop.py#L308) | 派工门通过后独占创建 inflight。拒绝或碰到同名文件时保留既有恢复字节，清理本次准备物。 | [test_ledger_time_view.py:1746](../../../tests/test_ledger_time_view.py#L1746) · [F-07.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/F-07.out) · 退出 0 |

七个新增方法在 r14 实现前复现七个 finding，定向红测退出 1。 [r14-before-unittest.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/r14-before-unittest.out)

四组扩展兼容用例用 r13 的六个生产模块做只读对照。相同失败按用例标识比较。 [r14-compat-comparison.json](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/r14-compat-comparison.json)

单项差异为 `tests.test_m10_waiver.Waiver.test_t12_input_identity_and_counterexamples`。原夹具在 10:32 核验 10:31 的豁免 seq 13，但前驱 seq 10 的有效时刻要到 12:00:50 才可见，收口按 F-03 退出 2。定向 F-03 通过公共收口入口验证较早拒绝和较晚通过，账本与 HEAD 零写入。对旧夹具提出 `propose(fix-only)`，按连续前缀契约补两个观测点，保留其余授权、快照和并发断言。 [r14-legacy-waiver-cutoff.out](../../../run/workers/16c1c6e497ca4384b211865cd1e805b7/r14-legacy-waiver-cutoff.out)

完整命令、输出哈希和写集见 [receipt.md](receipt.md)。
