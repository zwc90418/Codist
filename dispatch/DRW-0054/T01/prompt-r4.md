# T01 r4 施工合同（DRW-0054 / T01 / revision 1）

> 你上一轮交付的 r3 被评审拒收：**3 条 P1 + 1 条 P2**，全部能指到行号。r4 只修这四条，外加一条 K2 的证据补强。**不许扩范围，不许回改已裁定的 A（不按 actor 分叉）。**

## 1. 我作为督导自己核对过的现状（你先复现，再动手）

| 文件 | 现行行数 | 依据 |
|---|---|---|
| `src/codist/supervisor_wake.py` | 395 | 我实测 |
| `src/codist/supervisor_judge.py` | 649 | 我实测 |
| `src/codist/submit.py` | 712 | 我实测 |
| `tests/test_m10_dispatch_wiring.py` | 418 | 我实测 |
| `src/codist/supervisor_preview.py` | 400 | 本轮不动 |

三条 P1 的机制我逐条读过代码，不是"评审说改就改"：

- **P1-1**：`supervisor_judge.py:340` 取 `data["to"]`，`:341` 把 `to=current` 折成 `"active"`；`:359` 只在 state **不属于** `("active", completed, reviewing)` 时才拒，`:361` 只对 `state != "active"` 查完成序。于是 `task.completed` 之后再出现一条 `task.unblocked{to:current}`，state 被拉回 `active`，旧请求重新穿过全部条件；`wake:_advance:261` 用 `_bound_attempt` 重新折叠（同样看到 `active`），`:297` 会再写一条 `task.completed`。`to=active` 不在 FLOW 闭集里，但 `:341` 不拦（`ledger_view.py:85` 反而忽略它）。
- **P1-2**：`wake:120` 的 `if attempt.refusal: continue` 排在 `:123` 的 `_dispatch_signal` / `_stray` **之前**，`:131` 又直接返回 `in_flight`。被拒收的在飞孤儿因此不会被消费（对），但也不再报告未决提案与无主信封（错）。
- **P1-3**：`supervisor_budget.py:308` 只对 `duty.last_dispatch_id` 与当前 `active.dispatch_id` 去重；`wake:125` 对**每个**孤儿都 `replace_stale=True` 写一次，于是两个孤儿在两个计数槽之间来回抢：第 1 个 tick 计数 2，第 2 个 tick 计数 4。没有新派工，凭空触发值班熔断。
- **P2**：`wake:302-310` 与 `submit.begin_code_review:675-687` 是同一段逻辑的两份拷贝（校验 + payload 组装），改一处漏一处。

## 2. 必修四项：性质 + 可执行断言

每条都要"删掉对应那行 → 断言变红"的反向证据，写进报告。

### F1 已完成的轮次不再让旧派工取得完成权

**性质**：同一 activation 内已被 `task.completed` 消费过的派工请求，不得再次通过结算，也不得因此写出第二条 `task.completed` 或启动新 worker。

**落法**（选一种，报告里说明为什么）：在 `resident_attempts` 里把"本 activation 内存在晚于该请求的完成"作为 refusal（对 `state == "active"` 同样生效）；并且/或者按 FLOW 闭集校验 `task.unblocked` 的 `to`（`flow_model.next_states(flow_model.BLOCKED, "task.unblocked")`），非法值不参与折叠。

**断言（三条都要）**：
- a. `to=current`：一 tick 后**零**条新增 `task.completed`、零证据读取、零闸门执行、零新增 `dispatch.requested`；
- b. `to=active`（不在 FLOW 闭集内）：不得被当成 `active`（要么拒绝、要么不参与折叠，报告写清是哪一种）；
- c. 合法路径不被误伤：`blocked → task.unblocked{to=reviewing}` 的待评审派工仍能被消费并推进到 accept；`to=completed` 同样不许退步。

注：如果折叠成 refusal 之后，这一 tick 会继续走选择器给**同一个** target 新派一次工，那也不算通过——必须证明这条非法事件不会导致同一 tick 启动新 worker。做不到就在里面停下报错，不要"顺手再派一个"。

### F2 拒绝消费 ≠ 吞掉未决信号

**性质**：refusal 只表示"不能消费这份回执"，不表示"无事可报"。同一 attempt 上的风险 note（`affects_current`）、未决 `proposal.raised`、无主信封，仍然必须唤醒。

**落法**：把"是否应唤醒"（`_dispatch_signal` / `_stray`）与"是否可消费"（`attempt.refusal`）拆开，前者排在后者之前。

**断言**：构造"本地 worker 已 started + 同目标有未决 `proposal.raised` + 任务 blocked"，跑真实 `_tick`：返回的是 `propose_pending` 一类暂停/唤醒；`_consume` 调用 0 次、`task.completed`/`task.accepted` 零条；同一账本再跑一 tick 结果一致（幂等，不会因为被拒而反复刷日志或反复触发）。

### F3 每 tick 至多接管一个预算槽

**性质**：孤儿接管对 duty 计数的推进是"每 tick 至多一次"；扫描其他 target 的已结束／无主请求不得推进预算；已在飞的持有者优先保留。

**落法**：先读 `budget.read().active`，仅当它为空（或已被本 tick 清掉）时接管**一个**孤儿；循环里用一个本 tick 内的标记，第二个孤儿跳过接管，但仍走 F2 与结算路径。

**断言**：两个合法 target、两条 `dispatch.started`、零信封、预算存储换内存——连续两个 tick 后 `duty` 计数与 `last_dispatch_id` 与第一 tick 相同（不涨）、熔断不触发；同一账本里 T01 仍能独立收口（别把结算一并锁死）。

### F4 评审登记只留一份

**性质**：`submit` 提供唯一登记函数（接受已持锁 store、已核历史、显式 `at`、可选已核 `current`），`begin_code_review` 与 wake 的锁内登记都调它；wake 保留自己锁内的版本复核（`_verify_no_drift_check`）。

**断言**：
- 两条入口对同一输入产生**逐字段相同**的 `review.requested` payload（含 `at`）；
- wake 用 tick 时钟而非墙钟；
- 补强 K2 证据（astra 点名）：断言 `review.requested` 的 `at` **等于**登记它的那个 tick 的 `at`（夹具时钟 2026-01-02）。把"用 tick 时钟"那行换回墙钟，该断言必须变红。

## 3. 不许做的事

- 不改 ARCH、图纸、账本、`dispatch/**`；不新建模块或新文件（测试断言写进 `tests/test_m10_dispatch_wiring.py`，必要时少量进 `tests/test_supervisor_wake.py`）。
- 不回改 A 的判据（不按 actor 分叉）；不许为了过 F2 让被拒请求去消费回执。
- 不为了凑行数删既有分支（激活前/启动前的 `_breaker_pause`、`channel_deferred`、DSH 终态、`_remote_pause` 都要在）。
- `tests/test_supervisor_wake.py` 里 K2 剩余两条既有失败（`test_legacy_channel_records_effective_timeout`、`test_cold_start_does_not_use_local_pid_as_remote_termination`）不许改断言求绿，也不许改判；报告里点名列出。

## 4. 预算

| 文件 | 现 | 上限 | 要求 |
|---|---|---|---|
| `src/codist/supervisor_wake.py` | 395 | **400（硬，ARCH 定）** | F2/F3/F4 的**净增 ≤ 0**；靠 F4 把 `:302-310` 抽走换空间 |
| `src/codist/supervisor_judge.py` | 649 | 706 | 只加 F1 的逻辑与必要注释，别顺手重构 |
| `src/codist/submit.py` | 712 | 800 | F4 的共用函数放这里 |
| `tests/test_m10_dispatch_wiring.py` | 418 | 不设新上限 | 新断言写这里，能读得下去即可 |

**放不下就停**：如果 wake 在净 ≤0 的前提下装不下 F2/F3，**停下**，在报告里写"差几行、卡在哪条、三种可选落法及代价"，不要越过 400 偷加，也不要删分支凑数。

## 5. 必须自跑的证据

- 六套离线套件（用本仓既有入口，报告里贴**实际命令原文**与结果）：`tests/test_m10_dispatch_wiring.py`、`tests/test_supervisor_wake.py`、`tests/test_supervisor_judge.py`、`tests/test_supervisor_budget.py`、`tests/test_submit.py`、以及 `ls tests | Select-String resident` 找到的常驻那套。
- 行数：四个文件各 `wc` 一遍写进报告。
- 架构校验：用既有入口（如 `py -X utf8 -m codist.arch ...`）跑一次，把退出码原文贴出来；入口用法不确定就先 `--help`，别猜。

## 6. `report-r4.md` 要什么

结论先行（一行：r4 是否把 4 条修完、还剩什么）；然后：

1. F1–F4 逐条：改哪个文件的哪些行、断言是什么、**删掉哪一行会让哪条断言变红**（这是唯一被承认的机制证据）；
2. 行数表（含 wake 净增为几）；
3. 六套件输出摘要 + K2 剩余两条的名字；
4. 未做项与理由；你判断仍存疑、需要评审或我裁定的点；
5. 禁止在评审落盘前写"已通过验收"这类结论。
