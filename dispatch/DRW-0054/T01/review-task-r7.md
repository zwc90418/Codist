# DRW-0054 / T01 第七轮评审（r7）

只读评审。**不许改文件、不许写账本、不许跑整套测试**；验证机制用一次性内存替身，并在报告里说明用了哪种。

## 0. 这轮的范围与一个硬事实

r6 评审给了 5 条 P1 + 3 条 P2，督导裁定 **D 出界**（需要可恢复的值班计费所有权，落在 `supervisor_budget` 的写集，T01 禁写；AC-216 也不含它），其余 **B、C、E + 一条成功判据** 必须在 r7 关闭。交付物：`dispatch/DRW-0054/T01/report-r7.md`。

**硬事实：两个文件已经压到封顶，没有余量。**

| 文件 | 行数 | 上限 |
|---|---:|---:|
| `src/codist/supervisor_wake.py` | **400** | 400 |
| `src/codist/supervisor_judge.py` | **706** | 706 |

为了让 B/C/E 装进来，worker 做了四处**既有分支合并**（报告 §腾行说明）。所以本轮除了判 B/C/E，还要判**这些合并有没有改变语义**——这是本轮最可能出事的地方。

## 1. 必须回答的问题

1. **四处腾行合并**（逐条给结论：语义等价 / 有改变，若改变给反例）：
   - `judge:365` 把关闭/重开边界的条件与赋值合一；
   - `wake:247` 合并正常运行时的本地 kill 分支（先记 `ended`、查 duty、再 `confirm_killed`、请求停止）；
   - `wake:266` 内联 `_consume` 的 `target`（只在已有 `record_ended` 动作时用原目标）；
   - `wake:271` 内联 `_terminal` 的 `envelope_path`（有路径传 `[path]`，无路径走默认 ops 证据）。
2. **B**：`judge:384` 现在拒绝"从终态进入 `blocked`"。请核对这些都不被误伤：`reviewing → blocked`（真阻塞）、`repairing → blocked`、`blocked → blocked`、`task.skipped → resumed`（`skipped` 不是 `plan_model` 的终态吗？由你判）。同一 activation 内 `accepted_count("code:X")` 是否恒为 1。
3. **C**：`wake:126` 用完整在飞集合对账。请构造"在飞但无人负责"的第三种排列（例如两个 target 同时出现该情形），确认：给一次暂停、`_consume` 为 0、第二 tick 幂等；并且**不会**把已退役项的旧提案重新唤醒。
4. **E**：`judge:340` 返回结束类型。请核对①账本 `ended(killed)` 恢复只走 `confirm_killed`；②预算已 killed、最后在飞清空时 duty 只排空一次且 run 保持 killed；③普通成功恢复仍绿；④DSH 无信封不结清。特别查：**"kill 请求"会不会被当成"kill 已确认"**。
5. **A 的零退出码**：`judge:371` 只把 `returned` 且 `exit_code == 0` 列为成功候选。旧账本里 `exit_code` 缺失（历史事件）会不会让合法的完成归属被判成歧义？请给一条历史形状（无 `exit_code` 键）的实际结果。
6. **容量**：若你发现任何 P1 必须在 `judge`/`wake` 里加行才能修，请写明**差几行**、能否靠等价改写腾出、以及是否必须改 `supervisor_budget`。这条会直接决定督导是开新图还是改机制，请给准确数字。
7. **测试真假**：`tests/test_m10_dispatch_wiring.py:500/518/581/629/712/830/855/858/896/908` 这十处，哪些走真实 `tick → _tick → _advance/Budget`，哪些绕过待测分支；有没有断言在删掉生产接线后仍会绿。

## 2. 已知、不计入 r7 缺陷

- 两条 `E_ARCH_RATCHET_GROWTH`（judge 506→706、worker 457→458）：授权存在、额度记不上，督导按 R1 例外顺延。
- 两条既有 K2 失败；D 与三条 P2 已被督导裁定出界（`docs/M10-BACKLOG.md` N/O 条）。
- A 的 actor 判据、`_stray` 告警归属：已裁定，不要重开。

## 3. 输出格式

结论一行（受理 / 暂不受理 + 阻塞项）；P0/P1/P2/P3 分档，每条给现象、承载行、改坏后的断言、最小修法；**关闭证据表**逐项给"关闭 / 部分关闭 / 未关闭"并附变异结果；单列一节给**容量结论**（第 6 问）；最后写明未验证部分。
