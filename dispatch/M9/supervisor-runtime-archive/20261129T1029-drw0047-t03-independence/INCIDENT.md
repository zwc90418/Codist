# 事故记录：评审独立性门禁与「codex 优先 worker」冲突

- 时间：2026-11-29 10:29:56，`E_SUPERVISOR_WAKE_INVALID`，reason = `E_CAPABILITY: /reviewer/independence_declared`。
- 事实：`review_schema.independence_from_proof` 只在三件事同时成立时返回 true：只读证明、role=reviewer、
  **评审通道与 worker 通道不同（provider+model 二元组）**。
- 触发：10:00 按操作员指令把 worker 优先改成 codex（custom/gpt-6.2-sol），而评审优先是 codex（custom/gpt-6.2-astra），
  两者 provider 相同 → 最近两份评审（D-dbccef、D-d4f4c2）的 `independence_declared` 都是 false → 验收被拒。
  T01 时代 worker 是 agy（google），评审是 codex（custom），所以一直是 true。
- 处置：`.codist/agents.json` 的 worker 顺序恢复为 agy 优先、codex 次之（config_digest 回到 9565fcea）；
  评审保持 codex astra 优先。这样 worker≠reviewer，独立性成立。
- 结论：codex sol 只能做**降级** worker（agy 不可用时），不能与 codex astra 评审配对。这条与「codex 一旦修复就
  保持第一优先级 worker」的操作员指令冲突，按「门禁不放宽」处理，并已在上报里写明需要操作员确认口径。
