# 独立复审（第八轮）：DRW-0054 / T01 / revision 1

你是只读复审者。不要改任何文件、不要跑完整测试套件（会挂死）。只读源码、测试与本回执，给结论。

## 背景

这是同一个任务（T01，REQ-190 / AC-216）的第八轮。前七轮的结论已按你的意见修掉：A（成功判据要 `exit_code == 0`）与 E（killed 不得洗成 completed、kill 请求 ≠ 已确认）在你第七轮意见中已判**关闭**；你当时给的容量结论是：剩下的两条 P1 都有**净增 0 行**的改法（`supervisor_judge` 仍 706、`supervisor_wake` 仍 400、`_tick` 仍 54 行）。本轮就按你给的改法施工。

## 本轮交付（`dispatch/DRW-0054/T01/report-r8.md`）

1. **P1／B**：已 `accepted` 的任务，除新的 `task.activated` 外，后续任何任务事件都不再改写 resident 状态（`src/codist/supervisor_judge.py:384` 改写既有守卫）。测试 `tests/test_m10_dispatch_wiring.py:549`：同一 activation 先真实验收 X，再分别追加 `unblocked{reviewing}`、`blocked → unblocked{reviewing}`、`repairing → blocked → unblocked{reviewing}`；每例再次 tick，`accepted_count("code:X")` 仍为 1、折叠仍 `accepted`；随后新 activation 能进 active。
2. **P1／C**：`supervisor_wake.py:127` 排除活句柄所持 ID、`:131` 把原活 worker 快路径移到"对账其他本地在飞 ID"之后；排除的仅句柄持有的那个 dispatch ID。测试 `tests/test_m10_dispatch_wiring.py:658`：X 退役前正常 `in_flight`，X 被新 activation 淘汰后 `wake → paused`（发布 1 次、拒绝日志 1 条、零 `_consume`、第二 tick 不重发、账本与信封不变）；既有无活句柄用例 `:752` 仍绿。
3. **P2**：`tests/test_m10_dispatch_wiring.py:606` 先用合法 `blocked → unblocked(to=reviewing)` 建立并断言 resident 为 `reviewing`，再阻塞（断言 `blocked`）、解封、验收。

施工方自报：wiring **36** 项、judge **5** 项全绿；wake 仅前轮那两条既有失败；行数 **706 / 400 / _tick 54**；`arch check` 仅两条已知 ratchet 错误（`supervisor_judge 506→706`、`worker 457→458`）。督导复跑一致（41 项 exit 0，行数 706/400/54）。

## 你要判的四件事（每条给 pass / fail + 证据）

1. **B 真的关了吗**：构造你第七轮那条反例（`accepted → repairing → blocked → unblocked{reviewing}` 再 tick），新版是否真返回"不验收"？守卫位置是否在"更新 resident 状态之前"？有没有**别的路径**能把已 `accepted` 的 resident 状态洗掉再二次验收（例如 `task.skipped`、`task.resumed`、`task.blocked` 的 `resumed` 分叉、跨 activation 的旧候选）？删掉新守卫是否真变红（施工方称前两个子例变红）。
2. **C 真的关了吗**：先对账再走快路径的改法，是否**只**排除了活句柄持有的那个 dispatch ID？会不会把"远端 dsh、非 worker、resident 未退役"的项也一起放过或一起拒掉？**预算语义有没有被带跑**（原本只在无活句柄时恢复预算，现在是不是仍然如此）？拒绝是否幂等（第二 tick 不重复发包、不重复记日志）？有没有新的"每 tick 都 pause 一次"抖振？
3. **P2 的断言现在是真的吗**：删掉 judge 里"源状态为 reviewing 时允许 blocked"的判据，`:606` 是否真变红？若仍绿，说明前态没建立对。
4. **容量与语义**：`supervisor_judge` 是否仍 706 行、`supervisor_wake` 是否仍 400 行、`_tick` 是否仍 54 行；本轮有没有为了腾行而**改变既有分支语义**（逐条判断，不要只信回执）。若你需要动行数才能修，明确说"必须新起文件"还是"必须改机制"。

## 出界（已裁定，不要要求施工）

D（`begin_run` 接管孤儿不扣次、需可恢复的值班计费所有权，落在 `supervisor_budget`，另开图）、重开边界淘汰旧候选、零消费断言的顺序性、`_stray` 告警归属、ratchet 额度登记。

## 输出格式

结论先行：整体 **accept / accept-with-notes / reject**；然后按上面四件事逐条 `pass|fail` + 文件:行 + 反例或证据；最后列 P0/P1/P2 清单（每条给"改哪里 / 怎么断言 / 删哪行会变红"）。不要修改任何文件。
