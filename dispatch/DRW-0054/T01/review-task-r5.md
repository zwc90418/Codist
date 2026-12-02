# DRW-0054 / T01 第五轮评审（r5）

只读评审。**不许改文件、不许写账本、不许跑整套测试**；需要验证机制时用一次性内存替身，报告里说明用了哪种。

## 0. 这轮要判什么

r4 评审（`dispatch/DRW-0054/T01/astra-r4.md`）给了 3 条 P1 + 2 条 P2，其中 P2-1 已由督导裁定不做（既有读侧缺口，不在 T01 写集，记入 backlog N 条）。r5 的交付物是 `dispatch/DRW-0054/T01/report-r5.md`，声称关掉 **F1′ / F2′ / F3′ / P2-2** 四项。**你的任务是把这四项按"这一类是否真的关掉"重判，并独立找 r5 引入的新问题。**

上一轮的判据是"只修了第一例"；这一轮同样适用：**每项都要试第二种排列**（多请求、多 activation、终态之后再来事件、所有者与非所有者交错），而不是复核 worker 给的用例。

## 1. r5 声称的落点

| 项 | 声称 | 声称的收据 |
|---|---|---|
| F1′ | 完成序记**最后一次**完成；迟到请求不可冒领 | `supervisor_judge.py:351`（改 `setdefault`）、`:364`、`:368` |
| F2′ | 只有 `in_flight` 的派工参与信号检查；`_stray` 保持独立 | `supervisor_wake.py:124`、`:125` |
| F3′ | 占槽 = `is_active`；每 tick 至多接管一个 | `supervisor_wake.py:121`、`:130` |
| P2-2 | 最后一条在飞记录结算后才排空 | `supervisor_wake.py:101` |

## 2. 必须回答的问题（每条给行号或"找不到"）

1. **F1′ 的第二种排列**：同一 activation 内三次以上请求与完成交错时，`completions` 与 `states` 的配对是否仍然自洽？`task.repairing`、`task.skipped`、`task.resumed` 之后又来 `task.unblocked` 的排列呢？`task.activated` 清空完成序的行为是否会让"上一轮完成"重新变成可消费？
2. **F1′ 的误伤**：合法路径（一次请求、一次完成、然后 `reviewing→accept`）在"最新完成"语义下是否仍通？`blocked → unblocked{to=reviewing}` 的暂停派工是否仍能被消费？请给出你实际跑过的反例与不反例各一条。
3. **F2′ 的边界**：`in_flight` 来自 `fold_dispatch_states`，它与 `attempt.refusal` 的判据不同源。有没有一种状态是"已 `dispatch.ended` 但未结算、且 attempt 被拒"——此时信号检查被跳过，会不会重演"吞掉未决提案"？`_stray` 的全局判定在新条件下是否仍会在一个与它无关的 target 上抢先暂停？
4. **F3′ 的 `is_active`**：`RunBudgetState.is_active` 覆盖哪些状态？`awaiting_intervention`、`wake_pending`、`draining_to_pause` 是否仍算占槽？如果不算，两个派工同时被允许接管会怎样（对照上一轮的双孤儿用例上限）。每 tick 读一次预算（`:121`）是否与 `_finish_budget` 的写入构成竞争？
5. **P2-2 的锁序**：`:101` 在 `_finish_budget` 内读"已验证账本"，而 `_finish_budget` 本身会被 `_consume`/`_settle` 路径调用——这里有没有"账本锁 → 预算锁"与"预算锁 → 账本锁"交叉的可能？只读判断即可，给出两条路径的加锁顺序。
6. **测试真假**：`tests/test_m10_dispatch_wiring.py:456/469/510/559/611/630/633/654` 这八处，哪些走真实 `_tick`/`_advance`/`Budget`/`complete_run`，哪些用替身绕过了被测代码？有没有哪条断言在实现被删掉后**仍然会通过**（举一例即算）。

## 3. 已知、不计入 r5 缺陷的项

- `arch check` 的两条 `E_ARCH_RATCHET_GROWTH`（judge 506→656、worker 457→458）：授权存在但额度补记不了，督导按 R1 例外顺延到 PRD 轮之后的 ARCH rev 一并结算。
- 两条既有 K2 失败（`test_legacy_channel_records_effective_timeout`、`test_cold_start_does_not_use_local_pid_as_remote_termination`）。
- P2-1（`plan_model` 读侧 FLOW 缺口）。
- A（不按 actor 分叉）已裁定，不要重开。

## 4. 输出格式

结论一行（受理 / 暂不受理 + 阻塞项）；P0/P1/P2/P3 分档，每条给现象、承载行、改坏后的断言、最小修法；**关闭证据表**逐项给"关闭 / 部分关闭 / 未关闭"并附你抽取的变异结果；最后写明你没有验证的部分。P2 必须能落到一行代码或一条断言。
