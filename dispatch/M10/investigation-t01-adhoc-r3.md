I have completed the read-only preflight check (`codist.next`) and reviewed the worker role rules, `blocked.md`, `supervisor_adhoc.py`, and the `R2-*` probe scripts and outputs. Next, I will inspect `ledger_store.py`, `ledger_time_view.py`, `dispatch.py`, and the T01 dispatch/adjudication records to trace the exact lock-held time-view and write-transaction contracts.
I have analyzed `ledger_time_view.py`, `ledger_store.py`, and the T01 adjudication/dispatch documents, confirming how `_WriteState.stamp`, `gate_time`, `gate_view`, and `legacy_stamp` operate under the ledger lock. Next, I will examine `dispatch.py` (`request`/`end`), `task_guidance.md`, PRD `REQ-210`/`AC-236`, `drawings/DRW-0064.md`, and the legacy adhoc contract tests.
I have verified the PRD (`REQ-210` / `AC-236`), drawing `DRW-0064` rev3 write declarations, `arch check` line limits (`supervisor_adhoc.py` is at 400/400 lines), and the `r10`–`r21` adhoc contracts and compatibility suites. Next, I will inspect all production write entrypoints listed in the investigation matrix (`supervisor_wake`, `supervisor_loop`, `supervisor`, `supervisor_preview`, `dispatch`, `closure`, `drawing`, and the remaining `_LEDGER_WRITE_SITES` callers) to verify drivability and identify any remaining gaps or blockers across the four timing columns.
I have completed the line-by-line audit of all 23 matrix entrypoints across the 8 module families, cross-checked `_LEDGER_WRITE_SITES` / `_LEDGER_TIME_SITES`, and verified line-count ceilings and compatibility invariants. I will now mark all investigation steps complete and present the structured read-only investigation report.
# DRW-0064/T01 adhoc 时间契约与矩阵补齐：独立只读调查报告

> 角色声明：独立只读调查 worker。本轮仅读取当前工作树与既有 `run/` 证据（前置执行只读 `codist.next` 退出 0），未修改任何代码、测试、账本、注册表、图纸或报告，未执行写命令、全量 `unittest discover`、宿主评审或 Git 操作。

---

## 1. 结论

1. **问题 1（生效后写类 adhoc 最小生产修复）【已证实（实测证据 + 源码静态走读）】**：
   - 根因有两处：[supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L210) `_finalize_write_dispatch._finish` 在持锁事务内未调 `store.gate_view(...)`，直接用锁外传入的 `at` 切 `visible_prefix(evs, at)`，随后 [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L216-L220) `store.append("capability.denied", ...)` 与 `dispatch.end(...)` 在生效后经 `store.legacy_stamp(...) -> None` 走锁内 `store._effective_stamp` 盖章，造成门时（`10:02`）与落账 `ended.at`（`10:04`）分裂；同时 [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L275) 与 [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L329) 在锁外无条件调用 `self._now(...)`，产生锁外读钟。
   - **最小定点改法**：保持 `supervisor_adhoc.py` 400/400 行零净增（CRLF 行尾不变），不改仓外 `finalize.json` / `baseline.json` 崩溃恢复协议与 `_fin_result_sha` 绑定；在 `_finish` 内改由 `store.gate_view(lambda: end_dt_val if at is None else at)` 一次取得 `(gate_dt, after_up, after)`，生效后 `_start_tx` 返回 `mono = self.ledger.monotonic_writes()`，当 `mono` 为真时 `fin_doc["end_dt"]` 直接取已落账下界 `start_dt.isoformat()`（锁外零读钟），只读收尾将 `end_dt` 计算移入 `_with_ledger_lock` 的 `gate_time` 闭包，`_authorize` / `_deny` 改传惰性回调 `lambda: self._now(now)`。
2. **问题 2（生效前兼容口径）【已证实（实测证据 + 源码静态走读）】**：
   - [adjudication-r12.md](file:///F:/codist/dispatch/DRW-0064/T01/adjudication-r12.md#L15) F-05 与 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L564-L608) 明确锁定生效前只读 adhoc 的三时点契约：`requested.at`（探测前锁外采样 $t_{\text{req}}$）、`started.at`（探测后 `_start_tx` 锁内门时 $t_{\text{start}}$，排除探测耗时且拒绝 $t_{\text{start}} < t_{\text{req}}$）、`ended.at`（worker 完成后收尾锁内门时 $t_{\text{end}} \ge t_{\text{start}}$）。
   - 矩阵不得断言生效前 `requested.at == started.at`；应按**事件所属阶段门时**逐事件绑定断言（`requested -> req_gate`、`started -> start_gate`、`ended -> end_gate`），并叠加“屏障后权限/排空事实不可提前解阻”与“探测回拨零追加拒绝”双反例。
3. **问题 3（生效后 request/start 口径）【已证实（源码静态走读）】**：
   - 正常新建轮次（`pending is None`）在生效后，`requested` 与 `started` 在同一次 `_with_ledger_lock(self.ledger, _start_tx)` 持锁事务内追加（[supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L315-L318)）；由 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L7170) AC-236/c1、[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L145-L180) `_WriteState.stamp` 缓存以及 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L643)，**账本上的 `requested.at` 与 `started.at` 必须且已经同值**（均等于 `start_dt`）。唯一例外是 r17 F-04 崩溃恢复续跑（`pending is not None`，[supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L300-L309)、[test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L2650-L2702)），其 `requested` 属前一次崩溃前事务（$t_1$），续跑事务仅追加 `started`（$t_2 \ge t_1$）。但生效后 `dispatch()` 在 [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L275-L280) 仍多做了一次锁外 `self._now(now)`，按本文 §3 消除后即可满足锁内单次读钟且保留显式 `now` 夹具语义。
4. **问题 4（完整矩阵缺口与可驱动性评估）【已证实（源码静态走读）】**：
   - 当前 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L3547-L3602) 的 `test_write_paths_share_gate_view_invariants` 仅裸测 `Ledger.gate_view`，`test_hidden_facts_never_unblock` 仅裸测纯函数 `classify_suffix`；[investigation-t01-repair-recurrence.md](file:///F:/codist/dispatch/M10/investigation-t01-repair-recurrence.md#L450) 点名的 **8 族 23 个真实生产写入口 × 4 列 = 92 格**尚未建成表驱动真实入口矩阵。
   - **若严格限制“除 `supervisor_adhoc.py` 外不改任何其他生产文件”**，23 行中有 **19 行可全部真实驱动通过**，另有 **4 个精确单元格存在真实生产阻塞**（不能用合成占位行掩盖）：
     - **B-1**：`supervisor.enforce_convergence_gate`（[supervisor.py](file:///F:/codist/src/codist/supervisor.py#L266-L275)）在**生效前历史屏障下的同截止点重入（第 3 列）**未对物理后缀已有的隐藏 `task.blocked` 做 `classify_suffix` 去重，会重复追加第二条 `task.blocked` 并在写唤醒包时抛冲突异常。
     - **B-2a**：`drawing.close_drawing`（[drawing.py](file:///F:/codist/src/codist/drawing.py#L1206-L1272)）在**生效前 `at=None` 且默认 `basis="accepted_task"`（第 2 列）**下，`:1248` 写成了 `close_at = at`（`None`）而非 `gate_at`，导致 `ledger.append`（[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L264)）在锁内二次读钟且可能使 `gate_at != closed.at`（仅显式传 `at` 或 `basis="historical_pre_ledger"` 时为单次）。
     - **B-2b**：`drawing.record_evidence_waiver`（[drawing.py](file:///F:/codist/src/codist/drawing.py#L1147-L1158)、[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L91)）在**生效前（第 2 列）**锁内 `_approve_waiver` 会额外调 `utc_now_ms()` 二次读钟，且在**同截止点重入（第 3 列）**完全无 `evidence.waived` 幂等查重，重入会重跑门禁并重复追加第二条 `evidence.waived`。
     - **B-3（口径边界）**：`supervisor_wake` 派工启动行若按 `_LEDGER_WRITE_SITES` 登记入口测 `start_dispatch`（同 `PreparedRun`）或常驻内存 `WakeService.tick`（`self.active` 在途），四列全通；但若测**冷重启后 `WakeService.tick`（`self.active is None`）遇隐藏在屏障后的 `requested/started`**（即前次调查待验证项 R-08，[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L164)、[worker.py](file:///F:/codist/src/codist/worker.py#L309)），会发出第二条并发 `dispatch.requested`。
5. **问题 5（GO / NO-GO）【已证实】**：
   - 对“仅授权改 `supervisor_adhoc.py` 一处生产文件就要求 23 行 × 4 列真实入口矩阵全绿”判 **NO-GO**（会被 B-1 / B-2a / B-2b 真实卡住，再次触发 `propose_pending`）。
   - 对“在 `DRW-0064` T01 已声明的 53 条 `declarations.writes` 内，一次性定点授权 `supervisor_adhoc.py` + 上述 3 处 1–3 行级最小闭合修补（`supervisor.py`、`drawing.py`、`ledger_store.py`，可选含 R-08 `supervisor_wake.py`）并补齐 23×4 真实矩阵”判 **有条件 GO（无需升图、不改 PRD/ARCH/图纸、不破 400/423 行上限）**。

---

## 2. 证据

| 编号 | 类别 | 位置 | 事实摘要 |
|---|---|---|---|
| E-01 | 已证实（实测证据） | [R2-adhoc-write-end.py](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-write-end.py#L28-L60)、[R2-adhoc-write-end.out](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-write-end.out#L1-L25) | 生效后（`DRW-0064` 激活于 `10:02`）写类 adhoc 执行期间 `clock_source` 推进至 `10:04`；`_finish` 可见前缀截止于 `10:02`，而 `dispatch.ended.at` 盖章 `10:04`，断言失败退出 1。 |
| E-02 | 已证实（实测证据） | [R2-adhoc-matrix.py](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-matrix.py#L96-L109)、[R2-adhoc-matrix.out](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-matrix.out#L1-L36) | 只读 adhoc 四格探针中：`same cutoff reentry` 与 `concurrent head advance` 通过；`rollback` 因 `['authorization', 'worker complete']` 两次锁外读 `now_fn` 失败；`legacy historical barrier` 因 `requested.at=18:00+08` 与启动门时 `18:01+08` 不同而命中过严断言失败。 |
| E-03 | 已证实（实测证据） | [R2-legacy-contract.out](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/R2-legacy-contract.out#L1-L5)、[test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L564-L608) | `test_legacy_adhoc_start_excludes_probe_and_rejects_probe_rollback` 实测退出 0，锁定生效前 `[moment(1), moment(2), moment(3)]` 分离、`round_budget=60s` 及探测回拨 `/clock` 零追加拒绝。 |
| E-04 | 已证实（源码静态走读） | [DRW-0064.md](file:///F:/codist/drawings/DRW-0064.md#L372-L426) | `src/codist/supervisor_adhoc.py`（`:399`）、`supervisor.py`（`:395`）、`supervisor_wake.py`（`:396`）、`drawing.py`（`:387`）、`ledger_store.py`（`:374`）、`tests/test_ledger_time_view.py`（`:418`）均已在 T01 的 53 条 `declarations.writes` 内，无需升图。 |
| E-05 | 已证实（实测证据 + 源码静态走读） | [arch-check.out](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/arch-check.out#L1-L4)、[ratchet.json](file:///F:/codist/arch/ratchet.json) | `arch.line_limit=400`；当前 `supervisor_adhoc.py` 400 行（CRLF，最长函数 `dispatch` 62 行）、`supervisor.py` 400 行、`supervisor_wake.py` 400 行、`ledger_store.py` 417/423 行、`drawing.py` 1674/1676 行（棘轮上限 1676）。 |
| E-06 | 已证实（源码静态走读） | [test_supervisor_adhoc.py](file:///F:/codist/tests/test_supervisor_adhoc.py#L1442-L1473)、[test_supervisor_adhoc.py](file:///F:/codist/tests/test_supervisor_adhoc.py#L1633-L1729)、[d3-compat-check.json](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/d3-compat-check.json#L10-L17) | 既有测试强约束仓外 `finalize.json` 的 `_fin_result_sha(..., end_dt_iso, ...)` 防篡改、F-13 `LedgerBusy` 延迟收尾不重跑 worker、`_race_sync_first` 并发 `sync_drain` 幂等重放，以及 D-3 `compat-adhoc` 精确维持 2 项既有迁移失败。 |

---

## 3. adhoc 最小改法（对应问题 1 与问题 3）

### 3.1 根因定位【已证实（源码静态走读）】

1. **写类收尾双时点分裂**：
   - [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L329) 在账本锁外计算 `end_dt = start_dt if now is not None else completion_at(start_dt, self._now()).astimezone(start_dt.tzinfo)`，写入仓外 `fin_doc["end_dt"]` 并作为 `at=end_dt` 传给 `_finalize_write_dispatch`（`:332`）。
   - [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L210) `_finish()` 虽已在 `_with_ledger_lock(store, _finish)` 持锁内，却调用 `ledger_time_view.visible_prefix(evs, at)`，未使用锁内 `store.gate_view(...)`。
   - [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L216-L220) 追加 `capability.denied` 与 `dispatch.ended` 时传 `store.legacy_stamp(...)`；生效后返回 `None`，由 `Ledger.append`（[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L261-L262)）读取锁内 `_effective_stamp` 盖章，导致可见前缀门时与落账 `at` 不一致。
2. **锁外多余读钟**：
   - [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L275) `auth_dt = self._now(now)` 在锁外无条件读钟，但 `LeaseStore.verify`（[supervisor_lease.py](file:///F:/codist/src/codist/supervisor_lease.py#L388-L400)）根本不用时钟，且 `record_capability_denied`（[supervisor_lease.py](file:///F:/codist/src/codist/supervisor_lease.py#L242-L253)）原生支持 `now: Callable[[], datetime]` 并在锁内按 `monotonic_writes()` 惰性求值。
   - [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L329-L330) 在生效后写类收尾及生效前/后只读收尾均在锁外调用 `self._now()`；而默认构造 `AdhocDispatcher(root, now_fn=...)`（[supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L238)）将同一 `now_fn` 注入 `Ledger(clock_source=self._now_fn)`，导致锁外读钟被计入。

### 3.2 最小定点改法（零净增行，不改崩溃一致性协议）【已证实（源码静态走读）】

只改 [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py) 四处（维持 400 行、CRLF、函数签名与异常码不变）：

1. **`_finalize_write_dispatch`（`:208-225`）——同锁同 `gate_view` 有效时间**：
   - 保留 `:201-207` 对 `base_doc`、`fin_doc`、`_fin_result_sha(did, b_sha, end_dt_iso, rw, fcls)` 的完整性硬校验（拒绝时未进锁、零读钟、零追加，F-07 `"tampered-end-dt"` 原样保持）。
   - 保留 `:208` 锁外早退：`if at is not None and ledger_time_view.is_before(at, end_dt_val): return _read_state(root, lease_store), None, [], None, ""`。
   - 将 `:210-212` 改为在持锁 `_finish()` 内调用 `store.gate_view`：
     ```python
     try: gate_dt, after_up, after = (store.gate_view(lambda: end_dt_val if fin_doc is not None else (end_dt_val if at is None else at)) if (root / "ledger").exists() and not ledger_store.empty_skeleton(root) else (end_dt_val if at is None else at, [], []))
     except ledger_store.LedgerError: gate_dt, after_up, after = (end_dt_val if at is None else at), None, None
     if (fin_doc is not None and ledger_time_view.is_before(gate_dt, end_dt_val)) or (after is not None and ((_find_ev(after, dispatch.ENDED, did) is not None and _find_ev(after_up, dispatch.ENDED, did) is None) or (_find_ev(after, "dispatch.reconciled", did) is not None and _find_ev(after_up, "dispatch.reconciled", did) is None) or (fin_doc is None and _find_ev(after_up, dispatch.ENDED, did) is None and _find_ev(after_up, "dispatch.reconciled", did) is None))): return None, [], None, None, gate_dt
     ```
   - 效果核验：
     - **生效后（`store.monotonic_writes() == True`）**：`store.gate_view(...)` 在锁内调 `store.write_time()` **恰读一次钟**并缓存 `store._write.stamp`；`after_up` 用该 `gate_dt` 切连续可见前缀；若存在越界改动，`:216` 追加 `capability.denied` 与 `:220` `dispatch.end` 均传 `store.legacy_stamp(...) -> None`，直接复用同一 `store._write.stamp`（零二次读钟，`seen_cutoffs == [stamped]`）。
     - **生效前（`store.monotonic_writes() == False`）**：有 `fin_doc` 时门时与 `dispatch.end` 盖章同为 `end_dt_val`（锁内零额外读钟）；无 `fin_doc`（冷启信封/`reconciled` 崩溃恢复）时门时为调用方观测时刻 `at`，`:216` 留痕仍用 `term_t["at"]`。
     - **重入 / 延迟收尾**：F-13 `LedgerBusy` 时 `fin_doc` 仍在锁前落仓外盘，后续 `sync_drain` 重入时若 `at < end_dt_val` 或锁内 `gate_dt < end_dt_val` 则零追加保持 `running`；已存在可见审计 `dispatch.ended` 时 `:213` `_is_audited_ended` 直接返回已有事件，不重扫快照、零追加；`_race_sync_first`（[test_supervisor_adhoc.py](file:///F:/codist/tests/test_supervisor_adhoc.py#L1636-L1647)）保持 `at=end_dt` 兼容。
     - `:222` 状态镜像时间戳 `stamp` 在 `at is None` 或生效后取 `gate_dt.isoformat()`。

2. **`_deny` / `_authorize` 与 `dispatch` 入口（`:241-244, :275-280`）——消除授权阶段锁外读钟**：
   - `_deny` 与 `_authorize` 的 `at` 支持 `datetime | Callable[[], datetime]`，直接透传给 `supervisor_lease.record_capability_denied(..., now=at)`。
   - `:275` 改为 `auth_dt = lambda: self._now(now); self._authorize(caller, "adhoc.run", auth_dt)`（正常授权通过时零次调用 `_now_fn`；拒绝时由 `append_planned` 在锁内按生效前/后规则处理）。
   - `:280` 写类分支向 `_claim_write_slot` 直接传 `now`（由 `_claim_write_slot` `:250` 在 `self.ledger.locked()` 内经 `gate_time` 求值）；只读分支仅在 `now is not None` 或地基尚未激活（`ledger_time_view.foundation_activated_seq(_all_events(self.root, self.ledger)) is None`）时在探测前采样 `req_dt = self._now(now)`，生效后置 `req_dt = None` 并在 `_start_tx` 锁内令 `req_dt = start_dt`。

3. **`_start_tx` 与收尾分支（`:285-332`）——消除收尾阶段锁外读钟**：
   - `_start_tx` 返回五元组 `(..., start_dt, self.ledger.monotonic_writes())`（记为 `mono`）。
   - 只读收尾（`:330`）：在 `_with_ledger_lock(self.ledger, ...)` 内先取 `end_dt = self.ledger.gate_time(lambda: start_dt if now is not None else ledger_time_view.completion_at(start_dt, self._now()).astimezone(start_dt.tzinfo))`，再调 `dispatch.end(..., self.ledger.legacy_stamp(end_dt.isoformat()), locked=True, actor=ADHOC_ACTOR)`——生效前/后均为**锁外零次、锁内至多一次读钟**，且保留 `started.at` 时区偏移（[test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L605)）。
   - 写类收尾（`:329, :332`）：`end_dt = start_dt if (mono or now is not None) else ledger_time_view.completion_at(start_dt, self._now()).astimezone(start_dt.tzinfo)`。生效后 `fin_doc["end_dt"]` 绑定已提交的 `start_dt.isoformat()`（`result_sha256` 完整绑定不变，锁外零读钟），最终落账与可见前缀统一由 `_finish` 锁内 `store.gate_view` 决定。

4. **源点封闭表同步（D-1）**：
   - 在 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L153-L161) 的 `_LEDGER_WRITE_SITES` 同步更新 `supervisor_adhoc.py|_finish|store.gate_view(...)` 与 `dispatch|self.ledger.gate_time(...)` 登记项及 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L3606) 的精确计数断言（`_LEDGER_TIME_SITES` 99/100 项不变）。

---

## 4. 生效前/后矩阵口径（对应问题 2 与问题 3）

### 4.1 生效前与生效后三事件时间契约对照【已证实】

| 阶段 / 事件 | 生效前（`monotonic_writes() == False`） | 生效后（`monotonic_writes() == True`） | 权威依据 |
|---|---|---|---|
| `dispatch.requested` | 只读：探测前请求时刻 $t_{\text{req}}$（锁外采样以排除探测耗时）；写类：`_claim_write_slot` 锁内 `gate_time` $t_{\text{slot}}$ | 正常启动与 `started` 同属 `_start_tx` 持锁事务，必有 `requested.at == started.at == start_gate`；仅 r17 崩溃续跑（`pending is not None`）保留首次事务的 $t_1 \le t_2$ | [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L7170)、[adjudication-r12.md](file:///F:/codist/dispatch/DRW-0064/T01/adjudication-r12.md#L15)、[test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L564-L646) |
| `dispatch.started` | `_start_tx` 锁内 `gate_time` $t_{\text{start}}$；若 $t_{\text{start}} < t_{\text{req}}$ 抛 `AdhocError("/clock")` 且零追加 | `_start_tx` 锁内单次读钟的 `effective_at = max(clock_read, prev_max)`；探测期间墙钟回拨不误拒 | [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L287-L316) |
| `dispatch.ended`（及违规 `capability.denied`） | 收尾锁内门时 $t_{\text{end}} = \max(t_{\text{start}}, t_{\text{obs}})$；`round_budget = t_end - t_start` | 收尾事务锁内单次读钟的 `effective_at = max(clock_read, prev_max)`，且 `_finish` 可见前缀截止时刻与 `ended.at` 完全相等 | [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L210-L220) |

### 4.2 精确矩阵断言建议（替代 `R2-adhoc-matrix.py` 过严统一断言）

将 `supervisor_adhoc` 按调查 §8.2 原设计拆为 **3 行**（`adhoc_start`、`adhoc_readonly_end`、`adhoc_write_finalize`），每格执行以下精确断言：

1. **事件级门时相等断言（不破坏 r12 分离契约）**：
   - 不写 `rows[0]["at"] == start_gate` 的跨阶段一刀切断言，改写为每个事件绑定其自身决策门时：
     - 生效后（`pending is None`）：`same_instant(requested["at"], start_gate)` 且 `same_instant(started["at"], start_gate)`；收尾事务 `same_instant(ended["at"], end_gate)` 且 `_finish` 的 `visible_prefix` 实参 `cutoff == end_gate`。
     - 生效前：`same_instant(requested["at"], req_obs)`（写类为 `slot_gate`），`same_instant(started["at"], start_gate)`，`same_instant(ended["at"], end_gate)`，且 `is_at_or_before(requested["at"], started["at"])`、`is_at_or_before(started["at"], ended["at"])`、`round_budget(started, ended).duration_s == (end_gate - start_gate).total_seconds()`。
2. **生效前无未来事实解阻断言（证明无打孔放行）**：
   - 在 $t_{\text{bar}} = 10:02$ 写入屏障事件，在其后写入写类 `code` adhoc 所需的 `drawing.activated` / `task.activated`（或主任务在途结算 `dispatch.ended`）；在 $t_{\text{slot}}=10:00, t_{\text{start}}=10:01$ 调用 `dispatch()`，断言 `visible_prefix(physical, start_gate)` 不含屏障后事实、调用被拒（`E_SCOPE_DRIFT` 或 `E_SUPERVISOR_QUEUE_INVALID`）、`worker_runner.call_count == 0`、`dispatch.requested` 零追加（排空冲突场景下 `current.jsonl` 与 `HEAD.json` 字节逐字不变）。
3. **生效前无回拨放行断言**：
   - 探测前 $t_{\text{req}} = 10:01$、探测后回拨至 $t_{\text{start}} = 10:00$，断言抛 `AdhocError(E_FIELD_OUT_OF_RANGE, "/clock")`、`worker_runner.call_count == 0`、账本与 `HEAD` 字节不变。
4. **读钟纪律断言**：
   - 对 `Ledger` 写者时钟（`store._read_clock`）：断言 `all(locked for _, locked in writer_reads)`，且每次 `store.locked()` 持锁事务内读钟次数 $\le 1$（生效后恰为 1，生效前显式 `at` 为 0）。
   - 对业务注入时钟（`now_fn`）：生效后锁外读钟次数精确为 `0`；生效前只允许 r12/F-13 协议规定的锁外采样点（只读探测前 `req_dt` 1 次；写类 `now is None` 时 `fin_doc.end_dt` 1 次）。

---

## 5. 剩余矩阵缺口与可驱动性评估（对应问题 4）

### 5.1 现状盘点【已证实（源码静态走读）】

- [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L3604-L3612) 已完成 AST 静态源点封闭登记（`_LEDGER_WRITE_SITES` 53 组/59 处，`_LEDGER_TIME_SITES` 99 组/100 处）。
- 但 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L3547-L3602) 的 `test_write_paths_share_gate_view_invariants` 与 `test_hidden_facts_never_unblock` 目前仅测试底层 `Ledger.gate_view` 与 `classify_suffix`，**缺少调查 §8.2（`:450`）全部 8 族 23 个真实生产入口的表驱动四列覆盖**。

### 5.2 23 个真实入口 × 四列逐行可驱动性评估（前提：只改 `supervisor_adhoc.py` 与测试）【已证实（源码静态走读）】

下表列出全部 23 个入口在“不改其他生产文件”约束下的可驱动性与精确阻塞：

| 入口族 | 真实生产入口（行） | 四列真实驱动评估（不改其他生产文件） | 需注意的真实契约 / 精确阻塞点 |
|---|---|---|---|
| `supervisor_wake`（8 行） | 1. `_consume`（消费终态 `dispatch.ended`）<br>2. `_poll` 静默回收（`STALE`）<br>3. `_poll` 超时/kill 回收<br>4. `_advance` 完成（`task.completed`）<br>5. `_advance` 评审登记（`review.requested`）<br>6. `_advance` 受理（`task.accepted`）<br>7. `_task_event` 任务激活（`task.activated`）<br>8. `start_dispatch` 派工启动 | **1–7 全通；8 在 `start_dispatch` / 常驻 `WakeService` 口径下全通** | - 2/3（`_poll` [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L234-L245)）：首次回收后 `self.active=None`，同截止点重入走 `_tick -> in_flight`（`count=1` 静默回收与 `killed` 零追加且无新唤醒包；`reclaimed_unreachable` 首次本身即发终端唤醒包，重入保持 `paused` 零追加）。<br>- **阻塞 B-3（若按冷重启 R-08 口径测第 8 行第 3 列）**：若新建 `WakeService`（`self.active=None`）在 `10:01` 对隐藏于 `10:02` 屏障后的 `requested/started` 重入，`worker.prepare`（[worker.py](file:///F:/codist/src/codist/worker.py#L309)）取物理链尾 `head_hash` 而按可见前缀路由，[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L385-L391) 会发出第二条 `dispatch.requested`。按登记表函数 `start_dispatch`（同 `PreparedRun`）或常驻实例测试则无阻塞。 |
| `supervisor_loop`（1 行） | 9. `_reconcile_startup`（启动对账 `ended` / `reconciled`） | **可全通（需区分观测钟与写者钟）** | [supervisor_loop.py](file:///F:/codist/src/codist/supervisor_loop.py#L336-L345) 在锁外调一次 `obs_at := now_fn()` 扫描可见孤儿与信封，锁内 `store.gate_view` 再调一次写者钟；第 1 列（回拨）需将孤儿 `started` 置于 `10:00`、`DRW-0064` 激活置于 `10:02`、`obs_at=10:01`（若孤儿本身在 `10:02`，`:336` 在 `10:01` 不可见，属合法延后零追加）。 |
| `supervisor`（3 行） | 10. `record_adjudication`（裁决）<br>11. `_converge_guard`（常驻收敛门）<br>12. `enforce_convergence_gate`（CLI/API 收敛门） | **10 全通；11 在保留 `wake_packet.json` 时全通；12 第 3 列阻塞（B-1）** | - **阻塞 B-1【已证实】**：[supervisor.py](file:///F:/codist/src/codist/supervisor.py#L266-L275) `enforce_convergence_gate` 在**生效前历史屏障下同截止点重入**时，`evaluate_task`（[supervisor_converge.py](file:///F:/codist/src/codist/supervisor_converge.py#L256-L369)）只看 `visible_prefix`，隐藏的已写入 `task.blocked` 不可见，且无 `classify_suffix` 拦截，`:269` 会**重复追加第二条 `task.blocked`** 后在 `:274` 抛 `BudgetError`。（生效后因 `gate_time` 推至链尾而可见，故既有 `:1954` 用例未暴露）。 |
| `supervisor_adhoc`（3 行） | 13. 启动（`_claim_write_slot` + `_start_tx`）<br>14. 只读收尾（`dispatch(..., readonly=True)`）<br>15. 写类收尾（`_finalize_write_dispatch`） | **按本文 §3 修 `supervisor_adhoc.py` 后全通** | 按 §4.2 区分生效前三时点契约与生效后同锁单调契约。 |
| `supervisor_preview`（1 行） | 16. `CustomDispatchValidator.custom_dispatch` | **全通** | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L355-L378)：显式传 `now=obs` 并注入 `ledger=Ledger(root, clock_source=writer_clock)`，被派图纸注册于 `10:00`、`DRW-0064` 激活于 `10:02`，四列全通（重入在 `:371` 物理查重零追加拒绝）。 |
| `dispatch`（3 行） | 17. 请求/启动（`once` / `_probe_request` ok）<br>18. 结束（`once` / `end`）<br>19. 延后（`_probe_request` 无可用组 -> `dispatch.deferred`） | **全通（配 `worker/<type>.json` 通道计划 + 假 `probe`）** | [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L519-L600) 与 [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L698-L744)：有 `plan` 时请求锁、探测后启动/延后锁、结束锁各自经 `_write_gate -> store.gate_view` 锁内至多读钟 1 次、锁外 0 次；重入由 `_check_existing` 物理历史拦截零追加。（注：仅 `plan is None` 的旧直跑路径在生效前 `:702,:709` 同锁读钟 2 次，矩阵应走真实 worker 通道计划路径）。 |
| `closure`（1 行） | 20. `closure.confirm`（`settle` -> `milestone.closed`） | **全通（需区分锁外 `_collect` 预检钟与锁内 `gate_view` 钟）** | [closure.py](file:///F:/codist/src/codist/closure.py#L1412-L1443)：`now=None` 时 `:1442` 锁外读一次 `clock.utc_now()` 供证据子进程预采集，`:1412` 锁内 `ledger.gate_view()` 读一次定权威门时并盖章；第 3 列重入按 AC-72 先算摘要比对 `_closed_event` 后返回 `0`（`appended=False`，账本零追加）。 |
| `drawing`（3 行） | 21. `check_file(..., register=True)`（注册 `drawing.validated`）<br>22. `close_drawing`（关图 `drawing.closed`）<br>23. `record_evidence_waiver`（登记豁免 `evidence.waived`） | **21 全通；22 第 2 列（`at=None`）阻塞（B-2a）；23 第 2、3 列阻塞（B-2b）** | - 21（[drawing.py](file:///F:/codist/src/codist/drawing.py#L360-L505)、[registration_transaction.py](file:///F:/codist/src/codist/registration_transaction.py#L52)）：无 `waiver_seq` 时直接进锁调 `ledger.gate_view()`，锁外零读钟，重入 `matching_registration` 幂等零追加。<br>- **阻塞 B-2a【已证实】**：[drawing.py](file:///F:/codist/src/codist/drawing.py#L1206-L1272) `close_drawing` 生效前 `at=None` 且 `basis="accepted_task"` 时，`:1248` `close_at = at` 为 `None`，导致 `:1271` 传 `at=None` 触发 `Ledger.append` 锁内二次读钟且可能与 `gate_at` 分裂（显式传 `at` 时无此问题）。<br>- **阻塞 B-2b【已证实】**：[drawing.py](file:///F:/codist/src/codist/drawing.py#L1147-L1158) `record_evidence_waiver` 生效前在锁内 `:1152` 与 `_approve_waiver`（[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L91)）读钟 2 次，且**无 `evidence.waived` 幂等查重**，同截止点重入会重跑 `_waiver_run` 并追加第二条 `evidence.waived`。 |

### 5.3 消除 B-1 / B-2a / B-2b（及可选 B-3）的极小代价评估【已证实（源码静态走读）】

上述阻塞涉及的文件**全部已在 `DRW-0064` T01 的 53 条 `declarations.writes` 及当前工作树已改文件集内**，无需升图：
- **修 B-1（`src/codist/supervisor.py:266-269`，400/400 行）**：在 `enforce_convergence_gate` 持锁算出 `dec` 后，若 `planned_evs` 非空且 `ledger_time_view.classify_suffix(events, ledger_time_view.visible_prefix(events, at), relevant=lambda _: False, same_write=lambda r: r["type"] == "task.blocked" and r["object"].get("id") == dec.target)[0] == "defer"`，将 `planned_evs` 置 `()`（并复用已有唤醒包或跳过重复写账本），可在同表达式合并实现 **0 行净增**。
- **修 B-2a（`src/codist/drawing.py:1248`，1674/1676 行）**：将 `close_at = at` 改为 `close_at = gate_at`（**1 个标识符替换，0 行净增**，`_LEDGER_WRITE_SITES` 不变）。
- **修 B-2b（`src/codist/drawing.py:1152-1156` + `src/codist/ledger_store.py:91`，417/423 行）**：
  1. `ledger_store.py:91` 将 `final_at = event["at"] if effective else utc_now_ms()` 改为 `final_at = event["at"]`（`event["at"]` 在 `:262-264` 已是本次持锁事务的精确盖章时刻，消除锁内二次读钟，**0 行净增**，且减少 1 处锁内时间漂移源）；`drawing.py:1152` 改为 `gate_at = at or ledger_time_view.format_effective_at(ledger.gate_time(clock.utc_now)); at_val = gate_at`。
  2. `drawing.py` 在 `record_evidence_waiver` 入口（`_waiver_run` 前及 `with ledger.locked():` 内重读 `events = ledger._write_history()` 后）查物理历史中是否已有同 `(type=EVIDENCE_WAIVED, actor, object, payload)` 事件；若已存在直接返回该事件（幂等零追加、不重跑 `_waiver_run`，净增 ≤ 2 行，1674 → ≤ 1676 棘轮上限内）。
- **（可选）修 B-3 / R-08（`src/codist/supervisor_wake.py:385`，400/400 行）**：在 `start_dispatch` 持锁块内对物理历史检查是否存在隐藏的同 `target` 未结 `dispatch.requested`（有则退回延后/拒绝），避免冷重启在屏障前双派。

---

## 6. GO / NO-GO 与封闭清单（对应问题 5）

### 6.1 GO / NO-GO 裁决建议

- **若维持 r2“只准改调查 §7 文件”或仅追加授权 `supervisor_adhoc.py`：NO-GO**。原因：构建真实 23×4 矩阵时必然在 B-1（`enforce_convergence_gate` 生效前屏障重入）、B-2a（`close_drawing` `at=None` 二次读钟）、B-2b（`record_evidence_waiver` 重入重复落账与锁内二次读钟）真实变红，worker 按“不得用合成占位行”规则只能再次 `propose_pending`。
- **若督导在已注册的 T01 53 条 `declarations.writes` 内，一次性明确授权 `supervisor_adhoc.py` + `supervisor.py`（B-1）+ `drawing.py` / `ledger_store.py`（B-2a/B-2b，及可选 `supervisor_wake.py` B-3）的定点修补，并同步本文 §4 矩阵口径到 `task_guidance.md`：GO（一次有界补齐即可进入唯一一次官方 HostReview）**。

### 6.2 一次有界补齐修复的封闭验收清单

1. **生产改动封闭边界（零升图、零扩围）**：
   - 只允许触碰 T01 已声明写集内的定点行：`src/codist/supervisor_adhoc.py`（§3.2）、`src/codist/supervisor.py`（B-1）、`src/codist/drawing.py` 与 `src/codist/ledger_store.py`（B-2a/B-2b），以及督导若一并纳入的 `src/codist/supervisor_wake.py`（B-3）；测试只改 `tests/test_ledger_time_view.py`（保留 `tests/test_supervisor_resume.py` 已完成的 R-1 迁移）。
   - 行数与格式硬门：`supervisor_adhoc.py` ≤ 400、`supervisor.py` ≤ 400、`supervisor_wake.py` ≤ 400、`ledger_store.py` ≤ 423、`drawing.py` ≤ 1676、单函数（新增/被改）不破上限；保持 r11 行尾归一化风格（CRLF/LF 不翻转），不塞多语句规避行数。
   - 不触碰 F/K 族既有崩溃一致性结构，不改 PRD/ARCH/图纸/账本/注册表/正式评审报告，不加 `skip` / `expectedFailure` / `force` 开关。
2. **测试与证据门禁（全部实跑落盘并记 SHA-256）**：
   - **先红验证**：先在未改生产代码前运行 [R2-adhoc-write-end.py](file:///F:/codist/run/workers/a126774422464d37a4b83613c2dea2d9/R2-adhoc-write-end.py) 等价用例及 B-1/B-2a/B-2b 矩阵子格确认真实断言红，再应用定点修复转绿。
   - **完整 23×4 矩阵与结构测试全绿**：`test_write_paths_share_gate_view_invariants`（覆盖 §5.2 全部 23 个真实入口 × 四列，零合成占位行）、`test_hidden_facts_never_unblock`（覆盖真实带放行判据入口的屏障前零追加拒绝与屏障处放行）、`test_hidden_own_write_defers_on_reentry`、`test_every_ledger_write_site_is_registered`、`test_event_time_sources_are_registered` 全部退出 `0`。
   - **注册门禁 C-01–C-08**：C-01 沿用实施前真实红测（退出 `1`）；C-02–C-08 全部复跑退出 `0`，其中 C-06 精确输出 `Ran 90 tests`（0 skip / 0 expectedFailure）。
   - **架构与兼容门禁**：`{python} -m codist.arch check arch/ARCH-0001.md` 退出 `0`；D-3 四组兼容回归（`wake=28`、`adhoc=2`、`closure=5`、`focused=3`，合计精确 `38` 项，`added=[]`、`missing=[]`）逐项一致；965 个保护对象指纹与 denylist 检查零漂移。
   - 全部通过后由督导重建 bundle，按 [adjudication-post-investigation.md](file:///F:/codist/dispatch/DRW-0064/T01/adjudication-post-investigation.md#L60) 只执行**一次**官方 HostReview。

### 6.3 必须原样保留的旧契约清单

1. **REQ-210 / AC-236 四条核心契约**：生效后拒绝任意显式字符串 `at`（`E_FIELD_OUT_OF_RANGE` 零追加）、锁内单次读钟 `effective_at = max(clock_read, prev_max)` 同判门同盖章、历史倒序按 `seq` 前缀最大时间折叠且历史原文不改、九消费者统一经 `ledger_time_view.visible_prefix` 且全仓 AST 单一时间比较所有者零越界 + `doctor` 历史/未来异常告警保留。
2. **adhoc 既有协议与时间兼容契约**：
   - r12 F-05 生效前只读探测耗时不计入 `round_budget`（`requested.at`、`started.at`、`ended.at` 三时点可分离）及探测回拨 `/clock` 零追加拒绝（[test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py#L564-L608)）。
   - r11 F-01 / r14 F-04 / r15 F-04 / r16 F-02,F-03 / r17 F-04 / r18 F-03,F-05：生效后探测回拨不误拒、默认 `Ledger` 注入 `now_fn`、锁内复核主任务在途与 `current_task`、`requested`/`started` 半途失败及 owner 移交失败可恢复重试。
   - DRW-0030 / AC-207 仓外 `baseline.json` 与 `finalize.json` 的 `_fin_result_sha`（含 `end_dt`）防篡改校验、F-13 `LedgerBusy` 延迟收尾不重跑 worker、`_race_sync_first` 并发 `sync_drain` 幂等重放、越界写 `capability.denied` + `BLOCK_WORKER_DENYLIST` 审计留痕。
3. **REQ-87 与恢复投影契约**：`expected_head` CAS、段轮转、`HEAD.json`、哈希链不变；`aware_events_up_to` 连续前缀不打孔、`commit_time` 不越过 `observed_at`、裸短标识兼容、C-06 全部 90 个测试方法与 D-3 38 项封闭基线集一字不减。
