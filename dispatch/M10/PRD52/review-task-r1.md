角色：独立只读评审者（一次性外审，用于 PRD 注册）。对象：`prd/PRD-0001.md` **rev52**（**尚未注册**；账本最大已注册版本是 rev51，seq 1304）。不运行测试、不改文件、不写代码。

背景（必读，决定本报告的用途）：

1. 操作员 2026-12-01T08:15+08:00 逐字批准 A 方案（原文见 `dispatch/M10/operator-authorizations.md`）：新增需求把 backlog Q 认领进 M10B，并批准**一次独立外审的启动安排**，用来解开「新 REQ 要注册进 PRD、PRD 注册又依赖 Q」的自锁。本报告就是那次外审。
2. 你的结论会被转写成 `reviews/PRD-0001.rev52.review.json`（`codist/review@2`），作为注册门唯一接受的评审事实；所以请按「能不能支撑一次真实注册」来判，而不是按宽松的咨询意见。
3. 为什么不能等 Q 修好再注册：Q 的现状是文档类评审只探针不执行，正文不进通道（`src/codist/review.py:813`、`src/codist/review.py:987`），详见 `dispatch/M10/investigation-doc-review.md`。这次外审由宿主直接调外部只读通道完成，不是给空报告补字段，也不豁免任何门禁。

rev52 相对已注册的 rev51 只做三件事（请逐项核对，不要只信本段）：

- 新增 `REQ-203`～`REQ-206` / `AC-229`～`AC-232`（2026-11-30 与 2026-12-01 00:10 授权的四条：宿主侧清单生产者、暂停后的裁决恢复链路、督导消费既有重派与预检入口、已收口图纸的重开与验收缺陷独立重开预算）。依据 `reqdiscuss/codist/2026-11-30-supervisor-dispatch.md#02/#03/#04`、`reqdiscuss/codist/2026-11-30-reopen-after-close.md#01/#02` 与 `dispatch/M10/investigation-dispatch-r1.md`。
- 新增 `REQ-207`～`REQ-209` / `AC-233`～`AC-235`（本次 08:15 授权的文档类评审执行面）。依据 `reqdiscuss/codist/2026-12-01-m10b-doc-review.md#02/#03/#04` 与 `dispatch/M10/investigation-doc-review.md`。
- 只改 `revision`（51→52）、`confirmation` 与开头版本记录；**既有 202 REQ / 228 AC 一字不改**（可用 `prd/PRD-0001.rev51.json` 的 `machine` 逐条对比 `prd/PRD-0001.md` 的机器块）。

请逐条回答（给行号/字段，不要复述本段）：

1. **新增七条是否自洽、是否与既有需求冲突或重复**：逐条看 `REQ-203`…`REQ-209` 与它们的 `AC-229`…`AC-235`。重点判：REQ-207/208/209 是否把「要评文档」「四套 rubric」「绑定与覆盖」「报告合同」「结论与债」这些既有需求（REQ-72、REQ-127、REQ-129～131、REQ-132～136、REQ-167/168）偷换成第二份定义；REQ-207 的「真实退出记在版本化收据里、不偷换顶层 `exits`」是否与 `docs/M6-REVIEW-REQUIREMENTS.md:235` 的既有语义冲突；REQ-208 的 delta 继承是否与 `AC-167/c7–c10` 的债务边界冲突；REQ-209 的「退役」是否给出可执行条件而不是口号。
2. **M10B 归属是否成立**：七条是否都只落 M10B、有没有跨里程碑认领（M6/M8 已收口）；`docs/plan.milestones.json` 的 `requirement_milestone` 还没登记这七条，这是本轮已知缺口，请判它是**注册阻断**还是**计划修订的后续动作**，并给理由。
3. **新增 AC 的形状**：`AC-229`…`AC-235` 的 `criterion` 与 `cases` 是否一一对应（c1…cN 与 `cases[].id` 按序）、命令形态与整数 `expect_exit` 是否合法、是否把「合法通过 + 非法拒绝」塞进同一条命令（AC-141）；7 条新 case 指向尚未交付的 `tests.test_*` 模块，是否按既有口径（rev51 已有 90 个待交付目标）可以接受。
4. **全版一致性**：逐条核过 **209 REQ / 235 AC**（ID 连续不重复、每条 REQ 有 AC、每个 AC 被引用、`source_refs` 都能解析到真实章节、version 记录与实际新增一致）。有语义问题就列；没有就在 `COVERAGE` 写明「逐条核过 209/235」。
5. **能不能支撑本次注册**：若判 `pass` / `pass-with-notes` 且 `P0=P1=0`，督导会据本报告对 rev52 正文字节写 `reviews/PRD-0001.rev52.review.json` 并注册。明确回答：本报告的核对范围是否足够支撑；若不足，缺哪一块。注意：不能用「M10B 还没实现」当作 PRD 注册的阻断（注册对象是需求文本，不是实现）。
6. **还剩什么**（只列真实阻断，标责任人）：PRD 注册之后 M10B 的实际开工顺序（backlog P/Q、REQ-187 切点、四条旧 case 的测试缺口）里，哪些是本轮注册必须提的、哪些不是。

输出格式（严格）：

- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <必须写明是否逐条核过全部 209 REQ / 235 AC>`

只读、不执行测试、不修改文件。
