# B3 codex 只读复审（round 3，短）

只读，不修改文件。上一轮 `dispatch/M3/B3/codex.md` 是 P0=0/P1=3/P2=2。作者已按
`dispatch/M3/B3/codex-task-r2.md` 修复，请**只确认下面 4 点**，不要重跑整套测试（只读沙箱
的临时目录/`ledger/.lock` 权限错误不算代码失败）。

1. **P1-1 执行指纹**：`src/codist/dispatch.py` 的 `requested_payload()` 现在返回
   `base + fingerprint`，`fingerprint = content_hash({base, command, classify})`；
   `_duplicate_result()` 用完整 payload 相等比较。测试：
   `tests/test_dispatch_events.py::test_same_id_with_different_command_is_conflict`
   / `..._different_classify_is_conflict`。是否关闭 P1-1？有无新误判？

2. **P1-2 claim 持久化**：`src/codist/note.py::_claim()` 现在先写临时文件 + fsync，
   再用 `os.link` 原子发布 `<note_id>.claim`（目标已存在 → 别人已接手）；claim 本身就是
   接手事实，`inbox.handoff.jsonl` 只是 best-effort 审计。测试：
   `test_handoff_log_failure_does_not_lose_the_note`、
   `test_claimed_note_is_not_handed_off_twice`、`test_concurrent_handoff_hands_off_exactly_once`。
   是否关闭 P1-2（含空 claim 窗口）？

3. **P1-3 队列锁**：`note.py` 的 `_QUEUE_LOCK` 同时包住 `_merge_wake()` 与
   `_drop_from_wake()`；`handoff()` 不再写回快照，而是 `_drop_from_wake(root, ids)` 在锁内
   重读当前队列再过滤。测试：`test_new_wake_during_handoff_is_preserved`。
   是否关闭 P1-3？

4. **P2-2 锁内复检测试**：`tests/test_dispatch_events.py::test_lock_recheck_blocks_a_second_pair`
   用 outer runner 先触发 inner `once` 写入一对，再让 outer 进入锁内复检；断言 duplicate、
   只有一对、摘录不被覆盖。是否关闭 P2-2？P2-1（错误类别→四档的领域语义）是否仍为 P2？

输出格式：只写 P0/P1/P2 三组；每条一行（file:line + 结论 + 最小修法，若无写“无”），
最后一行 `P0=n P1=n P2=n`。不要复述实现。
