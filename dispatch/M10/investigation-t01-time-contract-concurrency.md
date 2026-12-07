# DRW-0064/T01 恢复时间契约与并发边界独立调查

> 角色：独立只读调查 worker（Claude Code / claude-fable-5-2 / high）。
> 本轮**未运行任何测试或命令**，未改生产代码、测试、账本、注册表、图纸、评审、运行状态或 Git；只写本文件。
> 凡写「修复后应通过 / 应失败」的句子都是**读码推断**，不是实测；逐条标了把握等级：**已证实**（文件/诊断输出直接可见）、**高概率推断**（读码推出，标明推断环节）、**待验证**（给出验证办法）。

## 1. 结论

54 项（51 失败 + 3 错误）：**A=40** 属 r5 已授权的时间断言迁移；**B=11** 是真实缺陷；**C=3** 需督导再裁决（无时区契约）。最重的 B：草稿把 `commit_time` 改成恒等后，`supervisor_authority.py:384` 的「因果链超前」检查变成恒真，物理账本里读钟后落入的 denied / 任务切换 / 后继派工被可见前缀藏住，过期批准**被追加**。修法不是恢复时钟膨胀，而是「前缀只管折叠 + 物理后缀只做否决 + 生效后门时取锁内 effective_at」。无时区记录推荐统一严格拒绝，已提交裁决按 seq 身份重放。

## 2. 证据

### 2.1 权威口径（已证实）

| 编号 | 出处 | 内容 |
|---|---|---|
| E-01 | `prd/PRD-0001.md:2577` | REQ-210：锁内只读一次钟，`effective_at=max(读数,上一条 at)`，时间门与 append 同用；历史按 seq 前缀最大 at 折叠；九类消费者统一调用唯一模块；冷启/常驻/裁决同前缀。 |
| E-02 | `prd/PRD-0001.md:7170` | AC-236 c1–c4。正文**没有**任何关于无时区历史记录的条款。 |
| E-03 | `drawings/DRW-0064.md:217` | D-03：只折叠连续可见前缀，删除 `task_exclusions` **时间膨胀**，`commit_time` 不越 `observed_at`。 |
| E-04 | `drawings/DRW-0064.md:336-340` | done_when.fail：读钟/判门/盖章跨锁跨时点；消费者自行打孔；CAS/HEAD/哈希链被削弱。 |
| E-05 | `drawings/DRW-0064.md:346` | must_not：不得保留 `task_exclusions` **时钟膨胀**，不得用拒绝裸短标识替代兼容修复。 |
| E-06 | `drawings/DRW-0064.md:1224-1236` | W-04：未来异图负向证据不得推高目标 `commit_time`。 |
| E-07 | `dispatch/M10/design-m10c-foundation.md:58` | `now=None` 仍返回连续前缀并校验时区。该文件自述「不是 PRD/ARCH 权威」（同文件 `:3`）。 |
| E-08 | `dispatch/DRW-0064/T01/adjudication-r4.md:11-17` | r4：连续前缀、`commit_time<=observed_at`、保留函数签名/时区硬检/异常类型/薄包装兼容。 |
| E-09 | `dispatch/DRW-0064/T01/adjudication-r5.md:11-16,28-30` | r5：双观测点；较早点「批准、派工或收口必须拒绝且零追加」；较晚点因果/绑定/信封/CAS「全部保留」；非时间口径的真实缺陷按 `propose(fix-only)` 报告。 |
| E-10 | `dispatch/DRW-0064/T01/blocked.md:88-92` | worker 第五次阻断：无时区契约冲突，建议统一拒绝。 |

### 2.2 草稿实现（已证实）

| 编号 | 出处 | 内容 |
|---|---|---|
| E-11 | `src/codist/supervisor_recovery_projection.py:243-248` | `commit_time` 校验后**恒返回 `observed_at`**，不再读因果集合。 |
| E-12 | `src/codist/supervisor_recovery_projection.py:215-218` | `terminal_causal_seqs` 带 `observed_at` 时先截成可见前缀；不再自检 `observed_at` 时区（交给 `aware_events_up_to`，消息变成 `cutoff …`）。 |
| E-13 | `src/codist/supervisor_recovery_projection.py:80-81` | `_anchor_seq` 简化为 `history[-1]["seq"]`。旧实现见 `dispatch/DRW-0063/T01/review-runs/D-d59b95a4ed554584b3593f52a1fc6089/1/sources/702d6e40…:82-109`。 |
| E-14 | 同上旧基线 `:129,184,246,253-254` 对比草稿 `:147,205-211` | `task_exclusions` 整个集合被删，不只是删膨胀。 |
| E-15 | `src/codist/supervisor_recovery_projection.py:251-258` | `aware_events_up_to(…, None)` 也走 `visible_prefix` 并校验时区；`ValueError` 原文转成 `ProjectionError`。旧实现 `None` 时原样返回（旧基线 `:319-320`）。 |
| E-16 | `src/codist/ledger_time_view.py:27-30,55-62,78-91` | `require_at` 消息为 `ledger timestamp must include a time zone offset`；`visible_prefix` 校验全部输入（含后缀）。 |
| E-17 | `src/codist/supervisor_authority.py:384` | `is_at_or_before(terminal_commit_time(events, moment, target), moment)` 否则抛 `terminal causal chain is ahead of adjudication clock`。E-11 之后此式恒真。 |
| E-18 | `src/codist/supervisor_authority.py:83,368` | `_ordered_events` 直接调 `visible_prefix`，裸 `ValueError` 向上冒。 |
| E-19 | `src/codist/supervisor.py:232,237-238,248,252,258` | 裁决：锁外读钟 `at`；锁内 `_scan()` 重读物理账本；终态 `rec_at` 取 `terminal_commit_time(events, read_time(), …)`；折叠在 `rec_at` 的可见前缀上做；追加用 `store.legacy_stamp(pl["at"])`。全文件**没有** `store.write_time()` 调用（`write_time()` 只出现在 `closure.py:1402`、`grant.py:185`、`registration_transaction.py:53`）。 |
| E-20 | `src/codist/supervisor.py:108` | `_match_planned` 要求 `parse_at(ev.at) == parse_at(pl.at)`。 |
| E-21 | `src/codist/ledger_store.py:145-170,243-249` | `legacy_stamp` 生效后返回 `None`，写者自行盖 `effective_at`；`write_time()` 返回本次持锁的门时。 |
| E-22 | `src/codist/supervisor.py:208-209` | `adjudicate_cli` 把无 `code` 的 `ValueError` 映射成 `/request-file: invalid request JSON: …`。 |
| E-23 | `src/codist/supervisor_loop.py:337` 与 `src/codist/supervisor.py:392` | 启动对账在 `try` 之外裸调 `visible_prefix`；`_run` 的 except 元组不含裸 `ValueError`。 |
| E-24 | `src/codist/supervisor_resume.py:197-209`、`src/codist/supervisor_wake.py:164,180,184,365-376` | 派工路径 `resumed_ledger_head` + `expected_head`，任务事件 `_verify_no_drift_check`：仓内已有「语义看可见、冲突看物理头」的先例。 |
| E-25 | 行数（Grep 计数） | `supervisor.py`、`supervisor_authority.py`、`supervisor_loop.py`、`supervisor_reconcile.py`、`supervisor_wake.py` 均 **400 行**；`supervisor_recovery_projection.py` 267；`supervisor_resume.py` 301；`ledger_time_view.py` 134；`ledger_store.py` 403。 |
| E-26 | `ledger/**` Grep | 带时区 `at` 共 1940 条，**无时区 0 条**（模式 `"at":"YYYY-MM-DDTHH:MM:SS[.fff]"` 紧接引号）。 |
| E-27 | `tests/test_ledger_time_view.py:55,111,120,127` | 目前只有 4 个用例；`test_single_time_comparison_owner`、`test_all_recovery_paths_share_visible_prefix`、`test_future_foreign_task_does_not_delay_commit` 尚未写。 |
| E-28 | `tests/test_supervisor_wake.py:77-78` | `Fixture.tick()` 每次把 `self.now` 前推 1 秒：常驻夹具的账本时间领先墙钟。 |

### 2.3 诊断输出（已证实）

`run/workers/d0f2261c99c14787b4b225def0afbf2a/recovery-migration-diagnostic.out:617-619`：90 tests，failures=51，errors=3。逐项位置见 §3。关键三处：

- `:368`、`:405`、`:491`：三条并发反例期望退出 2，实际退出 0，`committed_events` 含 seq 12 的 `proposal.decided(approved)`，而 `snapshot.ledger_seq=10`（seq 11 的 denied / 任务切换被跳过）。
- `:384`、`:392`：普通裁决报 `/request-file: invalid request JSON: ledger timestamp must include a time zone offset`。
- `:75-107`：`supervisor run` 冷启动抛未捕获 `ValueError`。

## 3. 失败分类表（问题 1）

合计 A=40（39F+1E）、B=11（10F+1E）、C=3（2F+1E）。行号指断言所在行。

### 3.1 A 类：r5 已授权的旧时间断言迁移（40）

| 文件 | 测试（子用例） | 行 | 旧断言依赖 |
|---|---|---|---|
| projection | `test_bare_task_activation_keeps_original_drawing_activation` | 68 | 未来首次激活提前可见 |
| projection | `test_foreign_bare_task_activation_remains_negative_evidence` | 89 | `commit_time` 被负向证据推高（另见 C-3） |
| projection | `test_pre_request_other_task_activation_remains_selection_evidence` | 107 | `commit_time==selected_at` |
| projection | `test_bare_activation_pinned_to_other_revision_does_not_delay_commit`（T01、T02） | 125 | 打孔后仍看到请求 |
| projection | `test_bare_unblocked_keeps_contextual_activation_binding` | 165 | 膨胀到 `binding_at` |
| projection | `test_fully_qualified_task_activation_ignores_later_drawing_activation` | 180 | 未来激活之后的事件可见 |
| projection | `test_bare_task_binding_retains_close_of_preempting_drawing` | 205 | 同上 |
| projection | `test_bare_task_binding_excludes_close_of_invisible_preemptor`（ERROR） | 225 | 「不可见抢占图」只在打孔下存在 |
| projection | `test_bare_task_binding_keeps_registration_of_original_activation_revision` | 240 | 未来注册之后的事件可见 |
| projection | `test_second_task_activation_replaces_old_binding` | 274 | 同上 |
| projection | `test_observed_close_preserves_last_reopen_across_activations` | 301 | 同上 |
| projection | `test_old_lifecycle_states_do_not_delay_current_commit` | 329 | 同上 |
| projection | `test_commit_retains_reopen_when_dispatch_end_exposes_old_close` | 343 | 迭代膨胀 |
| projection | `test_all_future_lifecycle_does_not_erase_earlier_reopen_anchor` | 358 | 打孔 |
| projection | `test_later_activation_keeps_future_close_needed_to_bind_target` | 376 | 打孔 |
| projection | `test_restoring_anchor_accounts_for_all_states_at_the_same_time` | 393 | 膨胀 |
| projection | `test_current_close_and_reopen_replace_old_anchor` | 407 | 打孔 |
| boundaries | `test_reactivation_keeps_reopen_required_by_terminal_ruling` | 144 | r5 已点名 |
| boundaries | `test_terminal_commit_time_uses_current_activation_lifecycle` | 198 | 打孔 + 膨胀 |
| resume | `test_terminal_commit_time_requires_timezone_and_covers_full_prefix` | 741 | r4 已点名 |
| resume | `test_clock_lagged_aware_prefix_recovers_and_dispatches` | 806 | 未来备注之后的批准在 t0 可见 |
| resume | `test_unrelated_future_events_do_not_delay_next_tick_dispatch` | 878 | 同上，冷启 t0 即派工 |
| resume | `test_clock_lagged_terminal_chain_clamps_to_chain_and_dispatches` | 893 | 「钳到链上」即膨胀 |
| resume | `test_wake_packet_evidence_adjudicates_directly_on_cold_and_continuous_ticks`（continuous_multi_tick） | 994 | 夹具时钟领先墙钟（E-28），旧实现靠膨胀追上 |
| resume | `test_pre_terminal_propose_wake_upgrades_to_bound_terminal_wake` | 1444 | 同上 |
| resume | `test_terminal_commit_time_scopes_to_target_causal_chain`（8 个因果变体） | 1091 | r5 已点名 |
| resume | `test_prior_same_name_round_does_not_delay_terminal_approval` | 1134 | r5 已点名 |
| resume | `test_settled_pre_request_proposal_does_not_delay_terminal_approval` | 1179 | r5 已点名 |
| resume | `test_no_drift_check_allows_filtered_non_contiguous_subsequence_and_rejects_gap_drift` | 1678 | 断言可见集非连续 |
| resume | `test_terminal_commit_time_includes_only_newer_closed_drawing_before_request`（False / True） | 1801 / 1800 | 打孔 / 膨胀 |
| resume | `test_closed_historical_drawing_registration_does_not_delay_terminal_resume` | 1820 | 未来注册之后的批准在 t0 可见 |

### 3.2 B 类：真实实现缺陷（11）

| 编号 | 测试 | 行 | 缺陷 |
|---|---|---|---|
| B-1 | `test_initial_approval_sees_denial_committed_after_its_clock_read` | 703→821 | 物理后缀否决失效，批准被追加 |
| B-1 | `test_pending_approval_sees_denial_committed_after_its_clock_read` | 747→821 | 同上 |
| B-1 | `test_same_drawing_task_switch_rejects_stale_terminal_approval` | 1106 | 同上（`:1110` 另含 A 类迁移） |
| B-1 | `test_direct_plan_rejects_premature_clock_before_terminal_chain`（before_later_denial） | 1033 | 同上，纯域 `plan` 直接可复现 |
| B-1 | `test_pending_terminal_ruling_replans_and_rejects_task_switch` | 691 | 同上（`:693` 另含 A 类迁移） |
| B-1 | `test_pending_terminal_ruling_replans_after_newer_causal_fact` | 631 | 重规划没看到新因果事实就落账（另含 A 类迁移） |
| B-1 | `test_pending_terminal_replan_denial_leaves_pending_and_ledger_unchanged` | 669 | 同上 |
| B-2 | `test_resume_preserves_error_type_code_and_message`（`terminal_causal_seqs`） | 440 | 消息由 `observed …` 变成 `cutoff …` |
| B-2 | 同上（`terminal_commit_time`） | 440 | 事件时区消息被改 |
| B-2 | 同上（`aware_events_up_to`） | 440 | 同上 |
| B-3 | `test_naive_event_timestamp_rejected_consistently_across_entrypoints`（ERROR） | 768 | 启动路径裸 `ValueError` |

### 3.3 C 类：权威仍冲突，需督导裁决（3）

| 编号 | 测试 | 行 | 冲突 |
|---|---|---|---|
| C-1 | `test_resume_preserves_error_type_code_and_message`（ERROR） | 442 | 旧断言要求 `aware_events_up_to([无时区], None)` 原样返回；E-07 要求 `None` 也校验时区。r4 要求「保留薄包装兼容」，r5 只覆盖未来后缀/提交上界。 |
| C-2 | `test_ordinary_adjudication_replays_across_naive_event_positions`（mid_naive、tail_naive） | 934 | 旧断言要求普通裁决跳过无时区记录并成功；跳过即打孔（E-04）。同一文件 `:761-774` 又要求终态与启动路径拒绝。 |

另有一条**尚未暴露**的解释分歧（C-3，不在 54 项内）：`tests/test_supervisor_recovery_projection.py:90` 要求异图负向证据的三个 seq 属于因果集合。草稿删了整个 `task_exclusions`（E-14），该行在较晚观测点会失败（高概率推断：按 `supervisor_recovery_projection.py:196-211` 走一遍，`selection` 为空时异图裸激活不入任何集合）。D-03 / must_not 禁的是**膨胀**（E-03、E-05），r5 要求较晚点因果 seq「全部保留」（E-09）。见 §5.3。

## 4. 根因链

### 4.1 B-1：并发反例失效（问题 2）

**症状**：批准退出 0 并追加 seq 12，物理账本 seq 11 已是 denied（诊断 `:368`）。

**触发**：旧式夹具（无 DRW-0064 激活）里，另一写者在批准方读钟 t0 之后、拿锁之前提交了 `at=t1>t0` 的事实（`tests/test_supervisor_resume.py:269-280,812-825`）。

**直接原因**（已证实）：

1. 批准方锁内确实重读了物理账本（E-19 `:238`），seq 11 在 `events` 里。
2. `rec_at = terminal_commit_time(...)` 现在恒等于 t0（E-11）。
3. `plan` 里折叠用 `_ordered_events(events, now=t0)`，seq 11 的有效时间 t1 > t0，被前缀截掉。
4. 原本负责拦截的 `supervisor_authority.py:384` 依赖「`commit_time` 会被因果事实推到 t1」。恒等之后它恒真（E-17）。

**为何没被拦住**：r4/r5 把「`commit_time` 不越界」当成纯断言迁移，没有人指出旧 `commit_time` 身兼两职：一是盖章时间（应退役），二是**物理后缀冲突探测器**（不能退役）。草稿删了第一职，第二职随之消失，没有替代物。

**三种未来事实逐一分析**（高概率推断，推断环节是「按现有代码走读」）：

| 读钟后落入的事实 | 草稿下结果 | 靠什么兜底 | 仍然错在哪 |
|---|---|---|---|
| `proposal.decided(denied)` | 批准被追加 | `fold_terminal_disposition` 按 seq 折叠，先 denied 后 approved 仍判 DENIED（`supervisor_resume.py:157-159`）；且连续前缀保证没人能只看到批准而看不到更早 seq 的拒绝 | 非零追加；CLI 向操作员返回 `ok/allowed`；ops 记了一条不生效的裁决；日志进入 committed |
| 同图任务切换 | 批准被追加 | 折叠在请求后遇到 `task.activated` 即返回 paused（`supervisor_resume.py:136-138`） | 同上 |
| 后继 dispatch | 批准被追加 | 折叠遇到后继请求即返回，不会读到批准（`supervisor_resume.py:146-150`） | 同上 |

所以**不会错误派工**，但「零追加拒绝过期批准」已丢失，直接违反 r5（E-09）。

**现有安全反例能否迁移**：能，而且修复后大部分**不用改断言**。

| 反例 | 修复后（见 §5.1） |
|---|---|
| `test_initial_approval_sees_denial_committed_after_its_clock_read` | 原样通过 |
| `test_pending_approval_sees_denial_committed_after_its_clock_read` | 原样通过 |
| `test_direct_plan_rejects_premature_clock_before_terminal_chain` | 三个子用例原样通过 |
| `test_same_drawing_task_switch_rejects_stale_terminal_approval` | 退出码、零追加、`switch.seq` 属于因果集合原样保留；仅 `:1110` 拆成 `commit_time(events, base)==base` 与 `commit_time(events, switch_at)==switch_at` |
| `test_pending_terminal_ruling_replans_and_rejects_task_switch` | 较早点（钟=planned_at）拒绝且日志/账本字节不变；较晚点（钟=switch_at）`plan` 的 `now==switch_at` 且仍拒绝 |

### 4.2 生效后写链的门时与盖章分离（B-1 的同源问题）

**高概率推断**，未被 C-06 覆盖（C-06 夹具都在生效前）。推断环节：E-19、E-20、E-21 三处读码，无测试佐证（E-27）。

- 裁决在 `rec_at`（一次独立读钟）上判门，写者在 `append` 里再读一次钟并盖 `effective_at`。这是 E-04 第一条所说的「判门/盖章跨时点」。
- 日志里的 `pl["at"]` 是 `rec_at`，落账事件的 `at` 是写者盖的章。`_match_planned`（E-20）要求两者相等，于是：
  - 已提交裁决重放会抛 `committed adjudication journal diverges`（`supervisor.py:241`）；
  - 「日志 pending、事件已落账」的恢复找不到命中（`supervisor.py:246`），会**再追加一条**同样的裁决。
- 同一修法能把并发问题从根上消掉：生效后门时取 `store.write_time()`，它不小于任何物理前驱，锁内可见前缀就是整个物理账本，不存在被藏住的后缀。

**验证办法**：在含真实 DRW-0064 `drawing.activated` 的最小夹具里跑一次 `adjudicate`，再用同一幂等键重放；再模拟「日志写完、`_write_journal(committed)` 前中断」。

### 4.3 B-2 / B-3：公开错误面漂移（问题 4）

- B-2：`ledger_time_view.require_at` 用了新措辞（E-16），`projection.aware_events_up_to` 原文转发（E-15）；`terminal_causal_seqs` 删掉了自己的 `observed` 检查（E-12）。
- B-3：`supervisor_loop.py:337` 在 `try` 外裸调纯域函数（E-23）。迁移前无时区事件是在首个 tick 的 `_checked_time(..., path="/ledger/at")` 里被结构化拒绝的（`supervisor.py:127`）；草稿把读取提前到了启动对账，却没带上转换。
- 为何没被拦住：新模块抛裸 `ValueError`，而各入口的 except 元组是按「带 `code` 的结构化错误」设计的；消费者迁移是逐文件替换，没有一条规则要求「唯一模块的异常必须带码」。

### 4.4 C-1 / C-2：无时区契约（问题 3）

旧实现有三套口径并存：`None` 原样返回、普通裁决逐条跳过、终态与启动拒绝。连续前缀要求唯一模块给出**一个**定义，三套不可能同时成立。PRD 与图纸机器块对此无条款（E-02），唯一成文的是非权威的设计文件（E-07），所以这是权威缺口而非 worker 失误。

## 5. 推荐方案

### 5.1 并发边界

**方案 A（推荐）：前缀只管折叠，物理后缀只做否决，生效后门时取锁内 effective_at。**

三层，各管一件事：

1. **语义折叠**：只消费 `visible_prefix(锁内重读的物理账本, T)`。不变。
2. **物理后缀否决（新增，纯域，约 12 行）**：放在 `supervisor_recovery_projection.py`。
   - 输入：物理事件、观测点 T、目标任务。
   - 规则：可见前缀之后的物理后缀里，只要 (a) 目标的在驻尝试在物理账本与可见前缀中不是同一条请求，或 (b) `terminal_causal_seqs(物理账本, target)` 有任何 seq 大于可见头，就返回冲突 seq。
   - 只比较 seq，不比较时间，不触 AST 门。
   - 隐藏事实**只能导致拒绝**，永远不能解阻、批准或派工，所以没有「未来事实提前可见」。无关的未来事件不在因果集合里，不触发否决，W-04（E-06）成立。
3. **接线**：把 `supervisor_authority.py:384` 那个恒真表达式换成对新函数的调用，沿用现有消息 `terminal causal chain is ahead of adjudication clock` 与现有 `/proposal_id` 映射（`:385`）。原地替换，400 行文件零净增。
   - 新建裁决、pending 复核（`supervisor.py:249`）、重规划（`supervisor.py:252`）三条路径都经过 `plan`，一处接线全覆盖。
   - 抛错点在 `_write_journal`（`supervisor.py:257`）与 `append`（`:258`）之前，天然零追加、日志不变。
4. **生效后门时**：`Ledger` 增一个 3 行方法 `gate_time(fallback)`（生效后返回 `write_time()`，否则返回 `fallback()`）；`supervisor.py:248,252` 里的 `read_time()` 与非终态的 `at` 原地换成 `store.gate_time(...)`。`ledger_store.py` 403→406，仍低于 423。
5. **CAS / 锁内重读保持不动**：裁决全程持锁（`supervisor.py:237-260`），锁的连续性即 CAS；派工路径的 `resumed_ledger_head` + `expected_head`、任务事件的 `_verify_no_drift_check`（E-24）不改。

**方案 B（不推荐）：只迁移测试。** 把三条并发反例改成「较晚观测点才拒绝」，较早点接受追加一条不生效的批准，靠折叠的 seq 顺序兜底。代价：违反 r5 的零追加（E-09），操作员拿到假的 `ok`，§4.2 的重放问题原样留着。

**方案 C（禁止）：恢复因果时钟膨胀。** 直接违反 D-03（E-03）。

### 5.2 无时区历史记录

**方案 A（推荐）：唯一模块严格拒绝，已提交事实按 seq 身份重放。**

| 场景 | 行为 | 错误面 |
|---|---|---|
| 任一带时间门的读取，输入含无时区记录（无论在可见段还是后缀） | 拒绝 | 见 §5.4 清单 |
| `at=None` 的全链视图 | 同样校验并拒绝（按 E-07） | 同上 |
| 普通裁决**首次提交**，历史中段或链尾有无时区记录 | 拒绝，零追加，不写日志 | `E_FIELD_OUT_OF_RANGE` / `input_error` / `/ledger/at` |
| 终态裁决首次提交 | 拒绝，零追加（现状已如此） | `E_FIELD_OUT_OF_RANGE` / `/events` |
| 已 committed 的裁决，之后才追加无时区记录，再用同键重放 | **成功重放**，`replayed=true`，返回原事件，零追加 | 无 |
| pending 日志 + 之后追加无时区记录 | 拒绝，日志与账本字节不变（现状已如此，`tests/test_supervisor_resume.py:776-789`） | `E_FIELD_OUT_OF_RANGE` / `/journal` |

重放之所以放行：它只校验日志自己的基线 `seq<=base_seq`（`supervisor_authority.py:393`）并按 seq 身份取回已落账事件，不做新的时间门判断。诊断里 `post_commit_naive` 与 `terminal_committed_post_naive` 两个子用例没有失败，说明草稿这条路径已经对。

理由：

- 无时区记录没有有效时间，「跳过它继续」就是打孔（E-04）。
- 真实账本无时区记录为 0（E-26），写者自 `validate_append_at` 起就拒收（`ledger_codes.py:46`），严格口径不会锁死真实项目。
- 终态、启动、dry-run 本来就是严格的，统一后只有一套。

**方案 B（不推荐）：把无时区记录当作永不可见的屏障。** 旧的普通裁决断言可以原样通过，但屏障之后的撤销、切换永远不可见，普通裁决会在冻结的前缀上放行已撤销的授权，比旧的打孔还不安全。

**哪些旧断言迁移、哪些实现必须修**：

| 位置 | 处置 |
|---|---|
| `test_supervisor_recovery_projection.py:442` | 迁移为断言拒绝：`TerminalDecisionError`、码 `E_FIELD_OUT_OF_RANGE`、消息 `ledger event timestamp must include timezone`、`__cause__` 为 `ProjectionError`。**需裁决（C-1）**。 |
| `test_supervisor_resume.py:918-939` 的 mid_naive / tail_naive | 每个位置拆两条路径：无时区 → 退出 2、零追加、无日志；把无时区备注换成**带时区的未来备注** → 原有成功、`snapshot.ledger_seq < base_seq`（`:939`）与重放断言全部保留。**需裁决（C-2）**。 |
| `:940-946` post_commit_naive、`:948-957` terminal_committed_post_naive | 不动。 |
| `:761-774`、`:776-789`、`:705-726` | 不动。 |
| 实现 | 修 B-2、B-3 与 E-22 的错误映射（见 §5.4）。即便裁决选方案 B，这三处也必须修。 |

### 5.3 恢复投影正确性（问题 5）

**已证实**：输入是连续前缀时，`_anchor_seq = history[-1]["seq"]` 与旧实现等价。旧实现在全部可见时 `visible_kind` 就是最后一条的类型，同样返回最后一条的 seq（旧基线 `:90-100`）。

**较晚观测点仍真实有效的因果回归**（与时间无关，应原样保留）：

| 测试 | 保留的含义 |
|---|---|
| `…keeps_original_drawing_activation` `:68` | 裸激活绑定到当时的图激活，不是最新一次 |
| `…remains_selection_evidence` `:106-108` | 请求前最后一次本图选择属于因果 |
| `…pinned_to_other_revision…` `:128` | 显式异修订的任务事件不入因果 |
| `…keeps_contextual_activation_binding` `:167-170` | 裸 `task.unblocked` 带上下文绑定 |
| `…ignores_later_drawing_activation` `:180-181` | 全限定激活不拖入更早的图激活 |
| `…retains_close_of_preempting_drawing` `:205` | 抢占图的关闭属于裸绑定 |
| `…keeps_registration_of_original_activation_revision` `:240-241` | 原激活修订的注册属于绑定 |
| `…second_task_activation_replaces_old_binding` `:273-274` | 新选择替换旧绑定与异图排除 |
| `…preserves_last_reopen_across_activations` `:301-302` | 锚点取最后一次 reopen |
| `…keeps_future_close_needed_to_bind_target` `:376` | 关闭后的重复激活不抢占 |
| `…all_states_at_the_same_time` `:393-394` | 同刻多状态按 seq 定序 |
| `…replace_old_anchor` `:407-408` | 当前生命周期状态取代旧锚点 |
| boundaries `:198-199,213-215` | 当前激活的关闭/重开入因果，旧激活的不入 |

**只是可见性口径变化的断言**（较晚观测点**必然翻转**，r5 的「全部保留」对它们做不到，建议裁决里点名）：

| 位置 | 旧断言 | 较晚点的事实 | 原因 |
|---|---|---|---|
| projection `:221` | 抢占图的关闭不在因果 | 在因果 | 「激活不可见而其后事件可见」在连续前缀下不存在 |
| projection `:329-330` | 早的 reopen 在、晚的 close/reopen 不在 | 最后一条 reopen 在，早的不在 | 同上 |
| projection `:358-359` | 同上 | 同上 | 同上 |
| boundaries `:190` | 旧未来状态全不在因果 | 本图最后一条旧状态成为锚点 | 同上 |
| 所有 `commit_time == <某未来事实时间>` | 等于因果事实时间 | 等于观测点 | D-03 |

这些断言在**较早观测点**仍原样成立（因果集合为空），所以迁移时旧行可以留在较早点，较晚点补事实断言。

**是否存在实现缺陷**：

| 关注点 | 结论 | 把握 |
|---|---|---|
| 错绑裸短标识 | 未发现。`binding_seqs` 的绑定逻辑未改（`:102-123`）。`visible_acts` 去掉了「注册在请求前」的条件（`:160`），只会多带入请求后抢占图的最后状态，而那一条本来就经 `include()` 入因果（`:164-176`），是超集不是错绑。 | 高概率推断 |
| 漏掉必要 reopen / preemptor | 未发现。锚点取最后一条状态与旧实现等价；抢占图路径未改。 | 高概率推断 |
| 误纳未来事实 | 带 `observed_at` 时不会（先截前缀）。不带时是全链视图，调用点 `supervisor.py:248` 用它触发重规划；重规划本身在可见前缀上判，配合 §5.1 的否决后安全。 | 高概率推断 |
| 负向证据丢失（C-3） | **有**。异图裸激活的三个 seq 不再入因果，`:90` 在较晚点会失败。安全含义（目标得不到在驻尝试）由 `:85,88` 的 `terminal_attempt is None` 保住，丢的是集合成员资格。 | 高概率推断 |

**C-3 的两个选项**：

- A（推荐）：把成员资格加回来（约 5 行，改名如 `negative_bindings`），**不参与任何时间计算**。这些 seq 都在请求之前，对重规划触发（`> base_seq`）和物理后缀否决（`> 可见头`）都无影响，`:90` 在较晚点原样通过，符合 r5 字面。
- B：认定 D-03 要求连集合一起删，由裁决明示 `:90` 迁移为只断言 `terminal_attempt is None`。

### 5.4 公开 API 兼容清单（问题 4）

必须保留（码一律 `E_FIELD_OUT_OF_RANGE`）：

| 入口 | 异常类型 | 消息 | path / 退出码 |
|---|---|---|---|
| `resume.terminal_proposal_id` 非法坐标 | `TerminalDecisionError`，cause=`ProjectionError` | `invalid dispatch_id` 等 | — |
| `resume.terminal_commit_time` 观测点无时区 | 同上 | `observed timestamp must include timezone` | — |
| `resume.terminal_causal_seqs` 观测点无时区 | 同上 | `observed timestamp must include timezone` | — |
| `resume.aware_events_up_to` 截止点无时区 | 同上 | `cutoff timestamp must include timezone` | — |
| 上述三者遇无时区/非法/缺失的事件时间 | 同上 | `ledger event timestamp must include timezone` | — |
| `terminal_decision_payload` | `TerminalDecisionError` | `ledger event timestamp must include timezone`（`supervisor_resume.py:279-280`，未变） | — |
| `supervisor adjudicate` 终态 | `AuthorityError` | 同上 | `/events`，退出 2 |
| `supervisor adjudicate` 因果超前 | `AuthorityError` | `terminal causal chain is ahead of adjudication clock` | `/proposal_id`，退出 2 |
| `supervisor adjudicate` pending 日志 | `AuthorityError`，kind=`conflict` | `adjudication journal diverges…` / `pending terminal ruling no longer authorized` | `/journal`，退出 2 |
| `supervisor run`、`dry-run` | `SupervisorLoopError` | `E_FIELD_OUT_OF_RANGE: /ledger/at: ledger event timestamp must include timezone` | 退出 2，stderr 含码 |
| `supervisor adjudicate` 普通裁决遇无时区（方案 A 新口径） | 带 `code`/`path` 的结构化错误 | `ledger event timestamp must include timezone` | `/ledger/at`，退出 2；**不得**是 `/request-file: invalid request JSON` |

最小修法（都不增加封顶文件行数）：

1. `ledger_time_view.py`：定义一个带属性的错误类（`ValueError` 子类，`code="E_FIELD_OUT_OF_RANGE"`、`path="/ledger/at"`、`message`），事件时间解析失败时抛它，消息用旧文案 `ledger event timestamp must include timezone`。截止点 / 时钟值的校验保持各调用方自己的文案。
   - `adjudicate_cli` 的 `hasattr(exc, "code")` 分支（`supervisor.py:209`）会自动产出结构化错误文档，无需改 `supervisor.py`。
2. `supervisor_recovery_projection.py`：`terminal_causal_seqs` 开头恢复 `observed` 时区检查（2 行）；`aware_events_up_to` 继续 `raise ProjectionError(str(exc)) from exc`，消息随第 1 步自动复原。
3. `supervisor_loop.py:337-339`：把 `try:` 提到 337 行之前（337/338/339 三行调序），并在 `:346` 现有 except 元组里加上新错误类。现有处理块会记 `supervisor.reconcile_rejected` 并转成 `SupervisorLoopError(exc.code, exc.path, exc.message)`。零净增。

## 6. 文件级修补计划（问题 6）

按顺序做，每步之后跑对应的定向命令（§7）。写集全部在 T01 现有 53 条内。

| 步 | 文件 | 改动 | 行数 |
|---|---|---|---|
| 1 | `src/codist/ledger_time_view.py` | 结构化错误类；事件时间失败用旧文案 | 134 → 约 142 |
| 2 | `src/codist/supervisor_recovery_projection.py` | 恢复 `observed` 检查；新增物理后缀否决函数；按 C-3 选项 A 加回负向绑定成员资格；去掉 `_anchor_seq(...) is not None` 的死条件可抵消几行 | 267 → 约 290，≤400 |
| 3 | `src/codist/supervisor_resume.py` | 否决函数的薄包装（`ProjectionError`→`TerminalDecisionError`），5 行 | 301 → 306（**待验证**：该文件是否列入已封顶清单；若是，直接从 authority 调 `supervisor_resume.projection.<fn>` 并在否决函数内部不再抛新异常类型） |
| 4 | `src/codist/supervisor_authority.py:384` | 恒真表达式原地换成否决调用 | 400 → 400 |
| 5 | `src/codist/supervisor_loop.py:337-346` | `try` 前移 + except 元组加类 | 400 → 400 |
| 6 | `src/codist/ledger_store.py` | `gate_time(fallback)` | 403 → 406，≤423，不需要棘轮 |
| 7 | `src/codist/supervisor.py:248,252` | `read_time()` / `at` 原地换 `store.gate_time(...)` | 400 → 400 |
| 8 | `tests/test_supervisor_recovery_projection.py` | 17+1 项按双观测点迁移；`:442` 按裁决 | 不限 |
| 9 | `tests/test_supervisor_recovery_boundaries.py` | 2 项迁移；F-02 首次退出码 / in_flight 断言（D-05） | 不限 |
| 10 | `tests/test_supervisor_resume.py` | 20 项迁移；B-1 七项按 §4.1 表；naive 两项按裁决 | 不限 |
| 11 | `tests/test_ledger_time_view.py` | 补 c3、c4、W-04 反例与生效后裁决用例 | 不限 |

**顺带应处理的两处消费者侧逐条比较**（不在 54 项内，**待验证**是否构成 E-04 第二条）：

- `supervisor.py:252` 的 `visible_seg`：倒序找第一条 `at<=rec_at` 的事件所在段，是逐条比较而非前缀头。历史倒序时可能选到可见前缀之外的段。建议改为取可见前缀最后一条所在段。
- `supervisor_wake.py:374-375`：对 `note.closed` **子序列**求前缀，再逐行比较 `row["at"]`。子序列的前缀不等于前缀的子序列。

**必须保留的测试**：C-06 全部 90 个方法；三条并发反例及其零追加、`unchanged_old_round(1)`、日志/账本字节不变断言；§5.3 第一张表的全部因果断言；§5.4 清单的类型/码/消息/path 断言。

**必须新增的测试**：

| 文件 | 用例 | 证明什么 |
|---|---|---|
| `test_supervisor_resume.py`（`…scopes_to_target_causal_chain` 内） | 8 个因果变体在 t0 被否决函数判为冲突，6 条无关事件不被判；t_plus 时均无冲突且 `commit_time==t_plus` | 旧用例的区分力不丢：从「无关不推高、因果推高」变成「无关不否决、因果否决」 |
| `test_supervisor_resume.py` | 较早点批准被拒时 `proposal.decided` 为空、日志文件不存在或字节不变 | r5 的零追加 |
| `test_supervisor_resume.py` | 两条常驻用例（`:994`、`:1444`）在夹具时钟 `self.now` 上裁决成功，在 `self.now - 1s` 上被拒 | E-28 的夹具时钟迁移 |
| `test_ledger_time_view.py` | 生效后夹具：读钟前插入 denied → 批准被拒、零追加、假时钟锁内恰读一次 | §4.2 与 AC-236 c1 |
| `test_ledger_time_view.py` | 生效后夹具：裁决成功后同键重放 `replayed=true`；落账后中断再恢复不重复追加 | `_match_planned` 与写者盖章一致 |
| `test_ledger_time_view.py` | `test_future_foreign_task_does_not_delay_commit` | W-04 |
| `test_supervisor_recovery_projection.py` | 每个迁移用例的较早点：`terminal_attempt is None`、因果集合为空、`commit_time==observed` | 未来后缀不可提前解阻 |

## 7. 验证方法

解释器与环境沿用 `dispatch/DRW-0064/T01/prompt.md:60`（`PYTHONPATH=src;.`、`PYTHONDONTWRITEBYTECODE=1`）。以下命令**本轮均未执行**。

1. 步 1–2 后：`{python} -m unittest tests.test_supervisor_recovery_projection.RecoveryProjection.test_resume_preserves_error_type_code_and_message`。期望只剩 `:442` 一处（待裁决）。
2. 步 3–4 后（**不改测试**先跑）：
   `{python} -m unittest tests.test_supervisor_resume.Resume.test_initial_approval_sees_denial_committed_after_its_clock_read tests.test_supervisor_resume.Resume.test_pending_approval_sees_denial_committed_after_its_clock_read tests.test_supervisor_resume.Resume.test_direct_plan_rejects_premature_clock_before_terminal_chain`。期望退出 0。这是否决层有效的直接证据。
3. 步 5 后：`{python} -m unittest tests.test_supervisor_resume.Resume.test_naive_event_timestamp_rejected_consistently_across_entrypoints`。期望退出 0。
4. 步 6–7 后：`{python} -m unittest tests.test_ledger_time_view`（含新增的生效后裁决用例）。
5. 测试迁移后跑注册原命令：C-06 `{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume`，期望 90 tests、退出 0；输出里用例数不得少于 90，不得出现 skipped / expected failures。
6. C-07、C-08、C-04、C-05 按图纸原命令。
7. 行数与分层：`{python} -m codist.arch check`（或督导惯用的等价入口），确认五个 400 行文件未增、`ledger_store.py` ≤423、新模块 ≤400、无函数超 150 行。
8. 反向证明否决层不是摆设：临时把否决调用改回恒真，步 2 的三条命令应重新失败（worker 自查用，不入库）。

## 8. 风险与不做事项

**需督导裁决（建议一份 r6，只问这一个问题的三个子项）**：

| 项 | A（推荐） | B |
|---|---|---|
| C-1 `None` 视图遇无时区 | 校验并拒绝，迁移 `:442` | 原样返回，在设计文件里写明例外 |
| C-2 普通裁决遇无时区 | 首次提交拒绝且零追加；成功路径改用带时区未来备注保留原断言；已提交重放放行 | 屏障式容忍（不安全，见 §5.2） |
| C-3 负向证据成员资格 | 加回集合、不参与时间 | 明示 `:90` 迁移 |

另请在裁决里点名 §5.3 第二张表的翻转断言，免得评审按 r5「全部保留」字面判回归。

**风险**：

- §4.2 是读码推断。若生效后夹具实测 `_match_planned` 并不失配（例如别处已对齐），步 6–7 可缩小为只补测试；但门时与盖章同点仍是 AC-236 c1 的要求。
- `supervisor_resume.py` 是否属已封顶清单未核实（`arch/ratchet.json` 单行过长未能定位）。步 3 给了不增行的备选。
- 旧式夹具下，普通（非终态）裁决对隐藏后缀没有否决层：未来盖章的授权撤销在较早点不可见。这与旧打孔行为一致，不是本次回归；生效后由 `gate_time` 消除。本轮不扩范围。
- 运行期提示：历史里只要有一条未来时间戳，其后全部事件对墙钟较早的读者不可见，直到墙钟追上。这是 AC-236 c4 的定义性结果，属活性而非安全问题；doctor 的未来事件告警（AC-236 c3）是唯一提示渠道，建议 C-04 用例覆盖到。

**不做**：

- 不恢复任何形式的 `commit_time` 推高，不保留 `_timed_events`。
- 不放宽 AC-236，不改 C-01–C-08 命令与退出码，不删用例，不加 skip / expectedFailure。
- 不加 force、环境变量或测试开关；生效边界只认真实 `drawing.activated`。
- 不改 T01 禁改路径（含 `tests/test_supervisor_wake.py`，夹具时钟问题在 `test_supervisor_resume.py` 内用补丁时钟解决）。
- 不用「拒绝裸短标识」替代兼容修复。
- 不把否决层做成时间比较；它只比较 seq，隐藏事实只能导致拒绝。
