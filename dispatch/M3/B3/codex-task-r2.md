# B3 只读复审（round 2）：确认 P1 修复

你是只读评审，不要修改文件。工作区 `F:\codist`，Python 3.12.9，`$env:PYTHONPATH='F:\codist\src'`。
上一轮（`dispatch/M3/B3/codex.md`）结论是 **P0=0 / P1=3 / P2=2**。本轮只复核这 3 个 P1
与 P2-2 是否真的关闭，并重新判断 P2-1。

## 上一轮 P1 与对应修改

1. **P1-1 不同执行请求被误判为幂等重复**
   - `src/codist/dispatch.py` 的 `requested_payload()` 新增 `fingerprint`：
     `content_hash({**base, "command": list(spec.command), "classify": dict(spec.classify)})`；
     `base` 含 dispatch_id/kind/target/runner/timeout_s/prompt。
   - `_duplicate_result()` 仍用完整 payload 相等比较，所以 command/classify 变化会改变
     fingerprint → `conflict`。
   - 新测试：`test_same_id_with_different_command_is_conflict`、
     `test_same_id_with_different_classify_is_conflict`；字段集合测试含 fingerprint。
2. **P1-2 claim 成功后 IO 失败永久吞 note**
   - `note.py` 的 `_claim()` 现在把 `{schema,note_id,posted_at,handed_off_at}` 写进
     `inbox.handoff.claims/<id>.claim`；claim 文件本身就是接手事实。
   - `handoff()` 的 `inbox.handoff.jsonl` 写失败改为 best-effort（claim 已持久完成），
     不再抛错、不再让 note 处于“claim 存在但未接手”的状态。
   - 新测试：`test_handoff_log_failure_does_not_lose_the_note`（日志写失败仍返回 Handoff、
     claim 文件存在、pending 清空、第二次接手 None）。
3. **P1-3 队列读改写覆盖新入队条目**
   - `note.py` 新增 `_QUEUE_LOCK = threading.RLock()`；`_merge_wake()` 与
     `_drop_from_wake()` 都在该锁内完成“读当前队列 → 过滤/合并 → 原子写”。
   - `handoff()` 不再把拍快照写回；改调 `_drop_from_wake(root, ids)`，它在锁内重读当前队列，
     保留并发期间新加入的条目。
   - 新测试：`test_new_wake_during_handoff_is_preserved`（claim 时 merge 一条新 note，
     handoff 后新 note 仍在 pending）。
4. **P2-2 锁内复检缺回归测试**
   - 新测试：`test_lock_recheck_blocks_a_second_pair`：outer runner 在返回前调用 inner
     `once` 写入一对事件；outer 随后进入锁内复检，必须返回 `duplicate`、账本仍只有一对、
     摘录不被 outer 覆盖。

## 请复核

- 上述 fingerprint 是否覆盖所有影响执行结果的输入；是否会让旧事件/半对/并发路径出现
  新的误判；`requested.payload` 新增字段是否违反图纸/PRD 的字段约定。
- claim 作为接手事实、日志 best-effort 是否真的消除“note 丢失”窗口（含进程在 claim 与
  日志之间退出的场景）；是否引入重复接手或重复日志。
- `_QUEUE_LOCK` 覆盖范围是否足够（poll 的 `_merge_wake`、handoff 的 `_drop_from_wake`、
  水位写入是否仍可能交错）；`test_new_wake_during_handoff_is_preserved` 是否真会在
  去掉锁/重读时失败。
- `test_lock_recheck_blocks_a_second_pair` 是否真能保护 `once()` 的锁内复检。
- P2-1（错误类别→四档缺少领域语义依据）是否仍成立；若是 P2，请说明可接受的理由或最小
  修法。作者当前解释：档位照 T02 派工行；tier 2 的“声明默认值”在 REQ-09 的 dispatch
  规格里没有默认 runner，dispatch 只记录 tier，实际推进归 supervisor fold；auth 是三个
  error_class 中唯一的终态失败，落档 4 `BLOCK_AUTH_REQUIRED`。
- 不要因为只读沙箱的临时目录/`ledger/.lock` 权限错误判代码失败；请用只读检查与纯内存探针，
  或明确标注环境错误。

## 复跑（可选，按现有环境）

```
py -m unittest tests.test_dispatch_events tests.test_note_inbox tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate
py -m unittest tests.test_flow_integration
py -m codist.flow check --ladder
py -m codist.drawing check --stage full drawings/DRW-0011.md --root F:\codist
```

输出：按 P0/P1/P2 分组，每条 file:line + 证据 + 最小修法；最后 `P0=n P1=n P2=n`。
