## 总结

**当前不能签字注册。** 14 条 REQ 的组件归属全部成立，r15 内容本身 **P0=0、P1=0、P2=0**。签字材料另有 **1 个 P1 阻塞**：现有 rev20 评审报告既未绑定当前制品，也未覆盖新增的 14 条 REQ。不需要再改归属；需要对最终候选出具匹配的报告。

## 逐条归属

依据为 [PRD 需求原文](F:/codist/prd/PRD-0001.md:125)、[ARCH 组件职责表](F:/codist/arch/ARCH-0001.md:193)及其[模块职责表](F:/codist/arch/ARCH-0001.md:298)。这里判定的是**谁拥有规则**，不是该规则是否已经实现。

| REQ | 组件 | 依据（组件职责对应 REQ 原文） | 判定 |
|---|---|---|---|
| REQ-03 | `ledger` | 「事件真值、哈希链、能力表」对应「由一份能力表在一处判定」。拒绝也要写 `capability.denied`，不是各 worker 自行授权。 | 成立 |
| REQ-04 | `ledger` | 「哈希链、能力表、存储」对应「触发点在追加路径」「链跨段连续」；切段与缓存恢复都属于账本存储。 | 成立 |
| REQ-07 | `dispatch` | 模块明列「失败四档、blocked 码」，直接对应「档 1–3 永不停，只有档 4 停」与「只允许 8 个码」。 | 成立 |
| REQ-09 | `dispatch` | 「派工事件」对应「一次 agent 启动」；`requested`、`started`、`ended` 的含义和预算起点由派工定义，账本负责保存。 | 成立 |
| REQ-10 | `dispatch` | 「note/inbox：原子 rename、`affects_current`、mtime/size 轮询」直接对应「为真时唤醒督导」「按 mtime/size 轮询 inbox」。 | 成立 |
| REQ-28 | `spec-sources` | 「锚点、覆盖、claims、重复判定」对应「每一节都必须有显式判定」「两侧互相指认」。注册门消费覆盖结果。 | 成立 |
| REQ-39 | `gates` | 「五类产物……的注册/校验编排」及图纸入口「含门/提交」，对应「只有产出新 revision 的改动算一次」「到顶不自动放行」。`dispatch` 承接阻塞状态，不决定第四次改图能否放行。 | 成立 |
| REQ-40 | `plan` | 「fold、进度、里程碑模型」对应「依赖它的边自动改指」和「可用 `task.resumed` 回到 pending」。图纸校验也调用同一依赖解析，不另定恢复规则。 | 成立 |
| REQ-42 | `spec-drawing` | 「图纸 schema/解析/图/关系/架构/任务」对应「每个必填字段必须有至少一条 REQ 认领」、red 收据及三种前置谓词；这些是图纸合同，不只是注册步骤。 | 成立 |
| REQ-43 | `spec-drawing` | 「图/关系」对应「该入口的 `created_by` 必须在本任务的依赖闭包里」及「每个模块至少被一条 wiring 触达」。 | 成立 |
| REQ-44 | `spec-drawing` | 「关系」对应记录「必须在 `confirmation.at` 之前存在」及「缺口未处置时不得签署」。`dispatch` 的「只读 runner」负责产出记录，不决定图纸能否签署。 | 成立 |
| REQ-46 | `plan` | 「里程碑模型」对应「起点状态与目标状态」和「可以 `after` 指向另一个里程碑」；REQ 明说「图纸校验读它」，区分了模型所有者与消费者。 | 成立 |
| REQ-68 | `review` | `evaluate` 明列「确定性 JSON：机器通过率 + `review.pending[]`」，对应「它是差距度量工具，不是门禁」。 | 成立 |
| REQ-70 | `spec-sources` | 「锚点、覆盖」及 `sources` 的「写 coverage/baseline」对应「正文改动而标题不变时判定作废」。正文漂移由来源基线判定，注册门执行拒绝。 | 成立 |

## 夹带检查

**r14 → r15 无夹带；rev19 → 当前工作区则不止这 14 条。** `git diff -- arch/ARCH-0001.md` 展示的是相对 rev19 的累计修改。为隔离本轮，我在内存中仅移除 14 个引用和[顶部新增的一句说明](F:/codist/arch/ARCH-0001.md:7)，还原出 **105746 字节**，完整 SHA-256 与 [r14 收据](F:/codist/dispatch/C4/report-r14.md:9) 一致。

因此，r15 相对 r14 的 `components[].req_refs` 恰好新增 14 项，每项只出现于一个组件；`components` 的其他字段、`layers`、`modules`、`gaps`、`migrations`、`target_state`、`drivers`、`current_state` 均逐字节未变。

## 告警与门禁

| 检查 | 实核结果 |
|---|---|
| 普通 `arch check` | 退出 **0**，**0 阻塞**。用同一检查器复算 r14 → r15：`W_ARCH_REQ_UNCOVERED` **14 → 0**，`W_ARCH_RATCHET_APPROVED` **5 → 5**，`W_ARCH_BUDGET_UNCALIBRATED` **1 → 1**。 |
| 注册评审范围 | 对已注册 rev19 快照取组件引用并集差，所得恰为表中 **14 条**，无删除；`anchors`、`ac_refs`、`tasks` 为空。 |
| `arch check --placeholder` | 本次实跑退出 **2**：`E_FIELD_MISSING` **14 条**，`E_REVIEW_RECORD_STALE` **7 条**。[旧报告](F:/codist/reviews/ARCH-0001.rev20.review.json:73) 只覆盖 `REQ-82` 至 `REQ-85`。比 worker 收据多出的第 7 条是检查输出 `03-arch-check-after.out` 本身的哈希也已变化。 |

**签字前的下一步：** 固定最终候选和证据文件，出具绑定这些文件实际哈希、逐项覆盖表中 14 条 REQ 的评审报告；再跑只读的 `arch check --placeholder`。通过后再进入签字注册，不要把普通检查的退出 0 当作签字门通过。

## 没有放宽

未发现为消除这 14 条告警而放宽测试。[注册测试](F:/codist/tests/test_arch_register.py:97) 相对 HEAD 的修改是适配 `@4` 夹具：保留事件 schema、事件数和幂等断言，并新增快照可解析且 schema **精确等于** `codist/arch@4` 的断言。[旧探针](F:/codist/dispatch/C4/run/probe_r12.py:146) 仍固定 r14 哈希和 14 条告警，不能直接充当 r15 证据；本次告警结论来自独立复算。全程只读，未运行测试套件、注册或 rebuild。