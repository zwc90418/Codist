# DRW-0059/T02 最终 @2 新 P1 定向调查：过滤视图头哈希、双 continue 与裁决字段一致性

> 角色：只读独立调查 worker（未修改仓库源码、测试、账本、注册表、图纸、评审报告或运行状态；全部动态复现、原型构建与门禁实测均在仓外临时目录执行）。  
> 调查对象：`reviews/D-3c5e61262cf9448c88a26bd922a4a056.json`（针对累计包 `0068416ea31cfe9da468298823c33f59f5233931ffcb37bfe3052c4815c341c4` / `task.diff` `7d1f5d5be0d3967ab02a789b3093515310833b50dd6839e88f7cef2471335646` 的官方 `mode=baseline` `codist/review@2` 报告，结论 `fail`）。

---

## 结论

1. **真伪与定性总判**：
   - **F-01（P1，真缺陷）**：`src/codist/supervisor.py:127` 按 tick 时点 `at` 将 `runtime.events` 过滤为可见视图 `aware_events_up_to(raw, at)`，`src/codist/supervisor_wake.py:164` 在终态获准恢复时将 `expected_head` 取为过滤视图末条哈希 `events[-1]["hash"]`；而只读模块 `src/codist/worker.py:249,309` 的 `PreparedRun.head_hash` 与下游持锁写入口 `src/codist/supervisor_wake.py:387`（`store.last(locked=True)["hash"]`）均绑定**完整物理账本末条哈希**。仓外动态复现证实：在 `t0` 合法批准暂停终态后，只要追加一条时间略超前（如 `t0+4s` `+02:00`，完全处于 `src/codist/doctor.py:37` `FUTURE_TOLERANCE = 5s` 合法容差内）的无关 `note.recorded(affects_current=False)`，在 `t0` 与 `t0+2s` 执行 `cold_tick()` 均在 `supervisor_wake.py:183` 误报 `E_SUPERVISOR_WAKE_INVALID`（`task or terminal approval changed while preparing the dispatch`）并停机，后继派工数为 `0`（总请求数停留在 `1`）。
   - **F-02（P1，真缺陷）**：`src/codist/supervisor_resume.py:306-313` 在 `_terminal_proposals` 中先用全量 `events` 的 `proposal.decided` 排除已决提案，再于 `:327` 判断剩余候选数是否为 `1`。仓外动态复现证实：同一轮 `(started.seq, ended.seq)` 内出现两条同任务 `continue` 提案 A、B 时，原本因 `len(candidates) == 2` 无法区分归属而保持 `paused`；一旦批准六维终态后再单独裁决 A（**实测无论对 A 判 `approved` 还是判 `denied`**），`candidates` 动态缩减为 `[B]`，`terminal_signal_history`（`:328`）立即把**从未取得独立 `proposal.decided` 的 B** 从信号历史中移除，`fold()` 变为 `granted` 且下一 `cold_tick()` 直接发出后继 `dispatch`。
   - **F-03（P2，真缺陷，建议同轮 0 行净增一并闭合）**：`src/codist/supervisor_authority.py:372` 构造审计 `summary` 时优先取 `verdict`（`_opt_line(verdict, ...) or _opt_line(proposal_decision, ...)`），而 `:384` 在 `terminal_resume` 分支只取 `proposal_decision`、在普通裁决 `else` 分支优先取 `proposal_decision`（`_opt_line(proposal_decision, ...) or _opt_line(verdict, ...)`），并将 `summary` 写入事件 `reason` 与 `ops_data.summary`。仓外动态复现证实：同时传入 `verdict="approved"` 与 `proposal_decision="denied"` 时，`terminal_resume` 与普通 `prd_sign` 均以退出码 `0` 落账，产出 `decision="denied"` 但 `reason` / `summary` 写 `terminal_resume(approved)` / `prd_sign(approved)` 的自相矛盾审计记录。
   - **F-04 / F-05（P2，已披露必要接线范围）**：符合 `REQ-161`、`AC-187/c1`、`AC-170/c5` 与 `dispatch/DRW-0059/T02/adjudication-final.md` 裁决口径，`declared` 仅作影响面评审基线而非允许写集，本次不构成代码缺陷且不扩未声明文件集合。
2. **契约选择、同根性与第四同类边界有界结论**：
   - **F-01 正确契约**：`PreparedRun.head_hash` 必须保持**完整物理账本头哈希**（因其核心消费者 `supervisor_wake.py:387` 在锁内核对物理链尾 `store.last()` 以保证新事件 `prev_hash` 单链追加与准备期并发零写入，且 `worker.py` 不可越界修改）；应在唤醒恢复侧新增纯函数 `resumed_ledger_head`，核验 `aware_events_up_to(raw, at) == visible` 且 `> at` 超前事件未改变当前 `pin`、活动请求、终态 `dispatch` 授权与任务级未决信号后，将完整账本头 `raw[-1]["hash"]` 传作 `expected_head`。
   - **F-02 正确契约**：采用无状态纯折叠方案——在终态形成前缀（仅排除 `row["seq"] < ended["seq"]` 已决提案，并将由 `open_dispatch_signal` 独立拦截的明确同任务 `repair`/`fix-only` 分离）冻结 `continue` 候选集，仅当终态形成时候选数严格为 `1` 且 `linked` 为真时允许折抵；无需改事件 schema 或新增持久化状态。
   - **F-03 正确契约**：采用“**冲突即拒 + 单一权威值 `eff_dec`**”——当 `verdict` 与 `proposal_decision` 同时存在且不一致（或 `terminal_resume` 传入与 `proposal_decision` 不一致/孤立的 `verdict`、或 `accept_review` 传入拒绝向值）时，直接抛 `AuthorityError("E_FIELD_OUT_OF_RANGE", ..., "input_error")`；合法请求由单一 `eff_dec` 同时驱动 `summary`、`ops_data` 与账本载荷。
   - **同根性与第四边界有界排查**：三条均源于 **R4/R17 双源投影不一致**（过滤视图 vs 物理全账本、终态形成静态区间 vs 事后动态未决集、双入口字段分头取值）。全链路排查定位到 **2 处同根邻近边界**并在同一最小修复内 0 行净增闭合：① **第四同类边界 A**（F-01 同根）：`src/codist/supervisor_wake.py:369-370` 的 `_verify_no_drift_check` 以 `current[:len(events)] != events` 假定 `events` 为物理连续前缀，当账本含早先超前无关事件（被 `aware_events_up_to` 滤出）且尾部另有超前无关事件时，任务状态推进（`_task_event` / 同进程 `_consume`）实测误抛 `ledger history diverged during task validation`；② **第四同类边界 B**（F-03 同根）：`supervisor_authority.py:372,384` 普通裁决分支同样存在 `verdict`/`proposal_decision` 优先级倒置及 `accept_review` 摘要污染。其余路径（`supervisor.py:240,255,376`、`supervisor_resume.py:145,162` 等）逐一核查确认无第五处同类缺口。
3. **写集、行数预算与放行判定（Conditional GO）**：
   - 本轮修复仅需改动现行冻结五文件中的 **4 个文件**（`supervisor.py` 零改动保持 400 行）：仓外原型实测 **`supervisor_resume.py` 398 行（净减 1 行，≤400，零分号）**、**`supervisor_wake.py` 400 行（净增 0）**、**`supervisor_authority.py` 400 行（净增 0）**、`tests/test_supervisor_resume.py` 新增 5 组正反回归用例；严格零触碰 `worker.py`、状态文件、图纸、账本、注册表与 `reviews/**`。
   - **禁止无条件放行**：修复落盘后旧累计包 `0068416e…` 立即 stale 作废；必须重建相对 Git HEAD 的五文件累计 diff/bundle 并通过新一轮正式 `mode=baseline` `codist/review@2`（`P0=0, P1=0`）方可进入 `completed → reviewing → accepted`。

---

## 逐项事实链与动态复现

### 1. F-01：过滤视图尾哈希与完整账本尾哈希错配导致误报停机（判定：**真**）

#### 源码事实链
1. `src/codist/supervisor.py:127,385`：`_QueueRuntime.facts(at)` 从 `self.store.verified_events()` 读取完整账本 `raw`，将 `self.events` 过滤为 `supervisor_resume.aware_events_up_to(raw, at)`（丢弃 `parsed > at` 的事件），并在 `on_tick` 中传入 `wake.tick(at, runtime.events, drawing_active=runtime.active)`。
2. `src/codist/supervisor_wake.py:131-133,164`：`WakeService._tick` 在过滤视图 `events` 上折叠暂停终态得到 `Disposition.GRANTED`（`target in resumed`），第 164 行调用 `self._launch(at, target, expected_head=events[-1]["hash"] if target in resumed else None, ...)`——此处 `expected_head` 取的是**过滤视图末条哈希 `H_visible`**。
3. `src/codist/worker.py:249,256,309`（只读模块）：`WakeService._launch`（`supervisor_wake.py:182`）经 `supervisor_preview.validated_prepare(worker.prepare)`（`supervisor.py:390`）调入 `worker._prepare`。第 249 行 `events = next_tool._events(root)` 读取**完整物理账本 `raw`**；当存在 `t0+4s` 无关事件时，第 256 行 `doctor.preflight`（`src/codist/doctor.py:37,228`，`FUTURE_TOLERANCE = 5s`）合法通过，第 269/272 行 `build_tier(..., now=stamp)` 与 `supervisor_preview.py:395` 预览校验均按 `t0` 一致通过，最终第 309 行返回 `PreparedRun(..., head_hash=events[-1]["hash"])`——即**完整物理账本末条哈希 `H_raw`**。
4. `src/codist/supervisor_wake.py:183,106-111`：第 183 行判断 `expected_head is not None and run.head_hash != expected_head`，因 `H_raw != H_visible` 直接抛 `_invalid("task or terminal approval changed while preparing the dispatch")`，被第 106 行捕获记 `supervisor.wake.rejected` 并写 `trigger="E_SUPERVISOR_WAKE_INVALID"` 唤醒包停机。
5. **既有单测漏检原因**：`tests/test_supervisor_resume.py:761-782`（`test_unrelated_future_events_do_not_delay_next_tick_dispatch`）在第 765–776 行**先**追加 `t0+4s` 无关事件，第 778 行**后**提交 `adjudicate("approved")`（`at=t0`），使批准事件物理上位于账本最末行（`seq` 最大），碰巧令 `events[-1]["hash"] == raw[-1]["hash"]`，掩盖了批准后追加超前无关事件的次序。

#### 仓外动态复现结果
在仓外临时目录使用未修改源码运行真实 CLI 链路：
- `start_paused()` 后，固定时钟 `t0` 执行 `adjudicate("approved")`（落账 `seq=11`，`hash="d3f930af9ff4419e…"`）；
- 追加一条 `at = t0 + 4s`（`+02:00`）的 `note.recorded`（`affects_current=False`，落账 `seq=12`，`hash="a10b3ecab5e3e834…"`）；
- 移走 `wake_packet.json`，分别在 `t0` 与下一默认节拍 `t0 + 2s` 执行 `cold_tick()`：
  - 两次均未派工，返回 `{"action": "wake", "stopped_by": "signal", "trigger": "E_SUPERVISOR_WAKE_INVALID", "wake_packet": "run/supervisor/wake_packet.json"}`；
  - `wake_packet.json` 的 `reason` 为 `"E_SUPERVISOR_WAKE_INVALID: /run/inbox: task or terminal approval changed while preparing the dispatch"`，`dispatch.requested` 总数停留在 `1`。

---

### 2. F-02：同轮双 `continue` 单独裁决其一后另一条被自动吞掉放行（判定：**真**）

#### 源码事实链
1. `src/codist/supervisor_resume.py:306-313`：`_terminal_proposals` 从全量 `events` 收集所有 `proposal.decided`（含 `seq > ended["seq"]` 的事后独立裁决），并在第 312 行执行 `if pid in decided: continue`。
2. `src/codist/supervisor_resume.py:324-329`：`terminal_signal_history` 在过滤后的 `candidates` 上判断 `if len(candidates) == 1 and candidates[0][1]:`，将剩余唯一候选从信号历史中移除。
3. 当同一轮 `(started.seq, ended.seq)` 内存在两条同任务 `continue` 提案 A（`worker-proposal`）与 B（`worker-proposal-B`）时，终态形成时无法区分信封 `propose_pending` 对应哪一条。批准六维终态后：
   - 裁决 A 前：`candidates = [(A, True), (B, True)]`（长 2），不折抵，`fold()` 为 `paused`，唤醒包指向 A；
   - 单独对 A 写入 `proposal.decided` 后：A 因 `pid in decided` 被第 312 行剔除，`candidates` 变为 `[(B, True)]`（长 1），第 328 行遂将**从未被裁决的 B** 从信号历史中删去，使 `open_dispatch_signal`（`supervisor_resume.py:162`、`supervisor_wake.py:132-134`）误判无未决提案而放行后继派工。

#### 仓外动态复现结果
在仓外临时目录构造同轮双 `continue`（`"worker-proposal"` + `"worker-proposal-B"`），先执行 `adjudicate("approved")` 批准六维终态，再仅对 `"worker-proposal"` 写入单条 `proposal.decided`，分别实测 `decision="approved"` 与 `decision="denied"` 两组：
- **对 A 判 `"approved"`**：`B_decided_in_ledger == False`，但 `B_retained_in_signal_history == False`，`fold_after_deciding_A == "granted"`，`cold_tick()` 直接返回 `{"action": "dispatch", "target": "DRW-0001/T01"}`（`dispatch_requests == 2`）；
- **对 A 判 `"denied"`**：即便第一条 `continue` 被明确拒绝，`B_decided_in_ledger == False` 下 B 仍被自动抹除，`fold_after_deciding_A == "granted"`，`cold_tick()` 同样直接发出后继 `dispatch`（`dispatch_requests == 2`）。

---

### 3. F-03：裁决请求同时携带相反 `verdict` 与 `proposal_decision` 致账本自相矛盾（判定：**真**）

#### 源码事实链与仓外动态复现
1. `src/codist/supervisor_authority.py:68`：`request_from_mapping` 同时提取顶层 `verdict` 与 `proposal_decision`，经 `supervisor.py:206,255` 传入 `AdjudicationRecorder.plan`。
2. `src/codist/supervisor_authority.py:372` vs `:384`：
   - 第 372 行构造 `summary`：`_opt_line(verdict, '/verdict') or _opt_line(proposal_decision, '/proposal_decision') or 'allowed'`（**`verdict` 优先**）；
   - 第 384 行构造 `proposal.decided` 载荷：`decision = proposal_decision if terminal else _opt_line(proposal_decision, '/proposal_decision') or _opt_line(verdict, '/verdict')`（`terminal_resume` **仅看 `proposal_decision`**，普通裁决 **`proposal_decision` 优先**），且同时把第 372 行的 `summary` 塞入 `reason=summary` 与 `ops_data["summary"]`。
3. **仓外动态复现结果**：
   - **`terminal_resume` 请求携带 `verdict="approved", proposal_decision="denied"`**：CLI 返回 `rc = 0`，落账事件为 `{"decision": "denied", "proposal_id": "terminal:95edabf4…", "reason": "[op:ac63ab5efb1cd517] terminal_resume(approved): offline ruling"}`，`record.summary` 与 `ops_entry.data.summary` 均为 `"terminal_resume(approved): offline ruling"`；
   - **普通 `prd_sign` 请求携带 `verdict="approved", proposal_decision="denied"`**（同根发现）：CLI 同样返回 `rc = 0`，落账事件为 `{"decision": "denied", ..., "reason": "[op:f247f3794adf5d27] prd_sign(approved): matched active grant.recorded authorization in ledger"}`。

---

### 4. 同根性分析与第四同类边界有界排查

#### 同根性结论
F-01、F-02、F-03 在架构纪律上**同属 R4（单一事实来源）/ R17（时间与状态绑定语义）的“跨步骤双源投影分裂”**：
- **F-01**：同一 tick 内“折叠路由所用的 `<= at` 时间过滤视图”与“准备/落账所用的完整物理账本”两套集合头哈希混比；
- **F-02**：同一终态上“终态形成时刻 `seq < ended.seq` 的静态候选集”与“扣除事后裁决后的动态剩余集”两套时点集合混用；
- **F-03**：同一裁决计划内 `summary` 与 `payload.decision` 对 `verdict` / `proposal_decision` 两套入口字段各自按相反优先级取值。

#### 全链路同类边界排查（有界结论）
逐行核查 `supervisor_resume.py`、`supervisor_wake.py`、`supervisor_authority.py`、`supervisor.py` 与只读 `worker.py` 后，确认除 F-01/F-02/F-03 外共有 **2 处同根邻近边界**（均可在本次最小修复中以 **0 行净增**一并根治），除此之外**无其它未收敛同类边界**：
1. **第四同类边界 A（`src/codist/supervisor_wake.py:369-370`，与 F-01 完全同根）**：
   - 事实链：`_verify_no_drift_check` 第 369–370 行写为 `current = events if store.last(locked=True)["hash"] == events[-1]["hash"] else store.verified_events()` 与 `if len(current) < len(events) or current[:len(events)] != events: raise _invalid("ledger history diverged during task validation")`。当账本先存在一条 `t0+4s` 无关 `note`（`seq=7`）、后有 `t0` 事件（`seq=8`）、末尾又有 `t0+4s` 无关 `note`（`seq=9`）时，`t0+1s` 的可见视图 `events` 为 `[seq=1..6, 8]`（非连续子序列而非前缀）。
   - 仓外动态复现：对未修改源码调用 `wake._task_event("task.completed", TARGET, t0+1s, vis)`，第 370 行当场抛出 `SupervisorLoopError: E_SUPERVISOR_WAKE_INVALID: /run/inbox: ledger history diverged during task validation`。
2. **第四同类边界 B（`src/codist/supervisor_authority.py:372,381,384`，与 F-03 完全同根）**：
   - 普通 `PROPOSAL_DECIDED` 分支（`prd_sign`、`arch_change`、`repair_amend` 等）同样存在 `:372` 与 `:384` 优先级倒置（已动态复现）；且 `ACTION_ACCEPT_REVIEW`（`:381`）在传入 `verdict="denied"` 时会生成 `accept_review(denied)` 摘要却写入 `task.accepted` 事件。
3. **已核查安全的其余接缝（确认无漂移）**：
   - `src/codist/supervisor.py:127,376-377`：`_converge_guard` 比对 `live_head` 与 `runtime.head_seq`，两侧均取自未过滤 `verified_events()[-1]["seq"]`，同源一致；
   - `src/codist/supervisor.py:240,255` & `supervisor_authority.py:393`：`base_seq`/`head_seq` 均为物理末序号，`snap_seq` 统一由 `_ordered_events(..., now=rec_at)` 派生；
   - `src/codist/supervisor_preview.py:387-396`：`validated_prepare` 已强制校验 `worker.prepare` 渲染出的 `prompt` 与 `PreviewService` 按 `at` 过滤视图渲染的预览逐字节相等。

---

## 方案对比

### 1. F-01：过滤视图哈希 vs 完整账本哈希契约对比

`PreparedRun.head_hash` 在全仓生产代码中仅有 **1 个生产者**（`src/codist/worker.py:309`，只读禁改）和 **2 个消费者**（`src/codist/supervisor_wake.py:183` `WakeService._launch` 与 `:387` `start_dispatch`）。

| 评估维度 | 方案 1A：在五文件内包装 `prepare`，使准备阶段使用可见视图并返回过滤视图哈希 `H_visible` | **方案 1B（推荐）：保持 `PreparedRun.head_hash` 为完整物理账本头，唤醒侧经 `resumed_ledger_head` 核验超前事件无害后比对完整账本头 `H_raw`** |
|---|---|---|
| `worker.py` 只读约束 | `worker._prepare`（`:249,309`）硬编码读取完整账本并返回 `events[-1]["hash"]`，不可修改；只能在外部 wrapper 强行覆写 `head_hash` | **完全不触碰 `worker.py`**，顺应 `PreparedRun.head_hash` 原生定义 |
| 下游消费者 `start_dispatch`（`supervisor_wake.py:387`）兼容性 | **直接冲突报错**：`:387` 在 `store.locked()` 内执行 `store.last(locked=True)["hash"] != run.head_hash`，而新事件 `prev_hash`（`ledger_store.py:277,286`）必须接在物理链尾 `H_raw` 上；覆写为 `H_visible` 会使 `:387` 必抛 `ValueError("ledger advanced while preparing the worker prompt")` | **100% 契合**：`:183` 与 `:387` 均统一核对同一物理链尾 `H_raw`，确保从恢复判定、prompt 准备到持锁追加 `dispatch.requested` 期间物理账本零并发写入 |
| R7/R18 并发与超前冲突防护 | 若连 `:387` 也改为只比 `H_visible`，准备期间并发写入的 `> at` 冲突事件（如冲突 `denied`、`affects_current=True` 风险便笺、后继 `dispatch.requested`）将被漏检，造成重复派工或越过阻断派工 | **严密 fail-closed**：`resumed_ledger_head` 强制校验 ① `aware_events_up_to(raw, at) == visible`（`<= at` 零漂移且无 naive 时间戳），② 完整账本 `raw` 上 `terminal_attempt`、`pin`、`paused_disposition == "dispatch"` 及零 `open_dispatch_signal` 全部成立；任何相关未来冲突一律返回 `None` 拒绝派工 |
| 写集与行数代价 | 破坏单链锁语义，不可行 | 仅改 `supervisor_resume.py` + `supervisor_wake.py`，两文件均 ≤400 行 |

### 2. F-02：终态形成时冻结双 `continue` 归属歧义方案对比

| 评估维度 | **方案 2A（推荐）：无状态纯函数在终态形成前缀（`seq < ended.seq`）判定 `continue` 候选数必须严格为 1 才允许折抵** | 方案 2B：在账本事件（如 `dispatch.ended.excerpt`）或运行态文件中持久化记录终态形成时候选集合 |
|---|---|---|
| 核心机制 | `_terminal_proposals` 仅排除 `row["seq"] < ended["seq"]`（终态形成前）已决提案，并将由 `open_dispatch_signal` 独立拦截的明确同任务 `repair`/`fix-only` 排除在 `continue` 槽位之外；终态形成后（`seq > ended["seq"]`）的任何 `proposal.decided` 均不改变 `candidates` 集合 | 对账落盘 `dispatch.ended` 时扫描区间写入 `candidate_proposal_ids` 字段，或另存状态文件供后续折叠读取 |
| 双 `continue` A/B 防吞保证 | **数学级不可变**：因账本只追加不修改，`(requested.seq, ended.seq)` 与 `< ended.seq` 事件在终态形成时永久固定，`candidates` 恒为 `[(A, True), (B, True)]`（长 2）；无论先批终态后裁 A、先裁 A 后批终态、对 A 判 `approved` 还是 `denied`，B 均不被折抵，唤醒包精准指向 B | 新生成的终态可防吞，但对既有/历史已落盘无该新字段的 `dispatch.ended` 仍需回退到方案 2A 的纯函数重算 |
| 契约与写集约束 | **零 schema 变更、零新状态文件**，完全符合 `AGENTS.md` §3.1“状态只从事件流水派生”与 `DRW-0059` `must_not`；且完美保持 `test_supervisor_resume.py:298,316,346` 全部既有语义 | 需改 `supervisor_reconcile.py`（越出冻结五文件）或引入双路径回退（违反 R9） |
| 行数代价 | **`supervisor_resume.py` 局部净减 1 行** | 净增十余行且越界 |

### 3. F-03：`verdict` 与 `proposal_decision` 统一权威方案对比

| 评估维度 | 方案 3A：静默选定单一优先级（如统一 `proposal_decision` 优先），忽略另一相反字段 | **方案 3B（推荐）：冲突即拒（`E_FIELD_OUT_OF_RANGE`）+ 归一化单一权威值 `eff_dec`** |
|---|---|---|
| 相反字段输入（`verdict="approved", proposal_decision="denied"`） | 虽消除内部矛盾，但调用方显式传入的 `"approved"` 被静默丢弃并落账 `"denied"`，易掩盖上游调用构造 bug | **显式拒绝（退出码 2，`input_error`）**，零账本/journal/ops 副作用，符合 R6 错误分类纪律 |
| `terminal_resume` 孤立 `verdict`（未传 `proposal_decision`） | 若允许 `verdict` 替代则模糊终态 API 边界；若静默忽略则在 `terminal_decision_payload` 报缺值前曾构造错误中间态 | **入口直接拦截**：`terminal_resume` 要求 `v_opt is None or v_opt == proposal_decision`；`adjudicate_finding` 要求 `pd_opt is None or pd_opt == v_opt`；`accept_review` 拒绝非正向裁决词 |
| 既有调用方兼容性 | 兼容 | **100% 兼容**（单传任一合法字段或双传同值均正常通过，`summary`、`ops_data` 与事件载荷共享同一 `eff_dec`；`test_supervisor_authority` 全套 10/10 通过） |

---

## 最小修复设计

本次修复仅需改动现行五文件中的 **4 个文件**（`src/codist/supervisor.py` 无需修改，保持 400 行原样不动），零分号新增于 `supervisor_resume.py`：

### 1. `src/codist/supervisor_resume.py`（F-01 + F-02，实测 `399 → 398` 行，净增 `-1` 行，零分号）
1. **修复 F-02（`_terminal_proposals`，原第 299–321 行）**：
   - 将 `decided` 收紧为仅统计终态形成前已决提案：`decided = {row["payload"].get("proposal_id") for row in events if row["seq"] < ended["seq"] and row["type"] == PROPOSAL_DECIDED and _authorized(row)}`；
   - 对明确归属本任务且由 `open_dispatch_signal` 独立守护的非 `continue` 提案跳过候选池：`if scope is True and _authorized(row) and isinstance(pid, str) and pid and kind in ("repair", "fix-only"): continue`；
   - 其余同任务或模糊作用域提案（含全部同任务 `continue` 提案）固定保留在终态候选池中，确保 ≥2 条 `continue` 时 `len(candidates) >= 2` 永久成立，事后单独裁决 A 绝不折抵 B。
2. **修复 F-01（新增纯函数 `resumed_ledger_head`）**：
   - 签名：`resumed_ledger_head(raw: Sequence[Event], visible: Sequence[Event], *, at: datetime, target: str, pin: DrawingPin | None) -> str | None`；
   - 当 `list(raw) == list(visible)` 时直接返回 `raw[-1]["hash"]`；
   - 当存在超前事件使 `raw != visible` 时，依次校验：① `aware_events_up_to(raw, at) == list(visible)`；② `vis_att := terminal_attempt(visible, target)` 与 `raw_att := terminal_attempt(raw, target)` 均非空、`raw_att.pin == pin` 且 `raw_att.request == vis_att.request`；③ `paused_disposition(raw, raw_att.request, ended := matching_end(raw, raw_att.request), pin)` 非空且 `next_action == "dispatch"`；④ `not open_dispatch_signal(terminal_signal_history(raw, requested=raw_att.request, ended=ended), raw_att.request)`。全部满足返回 `raw[-1]["hash"]`，任一不满足返回 `None`。
3. **等行压缩明细（抵消新增函数 15 行，全文件零分号，总行数 399 → 398 行）**：
   - 将原第 59–61（3→2 行）、76–77（2→1 行）、95–99（5→3 行）、107–108（2→1 行）、168–169（2→1 行）、200–201（2→1 行）、213–216（4→2 行）、245–246（2→1 行）、279–280（2→1 行）、302–305（4→3 行）、316–320（5→2 行）、336–337（2→1 行）、355–356（2→1 行）、364–367（4→3 行）的多行括号折行按同文件既有列宽自然收紧（共省 16 行，净 `399 + 15 - 16 = 398` 行，余 2 行安全裕度）。

### 2. `src/codist/supervisor_wake.py`（F-01 接线 + 第四边界 A，实测 `400 → 400` 行，净增 `0` 行）
1. **第 164 & 180 行（F-01 接线）**：
   - 第 164 行在 `target in resumed` 时传入 `expected_head=(supervisor_resume.resumed_ledger_head(self.store.verified_events() if self.store.dir.exists() else events, events, at=at, target=target, pin=pin) or "") if target in resumed else None`；
   - 第 180 行 `_launch` 入口前置拦截：`if expected_head == "": raise _invalid("task or terminal approval changed while preparing the dispatch")`（在触碰预算与 `self.prepare` 前即拒绝超前冲突事件，通过时 `expected_head` 为 64 位 `H_raw`，与 `:183` `run.head_hash` 及 `:387` `store.last()["hash"]` 完全一致）。
2. **第 369–375 行（第四同类边界 A：`_verify_no_drift_check` 支持时间过滤子序列并省出 1 行）**：
   - 仅当 `events and len(events) == events[-1]["seq"] and store.last(locked=True)["hash"] == events[-1]["hash"]`（既无中间过滤缺口也无尾部新增）时走 `O(1)` 短路；
   - 否则加载 `current = store.verified_events()`，建立 `by_seq` 与 `ev_seqs`，以 `any(by_seq.get(row["seq"]) != row for row in events)` 校验历史未分叉，并对全部 `row["seq"] not in ev_seqs` 的缺口/尾部事件校验 `drawing_facts` 与 `supervisor_judge.ledger_drift`（将原 `for` 循环收为单行 `next(...)`，抵消第 180 行新增的 1 行，全文件精确保持 **400 行**）。

### 3. `src/codist/supervisor_authority.py`（F-03 + 第四边界 B，实测 `400 → 400` 行，净增 `0` 行）
- **第 372、377、379、383–384 行（`AdjudicationRecorder.plan`）**：
  - 在第 372 行先提取 `v_opt = _opt_line(verdict, "/verdict")`、`pd_opt = _opt_line(proposal_decision, "/proposal_decision")` 与 `terminal = request.action == supervisor_resume.ACTION`；
  - 冲突即拒：`terminal` 时要求 `v_opt is None or v_opt == proposal_decision`；`ACTION_ADJUDICATE_FINDING` 时要求 `pd_opt is None or pd_opt == v_opt`；其余动作要求 `v_opt is None or pd_opt is None or v_opt == pd_opt`（且 `ACTION_ACCEPT_REVIEW` 要求 `eff_dec in (None, "approved", "accepted")`），违反一律抛 `AuthorityError(FIELD_RANGE, ..., "input_error")`；
  - 单一权威绑定：`eff_dec = proposal_decision if terminal else (_non_empty_line(verdict, "/verdict") if request.action == ACTION_ADJUDICATE_FINDING else (pd_opt or v_opt))`，`summary`、`:377` `verdict` 与 `:384` `adjudication_payload(..., decision=eff_dec, reason=summary)` 全部消费同一 `eff_dec`；将第 383 行的 `terminal` 提前至第 372 行定义，全文件精确保持 **400 行**。

---

## 测试矩阵与写集

### 1. 最小写集与行数预算核对表（仓外原型 + `arch check` 实测通过）

| 文件 | 累计包角色 | 当前行数 | 原型实测行数 | 净增 | 硬顶 / 约束 | 核验结果 |
|---|---|---:|---:|---:|---|---|
| `src/codist/supervisor_resume.py` | T02 `declared`（D-04） | 399 | **398** | **-1** | ≤ 400（零分号） | 达标（`semicolons=0`） |
| `src/codist/supervisor_wake.py` | T02 `declared`（D-05） | 400 | **400** | **0** | ≤ 400（净增 ≤0） | 达标 |
| `src/codist/supervisor_authority.py` | T02 既有必要接线（`undeclared` 不扩） | 400 | **400** | **0** | ≤ 400（净增 ≤0） | 达标 |
| `src/codist/supervisor.py` | T02 既有必要接线（本轮零改动） | 400 | **400** | **0** | ≤ 400（净增 ≤0） | 达标（零改动） |
| `tests/test_supervisor_resume.py` | T02 `declared`（D-06） | 1057 | **~1185** | +128 | 测试文件不受行数治理 | 达标 |

> **严守只读禁区**：不修改 `src/codist/worker.py`、`doctor.py`、`supervisor_reconcile.py`、`supervisor_loop.py`、`drawings/**`、`ledger/**`、`**/REGISTRY.json`、`reviews/**` 或 `run/supervisor/**`。

### 2. 回归测试矩阵（全部落 `tests/test_supervisor_resume.py`）

| 覆盖项 | 测试场景 | 正/反核心断言 | 独立红灯反证 |
|---|---|---|---|
| **F-01 正例：批准后追加超前无关事件** | 在 `t0` 执行 `adjudicate("approved")` 后，追加 `t0+4s`（`+02:00`，5s 容差内）的无关 `note.recorded(affects_current=False)` 与别任务 `proposal.decided`，删 `wake` 后在 `t0` 跑 `cold_tick()` | `cold_tick()["action"] == "dispatch"`，新增派工 1 次（总请求数 `2`），不落 `E_SUPERVISOR_WAKE_INVALID` | 现行代码在 `t0` 与 `t0+2s` 均返回 `trigger="E_SUPERVISOR_WAKE_INVALID"` 变红 |
| **F-01 反例：批准后追加超前相关冲突事件** | 在 `t0` 批准后，于 `t0+4s` 分别注入 ① `affects_current=True` 的 `note.recorded`、② 同 `proposal_id` 的冲突 `denied`、③ 同任务新 `proposal.raised`、④ 已发出的后继 `dispatch.requested`+`started`+`reconciled`，在 `t0` 跑 `cold_tick()` | 四种变体均不得发出新 `dispatch`（`res.get("action") != "dispatch"`），严防盲信 `raw[-1]["hash"]` 放行 | 若仅简单将 `expected_head` 改为 `raw[-1]["hash"]` 而不做 `resumed_ledger_head` 复核，变体 ①②③④ 将错误派工变红 |
| **F-02 正反闭环：同轮双 `continue` 归属冻结** | 同轮 `(started.seq, ended.seq)` 含 `continue` A 与 B，分别测试：① 先批终态再对 A 判 `approved`、② 先批终态再对 A 判 `denied`、③ 先对 A 判 `approved` 再批终态；随后再单独裁决 B | 仅裁决 A 后：`fold().state == "paused"`，`cold_tick()["trigger"] == "propose_pending"`，`wake["proposal_id"] == B`，请求数保持 `1`；再裁决 B 后：`fold().state == "granted"`，`cold_tick()["action"] == "dispatch"`；同时既有 `continue + repair`（`:298`）保持绿 | 现行代码在仅裁决 A（无论 `approved` 或 `denied`）后立即返回 `"dispatch"` 吞掉 B 变红 |
| **F-03 正反闭环：双裁决字段冲突拒绝与同源验证** | ① `terminal_resume` 传 `verdict="approved", proposal_decision="denied"`；② `terminal_resume` 仅传 `verdict="approved"` 缺 `proposal_decision`；③ 普通 `prd_sign` 传相反 `verdict`/`proposal_decision`；④ 同传一致 `denied` | ①②③ 均返回退出码 `2`（`E_FIELD_OUT_OF_RANGE`），零落账；④ 退出码 `0`，`payload["decision"] == "denied"` 且 `reason`、`record.summary`、`ops_entry.data.summary` 均含 `terminal_resume(denied):` | 现行代码对 ①③ 均返回 `rc=0` 并写入 `decision="denied"` + `summary="...(approved)"` 变红 |
| **第四边界 A：过滤子序列下的无漂移校验** | 账本依次含 `t0+4s` 无关便笺、`t0` 事件、尾部 `t0+4s` 无关便笺，在 `t0+1s` 过滤视图上执行 `_task_event("task.completed", ...)` | 正常追加 `task.completed`，不误报历史分叉；若注入真实同任务漂移事件仍报 `relevant ledger drift` | 现行代码在 `supervisor_wake.py:370` 抛 `ledger history diverged during task validation` 变红 |

仓外原型已实测全绿的门禁命令集：`C-04`、`C-05`、`C-06`、`tests.test_supervisor_resume`（全量 38 项 + 新增 5 项）、`tests.test_supervisor_authority`（10 项全绿）、`tests.test_supervisor_converge`、`tests.test_supervisor_p2_042`、`tests.test_supervisor_wake -k test_three_triggers`、`codist.arch check arch/ARCH-0001.md`（`findings=[]`, `arch.line_limit=400`）、`codist.drawing check drawings/DRW-0059.md`（`pass`）。

---

## go/no-go 与残余风险

### 1. 重建累计包与正式 `@2` 强制闭环
- **禁止直接放行现行制品**：当前累计包 `dispatch/DRW-0059/T02/code-bundle.json`（SHA-256 `0068416ea31cfe9da468298823c33f59f5233931ffcb37bfe3052c4815c341c4`）与 `task.diff`（`7d1f5d5b…`）绑定的官方评审 `reviews/D-3c5e61262cf9448c88a26bd922a4a056.json` 结论为 `fail`（含 2 条开放 P1）。任何源码或测试修改一经落盘，旧累计包与宿主发布凭证立即触发 `E_REVIEW_RECORD_STALE` 作废。
- **唯一合规放行步骤**：
  1. **修复施工轮**：督导更新 `dispatch/DRW-0059/T02/task_guidance.md`（明确 F-01/F-02/F-03 及 `_verify_no_drift_check` 修复口径、四生产文件 `<=400` 行硬顶、以及 `REQ-161`/`AC-187/c1`/`AC-170/c5` 五文件必要接线说明），派发代码 worker 完成修复并通过轮内自审后以 `propose_pending` 交回宿主；
  2. **宿主重建五文件累计包**：确认无在途运行且 `DRW-0059/T02` 处于 `active`，相对 Git HEAD 重建五文件 `task.diff` 与 `code-bundle.json`，执行 `supervisor_bundle.stage_cumulative_bundle`，并在收尾轮 `task_guidance.md` 中保留五文件 `REQ-161` 接线说明；
  3. **正式证据收尾轮与 `@2` 验收**：派发零代码改动的收尾轮，由宿主 `authorize_cumulative_bundle` 跑齐 `C-04/C-05/C-06` 门禁收据并产出新 `mode=baseline` `codist/review@2` 正式报告；**仅当新报告 `P0=0, P1=0` 且 `conclusion in {"pass", "pass-with-notes"}`（所有开放 P2 列入 `receipt.review.handoff`）** 时，方可以 `ready_to_accept` 退出并由督导推进 `completed → reviewing → accepted`。

### 2. go/no-go 结论与残余风险
- **判定：Conditional GO（有条件放行修复派工；在完成五文件累计包重建且新正式 `@2` 报告达到 `P0=0, P1=0` 前，绝对 No-Go 禁止受理）**。
- **残余风险与预案**：
  1. **`undeclared` 声明差异（F-04/F-05）的评审档位波动（低）**：在 `D-eb4c080d…` 与本次 `D-3c5e6126…` 两份正式报告中，同一模型 `gpt-6.2-astra` 均稳定将 `supervisor.py` 与 `supervisor_authority.py` 的未声明必要接线定为 **P2**（非阻断，通过 `receipt.review.handoff` 正常落 L4 债表即可受理）。本次修复完全不新增未声明文件，甚至不改动 `supervisor.py`；若极端情况下新报告在零行为缺陷时将纯声明差异误升 P1，仍按 `adjudication-final.md` 既有裁决启用 `DRW-0059` rev3 新增 `T05(kind="repair")` 兜底路径，绝不改代码求绿。
  2. **存量套件底噪隔离（已知可控）**：`tests/test_supervisor_wake.py` 与 `tests/test_m10_dispatch_wiring.py` 存在 B14 既有夹具红（直写 bundle 未经 host admission），验收门禁维持按图纸逐字证据命令（`C-04/C-05/C-06`）与相对基线 `added=0` 核验。
