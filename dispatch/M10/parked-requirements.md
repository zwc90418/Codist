
# 待落地需求草案（不参与本轮 PRD；下一轮全量评审时并入）

> 来源：操作员 2026-11-30 追加需求（原文见 `dispatch/M10/operator-authorizations.md`）。
> 为什么停在这里：本轮按方案 B 只做 M10A 范围内的督导接线，**不动 PRD**；任何新增 REQ 都需要一次覆盖全量 REQ/AC 的 review@2 才能钉进新版本，那是独立的一轮。

## R-01 验收缺陷触发的重开闭环（拟议 REQ）

**现状事实（2026-11-30 实测）**：
- `codist.drawing reopen` 已存在，要求 `--reason/--approved-by/--capability-ref/--scope` 四项；
- 只允许重开**最近一次收口**的 revision；重开次数 ≥3 拒绝（REQ-39 的预算）；同一授权参数幂等；
- 重开只写 `drawing.reopened`，**不给任务**：要加修复任务仍得 `drawing amend --reason repair` 再补两条激活事件。

**拟议需求文本（≤300 字，供 PRD 落地时用）**：
操作员在实际场景验收发现已收口图纸的问题时，应能用一条命令提出「重开并修复」：命令只需指明图纸、缺陷事实与批准出处，系统自行写重开事件、绑定缺陷并列出下一步修复任务落点（含写入范围与需要补的激活），不需要操作员手写范围列表或记住后续动作；重开预算仍按 REQ-39 计数并拒绝超额，缺陷事实缺失或与已受理结论冲突时拒绝。

**拟议 AC（cases）**：
- c1 `{python} -m unittest tests.test_m10_reopen_loop.ReopenLoop.test_operator_reports_acceptance_defect_and_reopens`
- c2 `{python} -m unittest tests.test_m10_reopen_loop.ReopenLoop.test_reopen_prints_next_repair_action`
- c3 `{python} -m unittest tests.test_m10_reopen_loop.ReopenLoop.test_reopen_budget_still_enforced`
- c4 `{python} -m unittest tests.test_m10_reopen_loop.ReopenLoop.test_reopen_without_defect_evidence_rejected`

**落地时要顺带回答的问题**：
1. 「缺陷事实」用什么形状承载（引用哪条验收记录/AC 用例失败证据），才能既不伪造又能机器判定？
2. 重开后的修复任务由谁写：命令直接落 repair 任务，还是只给落点、由督导 amend？（我倾向后者，保住「图纸只有校验器/督导能改」）
3. REQ-39 的 3 次上限对「验收缺陷」是否要另立预算——**这一条是禁区③，必须操作员显式决定**，我不代决。
