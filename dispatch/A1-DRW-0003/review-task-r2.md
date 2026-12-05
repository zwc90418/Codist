# DRW-0003 rev17 第二轮独立评审（codex r1 的修复）

你是独立评审者。**只读**，不跑测试套件，不改文件，不用 Git。仓库根 `F:\codist`。

本轮针对你上一轮的 6 条 finding（`dispatch/A1-DRW-0003/codex-r1.md`）逐条修了：

- **R17-01** W-05：`negative.expect_exit` 改为 0（命令是 unittest 用例），负例换成
  `tests.test_milestone_close.MilestoneCloseTest.test_confirm_refuses_gaps_without_writing`，
  该用例内部断言 confirm 退 2 且账本不落事件；`negative_case` 改成“缺 manual 记录”。
- **R17-02** T03 C-01 的收据 `test_closure_reject.py` 改为真跑 `closure confirm`（不是 check）；
  新增 T03 C-03 跑 `tests.test_drawing_codes_have_fix`，恢复六种情形的码面验收范围；
  X-01 同时引用 C-01 与 C-03。
- **R17-03** 补真实 drawing 入口 EP-04（`codist.drawing check --stage list`），W-09 从 EP-04 到
  `drawing#frozen_guard`，W-15 接 `prd_revision#closed_milestones`；T07 C-08 复跑 EP-04 的 e2e；
  负例 `tests.test_milestone_frozen` 覆盖“收口→尝试注册新 revision→冻结拒绝”。
- **R17-04** W-14 的 `to` 从 `closure_model#evidence_digest` 改为 `closure#main`：EP-03 的本地消费者
  是执行 `ledger verify --full` 的 closure 入口；外部账本链属 DRW-0001 的 EP-02；`resolution_by:["T02"]`。
- **R17-05/R17-06** 是流程项：先写 rev17 评审记录清掉本图 `E_PLACEHOLDER_MISSING`，再在固定输入副本
  重跑全量并逐项列外部失败；C-06/C-07 在 `%TEMP%` 副本补跑并记录。**这两项会在本轮评审通过、记录落地后执行**；
  请判断当前机器块与干跑记录是否已经具备可执行条件，还是仍有 drawing 本身的缺陷。

请重点判：
1. 上面 4 条语义修复是否真实、有没有新的假边/假断言/删弱。
2. `@7` 结构：26 步（含新增 C-03/C-05/C-08）是否都有 `do/intent/expect`；22 交付物 infrastructure；
   15 条 wiring 的 `negative.error_code` 在闭集；EP-04 的 e2e 与 invoke 同签名且被 T07 C-08 走到；
   `resolution_by` 与链上属主一致；没有 scope/交付物/断言被删。
3. pin PRD rev33 / ARCH rev19 与 ARCH 模块/层一致。
4. 干跑记录是否诚实：`dispatch/DRW-0003/dry-run.md` 的新段落是否如实标出未跑项与外部 red；
   `dispatch/A1-DRW-0003/run/dryrun2/summary.json` 是否与表格一致。
5. R17-05/R17-06 是否只能作为记录落地后的后置步骤，还是必须在评审前完成；如果是后者，请指出 drawing 里还缺什么。

输出：第一行 `CONCLUSION: pass|pass-with-notes|fail`，第二行 `FINDINGS: N`，然后
`severity | id | path:line | 证据 | 为什么 | 怎么修`；无 finding 写 `FINDINGS: 0`；可加 `NOTES:`。
