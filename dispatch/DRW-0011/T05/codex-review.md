# DRW-0011 / T05 codex 复审指向

本收据对应的只读复审输出：

| 轮次 | 任务书 | 输出 | 结论 |
|---|---|---|---|
| round 1 | `dispatch/M3/B3/codex-task.md` | `dispatch/M3/B3/codex.md` | `P0=0 P1=3 P2=2` |
| round 3（短确认） | `dispatch/M3/B3/codex-task-r3.md` | `dispatch/M3/B3/codex.r3.md` | `P0=0 P1=0 P2=2`；P2-2 已补实际摘录断言，最终 `P2=1` |

## round 1 的 P1 与关闭证据

1. **不同执行请求被误判幂等重复**：`requested.payload` 增加
   `fingerprint = content_hash({base, command, classify})`，`_duplicate_result` 比较完整
   payload；新增 `test_same_id_with_different_command_is_conflict` 与
   `test_same_id_with_different_classify_is_conflict`。
2. **claim 成功后日志失败吞 note**：claim 改为“临时文件 + fsync + `os.link`”原子发布，
   claim 本身是接手事实；日志 best-effort；新增
   `test_handoff_log_failure_does_not_lose_the_note`。
3. **handoff 覆盖并发新入队**：`_QUEUE_LOCK` 串行化 `_merge_wake` / `_drop_from_wake`，
   `handoff` 用 `_drop_from_wake` 重读当前队列；新增
   `test_new_wake_during_handoff_is_preserved`。

## round 1 的 P2

- P2-1（错误类别→四档的领域语义）：保留为 P2 债务，理由见
  `dispatch/M3/B3/report.md` §6。
- P2-2（锁内复检缺回归）：已加 `test_lock_recheck_blocks_a_second_pair`。

## 基线边界

round 1 独立确认 4 个全量失败是 `tests.test_code_capability_trace` 的 REQ-63 基线问题，
并核对 `dispatch/M3/B3/report.md` §5 的 12 条补丁（231 条 / `unclaimed=[]` / digest
`1553a6aa9c19997eb7f8e95f45eb909e5e0cea76534af7f2d3bf594b81cf2031`）一致；该门禁由督导在
`docs/capability-baseline.json` 更新后关闭，B3 不越界。

## 最终

**P0=0 P1=0 P2=1**（P2-1：错误类别→四档的领域语义依据，按 round 3 保留为收口债务，
处置说明见 `dispatch/M3/B3/report.md` §6）。
