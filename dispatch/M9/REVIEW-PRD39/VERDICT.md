# PRD rev39 独立评审（astra r1）与督导裁定

- 评审者：`codex exec -m gpt-6.2-astra -c model_reasoning_effort=high -s read-only`（只读，未跑测试）
- 原文：`dispatch/M9/REVIEW-PRD39/astra-r1.md`
- 结论：**fail — P0=5 / P1=16 / P2=1**
- 触发原因：`codist.drawing check --stage list drawings/DRW-0025.md` 报 `E_DECISION_MISSING /prd`
  （REQ-78/79/80/81：PRD rev39 没有任何已注册图钉它、又没有独立评审记录 ⇒ 任何 M9 图纸都不许注册）。
  **这条门是有效的**：它逼出了下面这些真问题。

## 我接受的 P0（全部成立，rev39 不可用）

| # | 冲突 | 为什么成立 | rev40 的改法（方向） |
|---|---|---|---|
| P0-1 | REQ-172「无信封中断不扣尝试预算」 vs REQ-08（attempts 由 `dispatch.ended` 派生、非 ok 计连续失败） | 新条款要求的结果，现有 fold 回放拿不到；不写清就是"声明了做不到的事" | 改为：补 `supervisor_interrupted` 终态时 `counts_toward_backoff=false`（**先核 `ledger_shapes` 是否已容该键**，不容则走"同事件 `outcome` 枚举扩展 + fold 分支"），并显式声明 attempts 仍由 REQ-08 派生 |
| P0-2 | AC-200 c1「一个 tick 内完成验收并派下一任务」 vs REQ-08/AC-13「一个 tick 最多推进一个动作」 | 两句直接矛盾（源文档 `#04` 的判据草稿本身就带着这个矛盾） | 改为「一个 tick 内识别信封并推进**首个合法动作**；验收与派工分 tick 依序；全程 0 次督导调用」 |
| P0-3 | REQ-174 直接 `task.completed → task.accepted`，跳过 REQ-142 的 `reviewing` | 免二次评审 ≠ 免状态链 | 改为「复用轮内既有 `@2` 报告，沿 `reviewing → accepted` 推进，用事件序列证明未新增评审调用」 |
| P0-4 | REQ-178「督导不得写制品正文」 vs REQ-38（`repair` 的图纸 md 由督导改） | 红线与既有职责正面冲突 | 加显式例外：**已授权的 `repair` 图纸修订按 REQ-38 属督导职责**，仍受冻结字段与改图预算约束；其余制品正文仍禁 |
| P0-5 | REQ-178「校验器硬拦无当次授权的 PRD 注册/重签」 vs REQ-72（代签条款明写不设机器强制校验） | 我在 ACK F5 里刚说过"机器只校验授权串形状"，转头又把"硬拦授权范围"写进 REQ | 改为「校验器只核授权串形状与账本一致性（REQ-72 既有口径），授权范围与有效期由督导纪律 + 事后审计承担」 |

## 我接受的 P1（16 条，摘要）

验收面缺口为主：AC-198 缺 c3（空转零落账/日志轮转/过滤）；AC-199 缺 c4（有委派推进 vs 无委派停机）与
"队列跑空是否需要覆盖里程碑全部 REQ 才进 `stage=close`"；AC-200 缺 DSH Push 成功/失败回退/非 DSH 不推；
AC-201 缺非法三轴与削弱禁写集的拒派；AC-202 缺失联安全垫三态；AC-203 缺 `stage=close` 触发与 worker 不可写简报；
AC-204 c2/c3 与 criterion 不对应（裁决四层派生、冒充评审与越权写码要分开）；AC-205 累计 vs 连续口径；
AC-206 缺"同一 session 混绑两项目"与"未授权 `--takeover`"；AC-207 缺主队列恢复确认。
条款面：REQ-172 缺"进程仍活"的第三态；REQ-173 缺队列耗尽的两条路径；REQ-176 的"四类 stage"未列合法键
（`requirements/arch/management/code`，且与 REQ-141 的 `worker_type` 是两根轴）；REQ-179 未定计数事件与重置条件；
REQ-178 未把四类 ARCH 禁区逐条列进权威判据；REQ-180 的 handover 字段与 REQ-11/AC-45 的 `from/to/reason` 不统一；
REQ-181 未说明临时写任务如何取得 REQ-140/REQ-149 的写权（排空只防并发、不授权）。

P2 一条：`coverage.json` 的 `#13` 理由说"八项逐条落在新 REQ"，其中 claims 迁移、零模块抽离、基线重冻并不在那 10 条里 → 改为逐项指明承接处。

## 处置

1. **rev39 作废**（已注册 seq 418，不回改）：它没有、也不会有任何图纸钉它（`E_DECISION_MISSING` 从源头挡住了）。
2. 写 **PRD rev40**：REQ-172…181 / AC-198…207 编号不变，按上表改；`REQ-08/11/169` 仍一字不动。
3. rev40 再跑同一份 astra 任务复审，`P0=0 且 P1=0` 才允许注册与出图。
4. rev39 的评审债销账方式：`reviews/PRD-0001.rev39.review.json` 记 rev39 的 fail 结论（这是**真评审**，不是占位），
   并在 `REVIEW-DEBT.json` 把 rev39 那行从 `placeholder` 改成 `reviewed`（reason 引本次 r1）。
5. `DRW-0025` 草稿保留（`--stage list` 只差干跑 + PRD 决策记录），等 rev40 落地后再补干跑与注册。

## 教训（给下一任）

- 我把"源文档判据草稿"几乎原样搬进 AC，把源文档自己的矛盾一起搬了（P0-2 就是 `#04` c1 与 REQ-08 的冲突）。
  **AC 必须与既有条款逐条对撞一遍**，不能只对锚点。
- `E_DECISION_MISSING` 那道门很值：它在我出图前拦住了"未评审的 PRD 直接驱动施工"。
