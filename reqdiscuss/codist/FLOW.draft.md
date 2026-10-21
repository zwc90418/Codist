# 流程契约（草稿）

> 状态：**草稿**。除 §10 外均已定。
> 依据：`reqdiscuss/codist/REQUIREMENTS.draft.md`、`docs/PRD.draft.md`、`reqdiscuss/codist/DRAWING.draft.md`、2026-10-19 流程讨论。
> 读者：supervisor 实现者、校验器实现者、评审者。

## 0. 一句话

**`blocked` 不是"失败"，是"向你提一个必须由人回答的问题"。** 其余一切失败都有兜底，不需要人。

---

## 1. 两个词：停摆 与 阻塞

| | 停摆（stalled） | 阻塞（blocked） |
|---|---|---|
| 触发 | 环境 / 通道 / 超时 / 证据不足 | 继续就必须**编造事实**或**替人做价值判断** |
| 状态 | 仍是 `current` / `reviewing` / `repairing` | `blocked` |
| 动作 | 退避重试 + 通知，**不等人** | 停，等人 |
| 落账 | `dispatch.ended` + `escalation.raised` | `task.blocked` |
| 上一代 | 也叫 BLOCKED（错） | 也叫 BLOCKED |

`stalled` 是**派生标记**，不是状态：`attempts > 0 且 next_retry_at > now`。

上一代的 `FINAL_REVIEW_NOT_ACCEPTED` 就是把停摆写成了阻塞：评审还没回来，却判收口失败。7 轮零推进就是这么来的。

---

## 2. 状态与转移

### 2.1 八个状态

| 状态 | 含义 | 终态 |
|---|---|---|
| `pending` | 尚未开工 | 否 |
| `current` | 正在施工（worker 轮） | 否 |
| `completed` | 活干完、待评审 | 否 |
| `reviewing` | 评审中 | 否 |
| `repairing` | 按 findings 修复中 | 否 |
| `blocked` | **等人回答一个问题** | 否 |
| `accepted` | 评审清账 | **是** |
| `skipped` | 授权跳过 / 被 repair 取代 | **是** |

### 2.2 转移表

| 事件 | 从 | 到 | 谁能发起 | 前置断言 |
|---|---|---|---|---|
| `task.activated` | pending | current | supervisor | 依赖全 `accepted`；`prerequisite` 全真；图纸已确认 |
| `task.completed` | current / repairing | completed | supervisor（代 worker） | `evidence.commit` == 本轮 HEAD；`done_when.evidence` 全 0 |
| `review.requested` | completed | reviewing | supervisor | 不可变包 hash 已落账 |
| `review.received` | reviewing | reviewing | reviewer | 包 hash 与开评时一致 |
| `task.accepted` | reviewing | accepted | supervisor | 无未决 p0/p1；无 pending dispute |
| `task.repairing` | reviewing | repairing | supervisor | 存在未修复的 p0/p1 |
| `task.blocked` | 任意非终态 | blocked | supervisor | `code` ∈ 闭集（§3.3）且证据齐 |
| `task.unblocked` | blocked | 原状态 | supervisor | 解除条件可证（§3.4） |
| `task.skipped` | pending / current | skipped | supervisor | 带 `capability_ref`，或 `reason:"superseded_by_repair"` |

### 2.3 出口表（每个状态至少一条合法动作）

| 状态 | 谁推进 | 动作 | 失败时去哪 |
|---|---|---|---|
| pending | supervisor | activate / block / skip | 依赖父任务 stalled → **保持 pending**（不是 block） |
| current | worker | complete / propose / note | 超时 → 档1 重派 → 档3 通知，仍不 block |
| completed | supervisor | 派 review | 派工失败 → 换组合 → 延后 |
| reviewing | reviewer | 收结论 | 预算耗尽 → 档3 通知；待人决定是否豁免 |
| repairing | worker | 修完再 complete / propose(repair) | K 轮不收敛 → 自动插入 repair（档2），不 block |
| blocked | supervisor | unblock | 条件不满足 → 保持（等人） |
| accepted / skipped | — | — | 终态 |

---

## 3. 四档兜底

### 3.1 阶梯

| 档 | 名字 | 做什么 | 改状态吗 | 要人吗 |
|---|---|---|---|---|
| 1 | 重试 / 换道 | 换组合、续跑、退避 | 否 | 否 |
| 2 | 默认推进 | 用声明的默认值继续（`default_on_timeout`、`upheld`、自动 repair） | 是 | 否 |
| 3 | 降级 + 通知 | `escalation.raised`，继续按退避重试 | 否 | **通知但不等人** |
| 4 | 阻塞 | `task.blocked`，提一个必须人答的问题 | 是 | **是** |

规则：**档 1–3 永不停；只有档 4 停。** 超预算只升档，不直接跳档 4。

### 3.2 按环节

| 环节 | 典型失败 | 档1 | 档2 | 档3 | 档4 |
|---|---|---|---|---|---|
| 循环启动 | 通道全挂 | 退避重测 60/300/900 s | — | 用剩余通道启动，`loop.started{degraded}` | 0 通道：循环起不来（不产生任务阻塞） |
| 派工 | 超时 / 崩 / 过载 | ≤3 次 / 90 min，按优先级换组合 | 从上一个 commit 续跑 | 通知，继续退避 | 从不 |
| 施工 | 越界 / 缺能力 | 改派更窄合同 | 转 `note` / `argue` | 交裁判 | `BLOCK_AUTH_REQUIRED` |
| 收口 | 证据不足 | 要求补证 1 次 | 裁判判"证据是否足够" | 重开任务（repair） | 从不 |
| 评审 | 通道全挂 | 换组合，≤6 次 / 15 min | 延后重试 | 通知，保持 `reviewing` | `BLOCK_REVIEW_WAIVER` |
| 裁决 | 裁判不可用 | 换裁判组合 | 默认 `upheld` | 标 `adjudicator_unavailable`，下 tick 重判 | 从不 |
| 修复 | 图纸校验失败 | 督导改图 ≤3 次 | K 轮不收敛自动插 repair | 通知 | `BLOCK_SCOPE_CHANGE` |
| 集成 | e2e 失败 | 自动插 repair 任务 | — | 通知 | 从不 |
| 崩溃 | 账本 / 快照不一致 | 全量重放 | 快照重建 | `system.recovered` | `BLOCK_LEDGER_UNRECOVERABLE` |
| 冷启动 | HEAD / snapshot 缺失（新机器、缓存被删） | 全量重建缓存 | — | — | 从不（重建失败才 `BLOCK_LEDGER_UNRECOVERABLE`） |
| 需求 | 未确认 / 互斥 | — | — | — | `BLOCK_CONFIRM_REQUIRED` / `BLOCK_REQUIREMENT_CONFLICT` |

### 3.3 允许阻塞的闭集（7 个）

| 码 | 适用于 | 问题（人必须回答的） | 解除条件 |
|---|---|---|---|
| `BLOCK_CONFIRM_REQUIRED` | task / loop | 这份 PRD 或图纸要不要签？ | `confirmation` 落盘且 hash 匹配 |
| `BLOCK_SCOPE_CHANGE` | task | 要不要扩大范围 / 改需求？ | 新 PRD 或新图纸 revision 已确认 |
| `BLOCK_AUTH_REQUIRED` | task | 要不要给他这个权限？ | `grant.issued` 覆盖该动作 |
| `BLOCK_REVIEW_WAIVER` | task | 要不要接受"没评审就交付"？ | `capability_ref` 记录豁免 |
| `BLOCK_REQUIREMENT_CONFLICT` | task / loop | 两条需求互斥，留哪条？ | PRD 新 revision 已确认 |
| `BLOCK_VERDICT_CONFLICT` | task | 评审与裁判证据对等，谁对？ | `operator.override` |
| `BLOCK_LEDGER_UNRECOVERABLE` | loop | 账本可能丢了，继续还是从备份恢复？ | 人工处理 + `system.recovered` |

- `task.blocked.code` 接受其中 6 个（`LEDGER_UNRECOVERABLE` 只属于 loop，记在 `loop.stopped.reason`）；其他值由校验器拒（`E_BLOCK_CODE_INVALID`）。
- 每条 `task.blocked` 必带 `suggested_action`（可执行的一句话）与 `default_if_ignored`（通常是"保持 paused"）。
- 这 7 个之外的一切，都必须能在 §3.2 找到一行；找不到就是流程设计缺陷，报 `E_FLOW_DEAD_END`。

---

## 4. 重试与预算

### 4.1 常量

| 项 | 值 |
|---|---|
| tick 间隔 | 2 s |
| 心跳 | 5 s；超过 15 s 无心跳 → `degraded` |
| worker 尝试 | 3 次 / 5,400 s |
| worker 退避 | 60 → 300 s（3 次尝试之间两次等待） |
| review 尝试 | 6 次 / 900 s |
| review 退避 | 30 → 60 → 120 → 300 → 300 s（5 次等待） |
| 连通性重测 | 60 → 300 → 900 → 900 …（不封顶，只通知） |
| 修复轮数 K | 2 |
| 图纸改图重试 | 3 次 |

### 4.2 `next_retry_at` 怎么来

不落盘、不是字段：

```
attempts(t)     = fold(events) 里该任务本轮的 dispatch.ended 次数
next_retry_at(t)= 最后一次 dispatch.ended.at + backoff[min(attempts-1, len-1)]
due(t)          = now >= next_retry_at(t) 且 attempts < 上限
stalled(t)      = attempts > 0 and now < next_retry_at(t)
```

**兜底完全落在 fold 里**：不新增状态、不新增可写字段、不新增第二套重试机制。

---

## 5. tick 判定顺序

```
tick(now):
  1. 读 HEAD；自检 snapshot / HEAD / current
       HEAD / snapshot 缺失 → 冷启动，静默全量重建（不写事件）
       HEAD 存在但不一致 → 全量重放 → system.recovered（失败则 BLOCK_LEDGER_UNRECOVERABLE）
  2. loop 未启动 → 测连通性 → loop.started{degraded}
  3. 摄入 inbox（worker / reviewer 结果、note、dispute）
  4. t = fold.head.current，没有就按规则选下一个待激活任务
  5. 按状态动作：
       pending    gate 全真 → activate；否则记录等待原因（不落账）
       current    due(t) → dispatch_worker(t)
       completed  dispatch_review(t)
       reviewing  due(t) → dispatch_review(t, 下一个组合)
      repairing   due(t) → dispatch_worker(t, fix 合同)
      blocked    unblock_condition(t) → unblock
  6. 写心跳
```

- 第 5 步什么都不做时**不落账**（空转不产生事件），健康靠心跳文件。
- 一个 tick 最多推进一个动作：宁可慢，不可并发写状态。
- 选下一个任务的规则必须是全函数：给定事件流，要么选出一个任务，要么给出一条带 `object + rule` 的等待原因。

---

## 6. 死锁检查（设计期，离线）

`E_FLOW_DEAD_END` 不是运行期错误，是对本文档本身的测试。五条禁止：

| # | 禁止 | 检查方式 |
|---|---|---|
| 1 | 状态没有出口 | 遍历 §2.3，每个状态至少 1 条动作 |
| 2 | 出口失败没有下一档 | 遍历 §3.2，每条失败都落到某一档 |
| 3 | 默认值改变事实 | 档 2 只允许白名单：`continue`、`upheld`、自动 repair、重派。**不许自动 accepted / 自动 skip** |
| 4 | 两个 block 互相等待 | 7 个码之间不得存在"A 要等 B 解除、B 要等 A 解除"的依赖 |
| 5 | 重试无上限或无退避 | 每个重试都有 attempts 上限与单调退避 |

检查脚本离线跑一张表（状态 × 失败 → 档位 → 目标），任何路径都必须收敛到 `accepted` / `skipped` / 7 个码之一。

---

## 7. 升级与通知

`escalation.raised`（新事件，27 → 28 类）：

```
{reason, object, detail, suggested_action, due_by}
```

`reason` 闭集：`channels_degraded` / `retry_exhausted` / `review_budget_exhausted` / `evidence_insufficient` / `adjudicator_unavailable`。

- 升级**不改任务状态**，只保证"人知道、系统继续跑"。
- 同一 `(reason, object)` 在 30 分钟内只升一次，避免刷屏。
- 升级不是阻塞：人可以不理，系统按退避继续。

---

## 8. 状态词与事件的对应（给 fold 实现者）

| 状态 | 由哪些事件推出 |
|---|---|
| pending | 任务存在于图纸，且无 `task.activated` 或其 `task.unblocked{to:"pending"}` |
| current | 最近一次转移是 `task.activated` 或 `task.unblocked{to:"current"}` |
| completed | 最近一次转移是 `task.completed` |
| reviewing | 最近一次转移是 `review.requested` |
| repairing | 最近一次转移是 `task.repairing` |
| blocked | 最近一次转移是 `task.blocked` 且无解除 |
| accepted | 存在 `task.accepted` |
| skipped | 存在 `task.skipped` |

`stalled` 不在这张表里——它是 §4.2 的派生标记。

---

## 9. 量化门槛

| 指标 | 门槛 | 含义 |
|---|---|---|
| `blocked` 轮次占比 | < 5% | 阻塞是例外，不是常态 |
| 同一 block 码连续出现 | ≤ 3 次 | 超过说明流程设计有问题，回去改图/改流程，而不是继续加兜底 |
| 无动作 tick 连续 | ≤ 5 min | 超过说明某处该升级却没升级 |
| `escalation.raised` 响应前的最小间隔 | ≥ 30 min | 防刷屏 |

---

## 10. 待确认

1. 7 个 block 码是否漏了"必须人定"的场景（尤其 `BLOCK_VERDICT_CONFLICT` 是否该保留——设计上它应该极罕见）。
2. tick 间隔 2 s / 心跳 5 s 是否合适（DSH 侧轮询成本可忽略，但账本写入会多）。
3. 一个 tick 只推进一个动作——是否会让小图变慢（可接受的话就按这个）。

## 11. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-19 | 初稿：8 状态、四档兜底、7 个 block 码、退避常量、tick 顺序、死锁检查 |
| 2026-10-20 | 冷启动与损坏分开：HEAD/snapshot 缺失静默重建、不写 `system.recovered`；tick 第 1 步同步 |
