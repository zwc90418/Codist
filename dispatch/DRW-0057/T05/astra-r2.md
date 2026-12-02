VERDICT: pass  
COUNTS: P0=0 P1=0 P2=0 P3=0

FINDINGS
- 无阻断或待修问题。这里的“去墙钟”指显式 `at` 的时间校验，不是整个调用栈无墙钟：`src/codist/ledger_store.py:255` 生成 UUIDv7 仍使用 `clock.now_ms()`；拒绝审计也仍以独立事件记录自己的时间。两者都不参与未来容差判定。

CHECKED
- D-17 `src/codist/ledger_store.py:221`：显式 `at` 只校验 ISO-8601 和时区偏移，不调用 `clock.utc_now()` 或 `utc_now_ms()`；缺偏移的错误码、文案符合合同。`at is None` 仍取 `utc_now_ms()`，事件闭集、拒绝审计、payload 校验和哈希链路径保留。
- D-17 入口 `src/codist/dispatch.py:782` 委托给 `activation.activate`；`src/codist/activation.py:81` 在拿锁、查幂等和追加前按严格 `> 5s` 拒绝。因此恰好 5 秒可写，越界不会被幂等返回掩盖。
- D-20 `tests/test_m10_rituals.py:115`：先注册 rev 1/2/3，再用注入时钟分别激活。rev 1、2 各追加一条，断言事件类型和各自时间；rev 3 超出 1µs，断言 `E_FIELD_OUT_OF_RANGE`、`future tolerance`、段/HEAD/临时根全部文件字节不变。时钟拨回一天后，`verify()` 断言为 5，即三条注册加两条激活。
- D-21 `tests/test_m10_repair.py:31`：三条回归钉及既有断言均保留；新增缺偏移反例检查错误码、文案不含 `future tolerance`、段和 HEAD 不变。相关用例使用临时根，无 `skip` 或 `expectedFailure`。
- D-18/D-19 `src/codist/drawing_rituals.py:143` 使用 `CURRENT_SEGMENT`；`tests/test_gate_decoupling.py:877` 保留两组冻结计数与摘要断言。按 `tests/test_plan_segments.py:241` 的白名单规则静态复算，仍有 **43 条、11 个文件，T05 写集内 0 条**，与 r1 记录一致。未运行测试套件。

SCOPE
- 仅改动允许的写集文件：**是**。r2 三处为 `src/codist/ledger_store.py:221`、`tests/test_m10_rituals.py:17`、`tests/test_m10_repair.py:44`。真实账本同期最后一笔是督导派工的 `task.activated`（seq 1544），不是 T05 的施工写入。

COUNTS-TABLE
- `ledger_store.py` 407（−1，满足净变化 ≤ 0） / `drawing_rituals.py` 228 / `test_m10_rituals.py` 378 / `test_m10_repair.py` 80 / `test_gate_decoupling.py` 916