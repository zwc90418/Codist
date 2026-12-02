# T01 r7 施工合同（DRW-0054 / T01 / revision 1）

r6 被拒收：5 条 P1 + 3 条 P2（`astra-r6.md`）。**这一轮我改判范围**：r7 只修 **B、C、E** 三条，外加一条顺手的成功判据；**D 与其余 P2 明确出界**，理由见 §4。这是督导的裁定，不要自行扩大。

## 1. 现状与必须守住的硬线

| 文件 | 行数 | 上限 | 余量 |
|---|---:|---:|---:|
| `src/codist/supervisor_wake.py` | 396 | **400** | 4 |
| `src/codist/supervisor_judge.py` | 705 | **706** | 1 |
| `tests/test_m10_dispatch_wiring.py` | 881 | 无新上限 | — |

astra 实测：B+E 一起修需要 `judge` 707（**超 1**），C+E 一起修需要 `wake` 401（**超 1**）。所以 r7 的要求是**先压缩再加行**：允许在 `judge`/`wake` 里合并、改写既有分支腾空间（r4 曾净减 5 行），但**不许删语义**、不许动写集外的文件。**净结果必须 `judge ≤ 706`、`wake ≤ 400`**；做不到就停下报告"差几行、卡在哪条、三种落法"，不要越线。

## 2. 必修 B：已验收任务不得回到可再次验收的路径

反例（astra 真实 `_advance` 复现）：同一 activation 里 `accepted → unblocked{reviewing}` 已被拒；但只要中间插入一条 `task.blocked`，再解封就对同一个 `code:A` **第二次**请求验收（追加端 1→2）。承载：`judge:384` 只查解封前一帧，`judge:386` 无条件接受那条 `blocked`。

**要做**：在 resident 折叠里拒绝由 `accepted`（及任何终态）打开的 `task.blocked`——即阻塞事件本身也要有源状态约束，不能"先污染状态再解封"就洗白。不要动 `plan_model`。

**断言**：同一 activation 内两种排列都满足 `accepted_count("code:A") == 1`；真正的 `reviewing → blocked → unblocked{to=reviewing}` 仍然通。

## 3. 必修 C：在飞但**没有可负责的 resident 请求**的本地派工，必须给一次暂停

反例：本地 X `requested → started → 同任务再次 activated → 未决提案`，X 的已知信封就绪。分类成 `RETIRED / outside the current task activation`，于是连续两次公开 `tick` 都返回 `in_flight`：事件增量 0、**无暂停、无日志**。第二排列不需要错配 pin：同目标旧 X 在飞、新 Y 只有 `requested`，`judge:368` 的 latest 覆盖就让 X 从可消费集合里消失。承载：`judge:408`、`wake:126`、`:138`。

**要做**：把「在飞集合」与「分类结果」对账——**仍在飞、却没有任何 attempt 能负责**的本地派工，产生一次带 `dispatch_id` + target + 原因的暂停（`WAKE_INVALID` 一类），**不消费**信封。同时不许把所有历史 `RETIRED` 的旧提案重新唤醒（那是 r5 的反面）。

**断言**：该构造下第一次 tick 返回暂停且 `_consume` 对该 dispatch 为 0；同一账本第二次 tick 幂等（不刷包、不重复追加 ops）；已 accepted 的退役项仍不唤醒。

## 4. 必修 E：恢复时保留已核证的结束类型

反例：`wake:237` 先记本地 `ended(killed)`，`wake:240` 才确认预算 killed；无遗留唤醒包时重放这个窗口，`tick` 返回 `wake/killed`，预算却变成 `completed/paused`——**把已确认的 kill 洗成正常完成**。另一半：预算已是 killed、无剩余孤儿时，`killed/draining_to_pause` 连续两 tick 不变（duty 该排空却没排空）。

**要做**：`resident_end_confirmed` 一带返回**结束类型**（成功 / killed / 未确认），不要只回答"有 ended"；`wake:122` 据此走对应终态，**killed 不得被 `complete_run` 覆盖**；run 终态与 duty 排空分开幂等处理。不要把"kill 请求"当成"kill 已确认"。

**断言**：① 账本 killed、预算仍活 → 恢复后预算是 killed，不是 completed；② 预算已 killed、末份在飞已清 → duty 允许排空，但 run 终态保持 killed；③ 普通成功 ended 的恢复路径（r6 已有的 `:765` 用例）仍绿；④ DSH 无信封不结清（`:790`）仍绿。

## 5. 顺手项（放得下就做，放不下就报）

**A 的成功判据要与 `submit` 对齐**：`judge:372` 接受 `returned` 且无 `terminal_state` 的旧记录，却不看退出码；`submit.py:75` 还要求 `exit_code == 0`。反例：A=`returned/1`、B=`ready_to_accept/0` 时 B 被误判成歧义。若能在 `judge` 余量内加零退出码条件，就加，并断言 `B.can_settle is True`、两个零退出码成功候选仍判歧义。

## 6. 明确出界（不要做，做了也不算）

| 项 | 为什么出界 |
|---|---|
| **D：已开始但未扣次的派工可以免费完成** | 修它需要**可恢复的值班计费所有权**，落在 `supervisor_budget` 的写集（DRW-0025 所有，T01 禁写）或需要新 API；行数也放不下（astra 的容量测算未含这条）。已裁定**单独分图**，归 PRD 轮之后。 |
| P2：重开边界没淘汰旧候选（`judge:392` 未过滤边界前的 ended） | 历史回放行为，正常关图器不一定产出该前缀；记 backlog。 |
| P2：`wake:124` 的零消费断言依赖请求顺序 | 属测试表达问题，随 D 的图一起处理。 |
| `_stray` 的告警归属 | 已裁定不做。 |

## 7. 写集与禁用

写集：`src/codist/supervisor_wake.py`、`src/codist/supervisor_judge.py`、`tests/test_m10_dispatch_wiring.py`。
**禁写**：`submit.py`、`supervisor_budget.py`、`supervisor_reconcile.py`、`supervisor_loop.py`、`supervisor.py`、`plan_model.py`、`supervisor_adhoc.py`、`ledger_*.py`、ARCH、图纸、账本、`dispatch/**`。

门禁已知红（**不许碰**）：

```
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/supervisor_judge.py: 506 增到 705，无足额增长审批
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/worker.py: 457 增到 458，无足额增长审批
```

## 8. 必须自跑的证据

- `py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring`（全绿）
- `py -B -X utf8 -m unittest tests.test_supervisor_judge`（全绿）
- `py -B -X utf8 -m unittest tests.test_supervisor_wake`（只允许那两条既有失败）
- 三个文件行数（含净增）、`arch check` 原文、实际命令与退出码

## 9. `report-r7.md`

路径 `dispatch/DRW-0054/T01/report-r7.md`。结论先行 → B/C/E 逐条"改哪行 / 断言 / 删掉哪行会让哪条断言变红" → **为腾行数改动了哪些既有分支（逐条说明语义不变）** → 行数表 → 套件输出 → 出界项确认未动 → 存疑。禁止在评审落盘前写"已通过验收"。
