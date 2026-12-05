# 独立评审 r3（DRW-0054 / T01）：收口所有权、版本边界与跨任务选择

你是独立评审者，**只读**：不改文件、不写账本、**不跑整测试套件**（需要时可跑题面点名的单条 `unittest`）。

## 背景

- r1（`astra-r1.md`）：5 条 P1。r2 后你判 3 条关闭、1 条带 P2、1 条只关正常路径，并新提 **A/B/C** 三条 P1 与 **P2**（`astra-r2.md`）。
- worker 已交 r3：`dispatch/DRW-0054/T01/report-r3.md`、`console-r3.log`。图纸仍是注册的 **rev1**（`drawing_hash 13c1a256…`），本轮**未升版**（原因见「已知限制」）。
- 合同仍以 `prd/PRD-0001.md:2342`（REQ-190）与 `:6508`（AC-216）原文为准。

## 我的裁决（先读，避免重复）

**P1-A 不采纳「仅本 actor 收口」**，两条理由已记 `status.md`：① 仓内没有 REQ/AC 把「派工生命周期只能由发起者收口」写成合同，而 `dispatch._ACTOR` 就是 `codist.dispatch`——`codist.worker run` 的派工正是它，若只认 `codist.supervisor`，CLI 派工将永远无人推进；②「冷启动替其他 actor 收口」在 r2 之前就存在（旧 in-flight 路径不查 actor），不是本轮引入。**我要求的是消除双判据**：两条路径收敛到同一纯函数。若你仍认为必须按 actor 绑定，请给出 **REQ/AC 依据**，否则按 P3 记录。

## 只判三件事

### 一、B / C / P2 是否真的关闭

对每一条指出**承载行**，并回答「删掉/改坏哪一行会让哪条断言变红」。

1. **B（版本边界）**：`supervisor_judge.py:351` 比较派工时 pin 与**当前**活动 pin，`:353` 判 close/reopen 边界；`supervisor_wake.py:261` 在读证据/跑闸门之前取该判定；写入侧 `_verify_no_drift_check` 在锁内再判一次（`:366`）。请核：
   - 「rev2 只激活图、不重新激活任务」时，旧证据**不会**被推进（不读证据、不跑闸门、不写任务事件）；
   - `close → reopen`（同 revision）也被隔断；
   - 锁内复核确实能抓住 tick 开始**之后**才发生的升版/关闭（不是只看开头快照）；
   - `task.completed` / `review.requested` / `task.accepted` 现在绑定了 `revision` 吗？绑定的 revision 与账本形状是否自洽（会不会让 `ledger verify` 或别的消费者不认）。
2. **C（跨任务与状态折叠）**：`supervisor_judge.py:320-364` 按 **target** 折叠（每任务只留最新请求），状态用 `task.unblocked.to`（`:340`），拒绝条件见 `:351-362`；`supervisor_wake.py:119-131` 逐 attempt 处理。请核：
   - T01 completed 待评审 + T02 后派且 blocked → T01 **仍被收口**（不被遮住）；
   - 同一任务的**新**请求不合格时不会回退到旧请求；
   - `unblocked(to=repairing)` 不再被当成 `active`（不重放旧派工）；
   - **反向**：这套折叠会不会把「已完成但被 `blocked` 后又被 `unblocked(to=active)`」的任务错误收口或错误拒绝。
3. **A（统一判据）**：`resident_attempts` 是纯函数；`_tick` 两条路径（in-flight 孤儿、已结束派工）都用它。请核两条路径对同一事件序列给出**同一结论**，且没有残留的 `actor` 分叉。
4. **P2（签名）**：`supervisor_preview.py:391` 只向可接受关键字的签名注入。请核位置专用参数（`/,`）不再被塞关键字，且真实 `worker.prepare` 行为不变。

### 二、有没有新的副作用（重点）

- `_tick` 从 400 行降到 **395**：请确认没顺手删掉既有行为（例如未决信号、stray 检查、`_breaker_pause`、`channel_deferred`、`in_flight` 的 dsh 分支）。逐条比对 r2 与 r3 的路径差异。
- `_tick` 现在**先做一次全账本折叠再读清单**：坏清单 + 存在可收口派工时，谁优先？这是否让 C-12「坏清单必须拒绝」在**有**待收口派工时被绕开（只在无待收口时才拒绝）——若这是有意的优先级，请判断它是否可接受并说明理由。
- `resident_attempts` 每个 tick 全量重放 1499 条事件：有无不可接受的成本或副作用（例如对 `context.record` 的重复副作用）。
- `states`/`attempts` 只在 `pin` 非空时计算；`pin` 为空（图已关/无活动图）时，`done` 阶段的收口会不会整段失效？
- 新增的 `revision` 字段进入 `task.*` payload 后，`ledger_shapes` 的闭集/严格字段是否仍然接受（本仓有形状正例表）。

### 三、K2 的位移（我已诊断，请复核）

`tests.test_supervisor_wake` 现在是 **1 failure + 1 error**（原来是 2 failures + 1 error）：`test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor` 转绿。

我在同一夹具里实测：`doctor.preflight` 在该时点**通过**（`bad []`），动作链 `complete → reviewing → accept → activate_task → dispatch`，第二条 `dispatch.requested` 正常入账。**不是**闸门被绕。请判这是本轮 C 改动的真修复，还是被别的路径掩盖；若你认为它掩盖了什么，请给出哪条断言抓不住。

## 已知限制：**不许重复报**

K2 剩余 2 条（`test_legacy_channel_records_effective_timeout`、`test_cold_start_does_not_use_local_pid_as_remote_termination`）；`E_CREATED_COVERAGE` 5 条指 T02 未写方法；本轮**不升版**（`amend` 被 full check 挡）；测试文件 418 行超过图纸 D-04 的「≤110」；只验离线接缝；`BLOCK_WORKER_DENYLIST` 不进负例码；A 的 actor 绑定已裁决（见上）。

## 输出

P0 / P1 / P2 / P3（没有写「无」），每条 `文件:行` + 复现要点 + 最小修法。**最后一句必须**是 **受理** 或 **暂不受理（列阻塞项）**。阻塞项只列 P0/P1。
