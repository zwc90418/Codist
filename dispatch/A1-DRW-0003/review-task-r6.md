# DRW-0003 rev17 第六轮独立评审（codex r5 的 1 P1）

只读，不跑测试套件，不改文件，不用 Git。仓库根 `F:\codist`。

本轮针对 `dispatch/A1-DRW-0003/codex-r5.md` 的唯一 P1（R17-08）：

- W-11 的 `to` 从公开 `prd_revision#closed_milestones` 改为真实挂载的
  `prd_revision#check_milestone`（`drawing.py:82` 的 CHECK_MODULES）；T06 的 `authority_of`
  同步改为 `prd_revision#check_milestone`。
- W-11 负例改为 `tests.test_prd_revision.MilestoneGateTest.test_unreadable_prerequisite_is_not_ready`
  （注册门场景，`E_MILESTONE_NOT_READY`）；公开 `closed_milestones()` 的消费者验收仍由
  T06 C-01 的 `tests.test_closed_milestones` 独立覆盖。
- W-11 的 `from` 仍是 `entrypoint:EP-04`（drawing 注册入口），e2e 是注册后幂等的 full。

请判：
1. W-11 现在是否接到真实 `check_milestone` 挂载点；T06 属主、负例码与命令是否一致。
2. 是否还有 `closure#main` 的假边或未同步的 `resolution_by`。
3. 26 步、24 交付物、13 wiring 的结构是否完整；有没有删弱断言/交付物/scope。
4. 如果只剩 R17-05 的全量复跑（评审记录落地后的后置步骤），请明确 `pass` 或 `pass-with-notes`，
   并把后置条件写进 NOTES。

输出：第一行 `CONCLUSION: pass|pass-with-notes|fail`，第二行 `FINDINGS: N`，然后
`severity | id | path:line | 证据 | 为什么 | 怎么修`；无 finding 写 `FINDINGS: 0`；可加 `NOTES:`。
