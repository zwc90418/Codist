# DRW-0064/T01 rev3 r11 修补记录

派工 `D-17d147231e6a4f17ac88fca5fe78935d`，运行 `6710def9731c456aa3757338e4db8dc4`，追踪 REQ-210 / AC-236。

| Finding | 实现 | 修法 | 回归与原始输出 |
|---|---|---|---|
| F-01 | [supervisor_adhoc.py:313](../../../src/codist/supervisor_adhoc.py#L313) | 探测后的启动时间在持锁事务确定。生效前使用请求时刻，生效后 requested、started 共用账本有效时刻。 | [test_ledger_time_view.py:242](../../../tests/test_ledger_time_view.py#L242) · [F-01.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/F-01.out) · 退出 0 |
| F-02 | [closure.py:1385](../../../src/codist/closure.py#L1385) | 用已验证历史推导采集有效时刻，再在锁内复核收口日。夹具覆盖 23:59Z 墙钟与次日 00:02Z 账本头。 | [test_ledger_time_view.py:458](../../../tests/test_ledger_time_view.py#L458) · [F-02.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/F-02.out) · 退出 0 |
| F-03 | [supervisor.py:230](../../../src/codist/supervisor.py#L230) | 租约预检使用独立墙钟。新裁决经锁内 gate_time 读注入时钟一次，已提交重放沿用原事件。 | [test_ledger_time_view.py:692](../../../tests/test_ledger_time_view.py#L692) · [F-03.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/F-03.out) · 退出 0 |
| F-04 | [ledger_time_view.py:133](../../../src/codist/ledger_time_view.py#L133) | 注册后观察时刻的比较归时间模块。AST 门覆盖 max、min 和顺序比较调用，保留纯日历与单调秒表例外。 | [test_ledger_time_view.py:999](../../../tests/test_ledger_time_view.py#L999) · [F-04.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/F-04.out) · 退出 0 |
| F-05 | [supervisor_authority.py:154](../../../src/codist/supervisor_authority.py#L154) | 复用账本撤销引用解析。正式 grant revoke 用十进制序号及不同凭据撤销后，原 PRD 授权被拒。 | [test_ledger_time_view.py:792](../../../tests/test_ledger_time_view.py#L792) · [F-05.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/F-05.out) · 退出 0 |
| F-06 | [supervisor_loop.py:345](../../../src/codist/supervisor_loop.py#L345) | 冷启动沿用常驻延后规则。较早观察返回 in_flight，账本和元数据保持字节一致，较晚消费原信封。 | [test_supervisor_recovery_boundaries.py:86](../../../tests/test_supervisor_recovery_boundaries.py#L86) · [F-06.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/F-06.out) · 退出 0 |
| F-07 | [supervisor_wake.py:370](../../../src/codist/supervisor_wake.py#L370) | 基线和登记在锁外准备，锁内复核 HEAD 与时间门再追加。并发推进 HEAD 后原派工零追加，并回收本次准备物。 | [test_ledger_time_view.py:345](../../../tests/test_ledger_time_view.py#L345) · [F-07.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/F-07.out) · 退出 0 |

为满足 wake 行数上限，既有争议折叠迁入终态恢复模块。直接验证覆盖 finding 大小写和报告哈希绑定。 [supervisor_resume.py:377](../../../src/codist/supervisor_resume.py#L377) · [compat-dispute-fold.out](../../../run/workers/6710def9731c456aa3757338e4db8dc4/compat-dispute-fold.out)

## 行尾与复验

以 D-214 的 pre-r6 持久基线为准，核对 24 个路径并恢复其中 9 个路径的行尾。逐文件核对基线内容 SHA-256、前后 AST 和统一行尾后的文本。宿主密钥由宿主保管，worker 的核对范围为基线记录身份与逐文件哈希。 [归一化记录](../../../run/r11-newline-normalization.json)

相同格式化器对原 24 路径的只读 diff 测算为 228,833 B，上一份 bundle 为 1,209,770 B。正式 bundle 与 HostReview 由督导接续。 [r11-diff-size.json](../../../run/workers/6710def9731c456aa3757338e4db8dc4/r11-diff-size.json)

定向命令与退出码见 [r11-targeted-results.json](../../../run/workers/6710def9731c456aa3757338e4db8dc4/r11-targeted-results.json)。注册门禁、行数与扩展对照见 [施工收据](receipt.md)。
