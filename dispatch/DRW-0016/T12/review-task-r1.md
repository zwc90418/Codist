# DRW-0016/T12 只读评审（r1）

你是评审者。**只读**审查本工作区的 T12 改动，**不要运行测试套件**（会挂死；证据已在
`dispatch/DRW-0016/T12/run/` 里）。不要修改任何文件。按 P0/P1/P2 列出问题；没有就写
「0/0/0」。每条问题给出文件:行号、为什么是问题、最小修法。

## 任务范围

T12 = AC-156（P0–P3 分级与三道门）、AC-162（argue 占位）、AC-163（历史只读与债归属）、
AC-164（争议三段合同），以及 dispatch / prd_registration / closure 三个真实消费面接线。
M6 只落合同：argue 不裁决不唤醒，争议裁决归 M7。

## 改动文件（审查范围）

- `src/codist/review_debt.py`：P0–P3 口径、`GATES`/`gate_effects`/`gate_table`、
  `P2-DEBT.json` 形状（新增 argued/waived 状态与 waiver 豁免）、`add_rows`/`set_status`、
  `legacy_debt_problems`、`p2_state`（区分缺文件/空仓）、`closure_gate` 仍为收口唯一判据。
- `src/codist/review_checks.py`：新增 `gates(...)`（注册/派工/收口**同一处判定**）、
  `binding_report`、`_artifact_mismatch`。
- `src/codist/dispatch.py`：`once` 在 runner 前调用 `review_gate` → `review_checks.gates`。
- `src/codist/prd_registration.py`：`write_confirmation` 新增 `review/root/owner/due`，
  注册前过同一门；`pass-with-notes` 落债；fail/缺项抛 `RegistrationRefused` 并只登记债。
- `src/codist/closure.py`：新增公开 `run_cases(...)`（先判门后跑证据）；
  `_review_debt_gate` 改调 `review_checks.gates(...)["closure"]`。
- `src/codist/milestones.py`：confirm payload 追加可选 `plan_digest`。
- `src/codist/ledger_shapes.py`：`milestones.confirmed` 可选 `plan_digest`；
  `finding.disputed` 可选 `evidence`。
- `src/codist/ledger_core.py`：**计划外的必要改动**：深校验的可选键集合改为
  取 `ledger_shapes` 的同一行，并校验 `plan_digest` 为 64 位十六进制。原因：
  `_validate_plan_payload` 原先自己维护 `{arch, scale_hint}` 闭集，不认 `plan_digest`，
  不改它则 confirm 追加摘要必然被拒（与任务书「只写 ledger_shapes」冲突）。
- `src/codist/review_store.py`：`plan_binding`（有摘要按摘要判 stale；无摘要
  `degraded=["milestones.plan_digest"]` + P2 债）、`history`、`split_decision_problems`、
  `binding` 扩展 degraded/debt。
- `src/codist/review.py`：argue service（`argue`/`argue_state`/`counts_as_cleared`/
  `argue_overdue`）、`adjudicate`/`wake` 越权拒绝、争议三段纯函数合同、`review.gates`
  service 包装。**没有新增 CLI 子命令/参数**：REQ-63 的 390 项能力基线被既有测试冻结，
  新增 `--evidence`/`--gates` 会使 `test_capability_claim_binding` 报未认领能力；
  证据引用改为从既有 `--reason` 文本里取仓库相对路径（已登记 finding 必填）。
- `tests/test_m6_review.py`：新增 `ReviewGates`（c1–c8）/`ReviewArgue`（c1–c5）/
  `ReviewHistory`（c1–c4）/`ReviewGatesConsumers`（c1–c4）。**只追加**，没改既有类。
- `tests/test_dispute_contract.py`：新建 `Dispute`（c1–c4）+ `DisputeFilter`（c1–c4）。
- `tests/review/gates/probe.py`：永久红收据（先真实调用，再无条件 `self.fail`，文案逐字）。
- `reviews/P2-DEBT.json`：`{"schema":"codist/p2-debt@1","items":[]}`。

## 必须回答的七问

1. **一处门判定**：注册/派工/收口是否真的是同一处 `review_checks#gates`？有没有
   second opinion 平行实现（尤其 `review_debt.closure_gate` 与 `gates` 的收口面、
   `prd.py::_review_gate` 与 `write_confirmation` 的注册面）？哪些是 T12 范围内的
   真实消费面，哪些是范围外的既有路径？
2. **先判门后跑证据**：`closure.check` / `run_cases` 是否可能在判门之前执行命令？
   `_run_evidence` 仍调 `_run_cases`（内层）是否构成绕过？`tests/test_review_closure.py`
   的接缝是否仍成立？
3. **argue**：是否真的「只改状态、不改变结论、不裁决、不唤醒」？被 argue 的 finding
   在裁决前是否仍按未清处理？超期转债是否保留原 severity/owner/到期、且不降级？
   有没有任何路径会写 `finding.adjudicated` 或唤醒会话？
4. **争议三段**：机械筛是否先于督导判？督导通道与 findings 来源同源是否被拒？
   是否做到「只有争议方仍反驳才 `BLOCK_VERDICT_CONFLICT` 问人」？发回证据自查是否
   只算一次重派？裁决前任务状态是否无法改变？
5. **@1 与 41 条拆分建议**：`@1`/`prd-review@1` 是否真被挡在注册/派工之外，同时
   仍可读？拆分建议未裁决是否挡收口？实际仓库返回多少条（rev29 的 41 vs 最新
   rev31 的 44），取最新一版的决定是否合理？
6. **plan_digest**：有摘要时同计数改 `after`/`to_state` 是否被判 stale？无摘要时
   是否「可见降级」（`binding.degraded` + 带 owner/到期 的 P2 债），而不是静默放行
   或硬拒？是否因此挡住 M6 自己的收口？
7. **规矩**：有没有改既有测试、把 P2 停进 `reviews/P2-DEBT.json` 给自己过门、
   `skipTest`/空断言、伪造证据？`tests/review/main/probe.py` 是否仍然只红不绿？
   `reviews/P2-DEBT.json` 是否保持空仓？

## 重点怀疑点（请优先核）

- `gates()` 的注册门是否在没有报告/结论时 fail-closed；`pass-with-notes` 的 P2 债
  缺 owner/到期时是否 fail（而不是降成 warning）。
- `add_rows`/`set_status` 是否会把已清条目重开、或把 argued 洗成 closed。
- `plan_binding` 在账本不可读、计划缺 pin、事件缺失时是否 fail-closed。
- `split_decision_problems` 的选择范围（最新一版 per PRD）是否会让中间版本的拆分
  建议永久不被裁决。
- 三个消费者是否都**只**消费 `review_checks#gates`，没有各自写一套 severity 判定。
- `ledger_core.py` 的计划外改动是否可接受（是否应改为只在 `ledger_shapes` 一处定义）。

## 输出格式

```
P0: <无 或 列表>
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```

只报真问题；不要用「建议加注释」凑数。宁可少报，不要漏 P0/P1。
