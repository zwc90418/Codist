# DRW-0064/T01 第三轮修复后新 findings 独立只读再调查

> 调查性质：严格静态只读代码与权威材料核验（未执行命令/测试/Git，未改仓，未读取并发 codex astra 本轮产出）。

---

## 1. 结论

### 六条 finding 逐条核验表

| ID | 报告级别 / 码 | 核验结论 | 真实严重度 | 把握 | 核心判据 |
|---|---|---|---|---|---|
| **F-01** | P1 / `BIZ_WIRING_MISSING` | **成立（真缺陷）** | **P1（阻塞）** | 高 | [dispatch.py](../../src/codist/dispatch.py#L477) 在锁内已得 `visible` 后仍于 `impact_gate` 重读物理全链并选最新 `(prd_rev, arch_rev)`，一次性/常驻/干跑三条派工路径同受影响。 |
| **F-02** | P1 / `BIZ_AC_MISMATCH` | **成立（真缺陷）** | **P1（阻塞）** | 高 | [supervisor_wake.py](../../src/codist/supervisor_wake.py#L237-L246) 在生效前屏障后写入不可见的 `dispatch.ended` 时即清空 `self.active`、结算预算、累加冷却/停止循环；且正常完成路径 [L251](../../src/codist/supervisor_wake.py#L251) 与 `_finish_budget` [L99](../../src/codist/supervisor_wake.py#L99) 存在同构缺陷。 |
| **F-03** | P2 / `ARCH_DUPLICATE_TRUTH` | **成立（真缺陷）** | **P2（阻塞）** | 高 | [review.py](../../src/codist/review.py#L1311) 锁外经 `review-clock.json` + 无锁物理账本判 due，[L1338-L1341](../../src/codist/review.py#L1338-L1341) 锁内另读钟逐条落账，可把到期项写在自身 `next_due` 之前（违背 R17 / REQ-210）。 |
| **F-04** | P2 / `BREAK_API_CHANGED` | **成立（真缺陷）** | **P2（阻塞）** | 高 | [grant.py](../../src/codist/grant.py#L186) 用 `_` 丢弃 `physical`，仅凭可见 `revoked` 去重；生效前屏障下同截止点连续撤销重复落账。全仓清点另检出 **8+ 处同构残留**。 |
| **F-05** | P2 / `BIZ_AC_MISMATCH` | **成立（合同死锁）** | **P2（阻塞）** | 高 | `C-01` 历史红证原文件丢失，当前只有绿输出 `C-01-current-green.out`；现行 [DRW-0064.md](../../drawings/DRW-0064.md#L98-L106) + [worker_receipt.py](../../src/codist/worker_receipt.py#L381-L400) + [evidence_waiver.py](../../src/codist/evidence_waiver.py#L18) 下**无法靠代码修复关闭**。 |
| **F-06** | P3 / `BREAK_UNDECLARED_FILE` | **事实准确（合规披露，非违约）** | **P3（非阻塞）** | 高 | [scope_drift.py](../../src/codist/scope_drift.py) 已获三轮授权、不在 `forbidden`、已过 ARCH 映射与棘轮；评审者按 `E_REVIEW_BLAST_UNREPORTED` 必须报告为 P3，不阻验收、不必单独升图。 |

- **当前判定**：**NO-GO（立即停机止损，禁止盲开第四轮代码修复）**。
- **是否超出上一轮调查 worker 的事实/方案边界**：**是，已明确超出**。一句话理由：r2 仅针对 5 个局部点位划定窄写集且 r3 未真正落地“三集合机器门”，静态全仓清点除证实 F-01–F-04 外另检出 8+ 处同构写入口隐患，且叠加 **F-05 历史红证合同死锁** 与 **HostReview 提示词仅剩 46,835 字符（4.5%）余量**，已无法靠孤立第四轮补丁收敛。
- **推荐方案**：**方案 B（先止损拍板 F-05 → `DRW-0064 rev4` 合同对齐 → 下沉统一锁内写门禁纯契约至 `ledger_time_view.py` 全入口一次性收敛 + 三集合机器门，无需 ARCH 升版）**。一句话理由：F-05 不先解则代码全修完也必 fail，方案 B 借助 `ledger_time_view.py` 193 行余量零 ARCH 改版一次性消除全部 4+8 处同构缺陷并解除 1 MiB 评审硬墙，避免第五轮返工触发 `REQ-211` 不收敛熔断。

---

## 2. 逐条证据

### F-01（P1）：派工影响面门消费物理全链

- **精确位置**：[dispatch.py](../../src/codist/dispatch.py#L466-L497)、[dispatch.py](../../src/codist/dispatch.py#L519-L539)、[arch_impact.py](../../src/codist/arch_impact.py#L1212-L1240)、[impact_points.py](../../src/codist/impact_points.py#L165-L175)、[supervisor_wake.py](../../src/codist/supervisor_wake.py#L372-L390)。
- **精确调用链**：
  - **一次性入口**：`dispatch.once` ([L604](../../src/codist/dispatch.py#L604)) → `_execute` ([L627](../../src/codist/dispatch.py#L627)) → `with store.locked():` ([L699](../../src/codist/dispatch.py#L699)) → `_request_gates` ([L703](../../src/codist/dispatch.py#L703)) → `_write_gate` ([L526](../../src/codist/dispatch.py#L526)，经 `store.gate_view(...)` 产出锁内 `(now, at, visible, physical)`) → `_drawing_closed_reason(..., visible=visible, physical=physical)` ([L530](../../src/codist/dispatch.py#L530)) → `review_gate(root, now=now)` ([L532](../../src/codist/dispatch.py#L532)) → **`impact_gate(root, spec, now=now)` ([L533](../../src/codist/dispatch.py#L533))**。
  - **常驻入口**：`supervisor_wake.start_dispatch` ([L372](../../src/codist/supervisor_wake.py#L372)) → `with store.locked():` ([L384](../../src/codist/supervisor_wake.py#L384)) → `dispatch.check_request_gates` ([L386](../../src/codist/supervisor_wake.py#L386)) → `_request_gates` ([L538](../../src/codist/dispatch.py#L538)) → 同上 `impact_gate(root, spec, now=now)`。
  - **干跑分支（附带漏点）**：`_request_gates` ([L527-L529](../../src/codist/dispatch.py#L527-L529)) 专门基于 `drawing_store` 重算了 `visible = visible_prefix(physical, at)`，但 [L533](../../src/codist/dispatch.py#L533) 仍丢弃 `visible` 并调 `impact_gate(root, spec, now=now)`。
  - **内部物理全链读取**：`impact_gate` ([L477](../../src/codist/dispatch.py#L477)) 无视调用方锁内视图，新建 `ledger_store.Ledger(root).verified_events()`（物理全链）传给 `arch_impact.check_hold(..., events=events, now=now)` ([L486-L494](../../src/codist/dispatch.py#L486-L494)) → `point_verdict` → `evaluate_state` ([arch_impact.py:L1229-L1230](../../src/codist/arch_impact.py#L1229-L1230)) 直接在物理全链上取 `latest_prd_rev(events)` / `latest_arch_rev(events)`（及 `adoption_seq`、`pair_history`、`_registered_drawing_doc`）。
  - *附带核验*：`review_gate(root, now=now)` → [review_checks.py:L1117-L1126](../../src/codist/review_checks.py#L1117-L1126) 仅读 `p2-debt.json` 与 `now`，不重读账本；`arch_impact.active_grants(root, now)` ([arch_impact.py:L1194](../../src/codist/arch_impact.py#L1194)) 仅读磁盘 `arch/grants/*.json` 与 `now`，故 `arch_impact.check_hold` 的唯一账本源即传入的 `events`。
- **最小隐藏注册序列**：
  1. 生效前（未激活 `DRW-0064`），`t=10:00` 账本已注册 `(PRD rev1, ARCH rev1)`（含 `@3` `arch.registered` 生效点），`arch/impacts/` 对 `(rev1, rev1)` 判定 `level="major"` 且无放行授权。
  2. `t=10:02` 账本记录新一对 `(PRD rev2, ARCH rev2)`，其影响面记录为 `level="none"`（构成 `10:02` 屏障后的隐藏注册）。
  3. 在 `now=10:01` 调用 `dispatch.once(..., now=lambda: "10:01")` 或 `supervisor_wake.start_dispatch(..., now_fn=lambda: 10:01)`。
- **错误结果**：`10:01` 的可见前缀仅含 `(rev1, rev1)`（`major` hold 必拒），但 `impact_gate` 读到物理全链的 `(rev2, rev2)` → `level="none"` → [impact_points.py:L171](../../src/codist/impact_points.py#L171) 返回 `None` → **一次性与常驻入口双双放行并落 `dispatch.requested` / `dispatch.started`（常驻还会起子进程）**；对称地，隐藏 `major` 或隐藏 `@3` 生效点也能错误拦截或提前激活 `10:01` 合法派工。
- **把握等级**：高。
- **修复落点与兼容性**：
  - **两处协同（主落点在 `dispatch`，底盘守门在三集合门/方案 B 同步收口 `arch_impact` 调用方）**：
    1. `dispatch.impact_gate(root, spec, *, now=None, events=None)`：调用方传入 `events` 时直接使用（不再建 `Ledger(root)`）；若 `events is None`（独立直调兼容），读取 `Ledger(root).verified_events()` 并在 `now is not None` 时经 `ledger_time_view.visible_prefix(events, ledger_time_view.require_at(now))` 裁剪。
    2. `_request_gates` ([L533](../../src/codist/dispatch.py#L533)) 传入 `events=visible`，一次统一收口 `dispatch.once`、`supervisor_wake.start_dispatch` 与 `drawing_store` 干跑。
    3. 之所以不优先直接改 `arch_impact.py`：其现为 **1571/1571（0 余量）且不在 T01 声明写集**；但在三集合机器门中强制检查所有 `arch_impact.check_hold` 生产调用方必须传入 `visible`（或 `visible_prefix(...)`）。
  - **保留物理头 CAS 与合法历史兼容**：CAS 基准继续绑定 `physical[-1]["hash"]`（见 [dispatch.py:L704](../../src/codist/dispatch.py#L704)、[supervisor_wake.py:L385](../../src/codist/supervisor_wake.py#L385)），`visible` 只服务于业务门禁；`impact_gate` 默认 `events=None` 保持全部旧调用兼容；生效后单调写下 `visible == physical`，历史与现行语义一致。

---

### F-02（P1）：常驻回收在终态不可见时清理 active

- **精确位置**：[supervisor_wake.py](../../src/codist/supervisor_wake.py#L230-L249)、同构连带 [supervisor_wake.py](../../src/codist/supervisor_wake.py#L250-L256) 与 [L94-L100](../../src/codist/supervisor_wake.py#L94-L100)、测试 [test_ledger_time_view.py](../../tests/test_ledger_time_view.py#L3727-L3766)。
- **为什么是真缺陷（非契约误读）**：
  - **REQ-210 / AC-236/c2 依据**：[PRD-0001.md:L2578](../../prd/PRD-0001.md#L2578) 规定生效前历史按 `seq` 前缀最大 `at` 折叠有效时间，“可见账本由唯一纯模块返回前缀……冷启/常驻/裁决同前缀”。当账本存在无关屏障 `other_t = cutoff + 2s` 时，在 `cutoff` 追加的 `dispatch.ended`（原始 `at = cutoff`）其有效时间为 `max(cutoff + 2s, cutoff) = cutoff + 2s > cutoff`，在截止点 `cutoff` **不在可见前缀内**。
  - **状态机自相矛盾铁证**：
    1. 在同一份矩阵测试 `_matrix_wake_reclaim` ([test_ledger_time_view.py:L3727-L3759](../../tests/test_ledger_time_view.py#L3727-L3759)) 中，`same_cutoff_reentry`（同一条 `dispatch.ended` 已位于 `cutoff + 2s` 屏障之后）触发 [L235](../../src/codist/supervisor_wake.py#L235) `classify_suffix != "clear"`，返回 `{"action": "in_flight"}`、**保留 `self.active`、不结算预算、不加冷却、不 `request_stop()`**；而 `historical_barrier` 刚把**同一条不可见 `dispatch.ended`** 写进屏障后，[L238-L246](../../src/codist/supervisor_wake.py#L238-L246) 却立即清 `self.active = None`、结算预算、累加 `stall.json` / 调用 `self.loop.request_stop()`！可见账本仍判定任务在途，运行态却已清零并停机，违背“常驻与冷启同前缀”不变量。
    2. 对比本仓已正确的范式：[supervisor_adhoc.py:L362-L364](../../src/codist/supervisor_adhoc.py#L362-L364) 写后按 `visible_prefix(physical, moment)` 复核可见性，不可见即延期；[supervisor_wake.py:L253-L255](../../src/codist/supervisor_wake.py#L253-L255) (`_finish_terminal`) 也以 `aware_events_up_to(..., observation_at(at, ended["at"]))` 复核不可见即返回 `{"action": "in_flight"}`。
  - **额外检出的两处同构连带缺陷**：
    1. [supervisor_wake.py:L251](../../src/codist/supervisor_wake.py#L251)（正常完成路径）：先 `self.active = None`，再调 `_finish_terminal`！在生效前屏障下 `_finish_terminal:L255` 因 `ended` 不可见返回 `in_flight`，但 `self.active` 已被提前清掉。
    2. [supervisor_wake.py:L99](../../src/codist/supervisor_wake.py#L99)（`_finish_budget`）：`draining_to_pause` 调 `supervisor_reconcile.find_orphans(self.store.verified_events())` 读物理全链而非 `visible_prefix(..., at)`，会因隐藏终态提前触发熔断器结清。
- **最小触发序列**：生效前账本已有 `dispatch.requested` + `dispatch.started`（`10:00`）及无关屏障 `note.recorded`（`10:02`）；本地 worker 静默超时或被 budget kill 且进程已退出（`active.future.done() == True`）；以 `at = 10:01` 调用 `wake.tick(10:01, ...)`。
- **错误结果**：`dispatch.ended`（raw `at = 10:01`，effective `10:02`）对 `10:01` 不可见，但 `self.active` 被清空、`budget.json` 结算、静默分支写 `stall.json` 返回 `channel_cooled`、kill 分支 `confirm_killed` 并调用 `self.loop.request_stop()` 提前停机。
- **把握等级**：高。
- **正确行为与修复落点（延期结算，不回滚）**：
  - **不回滚账本**（账本 append-only 且进程已真实退出）。
  - **写后重判可见性 → 不可见即延期**：锁内写入（或命中 `existing`）后，经 `ledger_time_view.visible_after_append(after_physical, ended_ev, at)` 检查 `ended_ev` 是否进入 `visible_prefix(after_physical, observation_at(at, ended_ev["at"]))`：
    - **生效后（单调写）**：`ended_ev["at"] == gate_at >= head_at`，必然立即立即可见，零行为变更。
    - **生效前屏障不可见**：**保持 `self.active` 不清空**、不结算预算、不写 `stall.json`、不调 `confirm_killed` / `request_stop()`，直接返回 `{"action": "in_flight"}`。
  - **为何不破坏真实退出后的资源回收、预算与停止语义**：
    - 进入 [L230](../../src/codist/supervisor_wake.py#L230) 前子进程树已被 `active.control.cancel()` 收割且 `active.future.done()` 为 `True`（`Future.result()` 幂等无副作用），无僵尸进程泄漏；
    - 当时钟推进至 `at >= 10:02`（终态变为可见），下一 tick 再次进入 `_poll:L230` → 锁内 `classify_suffix == "clear"` → [L236](../../src/codist/supervisor_wake.py#L236) 在 `visible` 命中已落盘的 `existing`（**零重复追加**）→ 判定可见 → 清空 `self.active = None` → 准确执行一次预算结算、冷却累加或 `confirm_killed` + `request_stop()`；
    - 若等待期间进程崩溃重启，冷启动 `plan_startup` 通过 `classify_suffix` 识别隐藏终态不重复补写，越过屏障后由 `_tick:L119,L139` 完成结算——冷启与常驻完全一致。
  - **同步修连带点**：[L251](../../src/codist/supervisor_wake.py#L251) 延后到确认 `ended` 可见后再置 `self.active = None`；[L99](../../src/codist/supervisor_wake.py#L99) 改为 `visible_prefix(self.store.verified_events(), at)`；修正 [test_ledger_time_view.py:L3759](../../tests/test_ledger_time_view.py#L3759) 的缺陷断言，要求 `historical_barrier` 首次 tick 返 `in_flight`、推进至 `other_t` 后返 `channel_cooled`/`killed` 且仅写一条 `dispatch.ended`。

---

### F-03（P2）：review tick 退避判定与事件盖章跨时点

- **精确位置**：[review.py](../../src/codist/review.py#L1299-L1358)、[review_channel.py](../../src/codist/review_channel.py#L196-L205) / [L725-L762](../../src/codist/review_channel.py#L725-L762)、[ledger_store.py](../../src/codist/ledger_store.py#L182-L185) / [L259-L270](../../src/codist/ledger_store.py#L259-L270)。
- **最小复现（确凿把到期项写在自身有效时间之前）**：
  1. 生效后隔离仓（已激活 `DRW-0064`），账本前驱 `at = 10:00:00+00:00`，账本系统时钟源返回 `10:00:00+00:00`。
  2. `reviews/*.review.failed.json` 含 `attempt=1, at=09:46:00+00:00`（`retry_after[0]=900s` → **`next_due = 10:01:00+00:00`**）。
  3. 仓根 `review-clock.json` 写 `at = 10:02:00+00:00`。
  4. 执行 `codist review tick --root <root>`（省略 `--at`）：
     - 锁外 [review.py:L1311](../../src/codist/review.py#L1311) 调 `backoff(at="")` → [review_channel.py:L744,L759](../../src/codist/review_channel.py#L744-L759) 读 `review-clock.json` 得 `10:02 >= 10:01`，判定 `due`；
     - [review.py:L1338-L1341](../../src/codist/review.py#L1338-L1341) 调 `_append_event(..., at=None)` → [ledger_store.py:L267](../../src/codist/ledger_store.py#L267) 读账本时钟得 `effective_at = max(10:00, 10:00) = 10:00`。
- **错误结果**：`next_due = 10:01` 的退避重试被盖章为 `at = 10:00` 的 `review.requested`（**早于自身到期有效时间 1 分钟**）；同时 `_already_dispatched` ([review_channel.py:L727](../../src/codist/review_channel.py#L727)) 锁外直读物理全链，存在并发双 tick 重复落账 TOCTOU 窗口及生效前屏障去重错判。
- **把握等级**：高。
- **正确锁序、单次读钟与历史兼容**：
  - **锁序与单次读钟**：
    1. 当 `_ledger_exists(args.root)` 为真时，**先进入 `with ledger.locked():`** 并先调用 `ledger.check_explicit_at(args.at)`（生效后传 `--at` 立即拒绝，零外部读）。
    2. **生效后（`ledger.monotonic_writes()` 为真）**：锁内调用一次 `gate_dt, visible, physical = ledger.gate_view()`（利用 [ledger_store.py:L182-L185](../../src/codist/ledger_store.py#L182-L185) `self._write.stamp` 缓存，整批 `tick` 只读一次时钟）；**忽略 `review-clock.json`**，把 `at=gate_dt.isoformat()` 传给 `backoff`（命中 [review_channel.py:L734-L736](../../src/codist/review_channel.py#L734-L736) 显式 `at` 分支，直接以 `gate_dt >= next_due` 判定）；随后在**同一把锁内**用 `visible` + `classify_suffix(physical, visible, same_write=review.requested[review_id])` 去重并逐条 `ledger.append(..., locked=True, at=None)`（全部复用同一次读钟的 `effective_at`）。
    3. **生效前兼容显式 `--at` 与 `review-clock.json`**：若显式传 `args.at`，锁内以 `args.at` 为唯一 `gate_dt` 既判 `backoff` 又作 `legacy_stamp`；若未传 `args.at`，仅当 `review-clock.json` 存在时锁内读一次其 `at` 作为唯一 `gate_dt`（兼容历史 M6/M8 `review-clock.json` 离线用例），否则无失败记录返空、有失败记录沿用 `E_FIELD_MISSING` 拒绝不读墙钟；且同样走锁内 `visible` + `classify_suffix` 去重并以同一 `gate_dt` 落账。
    4. **无账本时**：保留既有只读检查（有 `due` 报 `E_LEDGER_MISSING`，无 `due` 返 0）。
  - **修复落点**：主落点 [review.py](../../src/codist/review.py#L1299-L1358)（2069/2090，余量 21 行）；方案 B 中同步给 [review_channel.py:L730](../../src/codist/review_channel.py#L730) `backoff` 增可选 `events` 参数以彻底消除 `_already_dispatched:L727` 锁外物理读。

---

### F-04（P2）：grant 撤销隐藏同键重入重复落账

- **精确位置**：[grant.py](../../src/codist/grant.py#L175-L196)。
- **最小触发序列**：
  1. 生效前账本（未激活 `DRW-0064`）：`t=10:00` 写入 `grant.recorded`（seq=1）；`t=10:02` 写入无关屏障 `note.recorded`（seq=2）。
  2. 以 `now=10:01` 调用 `GrantCli(root, now=lambda: 10:01).revoke("1", ...)`：锁内 `visible=[seq 1]`，追加 `grant.revoked`（seq=3，原始 `at=10:01`，前缀有效时间 `10:02`）。
  3. 同一截止点 `now=10:01` 重入 `revoke("1", ...)`：[grant.py:L186](../../src/codist/grant.py#L186) `now, visible, _ = self.ledger.gate_view()` 丢弃 `physical`；`visible` 不含 seq=3 → `grant_id not in revoked` → **错误追加第二条 `grant.revoked`（seq=4）**。
- **错误结果**：同一 `grant_id` 在账本中出现多条重复 `grant.revoked`，破坏单次撤销与幂等契约。
- **把握等级**：高。
- **精确幂等键、隐藏同键行为、物理后缀分类与 CAS**：
  - **精确幂等键**：目标授权的规范 `grant_id`（即 `grant.recorded` 的十进制 `seq` 字符串）；须兼容旧撤销引用的解析（借助 `grant.py` 既有 `resolve_revocation` / 物理链 `recorded` 映射把物理后缀中指向同一 `grant_id` 的 `grant.revoked` 全部归一化到规范 `grant_id`）。
  - **隐藏同键正确行为**：`GrantCli.revoke` 的既定语义是“已撤销即拒并抛 `GrantError("E_GRANT_REVOKED", ...)`”（非返回旧事件）。在物理后缀经 `classify_suffix(physical, visible, same_write=..., relevant=...)` 检测到同键 `grant.revoked`（或相关冲突）时，**必须零落账并抛 `GrantError("E_GRANT_REVOKED", ...)`**（明示该授权已在物理后缀撤销、在当前截止点尚不可见，禁止重复落账）。
  - **CAS 要求**：`self.ledger.append(..., expected_head=physical[-1]["hash"] if physical else ZERO_HASH, locked=True)`。
- **同构授权 / 撤销 / 去重写入口清点（重大扩展发现）**：
  除 `grant.revoke` 外，以下入口存在完全同构的物理全链去重/丢弃 `visible` 或 `physical` 缺陷：
  1. [ledger_store.py:L303-L329](../../src/codist/ledger_store.py#L303-L329)（`Ledger.record_waiver` / `Ledger.record_grant` → `_record_review_fact`）：用 `self.find_event(...)` 扫**物理全链**，隐藏同键直接返回 `(existing, False)`。
  2. [drawing.py:L1136-L1152](../../src/codist/drawing.py#L1136-L1152)（`record_evidence_waiver`）：锁外读物理 `events`，锁内复用过时物理链传给 `evidence_waiver.decide`，隐藏 `evidence.waived` 直接返回。
  3. [drawing.py:L1290-L1345](../../src/codist/drawing.py#L1290-L1345)（`reopen_drawing`）：全读物理全链，无 `gate_view()`/`classify_suffix`，隐藏关闭可提前重开、隐藏重开误算预算。
  4. [activation.py:L126-L136](../../src/codist/activation.py#L126-L136)（`activate`）：锁内读 `store.verified_events()`（物理全链），隐藏 `drawing.validated` 可提前激活。
  5. [submit.py:L471-L573](../../src/codist/submit.py#L471-L573)（`handoff_p2` / `accept_p2`）：全程消费物理 `_events(store)`；[L564](../../src/codist/submit.py#L564) `store.gate_view()[0]` 直接丢弃 `visible` 与 `physical`。
  6. [registration_transaction.py:L52](../../src/codist/registration_transaction.py#L52)（`_Transaction.__init__`）：`self._moment, _, self._events = ledger.gate_view()` **显式丢弃 `visible` 把 `physical` 暴露给 PRD/ARCH/里程碑/图纸四类注册事务**！
  7. [review_debt.py:L1573-L1605](../../src/codist/review_debt.py#L1573-L1605)（`argue`）：用 `store._write_history()`（物理全链）做 `_filter_disputes` 去重。
  8. [supervisor_preview.py:L370-L378](../../src/codist/supervisor_preview.py#L370-L378)（`custom_dispatch`）：`_drawing_closed_reason` 缺 `physical` 且落账用外部 `at.isoformat()`。
  9. [dispatch.py:L376,L403,L700](../../src/codist/dispatch.py#L376)（`_check_existing` / `end`）：读物理全链做去重与前件查找。

---

### F-05（P2）：C-01 历史红证仍缺

- **精确位置**：[DRW-0064.md](../../drawings/DRW-0064.md#L98-L106)、[gate-results.json](../../run/workers/306c41169b8e432bbe0917db50e55c89/gate-results.json#L3-L5)、[task_guidance.md](../../dispatch/DRW-0064/T01/task_guidance.md#L34)、[worker_receipt.py](../../src/codist/worker_receipt.py#L381-L400)、[evidence_waiver.py](../../src/codist/evidence_waiver.py#L18)。
- **事实核验**：
  - `DRW-0064` rev3 硬性要求步骤 `C-01`（`intent=red`, `expect_exit=1`）在实现前失败留证；`worker_receipt._verify_red_evidence` 硬校验磁盘文件存在、SHA-256 与 `report.md`/`gates.log` 吻合、`actual_exit == 1` 且 `mtime_ns < min(impl_mtime_ns)`。
  - 原证 `dispatch/DRW-0064/T01/run/C-01-d0f2261c-unittest.out`（SHA-256 `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`）跨机迁移遗失，r2 扫描 3,195 候选零命中；当前包仅如实提供退出码 0 的 `C-01-current-green.out`。
  - `evidence_waiver.WAIVABLE_DISCIPLINE_CODES` ([evidence_waiver.py:L18](../../src/codist/evidence_waiver.py#L18)) 仅含 `E_RUN_DEBT_EXPIRED`、`E_TEACHING_MISSING`、`E_REVIEW_DEBT_UNCONSUMED`，且 `evidence_authentic` 为硬项，**不能走 `evidence.waived` 豁免**。
- **当前合同下能否关闭**：**不能**。即使代码缺陷清零，下一轮官方 HostReview 仍必然对 F-05 给出 P2 → `conclusion=fail`。
- **把握等级**：高。
- **操作员合规路径与代价**（绝不编造退出码、不改名绿输出、不回填 mtime/账本、不改校验器）：
  1. **路径 1（寻回原证，零合同变更）**：从最初执行 `C-01` 的源机器/备份介质找回原始字节（精确匹配 SHA-256 `af4ed40f...406` 及真实来源记录）。代价：依赖原机数据未销毁；若已灭失则不可行。
  2. **路径 2（操作员授权修订合同——`DRW-0064 rev4` 升版，推荐配合方案 B）**：由操作员正式批准在 `DRW-0064 rev4` 中记录“历史 C-01 原证跨机灭失、实现已就位”的真实事实，将 `C-01` 修订为可独立复算的合规验证口径（例如：在洁净实现前基线 `edf9dd08...` 隔离 worktree 真实重现失败作为独立历史复现记录，或按现状转为可复算验证步骤），完整走过 `drawing check` → 干跑 → 独立文档评审 → 注册 → `drawing.activated`。代价：需一次图纸修订与独立评审成本，零造假且可全链审计。

---

### F-06（P3）：`scope_drift.py` 为授权但未声明的实际写集

- **精确位置**：[scope_drift.py](../../src/codist/scope_drift.py#L286)、[adjudication-third-bounded-structural-repair.md](../../dispatch/DRW-0064/T01/adjudication-third-bounded-structural-repair.md#L69-L72)、[adjudication-third-implementation-verified.md](../../dispatch/DRW-0064/T01/adjudication-third-implementation-verified.md#L19)、[review_lenses.py](../../src/codist/review_lenses.py#L289-L291)、[DRW-0064.md](../../drawings/DRW-0064.md#L372-L426)。
- **定性判断**：**已授权且已完整披露的影响面记录问题（合法 P3），不是范围越权或契约违约**。
  - 按 [AGENTS.md](../../AGENTS.md) §6 与 [PRD-0001.rev53.md:L7245](../../prd/PRD-0001.rev53.md#L7245)，只有 `forbidden` 是硬边界，`declarations.writes` 不是允许列表；`src/codist/scope_drift.py` 不在 `forbidden`、已在 ARCH 映射（`ownership/service`）、已过 398/400 行棘轮，且由三轮裁决明确授权并在收据中披露。
  - 按 [review_lenses.py:L289-L291](../../src/codist/review_lenses.py#L289-L291) 与 [REVIEWER.md](../../docs/roles/REVIEWER.md) §4，只要 `code_facts.undeclared` 非空，评审者**必须**给出覆盖该路径的 `break` finding，否则报 `E_REVIEW_BLAST_UNREPORTED`；故评为 P3 完全合规，且 P3 不阻塞 `pass-with-notes`、派工、验收或收口。
- **把握等级**：高。
- **是否必须图纸 `amend` 与最小合法路径**：
  - **不必单独为 F-06 升版图纸**。最小合法路径是在收据与裁决书中保留授权出处与实际写集对照，接受该 P3 留痕。
  - **副作用**：若单独为 F-06 `amend`，会徒耗 `REQ-39` 变更预算并触发全套出图/干跑/文档评审/重新激活级联；仅在因 F-05 或方案 B 本就执行 `DRW-0064 rev4` 时顺带补入 `declarations.writes` 消除该 P3。

---

## 3. 共同根因与门禁失效链

### 失效因果链

`症状`（四处看似无关的新 finding：派工放行隐藏注册、回收提前清 `active`/停机、tick 倒挂盖章、grant 撤销重复写）
→ `触发`（生效前历史屏障 + 同截止点重入，或生效后外部时钟文件与锁内时钟分叉）
→ `直接原因`（**锁内写者与前件判门、嵌套子门、物理后缀去重、写后可见性结算之间没有强制的单一锁内事务视图**，在四类接缝上各自撕裂：
  1. **嵌套子门重读物理全链**：`dispatch.impact_gate:L477` 无视外层 `visible` 自行 `Ledger(root).verified_events()`；
  2. **写后未验可见即结算副作用**：`supervisor_wake._poll:L238-L246,L251` 写完即清 `active`/结算/停循环；
  3. **锁外异源时钟判门 + 锁内另读钟落账**：`review.command_tick:L1311,L1338` 用 `review-clock.json` 判 due、用 `Ledger` 盖章；
  4. **丢弃 `physical` 或 `visible`**：`grant.revoke:L186` 丢 `physical` 漏隐藏同键，而 `registration_transaction:L52`、`submit.accept_p2:L564` 丢 `visible` 用物理全链）
→ `为何第三轮修复仍漏检`：
  1. **r2 astra 的共同根因判断依然成立，但其落盘写集与 7 项测试只盯住了 r2 暴露的 5 个局部点位**，未盘点 `dispatch.impact_gate`、`grant.revoke`、`review.tick`、`supervisor_wake._poll` 及全仓另外 8 处同构入口。
  2. **已有测试反而在掩盖问题**：[test_ledger_time_view.py:L3759](../../tests/test_ledger_time_view.py#L3759) 把 F-02 的错误提前结算写成了断言；[L6119,L6135](../../tests/test_ledger_time_view.py#L6119) mock 掉了 `review._invoke_channel` 使真实 `backoff`/`review-clock.json` 永未执行；[L987-L1003](../../tests/test_ledger_time_view.py#L987-L1003) 只测生效后过期 grant 未测生效前隐藏注册；`grant.revoke` 完全缺少同截止点重入测试。
  3. **r2 建议的“三集合机器门”未真正落地**！核查 [test_ledger_time_view.py:L6330-L6487](../../tests/test_ledger_time_view.py#L6330-L6487) 与 [L4845-L4850](../../tests/test_ledger_time_view.py#L4845-L4850) 可见：
     - `test_every_ledger_write_site_is_registered` 只扫 `{legacy_stamp, append_planned, write_time, gate_time, gate_view}`，**不扫裸 `append` / `record_waiver` / `record_grant`**；
     - `test_registered_entrypoints_cover_actual_writes` 虽扫了 56 个写点并核对集合计数，但**没有任何“入口契约登记表”（观察点/有效时刻/前件源/幂等键/后缀策略）**，且 `entrypoint_tests` ([L6444-L6453](../../tests/test_ledger_time_view.py#L6444-L6453)) **仅硬编码了 8 个入口**，完全漏掉 `grant.revoke`、`review.tick`、`supervisor_wake._poll`、`reopen_drawing`、`activate`、`handoff_p2/accept_p2`、`record_waiver/record_grant`、`argue`、`custom_dispatch` 等，且不验“全部写点 ↔ 登记入口 ↔ 真实非 mock 入口测试”的三集合满射；
     - 门内仅有的 5 条 AST 断言 ([L6425-L6442](../../tests/test_ledger_time_view.py#L6425-L6442)) 都是针对 r2 某几行的特判，无法拦住子门重读 `Ledger(...).verified_events()`、`gate_view()` 丢 `_`、锁外调 `backoff`、写后无可见复核等通用反模式。

### 当前预算内可落地的最小三集合机器门（纯测试静态 AST，0 生产代码行增量）

在测试侧建立唯一 `WRITE_ENTRYPOINT_REGISTRY`（映射每个公开写入口到 `{write_sites, gate_mode, idempotency_key, suffix_policy, post_write_visibility, tests: {red, green, reentry}}`），由单测强跑 5 条通用硬断言：
1. **三集合满射门**：AST 扫描 `src/codist/**/*.py` 与 `scripts/**/*.py` 全部 `append` / `append_planned` / `record_waiver` / `record_grant` 写点，每处必归属 `WRITE_ENTRYPOINT_REGISTRY` 至少一个公开入口，且每个登记入口的 `red/green/reentry` 测试方法必须真实存在并执行（禁止 8/31 抽样）。
2. **禁止 `gate_view()` 丢弃视图**：AST 拒绝任何 `_, ... = ...gate_view(...)`、`(..., _) = ...gate_view(...)` 或 `gate_view()[0]` 丢弃 `visible` 或 `physical` 的调用（除非显式标为无前件/无去重纯审计事件）。
3. **禁止锁内/子门重读物理全链**：AST 扫描所有被登记写入口及其直接调用的门禁函数（如 `impact_gate`、`review_gate`、`_check_existing`、`_finish_budget`、`backoff` 等），拒绝在持锁或已接收 `now` 的门禁路径中无裁剪调用 `Ledger(...).verified_events()` / `events()` / `_write_history()` / `find_event()`。
4. **禁止锁外外部时钟 + 锁内仅盖章**：AST 拒绝写入口在 `with ...locked():` 之外读取时钟/调用 `backoff`/`_clock` 并进入锁内再 `append(..., at=None)`。
5. **禁止核心子门/时钟假 mock 覆盖登记测试**：对 `WRITE_ENTRYPOINT_REGISTRY` 绑定的入口测试体执行 AST 检查，禁止 `patch(..., "_invoke_channel")` 等跳过被测真实门禁/去重逻辑的伪覆盖。

---

## 4. 全入口清点

下表静态清点 `src/codist/` 与 `scripts/` 中全部 **31 类可写账本或推进状态的公开 API / CLI / tick / 恢复 / 回调入口**（`scripts/ledger_task_event.py` 已核实仅预览只读、拒 `--write`，非写入口）。标记 **🔴** 为已证实缺陷，**🟠** 为本次清点新暴露的同构隐患，**🟡** 为轻微边缘瑕疵，**🟢** 为已闭环。

| # | 状态 | 入口（文件:行） | 写点 | 观察截止点 | 锁内有效时点 | 正向前件来源 | 幂等键 | 隐藏同键 / 冲突后缀处理 | 现有测试绑定 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 🔴 | `dispatch.once` ([dispatch.py:L604](../../src/codist/dispatch.py#L604)) | `_execute` / `_probe_request` 写 `REQUESTED/STARTED/ENDED/DEFERRED` | `_write_gate` → `gate_view` | 单调 `effective_at` / 历史 `now()` | `_drawing_closed_reason` 用 `visible`；**`impact_gate:L477` 误用物理全链（F-01）**；`_check_existing:L700` 用物理链 | `dispatch_id` | `_drawing_closed_reason` 有 `classify_suffix`；`_check_existing` 物理直接返 `duplicate` | `test_f06_*`, `_matrix_dispatch_once`（未测隐藏注册） |
| 2 | 🟠 | `dispatch.end` ([dispatch.py:L394](../../src/codist/dispatch.py#L394)) | `append(ENDED)` | 无 `gate_view` | `append` 内部钟 / 显式 `at` | **物理全链** `verified_events()` ([L403](../../src/codist/dispatch.py#L403)) | `dispatch_id` | 物理直接返已有 `ENDED`，无后缀分类 | 仅通用单测，未入 `entrypoint_tests` |
| 3 | 🔴 | `supervisor_wake.start_dispatch` ([supervisor_wake.py:L372](../../src/codist/supervisor_wake.py#L372)) | `append(REQUESTED/STARTED)` | 调 `dispatch.check_request_gates` | `gate_view` + `legacy_stamp` | **同 F-01：`impact_gate` 误用物理全链** | `dispatch_id` | `expected_head` CAS 完整；缺 `impact_gate` 可见裁剪 | `_matrix_wake_start_dispatch`（未测隐藏注册） |
| 4 | 🔴 | `supervisor_wake._poll`（silent/kill 回收，[supervisor_wake.py:L230](../../src/codist/supervisor_wake.py#L230)） | `append(ENDED)` + `stall`/`budget`/`request_stop` | `gate_view(lambda: at)` | `gate_at` + `legacy_stamp` | `visible` 查 `ENDED`；**`_finish_budget:L99` 用物理全链** | `dispatch_id` | 写前有 `classify_suffix`；**写后不可见仍清 `active`/结算/停机（F-02）** | `_matrix_wake_reclaim`（[L3759](../../tests/test_ledger_time_view.py#L3759) 固化了缺陷行为） |
| 5 | 🔴 | `supervisor_wake._poll` + `_consume` + `_finish_terminal`（正常完成，[L250-L273](../../src/codist/supervisor_wake.py#L250-L273)） | `_consume` 写 `ENDED` | `gate_view(lambda: at)` | `action.event_at` + `legacy_stamp` | `visible`；`_finish_budget:L99` 用物理全链 | `dispatch_id` | `_verify_no_drift_check` 有 `classify_suffix`；**但 `:L251` 先清 `self.active=None` 再判可见（F-02 连带）** | `_matrix_wake_consume` |
| 6 | 🟢 | `supervisor_wake._advance` ([L282](../../src/codist/supervisor_wake.py#L282)) | 写 `task.completed` / `review.requested` / `task.accepted` | `gate_view(lambda: at)` | `stamp` + `legacy_stamp` | `visible` + `_verify_no_drift_check` | `(target, event_type)` / `review_id` | `classify_suffix` 冲突/隐藏同键延后 | `_matrix_wake_advance`, `entrypoint_tests` |
| 7 | 🟢 | `supervisor_wake._task_event` ([L323](../../src/codist/supervisor_wake.py#L323)) | `_append_task_event` 写 `task.activated` | `gate_view(lambda: at)` | `stamp` + `legacy_stamp` | `visible` + `_verify_no_drift_check` | `(target, task.activated)` | `classify_suffix` 冲突拒绝/延后 | `_matrix_wake_task_activate` |
| 8 | 🟡 | `supervisor_loop._reconcile_startup` ([supervisor_loop.py:L341](../../src/codist/supervisor_loop.py#L341)) | 写 `ENDED` / `RECONCILED` | `gate_view(...)` | `action.event_at` + `legacy_stamp` | `plan_startup` 切 `visible`（[supervisor_reconcile.py:L346](../../src/codist/supervisor_reconcile.py#L346)） | `dispatch_id` | `classify_suffix` 跳过隐藏终态（小瑕疵：`_prior_envelope_claims` 只扫 `visible`） | `_matrix_loop_reconcile` |
| 9 | 🟢 | `supervisor.record_adjudication` ([supervisor.py:L239](../../src/codist/supervisor.py#L239)) | 写 `finding.adjudicated` / 裁决事件 | 锁内 `gate_time` → `visible_prefix` | 锁内 `gate_time` + `legacy_stamp` | `visible` | `idempotency_key` | `classify_suffix` + `expected_head` | `_matrix_supervisor_adjudicate` |
| 10 | 🟢 | `supervisor._converge_guard` / `enforce_convergence_gate` ([supervisor.py:L130,L315](../../src/codist/supervisor.py#L130)) | 写 `task.blocked` | 锁内 `gate_time` → `visible_prefix` | 锁内 `gate_time` + `legacy_stamp` | `visible` | `(target, lineage)` | `classify_suffix` + `expected_head` | `_matrix_supervisor_*converge*` |
| 11 | 🟢 | `supervisor._handover`（warm / takeover，[supervisor.py:L345](../../src/codist/supervisor.py#L345)） | 写 `supervisor.handover` | `gate_view()` | `plan.at` + `legacy_stamp` | `visible` | `(from, to, epoch)` | `classify_suffix` + `expected_head`（r3 已修） | `_matrix_supervisor_handover`, `entrypoint_tests` |
| 12 | 🟡 | `supervisor_adhoc.AdhocDispatcher.dispatch` / `_finish` / `_resume_locked` ([supervisor_adhoc.py:L165](../../src/codist/supervisor_adhoc.py#L165)) | 写 `REQUESTED/STARTED/ENDED/capability.denied/drawing.activated` | `gate_time` / `gate_view` | `gate_dt` + `legacy_stamp` | `visible`；`_finish` 写后验可见（小瑕疵：`_claim_write_slot:L230` 调 `activation.is_active` 读物理链） | `dispatch_id` / `confirm_token` | `classify_suffix` + 写后不可见延后 | `_matrix_adhoc`, `entrypoint_tests` |
| 13 | 🟠 | `supervisor_preview.custom_dispatch` ([supervisor_preview.py:L350](../../src/codist/supervisor_preview.py#L350)) | 写 `REQUESTED` | `gate_time` 仅在 `pin` 非空时调 | **落账用外部 `at.isoformat()` ([L377](../../src/codist/supervisor_preview.py#L377))** | `visible`（未传 `physical` 给 `_drawing_closed_reason`） | `dispatch_id` | 无 `classify_suffix` 检隐藏 `drawing.closed` | `_matrix_preview_custom_dispatch` |
| 14 | 🟢 | `supervisor_lease.record_capability_denied` ([supervisor_lease.py:L371](../../src/codist/supervisor_lease.py#L371)) | `append_planned(capability.denied)` | 无前件审计事件 | 生效后单调钟 / 历史 `at` | 无业务前件（仅拒绝留痕） | 无（每次越权均记） | 无（纯审计追加） | 权限拒绝单测 |
| 15 | 🔴 | `review.command_tick` ([review.py:L1299](../../src/codist/review.py#L1299)) | 循环 `_append_event(review.requested)` | **锁外 `review-clock.json` / `args.at`（F-03）** | **锁内另读钟逐条 `append`（跨时点）** | **锁外物理全链 `_already_dispatched:L727`** | `review_id` | **无锁内去重、无 `classify_suffix`、并发可重落** | [L6119](../../tests/test_ledger_time_view.py#L6119) mock 了 `_invoke_channel`（未真测） |
| 16 | 🟢 | `review.command_request` ([review.py:L1278](../../src/codist/review.py#L1278)) | `_land` → `_append_event(review.requested)` | 无前置门禁 | 生效后单调钟 / 历史 `args.at` | 无前件依赖 | `review_id`（无去重） | 仅 `check_explicit_at` | `test_review_write_cli_*` |
| 17 | 🟢 | `review.command_register` ([review.py:L1670](../../src/codist/review.py#L1670)) | 写 `review.received` | `gate_view` | `gate_dt` + `legacy_stamp` | `visible`（r3 已修） | `review_id` | `classify_suffix` + `expected_head` | `entrypoint_tests["review.register"]` |
| 18 | 🟠 | `review.command_argue` → `review_debt.argue` ([review_debt.py:L1547](../../src/codist/review_debt.py#L1547)) | `append(finding.disputed)` | **无 `gate_view`** | `append` 内部钟 / 显式 `at` | **锁内物理全链 `_write_history()` ([L1573](../../src/codist/review_debt.py#L1573))** | `(fid, review_id)` | 物理 `_filter_disputes` 直接判重复，无后缀分类 | 仅 M6/M8 单测，未入 `entrypoint_tests` |
| 19 | 🔴 | `grant.GrantCli.revoke` ([grant.py:L175](../../src/codist/grant.py#L175)) | `append(grant.revoked)` | `gate_view()` | `now` + `legacy_stamp` | `visible` 投影 `recorded`/`revoked` | 规范 `grant_id` | **丢弃 `physical`（`_`），隐藏同键重入重复落账，缺 CAS（F-04）** | **无同截止点重入测试，未入 `entrypoint_tests`** |
| 20 | 🟡 | `grant.GrantCli.record` ([grant.py:L118](../../src/codist/grant.py#L118)) | `append(grant.recorded)` | 无 `gate_view`（无前件去重） | `append` 内部钟 / `now()` | 仅校验参数形状 | 无（允多条，冲突由消费端判） | 无后缀冲突检查 | `test_m10_grant.py` |
| 21 | 🟠 | `Ledger.record_waiver` / `Ledger.record_grant` ([ledger_store.py:L303-L329](../../src/codist/ledger_store.py#L303-L329)) | `_record_review_fact` 写 `review.waived` / `grant.recorded` | **无 `gate_view`** | `append` 内部钟 / 显式 `at` | **物理全链 `self.find_event(...)` ([L325](../../src/codist/ledger_store.py#L325))** | `(event_type, object)` | 隐藏同键直接返回 `(existing, False)`，未区分可见/隐藏 | 无屏障重入测试，未入 `entrypoint_tests` |
| 22 | 🟢 | `submit.begin_code_review` ([submit.py:L338](../../src/codist/submit.py#L338)) | 写 `review.requested` / `task.completed` | `gate_view` | `gate_dt` + `legacy_stamp` | `visible`（r3 已修） | `(task, report/bundle)` | `classify_suffix` + `expected_head` | `entrypoint_tests["submit.begin_code_review"]` |
| 23 | 🟠 | `submit.handoff_p2` ([submit.py:L456](../../src/codist/submit.py#L456)) | 写 `note.recorded` | **无 `gate_view`** | `append` 内部钟 | **物理全链 `_events(store)` ([L471](../../src/codist/submit.py#L471))** | `handoff_key` | 物理去重，无 `visible` 裁剪与后缀分类 | 未入 `entrypoint_tests` |
| 24 | 🟠 | `submit.accept_p2` ([submit.py:L520](../../src/codist/submit.py#L520)) | 写 `note.closed` + 落 `p2-debt.json` | **`store.gate_view()[0]` 丢弃 `visible`/`physical` ([L564](../../src/codist/submit.py#L564))** | `at` + `legacy_stamp` | **物理全链 `_events(store)` ([L534](../../src/codist/submit.py#L534))** | `(handoff_key, note_seq)` | 物理去重，无 `classify_suffix` | 未入 `entrypoint_tests` |
| 25 | 🟢 | `closure.settle` / `confirm` ([closure.py:L1390](../../src/codist/closure.py#L1390)) | 写 `milestone.closed` | `gate_view()` | `committed_at` + `legacy_stamp` | `visible`（r3 已修） | `milestone` | `classify_suffix` + `expected_head` | `_matrix_closure_confirm`, `entrypoint_tests` |
| 26 | 🟠 | `activation.activate` ([activation.py:L110](../../src/codist/activation.py#L110)) | `append(drawing.activated)` | **无 `gate_view`** | `_planned_at` + `legacy_stamp` | **物理全链 `store.verified_events()` ([L126](../../src/codist/activation.py#L126))** | `(drawing_id, revision)` | 隐藏 `drawing.validated` 可提前激活，隐藏 `activated` 直接返回 | `test_activate_cli_*`（未测生效前隐藏注册） |
| 27 | 🟡 | `drawing.close_drawing` ([drawing.py:L1190](../../src/codist/drawing.py#L1190)) | `append(drawing.closed)` | `gate_view(...)` | `close_at` + `legacy_stamp` | `visible`（注：[L1221](../../src/codist/drawing.py#L1221) `_verify_drawing_waiver` 传物理 `events`，但 `decide` 内部重切 `visible_prefix_times`） | `(drawing_id, rev)` | `classify_suffix` 完整 | `_matrix_drawing("close")`, `test_hidden_facts_never_unblock` |
| 28 | 🟠 | `drawing.reopen_drawing` ([drawing.py:L1280](../../src/codist/drawing.py#L1280)) | `append(drawing.reopened)` | **无 `gate_view`** | `append` 内部钟 | **物理全链 `ledger.verified_events()`** | `(drawing_id, rev, reopen_count)` | **无 `visible` 裁剪、无 `classify_suffix`，隐藏 `closed` 可提前重开** | 未入 `_matrix_drawing` 与 `entrypoint_tests` |
| 29 | 🟠 | `drawing.record_evidence_waiver` ([drawing.py:L1130](../../src/codist/drawing.py#L1130)) | `append(evidence.waived)` | 锁内 `gate_time`，但 **`:L1136` 锁外读物理全链** | `at_val` + `legacy_stamp` | 锁外物理 `events` 传给 `decide`（内切时间，但外层 `:L1137/1146` 物理判 `prev`） | `(artifact, finding_code, finding_hash)` | 锁外/锁内隐藏 `evidence.waived` 直接返回 `prev` | `_matrix_drawing("record_waiver")`（未测锁外漂移） |
| 30 | 🟠 | `registration_transaction._Transaction` 承载的 `prd.register_file`（含 `_ensure_resign_event`）、`arch_register`、`milestones.confirm`、`drawing.check_file(register=True)` / `amend_file` ([registration_transaction.py:L52](../../src/codist/registration_transaction.py#L52)) | 写 `prd.registered` / `prd.resigned` / `arch.registered` / `milestones.confirmed` / `drawing.validated` | **`self._moment, _, self._events = ledger.gate_view()` 显式丢弃 `visible`！** | `self.moment` + `legacy_stamp` | **全部消费 `tx.events`（物理全链）**；`prd._ensure_resign_event:L529` 锁外 `find_event` | `(kind, id, rev, hash)` | 仅有 `self._head` CAS，缺生效前隐藏前缀隔离 | `_matrix_drawing("register")`, `entrypoint_tests["drawing.amend"]`（未测生效前隐藏上游注册） |
| 31 | 🟡 | `Ledger.append` 直接公开写入口（含 `RATCHET_ALLOCATED`/`ARCH_MODULE_PROVISIONAL`/`EVIDENCE_WAIVED` 内置审批，[ledger_store.py:L240](../../src/codist/ledger_store.py#L240)） | 原子追加 + HEAD 更新 | 生效后 `visible == physical`；生效前用物理 `predecessors` | 生效后 `_effective_stamp` 锁内单次缓存 | `_approve_waiver` 内部切 `visible`；`_approve_ratchet`/`_approve_provisional` 消费物理 `predecessors` | 由调用方/payload 保证 | `expected_head` 可选 CAS | `test_writer_stamps_monotonic_time` 等核心用例 |

---

## 5. 方案 A / B 对比

### 硬约束盘点（必须先于修法直面）

1. **行数天花板几乎全满**：
   - `supervisor_wake.py` **400/400**（0 余量）、`ledger_store.py` **423/423**（0 余量）、`submit.py` **720/720**（0 余量）、`arch_impact.py` **1571/1571**（0 余量且未声明）、`drawing.py` **1675/1676**（1 余量）、`supervisor_adhoc.py` **399/400**（1 余量）、`dispatch.py` **789/791**（2 余量）、`closure.py` **1495/1500**（5 余量）、`review.py` **2069/2090**（21 余量）、`grant.py` **249/400**（151 余量）。
   - **唯一充裕的纯域承载点**：`src/codist/ledger_time_view.py`（**207/400，余量 193 行**，纯 domain 层，已在 ARCH 与 T01 声明写集）；另 `registration_transaction.py`（217/400，余量 183 行）与 `activation.py`（156/400，余量 244 行）均在 T01 声明写集内。
2. **官方 HostReview 提示词仅剩 46,835 字符（4.5%）**：当前 30 路径累计 `task.diff` = 957,343 B → prompt stdin = **1,001,741 / 1,048,576 chars**。若在单包里盲目扩写测试或生产代码超过 ~35 KB，将直接撞爆官方评审通道上限。
3. **F-05 合同死锁**：不解决 `C-01`（寻回原证或修订合同），任何方案都不可能拿到官方 `pass`。

### 架构选择：下沉共享纯契约至 `ledger_time_view.py` vs 逐入口打补丁

**结论：必须下沉共享纯契约 helper 到 `src/codist/ledger_time_view.py`，绝不可继续逐入口手写内联补丁。** 原因：① `supervisor_wake.py` (0)、`ledger_store.py` (0)、`submit.py` (0)、`dispatch.py` (2)、`drawing.py` (1) 均无原地堆代码的空间，逐入口硬塞必迫使分号压缩或删注释；② 把“写后可见性复核 (`visible_after_append`)、后缀同键/冲突分类封装 (`require_suffix_clear` / `grant_revoke_conflict`)、单时点退避筛选 (`select_due_reviews`)、物理/可见双视图绑定校验”沉入纯 domain 层 `ledger_time_view.py`（零 I/O，不违 R2），既不新增模块、不改 ARCH，又把各入口改动压到 0–15 行以内且统一唯一判据（R3/R4/R17）。

### 方案 A vs 方案 B 详细对比

| 维度 | 方案 A（最小有界第四轮修复：仅封闭 F-01–F-04 + 精简三集合门） | 方案 B（推荐：先停机拍板 F-05 + `DRW-0064 rev4` 合同对齐 + 共享纯契约全入口一次性收敛 + 完整三集合门） |
|---|---|---|
| **前置前提** | 操作员先解决 F-05（寻回原证或另行裁决）并授权第四轮 | 操作员一次性拍板 F-05 出口并批准 `DRW-0064 rev4` 升版（可顺带把 T01 拆成地基+全入口收敛，或收口为单一对齐任务） |
| **根因关闭程度** | **局部（约 60%）**：关闭 F-01–F-04 与 `supervisor_wake` 两处连带点；但 §4 清点出的 **8 处同构残留入口**仍暴露在第四轮审稿人视野内，**无法证明单轮收敛**。 | **彻底（100%）**：基于 `ledger_time_view.py` 共享纯契约一次性关闭 F-01–F-04 **及全部 8 处同构入口**，并由三集合机器门以 AST 证明全仓 31 处写点零漏网。 |
| **写集与越界** | 改动 5 个生产文件 + 1 个测试文件（全在 T01 声明写集内，不碰 `review_channel.py`/`arch_impact.py`；F-06 留为 P3）。 | 在 `DRW-0064 rev4` 中将 `scope_drift.py` 与必要文件（如 `review_channel.py`）正式纳入声明写集，**彻底清零 F-06（P3=0）与 F-05（P2=0）**。 |
| **行数预算** | 紧绷：`dispatch.py` 791/791、`supervisor_wake.py` 400/400 零缓冲；依赖向 `ledger_time_view.py` 抽离避免超限。 | 充裕可控：纯逻辑全下沉 `ledger_time_view.py`（207→~285/400）；0 余量文件（`supervisor_wake`/`ledger_store`/`submit`/`drawing`）通过等行替换调用纯 helper 保持净变 ≤0，**零分号压缩、零删注释、零放宽棘轮**。 |
| **1 MiB 评审硬墙风险** | **高风险**：仅剩 46,835 chars；新增 4 组红/绿/反例 + 三集合门极易把累计包顶过 1,048,576 chars。 | **低风险**：`rev4` 可将既有已稳的 r1–r3 地基与本轮全入口收敛边界合理切分（或清理冗余重复夹具），使单包 HostReview 提示词大幅回落至安全区。 |
| **架构与合同影响** | 零 ARCH 改版、零 PRD 改版、不改图纸（前提是原机找回 C-01）。 | **零 ARCH 改版**（不新增模块！）、**零 PRD 改版**；仅需 1 次 `DRW-0064 rev4` 合规升版以解除 F-05 死锁与对齐写集。 |
| **回归风险与代价** | 实施快（1 轮），但若第四轮再被扫出 8 处同构项或撞爆 1 MiB 提示词，会立即触发第五轮与 `REQ-211` 不收敛停机，**总代价更高**。 | 前期多 1 次图纸升版与独立文档评审流程，但一次性清账全部代码缺陷、同构隐患、F-05 合同死锁与 F-06 声明漂移，**一次收敛概率最高**。 |

---

## 6. 推荐方案的文件级清单

### 推荐方案 B（零 ARCH 改版、`DRW-0064 rev4` 对齐后全入口一次收敛）

> 说明：下表“是否越出 T01 声明写集”以**现行 `DRW-0064 rev3` 声明写集**对照；在方案 B 升版 `DRW-0064 rev4` 后，表中越出项（`review_channel.py`、`scope_drift.py`）将全部正式入表，实现 **0 未声明文件**。若操作员因已找回 `C-01` 而改选**方案 A**，则仅执行标有 **`[A]`** 的前 6 个文件（严格 0 新越界、总 diff 压在 ≤25 KB，并接受 8 处同构残留后续单列）。

| 阶段 | 文件 | 当前行数 / 上限 | 预计净变 | 职责 | 相对 rev3 是否越出 T01 声明写集 |
|---|---|---|---|---|---|
| `[A][B]` | [src/codist/ledger_time_view.py](../../src/codist/ledger_time_view.py) | 207 / 400 | +65 ~ +80（→ ~280） | 承载唯一共享纯域契约：`visible_after_append`、物理后缀同键/冲突统一封装（含 `grant.revoked` 规范 ID 归并）、锁内单时点退避到期与去重纯函数、写前视图校验 helper。 | 否 |
| `[A][B]` | [src/codist/dispatch.py](../../src/codist/dispatch.py) | 789 / 791 | 0 ~ +2（≤791） | **修 F-01**：`impact_gate` 增 `events=None`（传则直用，空且有 `now` 则切 `visible_prefix`）；`_request_gates:L533` 传入 `events=visible`；方案 B 同步令 `_check_existing`/`end` 走 `gate_view` + 后缀分类（借抽取 helper 至 `ledger_time_view` 守 ≤791）。 | 否 |
| `[A][B]` | [src/codist/supervisor_wake.py](../../src/codist/supervisor_wake.py) | 400 / 400 | 0（=400） | **修 F-02 及两处连带**：`_poll:L233-L246` 写后调用 `visible_after_append`，不可见则保留 `self.active` 返 `in_flight`；`:L251` 延后清 `self.active`；`_finish_budget:L99` 改用 `visible_prefix` 判孤儿（抽离重复判定至 `ledger_time_view` 腾出 4–6 行，零分号压缩）。 | 否 |
| `[A][B]` | [src/codist/review.py](../../src/codist/review.py) | 2069 / 2090 | +12 ~ +18（≤2087） | **修 F-03**：`command_tick` 在账本存在时先持 `ledger.locked()` + `check_explicit_at`，生效后单次 `gate_view()` 传 `gate_dt` 给 `backoff` 跳过 `review-clock.json`，同锁内完成去重与批量 `effective_at` 落账；生效前同锁兼容 `--at`/`review-clock.json`。 | 否 |
| `[A][B]` | [src/codist/grant.py](../../src/codist/grant.py) | 249 / 400 | +12 ~ +16（≤265） | **修 F-04**：`revoke` 保留 `physical`，以 `classify_suffix` + 规范 `grant_id` 识别物理后缀隐藏撤销并抛 `E_GRANT_REVOKED` 零落账，追加绑定 `expected_head` CAS。 | 否 |
| `[A][B]` | [tests/test_ledger_time_view.py](../../tests/test_ledger_time_view.py) | 6487 / 无棘轮 | 方案 A +220；方案 B 拆新测文件或 +380 | 修正 [L3759](../../tests/test_ledger_time_view.py#L3759) 缺陷断言，补全 §7 红/绿/反例矩阵与 5 条通用 AST 三集合机器门（方案 B 建议将三集合门与新入口矩阵拆至独立测试文件以控单文件体积）。 | 否（若拆新测文件则在 rev4 声明） |
| `[B]` | [src/codist/review_channel.py](../../src/codist/review_channel.py) | 1373 / 1402 | +4 ~ +8（≤1381） | `backoff` 增可选 `events=None` 传给 `_already_dispatched`，消除 [L727](../../src/codist/review_channel.py#L727) 锁外物理全链读取。 | **是（rev4 正式声明）** |
| `[B]` | [src/codist/ledger_store.py](../../src/codist/ledger_store.py) | 423 / 423 | 0（=423） | 封闭 `_record_review_fact` (`record_waiver`/`record_grant`)：改用 `gate_view()` + `ledger_time_view` 后缀同键判定替代物理 `find_event`，等行精简旧冗余分支保持 423/423。 | 否 |
| `[B]` | [src/codist/registration_transaction.py](../../src/codist/registration_transaction.py) | 217 / 400 | +10 ~ +18（≤235） | 消除 [L52](../../src/codist/registration_transaction.py#L52) 丢弃 `visible` 问题：同时暴露 `tx.visible` 与 `tx.physical`（或默认 `tx.events` 返回可见前缀、`tx.physical_events` 供 CAS/后缀检查），一次收口四类注册事务。 | 否 |
| `[B]` | [src/codist/activation.py](../../src/codist/activation.py) | 156 / 400 | +10 ~ +15（≤171） | 锁内改用 `gate_view()` + `visible` 验 `drawing.validated` + `classify_suffix` 拦隐藏 `drawing.activated` + `expected_head` CAS。 | 否 |
| `[B]` | [src/codist/drawing.py](../../src/codist/drawing.py) | 1675 / 1676 | 0 ~ +1（≤1676） | 封闭 `reopen_drawing`、`record_evidence_waiver`（消除 [L1136](../../src/codist/drawing.py#L1136) 锁外读物理链）及 `close_drawing:L1221`，核心判定委托 `ledger_time_view` 保持 ≤1676。 | 否 |
| `[B]` | [src/codist/submit.py](../../src/codist/submit.py) | 720 / 720 | 0（=720） | 封闭 `handoff_p2` / `accept_p2`（消除 [L564](../../src/codist/submit.py#L564) `gate_view()[0]` 丢视图及物理 `_events(store)`），复用 `ledger_time_view` 保持 720/720。 | 否 |
| `[B]` | [src/codist/review_debt.py](../../src/codist/review_debt.py) | 1980 / 1985 | +3 ~ +5（≤1985） | 封闭 `argue:L1573`：锁内改用 `gate_view()` + `visible` + 后缀同键防重。 | 否 |
| `[B]` | [src/codist/supervisor_preview.py](../../src/codist/supervisor_preview.py) | 400 / 400 | 0（=400） | `custom_dispatch` 统一走 `gate_view()`、向 `_drawing_closed_reason` 传 `physical`、落账用 `gate_dt.isoformat()`。 | 否 |
| `[B]` | [drawings/DRW-0064.md](../../drawings/DRW-0064.md) | 文档 | 升 rev4 | 合规解决 F-05（C-01 证物口径）、把 `scope_drift.py` 与 `review_channel.py` 纳入声明写集（消除 F-06）、按需拆清任务边界释放 1 MiB 评审提示词压力。 | 图纸合同本身（由操作员/督导走正规注册链） |

---

## 7. 收敛测试矩阵与验收标准

### 逐条 Finding 测试矩阵（每项至少 1 红 + 1 绿 + 1 隐藏/倒序/幂等反例）

| 对应项 | 建议测试名 | 红测场景（修前必败） | 绿测场景（修后必过） | 隐藏 / 倒序 / 幂等反例 |
|---|---|---|---|---|
| **F-01** | `test_f01_dispatch_impact_gate_uses_locked_visible_prefix` | 生效前 `10:00` `(rev1,rev1)` 为 `major` hold、`10:02` 隐藏 `(rev2,rev2)` 为 `none`；在 `10:01` 分别调 `dispatch.once` 与 `supervisor_wake.start_dispatch`（断言必报 `E_IMPACT_HOLD` 且零落账，修前错误放行）。 | 同一夹具推进时钟到 `10:02`（`(rev2,rev2)` 进入可见前缀）后，`dispatch.once` 与 `start_dispatch` 均成功放行并准确绑定最新物理头 CAS。 | ① 对称反例：`10:00` `(rev1,rev1)` 为 `none`、`10:02` 隐藏 `(rev2,rev2)` 为 `major`，`10:01` 仍合法放行；② 干跑 `drawing_store` 隔离分支下同样使用 `drawing_store` 的可见前缀；③ 生效后单调写且时钟回拨时仍拒绝已过期的 impact grant。 |
| **F-02** | `test_f02_wake_reclaim_defers_settlement_while_ended_hidden` | 生效前 `10:02` 屏障下，worker 于 `10:01` 静默/被 kill 退出，调 `wake.tick(10:01)`（断言返 `{"action": "in_flight"}`、`wake.active is not None`、预算未结算、无 `stall.json` 递增、kill 未 `request_stop()`；修前直接 `channel_cooled`/`killed`）。 | 推进时钟至 `10:02` 再调 `wake.tick(10:02)`：识别可见的既有 `dispatch.ended`（**不追加第二条**），清空 `wake.active`，准确执行 1 次预算结算、冷却递增或 `confirm_killed`+`request_stop()`；生效后单调写则在首次 tick 立即结算。 | ① 同一截止点 `10:01` 连续 tick 3 次均返 `in_flight` 且全账本仅 1 条 `dispatch.ended`；② 正常完成路径 `_poll:L251` 在 `10:01` 屏障下不提前清 `wake.active`；③ `_finish_budget:L99` `draining_to_pause` 不因隐藏终态提前结算熔断器；④ 冷启动对账与常驻同前缀。 |
| **F-03** | `test_f03_review_tick_single_locked_clock_and_due_recheck` | 生效后前驱 `10:00`、账本钟 `10:00`、`next_due = 10:01`、`review-clock.json = 10:02`，不传 `--at` 跑真实 `review.main(["tick", ...])`（**禁止 mock `_invoke_channel`**；断言 `due=0, landed=[]`，零事件落账；修前写出 `at=10:00 < next_due` 的倒挂事件）。 | 账本钟推进至 `10:01`（或回拨至 `09:55` 而前驱在 `10:01` 使 `effective_at = 10:01`），单次锁内读钟命中 2 条到期项，批量写入 2 条 `review.requested`，两条 `at` 均等于唯一 `effective_at >= next_due` 且总读钟次数 == 1。 | ① 并发/连续重入 `tick` 不重复写同 `review_id`；② 生效前显式 `--at` 与 `review-clock.json` 仍受支持且与落账时点严格同一；③ 生效后传 `--at` 立即以 `E_FIELD_OUT_OF_RANGE` 拒绝且零读 `backoff`；④ 生效前物理后缀有隐藏同 `review_id` 时拒绝重复落账。 |
| **F-04** | `test_f04_grant_revoke_blocks_hidden_same_key_reentry` | 生效前 `10:00` `grant.recorded(seq=1)`、`10:02` 屏障，在 `10:01` 连续两次调 `GrantCli.revoke("1")`（断言第二次抛 `GrantError("E_GRANT_REVOKED")` 且账本字节与 HEAD 不变；修前追加第二条 `grant.revoked`）。 | 推进时钟到 `10:02` 后 `revoke("1")` 仍稳定抛 `E_GRANT_REVOKED`；生效后单调写首次成功、二次抛 `E_GRANT_REVOKED` 且仅 1 条撤销事件。 | ① 物理后缀中旧格式 `cause_seq` 指向同一 `grant_id` 同样被归一化拦截；② 物理头并发漂移触发 `E_HEAD_MISMATCH` CAS 拒绝；③ 方案 B 同构回归覆盖 `record_waiver`/`record_grant`/`reopen_drawing`/`activate`/`handoff_p2`/`accept_p2`/`argue`/`registration_transaction`。 |
| **F-05** | `test_f05_red_evidence_contract_verified`（与收据门禁配合） | 缺原证/绿输出冒充红证时，`worker_receipt._verify_red_evidence` 必须持续拒绝（严禁放宽）。 | 原证找回或 `DRW-0064 rev4` 合规修订后，官方 `HostReview` 与收据门禁均零 P2 放行。 | 伪造 `exit_code=1`、`mtime >= impl_mtime`、或摘要漂移均被 `worker_receipt` 硬拒。 |
| **F-06** | `test_f06_undeclared_disclosure_policy` | 未声明文件未在 `break` 透镜披露时，[review_lenses.py:L291](../../src/codist/review_lenses.py#L291) 仍硬拒 `E_REVIEW_BLAST_UNREPORTED`。 | rev4 将 `scope_drift.py` 纳入 `declarations.writes` 后 `code_facts.undeclared == []`，零 F-06。 | `forbidden` 路径即便披露仍硬拒 `E_REVIEW_FORBIDDEN_HIT`。 |

### 机器门验收标准（新增于 `test_write_entrypoint_three_set_gate`）

必须以静态 AST + 运行态断言同时拒绝五类违规：
1. **未登记裸写**：任何 `src/codist/**/*.py` / `scripts/**/*.py` 中的 `append`/`append_planned`/`record_waiver`/`record_grant` 若未登记在 `WRITE_ENTRYPOINT_REGISTRY` → 失败；
2. **未覆盖包装器**：登记的每个公开写入口若缺 `red`/`green`/`reentry` 真实测试绑定，或测试体 mock 掉了自身核心门禁/通道（如 `patch(..., "_invoke_channel")`）→ 失败；
3. **物理全链误传**：写入口或持锁子门中直接新建 `Ledger(...).verified_events()` / 调 `find_event()` / `_write_history()` 而未裁剪，或解包 `gate_view()` 时丢弃 `visible`（如 `_, _, physical = gate_view()`）→ 失败；
4. **锁外选时后仅盖章**：写入口在 `locked()` 外调 `_clock`/`backoff`/`utc_now` 判门后，在锁内以 `at=None` 另读钟落账 → 失败；
5. **隐藏同键重复写**：解包 `gate_view()` 时丢弃 `physical`（如 `now, visible, _ = gate_view()` 或 `gate_view()[0]`）且未调 `classify_suffix`/等价后缀判定 → 失败。

### 明确不得删改或弱化的既有断言

- [test_ledger_time_view.py:L4845-L4855](../../tests/test_ledger_time_view.py#L4845-L4855)（`test_every_ledger_write_site_is_registered`、`test_event_time_sources_are_registered`）：只许同步更新精确登记清单与升级覆盖，不得删减或跳过；
- [test_ledger_time_view.py:L4677-L4711](../../tests/test_ledger_time_view.py#L4677-L4711)（25 入口 × 4 场景矩阵）：除修正 `:L3759` 被 F-02 证实为缺陷的 `historical_barrier` 预期值（须同步加强为“首 tick `in_flight` + 越屏障后精确结算 1 次”）外，其余 98 组断言不得删改或降级；
- [test_ledger_time_view.py:L4712-L4844](../../tests/test_ledger_time_view.py#L4712-L4844)（`test_hidden_facts_never_unblock` 五类隐藏事实）与 [L956-L1060](../../tests/test_ledger_time_view.py#L956-L1060)（单调写时钟、过期 grant、`activate` 边界、`closure` 午夜回拨）；
- [test_ledger_time_view.py:L42-L54](../../tests/test_ledger_time_view.py#L42-L54)（`PRE_T01_FULL_REPLAY` 全账本关键折叠逐字节黄金基线）及 `production_time_comparisons` ([L463-L485](../../tests/test_ledger_time_view.py#L463-L485)) 模块外禁比时间守卫；
- `worker_receipt._verify_red_evidence` 与 `review_lenses._break`（`E_REVIEW_BLAST_UNREPORTED`）的所有既有安全与真实性断言。

---

## 8. 四禁区与止损条件

| 禁区 / 治理红线 | 推荐方案 B 检查 | 方案 A 检查 | 触发即止损条件 |
|---|---|---|---|
| **① 分号压缩 / 删注释 / 降可读性** | **绝不触碰**：核心纯逻辑下沉至 `ledger_time_view.py`（余量 193 行），0 余量文件以语义等价委托替换旧内联代码。 | 风险偏高（`dispatch.py` 仅剩 2 行、`supervisor_wake.py` 0 余量），须严禁分号合并或删注释。 | 任一文件为凑行数出现分号拼接、删除业务注释或破坏 PEP8 换行 → **立即止损**。 |
| **② 放宽校验器 / 伪造历史证物 / 弱化断言** | **绝不触碰**：不放宽 `worker_receipt.py`、`evidence_waiver.py`、`arch_ratchet.py` 或 `review_lenses.py`；F-05 仅通过原证找回或操作员正式合同修订解决。 | 同左（若 F-05 无解则无法开工）。 | 任何提议修改 `C-01` 退出码、改名绿输出、回填 `mtime`、手改账本或放宽校验器 → **立即拒止**。 |
| **③ 新增未登记模块 / 未授权 ARCH 升版** | **无需新增模块、无需 ARCH 升版**（全程复用 `ledger_time_view.py` 既有 domain 模块与既有文件）。 | 同左。 | 仅当实施中实测某 0 余量 service 文件无法靠纯域下沉保持行数上限，才停下提请 ARCH 预登记薄 service helper，绝不先斩后奏。 |
| **④ 绕过权限 / 越权升版图纸或 PRD / 撞爆评审硬墙** | **零 PRD 改版**；`DRW-0064 rev4` 必须由操作员显式拍板授权并走完完整注册链；同时评估拆包使 HostReview 提示词远低于 1,048,576 字符。 | 剩余 prompt 余量仅 46,835 chars，极易超限瘫痪官方评审。 | 若新增代码+测试使官方 HostReview prompt 逼近/超过 `1,048,576` chars，或第四轮前操作员未签发 F-05 裁决与第四轮授权 → **立即止损，不得硬跑**。 |

**是否需要操作员决策与授权**：**是（必须先获三项拍板，严禁擅开第四轮）**——① F-05 历史红证的合规出口；② 采用方案 B（`DRW-0064 rev4` 全入口收敛）还是方案 A（仅在找回原证前提下的窄修）；③ 正式授出第四轮施工（或 `rev4` 升版）许可。

---

## 9. 未决问题（仅列需操作员拍板项）

1. **F-05（C-01 历史红证丢失）合规出口拍板**：
   - **选项 1（零合同改版）**：请确认是否仍能从最初产出 `C-01-d0f2261c-unittest.out` 的原机器/备份介质取回原始字节（SHA-256 `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`）。
   - **选项 2（推荐，若原证已确认灭失）**：批准走正式 `DRW-0064 rev4` 合同修订，如实记录原证跨机灭失事实并将 `C-01` 改为隔离前基线可复算验证步骤（不造假、不放宽校验器）。
2. **收敛路线与第四轮授权拍板**：
   - **选项 B（推荐）**：批准暂停现行 T01，执行一次 **零 ARCH 改版** 的 `DRW-0064 rev4` 升版（同步解除 F-05、把 `scope_drift.py`/`review_channel.py` 入声明写集清零 F-06、合理切分包体规避 1 MiB 评审硬墙），借助 `ledger_time_view.py` 共享纯契约一次性收敛 **F-01–F-04 + 全仓 8 处同构残留入口 + 三集合机器门**。
   - **选项 A（仅当选项 1 找回原证时可选）**：保持 `DRW-0064 rev3` 不动，授权在 ≤25 KB 严格增量预算内仅封闭 F-01–F-04 与精简三集合门，显式接受 8 处同构残留入口留待后续任务（存在第四轮被扫出新同构 finding 及 1 MiB 提示词逼近上限的风险）。
