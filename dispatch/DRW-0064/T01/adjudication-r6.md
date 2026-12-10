# DRW-0064/T01 rev3 独立调查后的 r6 裁决

## 结论

独立调查成功：Claude Code `claude-fable-5-2/high`，session `e0fe9609-b373-4914-a8aa-143bb16a37e5`，`subtype=success`、`is_error=false`、`permission_denials=[]`、`subagent_stats.spawned=0`、stderr 空。报告 `dispatch/M10/investigation-t01-time-contract-concurrency.md` 共 390 行 / 38969 B，SHA-256 `a0ebf9ff4c410a1f97add5d9b1b43d698f510ead393e9731e27387772bd94696`。

调查把 54 项诊断分为 A=40（r5 已授权迁移）、B=11（真实缺陷）、C=3（需裁决）。督导采纳其推荐方案，批准在 DRW-0064 rev3 现有写集内继续完成 T01；不升图、不受理、不放宽 AC-236 或 C-01–C-08。

## 三项契约裁决

1. **C-1：无时区记录统一严格拒绝。** `visible_prefix` 对带截止点和 `at=None` 的全链视图都校验每条事件时间；无时区、非法或缺失时间不得静默跳过。公开恢复 API 保留 `TerminalDecisionError` / `E_FIELD_OUT_OF_RANGE` / 旧消息 / `ProjectionError` cause。
2. **C-2：普通裁决首次提交遇无时区记录拒绝且零追加、不写日志。** 原成功路径改用带时区的未来备注，保留 `snapshot.ledger_seq < base_seq`、幂等重放与合法授权断言。已经 committed 的裁决在同键重放时按 seq 身份取回原事件；之后才追加无时区记录不得破坏重放。pending 日志遇无时区记录仍拒绝且日志/账本字节不变。
3. **C-3：恢复负向绑定成员资格加回，但不参与任何时间计算。** 异图裸激活等请求前的负向绑定 seq 仍属于因果集合；删除的是 `task_exclusions` 时钟膨胀，不是因果成员资格。较晚观测点保留原有成员资格断言。

r5 的“较晚点全部保留因果断言”按语义有效部分执行。调查点名以下旧断言在连续前缀下必然翻转，不得误判为回归：不可见抢占图的关闭在较晚点进入因果；较早 reopen 被最后一条旧状态取代；旧未来状态在较晚点成为最后锚点。迁移时较早观测点保留原反例，较晚观测点补事实断言。

## 必须修复的实现缺陷

1. **物理后缀否决层**：在 `supervisor_recovery_projection.py` 增加纯域、只比较 seq 的否决函数。语义折叠仍只用可见前缀；可见头之后的物理后缀中，若目标在驻尝试与可见前缀不是同一请求，或物理因果集合含大于可见头的 seq，则拒绝。隐藏事实只能导致拒绝，永远不能解阻、批准或派工。由 `supervisor_authority.py` 原地接入，保留 `terminal causal chain is ahead of adjudication clock` 与 `/proposal_id` 错误面。
2. **生效后门时与盖章同点**：`Ledger` 增加 `gate_time(fallback)`；生效后在持锁状态返回本次写锁的 `write_time()`，生效前返回原 fallback。督导新建裁决、pending 复核、重规划及普通裁决在锁内使用该门时；写者复用同一锁内 stamp。不得恢复 `commit_time` 推高或 `_timed_events`。
3. **结构化错误兼容**：`ledger_time_view` 的事件时间错误使用带 `code=E_FIELD_OUT_OF_RANGE`、`path=/ledger/at` 的错误类，消息恢复 `ledger event timestamp must include timezone`；截止点/观测点各自消息不变。`terminal_causal_seqs` 恢复 observed 时区预检。`supervisor_loop` 启动对账把该错误转成既有 `SupervisorLoopError`，不得裸抛 `ValueError`。普通裁决不得误报 `/request-file: invalid request JSON`。
4. **可见段选择**：裁决的 `visible_seg` 取可见前缀头所在段，不得倒序寻找任意 `at<=rec_at` 的历史事件。
5. **wake 关闭集合审计**：`supervisor_wake.py` 对 `note.closed` 子序列求前缀再逐条比较的做法若违反“前缀的子序列”性质，改为先在完整事件上取可见前缀，再取关闭集合，并补反例。
6. **按调查 §3 迁移 A 类 40 项**，保留 C-06 全部 90 个测试方法。B 类 11 项按实现修复，不得改断言求绿；C 类按本裁决迁移。

## 必须新增的证据

- 三条并发反例原样通过：未来 denied、任务切换、premature clock 均拒绝且零追加、日志/账本字节不变。
- 8 个因果变体：t0 被物理后缀否决，t_plus 可见后无冲突且 `commit_time==t_plus`；无关未来事件不否决。
- 生效后裁决夹具：锁内假时钟恰读一次，批准/重放不重复追加，门时与事件盖章一致。
- 无时区：None 视图、普通裁决首次提交、终态、启动、pending 均结构化拒绝；committed 重放仍成功。
- C-03/C-04/C-05/W-04 与调查列出的全部公开错误面。
- 每个迁移用例的较早观测点：未来后缀不可见、无可见终态、`commit_time==observed`，涉及写链时零追加。

## 边界

- 继续使用当前 worker 草稿；草稿是 T01 未完成交付，不得当成不可触碰的他人 WIP，也不得撤回。
- 不删 case、不加 skip/expectedFailure、不留 force/环境变量后门、不改历史账本或 T01 禁改路径。
- 已封顶的 400 行文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。
- 完成后仍须独立 astra @2 与督导复跑。P0/P1 未清零不得受理或开 T02；T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
