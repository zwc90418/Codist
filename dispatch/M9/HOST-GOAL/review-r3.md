**第 3 轮复审：仍有 1 条 P1。** 上轮三处修改均已落地；唤醒包校验和派工记录已闭合。空队列夹具已能发现漏键，但仍不能发现原有字段的 JSON 类型变化。本轮只读，未修改文件，未运行测试或门禁。

- **P1｜判据 1：空队列可能在字段类型错误时仍然通过。** `tests/test_delegation_anchor.py:74` 和 `tests/test_delegation_anchor.py:89` 都用 Python 字典相等作断言。如果 `epoch` 从 JSON 数字 `0` 变成布尔值 `false`，或 stdout 的 `ok` 从 `true` 变成数字 `1`，相应断言仍会通过。当前生产输出正确，缺口在回归保护。保留手写期望值，将这两处改为比较 `canonical_bytes(实际值)` 与 `canonical_bytes(期望值)` 即可；无需修改生产代码。
- **已闭合｜判据 6：** `src/codist/supervisor_wake.py:79` 按规范化 JSON 比较内容，下一行仍对原始磁盘字节 `raw` 求摘要。`tests/test_delegation_anchor.py:262` 明确断言 `false` 被替换成 `0` 时抛出 `SupervisorLoopError`，且发送次数为零。
- **已闭合｜判据 2：** `tests/test_delegation_anchor.py:142` 限定唯一的 `[dispatch]` 行，再按完整 `key=value` 匹配；`old_delegated_to=…` 不会命中。假 HTTP 的 stdout 与 `.channel.json` 也有独立断言。

**行数与收据：** 实测 `supervisor.py` 396、`supervisor_queue.py` 367、`supervisor_wake.py` 351（净增 0）、`worker.py` 400、`doctor.py` 1061。`dispatch/M9/HOST-GOAL/run/gates.log:570` 起记录了完整命令和退出码：定向 127 项 `OK`、退出 0；`supervisor check-config --json` 退出 0；M8 的 13 道门禁 **12 绿、1 红**，`09-closure` 退出 2，外层脚本退出 0 不代表全绿。同一摘要的诊断在 `dispatch/M9/HOST-GOAL/run/gates.log:547` 指向并行任务的 `ledger_query.py` 未映射，不计入 R1。

P0: 0, P1: 1, P2: 0, P3: 0  
结论：**FAIL**