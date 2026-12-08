# DRW-0059/T02 正式复审新 P1 独立调查：恢复边界三项（F-01 / F-02 / F-03）

> 角色：只读独立调查 worker（未修改仓库源码、测试、账本、注册表、图纸、评审报告或运行状态；动态复现全部在仓外临时目录执行）。  
> 调查对象：`reviews/D-b5931b9e0fe749508c53d87b0476b742.json`（针对累计包 `0e664055…` / `task.diff` `10eeebe0…` 的正式 `mode=baseline` `codist/review@2` 报告）中的三条新 P1（F-01、F-02、F-03）。

---

## 结论

1. **真伪总判：F-01、F-02、F-03 三条均为真实可动态复现缺陷（真），无误报**；但 F-02 与 F-03 均存在评审报告未完全揭露的上下游关联接缝，若仅按报告点名的单行修补会触发二次阻断：
   - **F-01（真，归属 A）**：`src/codist/supervisor_resume.py:236-250` 的 `_terminal_proposals` / `terminal_signal_history` 仅按 `(requested.seq, ended.seq)`、任务作用域与 `worker` 角色筛选，未核对提案 `kind == "continue"`、未收紧至 `started.seq` 之后、未排除已单独 `proposal.decided` 的提案，且 `src/codist/supervisor_wake.py:132` 在终态未获准时也提前过滤信号历史。当区间内唯一提案是独立的 `kind="repair"`（或 `"fix-only"`）修复请求时，批准六维终态键会直接抹去该未决提案并放行重派代码 worker，同时账本交接门 `supervisor_handover.py:242` 仍判其为悬空 `pending_proposal`。
   - **F-02（真，归属 A 或 B 二选一，仅改 `supervisor_resume.py` 单文件不可解）**：裁决端（`supervisor_resume.py:200`、`supervisor_authority.py:393`）跳过无时区时间戳放行批准，而冷启动 `supervisor.py:124` 调 `supervisor_adhoc.py:26` `_events_up_to` 直接执行 naive/aware `<=` 抛未捕获 `TypeError`。**深潜实测进一步证实**：即便修好 `supervisor_adhoc._events_up_to`，批准后的 `cold_tick()` 进入 `WakeService._launch → worker.prepare → doctor.preflight` 时，仍会在 `src/codist/doctor.py:228, 318` 二次触发同一 `TypeError` 并转成 `E_SUPERVISOR_WAKE_INVALID` 停机，依旧无法恢复派工。同时核实本仓真实账本 **1752 条事件中无时区事件为 0 条**，写门 `ledger_codes.py:42-46`（`validate_append_at`）早已硬性拒绝无时区 `at`，现有无时区用例均系测试 `patch` 写门人工注入。因此 F-02 有两条干净闭环路线：**方案 A（五文件内收敛，撤除无时区特例、统一按 `E_FIELD_OUT_OF_RANGE` fail-closed）** 或 **方案 B（保留无时区历史兼容，跨模块等行修补 `supervisor_adhoc.py:26` + `doctor.py:228, 318`）**。
   - **F-03（真，核心归属 A，另附 `supervisor_loop.py:338` 次生观察）**：`supervisor_reconcile.py:52, 220, 238, 353` 契约支持自定义 `InflightMeta.inbox_dir`（如 `.codist/runs/<run_id>/inbox`），但 `supervisor_resume.py:90-94` 硬编码 `inbox_rel_parts(None)`（`run/inbox`）导致合法自定义路径的暂停终态折叠出 `proposal_id=None`，`wake_packet` 丢标识且裁决报 `E_FIELD_OUT_OF_RANGE`；`supervisor_resume.py:175` 重建 `InflightMeta` 也丢弃了 `inbox_dir`，导致 `supervisor.py:93` 锁内复核找不到信封。两处均可在 `supervisor_resume.py` 内 100% 闭合（归属 A）。此外定位到上游 `supervisor_loop.py:338` 在 `o.run_id is not None` 时覆盖 `InflightMeta` 也漏传了 `inbox_dir`（生产 `start_dispatch` 恒用默认 `run/inbox`，线上 1752 条事件无非默认路径）。
2. **同根性与有界性**：三条 P1 在代码机制上**不同根、互正交**（提案业务归因 vs R17 跨入口时间解析 vs 信封目录坐标投影），最小修复互不冲突。经对恢复全链路 6 个边界接缝穷举核查，除随 F-01 同处闭合的“区间内 `continue + repair` 在 `repair` 单独结清后死锁”及 `denied` 唤醒标识细节外，**不存在第四个同类未收敛恢复边界**。
3. **行数预算与写集**：`supervisor_resume.py` 修复后约 **343～347 行**（硬顶 400，余量 >50 行）；`supervisor_wake.py`、`supervisor.py`、`supervisor_authority.py`（及方案 B 下的 `supervisor_adhoc.py` 400 行、`doctor.py` 1380 行）全部采用**等行替换（净增 0 行）**，无需拆新模块，亦无需（且因 REQ-38 冻结任务规则不得原地修改已派工的 T02）走图纸 `repair_amend`。
4. **累计评审与放行结论**：任何源码或测试改动均使现行累计 bundle `0e664055…` 与 `task.diff` `10eeebe0…` 立即 `E_BUNDLE_STALE` 作废；修复后必须重算相对于 Git HEAD `e1119a0f…` 的全量累计 diff/bundle，经宿主 `stage_cumulative_bundle` + 收尾派工 `authorize_cumulative_bundle` 重新执行正式 `@2`（`mode=baseline`）复审通过后方可受理。**判定：Conditional GO（督导在 F-02 的方案 A/B 间二选一拍板后，单轮施工即可闭环，无需操作员动用四禁区授权）。**

---

## 逐项事实链与动态复现

### 1. F-01：终态获准后删除区间内唯一的独立 `repair` / `fix-only` 提案（判定：**真**）

#### 源码事实链
1. `src/codist/supervisor_resume.py:236-241`：`_terminal_proposals(events, requested, ended)` 扫描 `requested["seq"] < row["seq"] < ended["seq"]` 内的全部 `proposal.raised`，只要 `_proposal_scope(row, target)` 为 `True` 且 `_authorized(row)`（`actor.role == "worker"`），即标为可消费候选，**未检查 `row["payload"].get("kind")` 是否为 `"continue"`，未检查 `row["seq"] > started["seq"]`，也未排除已有 `proposal.decided` 的提案**。
2. `src/codist/supervisor_resume.py:244-249`：`terminal_signal_history` 在 `len(candidates) == 1 and candidates[0][1]` 时，无条件从返回列表中删除该条 `proposal.raised`。
3. `src/codist/supervisor_resume.py:98, 149-150`：`fold_terminal_disposition` 用删除后的 `signal_history` 调用 `open_dispatch_signal(signal_history, requested)`；当督导仅对六维终态键 `terminal:<64hex>` 批准（`decision in {"approved", "continue"}`）时，因唯一的独立 `repair` 提案已被删去，`open_dispatch_signal` 返回 `None`，折叠直接返回 `TerminalDisposition(Disposition.GRANTED, proposal_id, "dispatch")`。
4. `src/codist/supervisor_wake.py:132-134, 160-166`：`WakeService._tick` 对 `signals[target]` 使用同一 `terminal_signal_history`，`_dispatch_signal` 看不到未决 `repair` 阻塞，第 166 行直接执行 `self._launch` 派出新一轮代码 worker。
5. `src/codist/supervisor_handover.py:242-243`：与此同时，账本中该独立 `proposal_id` 仍无对应的 `proposal.decided`；`HandoverPolicy.scan_dangling` 扫描出 `DanglingItem("pending_proposal", "standalone-repair-1", ...)`，导致恢复折叠与账本真值分裂。
6. **既有测试漏检原因**：`tests/test_supervisor_resume.py:44-47` 的 `Resume.worker_pause` 总是先写入一条硬编码的 `original = {"proposal_id": "worker-proposal", "kind": "continue", ...}`，再拼上 `extra_proposals`；因此第 296 行 `test_terminal_approval_preserves_other_proposals` 实际产生了 2 条候选（`len(candidates) == 2`），从未触达第 247 行的单候选删除分支。
7. **同处附带发现（次生死锁边界）**：在第 296 行 `worker-proposal(continue) + separate-repair(repair)` 双提案场景下，若督导后续单独对 `separate-repair` 写入 `proposal.decided` 结清该修复提案，现行 `_terminal_proposals` 因未过滤 `decided`，`len(candidates)` 恒为 `2`，导致 `worker-proposal` 永远无法折抵，任务永久卡死在 `paused`。

#### 仓外动态复现摘要
在仓外临时目录构造：`dispatch.requested` → `dispatch.started` → 唯一 `proposal.raised(proposal_id="standalone-repair-1", kind="repair", drawing_id="DRW-0001", task_id="T01")` → `terminal.json(propose_pending)` → `dispatch.ended` → 仅对 `terminal:<64hex>` 执行 `adjudicate("approved")` → `cold_tick()`：
- 实测结果：`terminal_signal_history` 中 `proposal.raised` 被清空为 `[]`；`fold().state == "granted"`；`HandoverPolicy.scan_dangling` 仍报 `("pending_proposal", "standalone-repair-1")`；紧随其后的 `cold_tick()` 返回 `{"action": "dispatch", "dispatch_id": "D-0de250d6...", "target": "DRW-0001/T01"}`，`dispatch.requested` 总数增至 `2`，未裁决修复阻塞彻底消失。

---

### 2. F-02：含无时区历史事件账本在裁决端可批准、冷启动端触发 `TypeError`（判定：**真，且下游 `doctor.py` 存在第二爆点**）

#### 源码事实链
1. **裁决端放行路径**：
   - `src/codist/supervisor_resume.py:198-202`：`terminal_commit_time` 使用 `supervisor_judge._parse_iso_aware(row.get("at"))`，对无时区字符串（如 `"2000-01-01T12:00:00"`）返回 `None` 并跳过。
   - `src/codist/supervisor_authority.py:83, 264, 384`：`_ordered_events` 跳过无时区事件，而 `AdjudicationRecorder.plan` 第 384 行对 `terminal=True` 传入完整 `events`。
   - `src/codist/supervisor_authority.py:393`：`verify_journal_entry` 特意通过 `action != supervisor_resume.ACTION if (m := _parse_iso_aware(ev.get("at"))) is None else ...` 对 `terminal_resume` 豁免了无时区事件拦截。
   - `tests/test_supervisor_resume.py:474-496`：通过 `with patch.object(ledger_store, "validate_append_at"):` 写入 `at="2000-01-01T12:00:00"` 的 `note.recorded`，验证首次批准与 pending 恢复均成功，但用例在 `unchanged_old_round(1)` 结束，未调用 `cold_tick()`。
2. **冷启动第一爆点（评审报告点名处）**：
   - `src/codist/supervisor.py:385` `on_tick` 调用 `runtime.facts(at)`（`src/codist/supervisor.py:124`），后者调用 `src/codist/supervisor_adhoc.py:26` 的 `_events_up_to(raw, at)`（且 `supervisor_adhoc.py:396` `guard_tick`、`supervisor.py:200` `dry-run`、`supervisor.py:376` `_converge_guard` 均调用同一函数）。
   - `supervisor_adhoc.py:26` 直接执行 `datetime.fromisoformat(...) <= at`。无时区 `datetime(2000, 1, 1, 12, 0)` 与带时区 `at` 比较抛出 `TypeError: can't compare offset-naive and offset-aware datetimes`。
   - 因该调用位于 `WakeService.tick` 的 `try/except`（`supervisor_wake.py:106`）之外，且 `SupervisorCli._run`（`supervisor.py:392`）未捕获 `TypeError`，`supervisor run` 直接未捕获异常崩溃。
3. **冷启动第二爆点（本次动态追踪新发现的下游阻断）**：
   - 在仓外将 `supervisor_adhoc._events_up_to` 打补丁兼容无时区事件后，继续对第 481 行批准后的同一账本执行 `cold_tick()`：
   - `WakeService._tick` 折叠出 `GRANTED` 并调用 `WakeService._launch`（`supervisor_wake.py:184`）→ `worker.prepare`（`src/codist/worker.py:202, 256`）→ `doctor.preflight(root, "worker", now=stamp)`（`src/codist/doctor.py:278`）。
   - `src/codist/doctor.py:318`（`visible = [row for row in events if datetime.fromisoformat(row["at"]) <= moment ...]`）与 `src/codist/doctor.py:228`（`_future_check` 中 `datetime.fromisoformat(row["at"]) > deadline`）直接从磁盘重读账本并比较 naive/aware `datetime`，再次抛出 `TypeError`！
   - `doctor.py:320` 将 `TypeError` 捕获为 `ledger_error`，导致 `drawing-pin`、`future-event`、`write-set-margin` 三项预检全败，`WakeService.tick` 发出 `trigger="E_SUPERVISOR_WAKE_INVALID"` 的唤醒包并停机，`dispatch.requested` 仍为 `1`，**已批准终态依然无法恢复**。
   - 此外，若历史无时区事件本身是含 `cooled_priority` 的同任务 `dispatch.ended` 或走 `--dispatch-target` 显式重派，还会命中的第三处裸比较位于 `src/codist/worker.py:214, 251`（而 `worker.py` 位于 DRW-0059/T02 `must_not` 禁止修改列表）。
4. **旧门行为与真实账本核查**：
   - 账本追加门 `src/codist/ledger_codes.py:42-46` `validate_append_at`（由 `src/codist/ledger_store.py:249` 调用，并由 `tests/test_m10_repair.py:47-61` 与 `tests/test_m10_tolerance.py:134-140` 锁定）严格要求 `utcoffset() is not None`，无时区 `at` 一律拒写（`E_FIELD_OUT_OF_RANGE`）。
   - 扫描本仓真实 `ledger/` 全部 **1752 条已验证事件**：无时区事件数为 **0**。

---

### 3. F-03：恢复端硬编码默认 `run/inbox`，拒绝合法自定义 `inbox_dir` 暂停信封（判定：**真**）

#### 源码事实链
1. **对账域契约已支持自定义 `inbox_dir`**：`src/codist/supervisor_reconcile.py:52, 90-100, 220, 234, 238-239` 定义 `InflightMeta.inbox_dir`（经 `validate_rel_posix_dir` 校验），`supervisor_loop.py:325` `_find_envelope` 按 `inbox_rel_parts(meta)` 查找 `<inbox_dir>/<run_id>.done.json`，`SupervisorReconcile.plan`（`supervisor_reconcile.py:390`）将实际相对路径写入 `dispatch.ended.payload.excerpt.envelope_path`（如 `.codist/runs/<run_id>/inbox/<run_id>.done.json`）。
2. **恢复折叠断路点（`supervisor_resume.py:90-94`）**：`fold_terminal_disposition` 固定调用 `inbox = supervisor_reconcile.inbox_rel_parts(None)`（恒为 `("run", "inbox")`），第 92 行比较 `excerpt.get("envelope_path") != "run/inbox/<run_id>.done.json"` 成立后立即返回无 `proposal_id` 的 `TerminalDisposition(Disposition.PAUSED)`。
   - 导致 `cold_tick()` 产出的 `wake_packet.json` 缺少 `proposal_id`；
   - 导致后续持正确六维坐标提交 `adjudicate("approved")` 时，`terminal_decision_payload`（`supervisor_resume.py:292-294`）因 `disposition.proposal_id` 为 `None` 拒绝请求（`E_FIELD_OUT_OF_RANGE: /proposal_id: proposal_id does not match an undecided paused terminal`）。
3. **锁内信封复核断路点（`supervisor_resume.py:169-175`）**：`terminal_envelope_coordinates` 返回 `supervisor_reconcile.InflightMeta(request["dispatch_id"], run_id)`，丢弃了 `inbox_dir`；`src/codist/supervisor.py:93` `_verify_terminal_envelope` 调用 `supervisor_loop._find_envelope(root, meta.dispatch_id, meta)` 时只会去 `run/inbox` 查找，返回 `None`，触发 `TerminalDecisionError("terminal envelope is missing or its path or bytes changed")`。
4. **附加冷启动对账观察（`src/codist/supervisor_loop.py:338`）**：
   - 评审报告引用的 `tests/test_supervisor_loop.py:673`（`D-0002`）中，`dispatch.requested` 未设 `runner.run_id`（`o.run_id is None`），故保留了 `inflight/D-0002.json` 的 `inbox_dir`；但无 `runner.run_id` 的派工在 `supervisor_judge.py:407` 会被判 `refusal = "dispatch has no resident run id"`，原本就不属于可恢复的常驻派工。
   - 而当 `o.run_id is not None`（合法常驻派工）时，`supervisor_loop.py:338` 执行 `InflightMeta(did, validate_safe_token(o.run_id, ...), inflight.get(did, ...).pid)` **漏传了第 4 参数 `inbox_dir`**，导致 `_reconcile_startup` 自身在带 `run_id` 时也会丢失 `inflight/{did}.json` 中的自定义 `inbox_dir`（注：标准常驻入口 `supervisor_wake.py:384` 与 `worker.py:415` 恒使用默认 `run/inbox`，本仓真实账本 1752 条事件中非 `run/inbox/` 信封路径为 **0 条**）。
   - 对已经由 `SupervisorReconcile.plan` 生成合法自定义 `envelope_path` 的 `dispatch.ended` 事件，在仓外动态复现完全命中上述两处断路点（`wake_packet` 无 `proposal_id`、`adjudicate` 退 2 报 `E_FIELD_OUT_OF_RANGE`、`_verify_terminal_envelope` 报信封缺失）。

---

## 写集归属表

> 归属编码：`A` = 仅 T02 冻结五文件内（`supervisor_resume.py`、`supervisor_wake.py`、`supervisor_authority.py`、`supervisor.py`、`tests/test_supervisor_resume.py`）；`B` = 须改写集外生产模块；`C` = 需改图纸/契约；`D` = 不修及理由。

| 编号 | 真伪 | 归属 | 涉及文件与行号 | 判定说明 |
|---|---|---|---|---|
| **F-01** | 真 | **A** | `src/codist/supervisor_resume.py:236-250, 272-279`<br>`src/codist/supervisor_wake.py:132`<br>`tests/test_supervisor_resume.py` | 100% 落在 T02 原始声明三文件内（甚至不触碰 `supervisor.py` 与 `supervisor_authority.py`）。 |
| **F-02（方案 A：推荐主选）** | 真 | **A** | `src/codist/supervisor_resume.py:198-202`<br>`src/codist/supervisor_authority.py:393`<br>`src/codist/supervisor.py:124, 200, 248, 255, 376`<br>`tests/test_supervisor_resume.py:438-496` | 撤除前序轮次自造的无时区特例，向写门 `validate_append_at` 对齐，裁决端与冷启动端对无时区事件一致返回 `E_FIELD_OUT_OF_RANGE`（无裸 `TypeError`）。零新增 `undeclared` 文件，但需督导确认改判第 481/489 行人工 `patch` 无时区用例的预期。 |
| **F-02（方案 B：备选兼容）** | 真 | **B** | `src/codist/supervisor_adhoc.py:26`<br>`src/codist/doctor.py:228, 318`<br>`tests/test_supervisor_resume.py:481-496` | 保留第 438–496 行全部原断言并让批准后 `cold_tick()` 恢复派工成功；必须改 2 个写集外模块（均净增 0 行），会使累计 bundle 的 `undeclared` 增至 4 个文件（新增 2 条 P2），且 `worker.py:214, 251` 受 `must_not` 限制不能动。 |
| **F-03（恢复闭环）** | 真 | **A** | `src/codist/supervisor_resume.py:90-94, 169-175`<br>`tests/test_supervisor_resume.py` | 100% 落在 T02 原始声明文件内；解析并校验 `<valid_inbox_dir>/<run_id>.done.json`，同步填入 `InflightMeta.inbox_dir`，无需改 `supervisor.py`。 |
| **F-03（上游对账附记）** | 次生观察 | **D（记 backlog note）或 B** | `src/codist/supervisor_loop.py:338` | 属 M9 冷启动对账存量漏参（`o.run_id` 非空时覆盖丢弃 `prev.inbox_dir`），非 T02 引入且生产恒为默认 `run/inbox`；建议记 note 归后续清理，不在此轮扩 `undeclared` 写集（若选方案 B 已扩写集，可顺手 0 行补 `, prev.inbox_dir`）。 |

> **关于 C（改图纸 `repair_amend`）的硬约束核查**：`DRW-0059/T02` 已落账 `task.activated` 与 `dispatch.requested`，按 `src/codist/supervisor_authority.py:213-218, 346`（REQ-38 冻结规则），`T02` 属于 `frozen` 任务，原地通过 `repair_amend` 修改 `T02.declarations.writes` 会被直接拒绝（`E_SCOPE_FROZEN: /tasks/T02`）。因此不走原地改图。

---

## 最小修复设计

### 1. F-01 最小修复（写集 A）

1. **`src/codist/supervisor_resume.py`（`_terminal_proposals` & `terminal_signal_history` & `dispatch_wake_signal`）**：
   - 在 `_terminal_proposals(events, requested, ended)` 中：
     - 定位匹配的已授权启动事件 `started`（`type == "dispatch.started"`、`dispatch_id` 相同、`requested["seq"] < started["seq"] < ended["seq"]`）；
     - 收集已授权 `proposal.decided` 的 `decided` 集合，**跳过已单独裁决结清的 `proposal.raised`**（同时消除 `continue + repair` 双提案在 `repair` 结清后永久死锁的次生缺陷）；
     - 对区间内未决的相关 `proposal.raised`，仅当同时满足以下 **5 项关联条件**时才标为可随终态批准折抵（`linked = True`）：
       1) `started is not None and started["seq"] < row["seq"] < ended["seq"]`（排除启动前提案）；
       2) `_proposal_scope(row, target) is True`（作用域唯一无歧义）；
       3) `_authorized(row)`（`actor.role == "worker"`）；
       4) `(row["object"].get("kind"), row["object"].get("id")) == ("proposal", row["payload"].get("proposal_id"))`；
       5) **`row["payload"].get("kind") == "continue"`**（`kind` 为 `"repair"` 或 `"fix-only"` 的独立修复提案一律 `linked = False`，绝不随 `terminal_resume` 删除）。
   - 在 `fold_terminal_disposition` 中：仅当 `decision in APPROVALS` 时才对 `open_dispatch_signal` 应用 `terminal_signal_history` 折抵。
   - 在 `dispatch_wake_signal`（第 272–275 行）中：将 `if disposition.decision is None:` 收紧为 `if disposition.decision not in APPROVALS:`，并对 `decided` 集合补 `_authorized(row)` 校验——保证终态未决或已 `denied` 时唤醒包稳定返回终态 `proposal_id`，而终态获准后若仍有未决独立 `repair`/`fix-only` 提案，唤醒包精确返回该独立提案的 `proposal_id`。
2. **`src/codist/supervisor_wake.py:132`（等行替换，净增 0 行）**：
   - 将 `if disposition and disposition.proposal_id:` 改为 `if disposition and disposition.decision in supervisor_resume.APPROVALS:`，避免在终态未获准前提前从常驻信号视图中剥离提案。

### 2. F-03 最小修复（写集 A）

1. **`src/codist/supervisor_resume.py` 新增纯域解析函数 `_envelope_inbox_dir(envelope_path: object, run_id: str) -> str | None`**：
   - 要求 `isinstance(envelope_path, str)` 且不以 `"~"` 开头（对齐 `supervisor_authority._is_safe_rel_posix` 与 `supervisor_reconcile.validate_rel_posix_dir` 的交集）；
   - `inbox_dir, sep, filename = envelope_path.rpartition("/")`，要求 `sep == "/"` 且 `filename == f"{run_id}.done.json"`；
   - 调用 `supervisor_reconcile.validate_rel_posix_dir(inbox_dir, "/envelope_path")` 校验相对 POSIX 目录，失败返回 `None`，成功返回 `inbox_dir`。
2. **`fold_terminal_disposition`（原第 90–94 行）**：
   - 用 `_envelope_inbox_dir(excerpt.get("envelope_path"), run_id) is None` 替代硬编码的 `inbox_rel_parts(None)` 比较（净减 2 行），支持任意合法相对 `inbox_dir` 同时继续拒绝错配 `run_id`、目录穿越与绝对路径。
3. **`terminal_envelope_coordinates`（原第 169–175 行）**：
   - 从 `ended["payload"]["excerpt"].get("envelope_path")` 提取 `inbox_dir = _envelope_inbox_dir(..., run_id)`（为 `None` 时抛 `TerminalDecisionError`），构造 `supervisor_reconcile.InflightMeta(request["dispatch_id"], run_id, inbox_dir=None if inbox_dir == "run/inbox" else inbox_dir)`。默认目录保持 `inbox_dir=None` 兼容既有单测；自定义目录自动透传至 `supervisor.py:93` 的 `supervisor_loop._find_envelope` 完成字节与 `file_id` 锁内复核。

### 3. F-02 最小修复（方案 A vs 方案 B 对比）

| 维度 | 方案 A（推荐：五文件内统一 fail-closed） | 方案 B（备选：跨模块容忍无时区历史事件） |
|---|---|---|
| 核心语义 | 与账本写门 `validate_append_at` 对齐：已验证账本事件 `at` 必须带时区；裁决端与常驻/dry-run 入口遇无时区事件一致报 `E_FIELD_OUT_OF_RANGE`（退出码 2，无裸 `TypeError`） | 保持裁决端放行无时区历史无关事件，令常驻 `_events_up_to` 与预检 `doctor.preflight` 将无时区 ISO 时间视为历史已发生事件保留 |
| 修改文件 | 仅冻结五文件内：`supervisor_resume.py:198-202`、`supervisor_authority.py:393`、`supervisor.py:124,200,248,255,376`、`tests/test_supervisor_resume.py` | 越出 T02：须改 `supervisor_adhoc.py:26`（400→400 行）+ `doctor.py:228, 318`（1380→1380 行）+ `tests/test_supervisor_resume.py` |
| `undeclared` 影响 | 保持现有 2 个文件（F-04/F-05 不增） | 增至 4 个生产文件（新增 2 条 `BREAK_UNDECLARED_FILE` P2） |
| 残余边界 | 无（真实账本 1752 条事件 0 无时区，全入口同一契约） | 若无时区事件为冷却 `dispatch.ended` 或走 `--dispatch-target`，仍会撞上 T02 `must_not` 禁改的 `worker.py:214, 251` |
| 评审风险与前置条件 | 需督导书面确认撤回 `cumulative-r2` 第 481/489 行人工 `patch` 写门的无时区放行假设（改为测一致拒绝 + 带时区时钟滞后正例）；下次跑累计 `mode=baseline` 自洽 | 保留第 438–496 行全部原断言并在第 481/489 行后直接追加 `cold_tick() == "dispatch"`，完全顺着本次 F-02 复现描述走 |

- **方案 A 精确改点（0 行净增于 400 行文件）**：
  - `supervisor_resume.py:198-202`：`terminal_commit_time` 若遇 `_parse_iso_aware(row.get("at")) is None` 抛出 `TerminalDecisionError("ledger event timestamp must include timezone")`。
  - `supervisor_authority.py:393`：移除 `action != supervisor_resume.ACTION` 特例，恢复全动作统一的 `_parse_iso_aware(ev.get("at")) is None or m <= rec_at` 校验。
  - `supervisor.py:124, 200, 376`：调用 `_events_up_to` 时将 `TypeError`/`ValueError` 转为 `supervisor_loop.SupervisorLoopError("E_FIELD_OUT_OF_RANGE", "/ledger/at", "timestamp must include timezone")`；第 248、255 行将 `terminal_commit_time` 抛出的 `TerminalDecisionError` 转为 `AuthorityError(FIELD_RANGE, "/events", str(exc))`。
- **方案 B 精确改点（0 行净增于 400/1380 行文件）**：
  - `supervisor_adhoc.py:26`：`((d := datetime.fromisoformat(r[:-1] + "+00:00" if r.endswith("Z") else r)).tzinfo is None or d.utcoffset() is None or d <= at)`（保留无时区历史事件，故历史无时区 `denied` 仍阻断、无关 `note` 不崩）。
  - `doctor.py:228`：`late = [f"seq={row['seq']} at={row['at']}" for row in events if (d := datetime.fromisoformat(row["at"])).utcoffset() is not None and d > deadline]`。
  - `doctor.py:318`：`visible = [row for row in events if ((d := datetime.fromisoformat(row["at"])).utcoffset() is None or d <= moment) and next_tool._role_allowed(row)]`。

---

## 测试矩阵与行数

### 1. 行数预算核对表（仓外原型实测）

| 文件 | 当前行数 | 硬顶 / 棘轮上限 | 方案 A 修改后行数 | 方案 B 修改后行数 | 是否达标 |
|---|---:|---:|---:|---:|---|
| `src/codist/supervisor_resume.py` | 317 | 400（余 83） | **~345**（+28） | **~341**（+24） | 达标（余 >50 行） |
| `src/codist/supervisor_wake.py` | 400 | 400（净增 ≤0） | **400**（+0） | **400**（+0） | 达标 |
| `src/codist/supervisor.py` | 400 | 400（余 0） | **400**（+0） | **400**（不变） | 达标 |
| `src/codist/supervisor_authority.py` | 400 | 400（余 0） | **400**（+0） | **400**（不变） | 达标 |
| `src/codist/supervisor_adhoc.py` | 400 | 400（余 0） | 400（不变） | **400**（+0） | 达标 |
| `src/codist/doctor.py` | 1380 | 1380（棘轮余 0） | 1380（不变） | **1380**（+0） | 达标 |
| `tests/test_supervisor_resume.py` | 541 | 不受 `arch` 治理 | ~640 | ~635 | 达标 |

### 2. 新增与更新回归测试矩阵（均落 `tests/test_supervisor_resume.py`）

| 对应项 | 测试用例设计 | 核心正/反断言 | 独立红灯反证（回退哪处必红） |
|---|---|---|---|
| **F-01 / c1** | 区间 `(started.seq, ended.seq)` 内**唯一**提案为 `kind="repair"`（含 `drawing_id+task_id` 与全限定 `task_id=TARGET` 两种形态）及 `kind="fix-only"`，无 `worker-proposal(continue)`；批准六维终态键后跑 `fold()` 与 `cold_tick()` | `fold().state == "paused"`；`cold_tick()["trigger"] == "propose_pending"`；`wake_packet["proposal_id"]` 等于该独立提案 ID；`dispatch.requested` 总数保持 `1`；随后对该独立提案追加 `proposal.decided` 后再跑 `cold_tick()` 返回 `"dispatch"`（总数变 `2`） | 回退 `kind == "continue"` 关联检查，首次 `cold_tick()` 会直接误派第 2 轮而变红 |
| **F-01 / c2** | `requested.seq < row.seq < started.seq`（启动前）存在唯一 `kind="continue"` 提案；批准终态后跑 `fold()` 与 `cold_tick()` | 未绑定本次启动运行区间，保持 `paused`，不隐式折抵 | 将窗口放宽回 `requested.seq` 则变红 |
| **F-01 / c3** | 区间内同时含 `worker-proposal(continue)` 与 `separate-repair(repair)`；先批准终态断言 `paused`，再单独裁决 `separate-repair` 后跑 `cold_tick()` | 单独结清 `separate-repair` 后剩余唯一未决终态 `continue` 提案可正常折抵，`fold().state == "granted"` 且 `cold_tick()["action"] == "dispatch"` | 若 `_terminal_proposals` 未排除已 `decided` 提案，结清后仍卡死 `paused` 而变红 |
| **F-03 / c1** | 由 `SupervisorReconcile.plan` 结合 `InflightMeta(..., inbox_dir=".codist/runs/<run_id>/inbox")` 产出的暂停 `ended` 事件：冷启动唤醒 → 批准重放 → 冷启动恢复派工 | 首轮 `cold_tick()` 产出 `wake_packet["proposal_id"] == terminal_proposal_id(...)`；两次 `adjudicate("approved")` 幂等且成功；次轮 `cold_tick()["action"] == "dispatch"`，旧 `ended` 字节不变 | 回退 `supervisor_resume.py:90-94` 或 `:175` 任一处均报 `proposal_id` 缺失或 `/evidence` 错误变红 |
| **F-03 / c2** | 自定义 `inbox_dir` 信封在读证据后、取账本锁前被替换（`file_id` 改变）或删除，以及 `envelope_path` 含 `..` / `~` / 错配 `run_id` | 裁决拒绝 `E_FIELD_OUT_OF_RANGE`（`/evidence`），零 `proposal.decided` 落账；非法路径折叠返回无标识 `paused` | 跳过 `_verify_terminal_envelope` 目录透传或放宽 `_envelope_inbox_dir` 校验即变红 |
| **F-02（按选定方案）** | **若选方案 A**：含无时区 `at` 账本在首次/pending 裁决与 `supervisor run` / `dry-run` 均返回 `E_FIELD_OUT_OF_RANGE`（退出码 2，无未捕获 `TypeError`）；另用带时区超前事件（`+02:00` / `+08:00`）验证时钟滞后前缀全覆盖并完成 `cold_tick()` 恢复派工。<br>**若选方案 B**：在第 481、489 行无时区 `note` 批准用例末尾直接追加 `wake_path.unlink()` + `self.assertEqual(self.cold_tick()["action"], "dispatch")`；在第 447 行无时区 `denied` 用例末尾追加 `self.assertEqual(self.cold_tick()["trigger"], "propose_pending")`。 | 裁决端与常驻冷启动端在完整恢复闭环上时间投影一致，零 `TypeError` | 仅改一端（如只改 `_events_up_to` 不改 `doctor.py`，或只改 `supervisor_resume.py`）必在 `cold_tick()` 变红 |

必跑门禁集：`C-04`、`C-05`、`C-06`、`tests.test_supervisor_resume`、`tests.test_supervisor_authority`、`tests.test_supervisor_wake`、`python -X utf8 -m codist.arch check arch/ARCH-0001.md`、`python -X utf8 -m codist.drawing check drawings/DRW-0059.md`（方案 B 另加 `tests.test_supervisor_adhoc`、`tests.test_m10_preflight`）。

---

## 累计评审影响

1. **现行累计包立即失效**：当前累计清单 `dispatch/DRW-0059/T02/code-bundle.json`（`0e664055…`）与 `dispatch/DRW-0059/T02/task.diff`（`10eeebe0…`）通过文件级 SHA-256 与字节长度精确绑定五文件（`supervisor_bundle.py:151-156` `_verify_cumulative`）。任何一字节修复落盘后，旧累计包与旧宿主发布签名（`_state_name("pub", task, digest)`）立即报 `E_BUNDLE_STALE` 作废。
2. **为什么绝不能只做轮内 delta 自审后直接受理**：
   - T02 的前序改动目前全部处于未提交工作区（相对于 Git HEAD `e1119a0f177d05a855ef3e4fa209559b1bd63835`）。
   - 普通修复派工轮启动时，`supervisor_bundle.capture_baseline`（`supervisor_bundle.py:108`）以**本轮启动前工作区**为基线；因此修复 worker 在轮内触发自审时，`_extract_snapshot`（`supervisor_bundle.py:135-144`）仅能捕获**本轮相对上一轮工作区的局部改动文件**，无法覆盖未在本轮改动的其余累计文件（例如若选方案 A 但未动某文件，或若选方案 B 未动 `supervisor.py` / `supervisor_authority.py`），产出的 bundle 不代表 DRW-0059/T02 完整交付物。
   - 同时，上一份覆盖完整五文件的正式报告 `reviews/D-b5931b9e0fe749508c53d87b0476b742.json` 结论为 `fail`，不能作为放行依据；而 `WakeService._advance`（`supervisor_wake.py:281-296, 311-324`）及 `AuthorityPolicy._eval_accept_review`（`supervisor_authority.py:309, 316-323`）强制要求绑定最新返回 `dispatch_id` 的正式 `codist/review@2` 报告 `P0/P1 == 0`、结论为 `pass` 或 `pass-with-notes`、且 `artifact.sha256` 与 `receipt.json` 及磁盘 `code-bundle.json` 三方一致。
3. **标准累计复审与收口路径**：
   - **第 1 步（修复施工轮）**：派发修复 worker 完成 F-01/F-02/F-03 代码与单测修复（轮内自审可先验局部改动无新问题，若因基线差异需停轮交宿主重签累计包则按规停轮或完成后由宿主重签）。
   - **第 2 步（宿主重建并阶段化签署新累计包）**：在无在途派工且 `DRW-0059/T02` 处于 `active` 时，由宿主相对于 Git HEAD `e1119a0f…` 重新生成完整五文件（方案 A）或七文件（方案 B）的 `dispatch/DRW-0059/T02/task.diff` 与 `dispatch/DRW-0059/T02/code-bundle.json`，写入宿主发布记录并执行 `supervisor_bundle.stage_cumulative_bundle`（`supervisor_bundle.py:159-165`）。
   - **第 3 步（证据收尾轮正式 `@2` baseline 复审与受理）**：派发不改字节的收尾轮（宿主自动完成 `authorize_cumulative_bundle`，`supervisor_bundle.py:167-174, 261-266`），由收尾 worker 跑齐 `C-04/C-05/C-06` 门禁证据并提交 `round=1` 评审请求，产出绑定该收尾 `dispatch_id` 与新累计 `bundle_sha256` 的正式 `mode=baseline` `@2` 报告；报告 `P0/P1=0`（未声明接线文件 F-04/F-05 等 P2 列入 `receipt.review.handoff`）并以 `ready_to_accept` 正常退出后，由督导沿 `completed → reviewing → accepted` 推进受理（P2 自动落入 30 天到期 `review_debt`）。

---

## go/no-go 与下一步

- **总体判定：Conditional GO**（不触及 PRD、架构层/ADR、缩减范围或豁免 P2 等操作员专属四禁区，**无需操作员签字阻塞**；仅需督导在派工书 `task_guidance.md` 中对 F-02 拍板选定路线 A 或路线 B 即可立即派工）。
- **督导拍板建议（推荐选方案 A，备选方案 B）**：
  - **推荐主选（F-01[A] + F-03[A] + F-02[方案 A]）**：全部改动严格收敛在现有冻结五文件内（不新增 `supervisor_adhoc.py` 与 `doctor.py` 两个未声明文件、不留 `worker.py` 残余时间边界），彻底消除违反 R17 与 `validate_append_at` 的伪无时区双轨；仅需在 `task_guidance.md` 中明确写出：“本仓账本写门强制带时区时间戳且历史无时区事件为 0；F-02 按统一带时区契约收敛，裁决端与常驻入口对无时区事件一致拒绝 `E_FIELD_OUT_OF_RANGE`，原无时区放行用例迁移为一致拒绝用例 + 带时区时钟滞后恢复正例”。
  - **保守备选（F-01[A] + F-03[A] + F-02[方案 B]）**：若督导希望零改动保留 `cumulative-r2` 第 438–496 行所有旧断言字面不变，则授权 worker 同时等行修改 `src/codist/supervisor_adhoc.py:26` 与 `src/codist/doctor.py:228, 318`（均净增 0 行），并接受累计报告新增 2 条 `BREAK_UNDECLARED_FILE` P2 随 F-04/F-05 一并交 `review.handoff` 落 L4 台账。
- **推荐执行顺序**：
  1. 督导选定 F-02 路线（推荐方案 A），更新 `dispatch/DRW-0059/T02/task_guidance.md`；
  2. 对当前暂停终态（若需）执行合法恢复或派发新一轮 T02 代码修复 worker，一次性落地 F-01 + F-03 + F-02 代码与回归矩阵，核对全文件行数（`supervisor_resume.py ≤ 350`、其余 400/1380 行文件净增 `0`）；
  3. 宿主基于新五文件（或七文件）工作区相对于 HEAD `e1119a0f…` 重建累计 `task.diff` 与 `code-bundle.json` 并完成 `stage_cumulative_bundle`；
  4. 启动正式证据收尾轮，取得绑定新累计包的正式 `@2`（`P0=0, P1=0`）报告与 `worker-receipt@1`，按单 tick 顺序走完 `completed → reviewing → accepted` 并提交 Git。
