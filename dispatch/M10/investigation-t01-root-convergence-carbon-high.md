# DRW-0064/T01 全写入口统一收敛根治方案调查报告

> **调查身份**：独立只读调查 worker（`agy / gemini-4-carbon-high`）  
> **合规声明**：本轮仅执行只读文件读取；零代码/测试/文档改动、零命令执行、零 Git 写入、零子代理。所有需运行命令核实的事项均标注为**「待督导复跑验证」**。

---

## 1. 结论与推荐路径

### 1.1 核心结论

1. **为什么前四轮修补无法闭环**：全仓共有 **55 个已登记账本写点（60 处调用表达式）+ 2 处底层段维护写点（`_append_recovered`、`rotate`）+ 24 类仓内/仓外文件副作用写入口**。当前 [`Ledger.append`](file:///F:/codist/src/codist/ledger_store.py#L236-L299) 只是一个“无上下文物理落盘汇点（dumb physical sink）”——它不要求调用方证明“前件、幂等与后缀分类来自同一把锁内的可见视图”，反而提供 `legacy_stamp` 让 **41 处调用点**在锁外或半锁状态下手工拼装时间与前件。只要中央写口不接管事务上下文，手工修补清单永远堵不住旁路。
2. **本轮全量排查结果**：除第四次止损已证实的 **12 处独立缺陷（`F-01`–`F-04`、`P-01`–`P-10`）** 外，本次全仓源码审计新定位 **5 处同源结构性缺陷（`N-01`–`N-05`）**，其中包括 [`ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py#L28-L56) 内部 `_approve_ratchet` / `_approve_provisional` 直接折叠物理全链、[`supervisor.py`](file:///F:/codist/src/codist/supervisor.py#L252-L254) `record_adjudication` 把物理全链喂给终态信封核验、以及 [`prd.py`](file:///F:/codist/src/codist/prd.py#L528-L555) `confirm --resign` 锁外未验链查重。**17 处缺陷 100% 归结为同一根因**。
3. **最优根治路径（唯一写事务门禁 + Strangler 五批接管 + 最小显式授权绕过）**：
   - **技术面**：在既有 `ledger` 组件内建立唯一写事务边界 `Ledger.write_tx(...)`——纯域契约（`WriteContext`、`SuffixPolicy`、`evaluate_write_gate`）落 [`ledger_time_view.py`](file:///F:/codist/src/codist/ledger_time_view.py)（`ledger/domain`，现 207/400 行，余量 **193 行**），IO 事务执行器与锁内批准辅助下沉至同层已互引的 [`ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py) + [`_ledger_recover.py`](file:///F:/codist/src/codist/_ledger_recover.py)（`ledger/io`，现 231/400 行，余量 **169 行**）。**零新增 ARCH 模块 ID，不触发 `ARCH rev77` 在 `seq 2079`（`doc_review_effective@1`）下的全量基线评审死锁**；同时因消除了各调用方手工 `locked + gate_view + classify_suffix + expected_head + legacy_stamp` 样板，所有已封顶文件（`supervisor_wake.py` 400/400、`submit.py` 720/720、`dispatch.py` 789/791、`drawing.py` 1675/1676 等）迁移后**行数净减**。
   - **治理面**：纯合法升版 `DRW-0064 rev4` 会触发 `REQ-37` 强制重钉最新 `PRD rev54` + `ARCH rev76` + `impact@2` + `doc_review` 全链传染，且 `C-01` 跨机遗失原红证与 `git archive HEAD` 评审快照限制在现行规则下构成硬死锁。推荐采用**最小、显式、可审计的操作员授权绕过**：先提交 Batch 0（`review_lenses.py` >64 KiB 大 diff 提示词链接化）破除 1 MiB 墙，再在 `DRW-0064 rev3` 下凭显式授权放行 3 个漏声明联动文件（`review_channel.py`、`arch_register.py`、`milestones.py`）并诚实登记 `C-01` 原红证为 `operator-waived`，按 Batch 1→4 渐进接管并最终用 AST + 运行时写边门封死全部直写旁路。

---

## 2. 已证实事实与根因

### 2.1 代码与账本已证实事实

1. **存量写点规模**：[`tests/test_ledger_time_view.py`](file:///F:/codist/tests/test_ledger_time_view.py#L6383-L6440) 的 `registered_writes` 已登记 `src/codist/` 内 **19 个模块、55 个 `(file, scope, method)` 账本写点（60 处调用）**，外加 [`_ledger_recover.py`](file:///F:/codist/src/codist/_ledger_recover.py#L182) `_append_recovered`（恢复事件直写）与 [`ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py#L210) `rotate`（段轮转写 `HEAD.json`）。
2. **17 处写路径缺陷同源清单**：
   - **本轮评审 `F-01`–`F-04`（4 处）**：
     - `F-01` [`dispatch.py`](file:///F:/codist/src/codist/dispatch.py#L468-L534)：`_request_gates` 锁内取得 `visible` 后，调用 `impact_gate(root, spec, now=now)` 在 L477 重新打开 `Ledger(root).verified_events()` 读物理全链。
     - `F-02` [`supervisor_wake.py`](file:///F:/codist/src/codist/supervisor_wake.py#L237-L253)：`_poll` 在生效前历史屏障后写入仍不可见的 `dispatch.ended`，未核写后可见性即清空 `self.active = None`、结算 `budget.json`、累计 `stall.json` 或调 `request_stop()`；L99 `_finish_budget` 亦读物理全链判孤儿；且 [`tests/test_ledger_time_view.py`](file:///F:/codist/tests/test_ledger_time_view.py#L3759) 把该错误抢跑写成了期望断言。
     - `F-03 / P-10` [`review.py`](file:///F:/codist/src/codist/review.py#L1311-L1343) + [`review_channel.py`](file:///F:/codist/src/codist/review_channel.py#L725-L762)：`command_tick` 锁外调 `backoff()`（读 `review-clock.json` 及物理全链 `_already_dispatched`），随后循环逐条进锁调 `_append_event`，既存在并发双写 `review.requested` 的 TOCTOU 竞态，又出现 `review-clock=10:01` 放行但账本时钟盖章 `10:00 < next_due` 的时间倒挂。
     - `F-04` [`grant.py`](file:///F:/codist/src/codist/grant.py#L186-L195)：`GrantCli.revoke` 用 `now, visible, _ = self.ledger.gate_view()` 丢弃 `physical`，不做 `classify_suffix` 亦无 `expected_head` CAS，屏障后同截止时刻重入重复追加 `grant.revoked`。
   - **第四次止损探针 `P-01`–`P-09`（8 处独立缺陷）**：
     - `P-01` [`activation.py`](file:///F:/codist/src/codist/activation.py#L117-L135)：`activate` 默认锁外读 `clock.utc_now()`，锁内读物理 `verified_events()`，无 `gate_view`、`visible_prefix`、`classify_suffix`、`expected_head` 与写后可见性校验。
     - `P-02` [`drawing.py`](file:///F:/codist/src/codist/drawing.py#L1299-L1329)：`reopen_drawing` 锁内读物理全链，允许重开屏障后尚未可见的 `drawing.closed`。
     - `P-03a / P-03b` [`submit.py`](file:///F:/codist/src/codist/submit.py#L471-L489) & [`submit.py`](file:///F:/codist/src/codist/submit.py#L534-L575)：`handoff_p2` 读物理全链；`accept_p2` 丢弃 `gate_view()` 的 `visible`/`physical`，且在 L572 **先改写 `reviews/P2-DEBT.json` 再在 L573 `store.append("note.closed")`**，追加失败时债表已脏且无回滚。
     - `P-04` [`registration_transaction.py`](file:///F:/codist/src/codist/registration_transaction.py#L51-L54)：`_Transaction.__init__` 写死 `self._moment, _, self._events = ledger.gate_view()`，**主动丢弃 `visible` 并把物理全链暴露为 `tx.events`**，污染 `prd`、`arch`、`milestones`、`drawing` 四条注册写链与 `verify_receipt`。
     - `P-05` [`supervisor_preview.py`](file:///F:/codist/src/codist/supervisor_preview.py#L368-L378)：`custom_dispatch` 仅在 `pin is not None` 时调 `gate_time`，L375 漏传 `physical=locked_all` 给 `_drawing_closed_reason`，L376 先落盘 `prompt.md`，L377 仍用外生 `at.isoformat()` 盖章。
     - `P-06` [`dispatch.py`](file:///F:/codist/src/codist/dispatch.py#L374-L409)：`dispatch.end` 与 `_check_existing` 读物理 `verified_events()`，无 `gate_view`/`classify_suffix`。
     - `P-07` [`review_debt.py`](file:///F:/codist/src/codist/review_debt.py#L1572-L1609)：`argue` 锁内读物理 `_write_history()`，屏障后提前把 `P2-DEBT.json` 改为 `argued` 并返回不可见事件。
     - `P-08` [`ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py#L316-L353)：`_record_review_fact`（`record_grant`/`record_waiver`）用未验链的物理 `find_event` 做幂等短路，直接泄露屏障后不可见事件。
     - `P-09` [`drawing.py`](file:///F:/codist/src/codist/drawing.py#L1136-L1152)：`record_evidence_waiver` 在 L1136 锁外读物理 `events`，进锁后（L1149）未重取 `gate_view` 而是继续用锁外旧物理视图调 `evidence_waiver.decide`。
   - **本次全仓排查新增发现 `N-01`–`N-05`（5 处）**：
     - `N-01` [`ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py#L28-L56) & [`L283-L286`](file:///F:/codist/src/codist/ledger_store.py#L283-L286)：`Ledger.append` 内部的 `_approve_ratchet` 与 `_approve_provisional` 直接消费物理 `events`，未按 `final_at` 切 `visible_prefix`，屏障后隐藏的 `grant.recorded` 或 `arch.registered` 可越权放行棘轮扩容或临时模块。
     - `N-02` [`supervisor.py`](file:///F:/codist/src/codist/supervisor.py#L252-L254)：`record_adjudication` 虽算出 `prefix` 选段，却把物理全链 `events` 传给 `evaluate_authority` 与 `_verify_terminal_envelope`（后者调 `terminal_envelope_coordinates(events, target)` 扫原始全链）。
     - `N-03` [`supervisor_queue.py`](file:///F:/codist/src/codist/supervisor_queue.py#L386-L390) + [`supervisor.py`](file:///F:/codist/src/codist/supervisor.py#L126-L140)：`queue.tick` 调 `activate(pending[0], now)` 后无条件把图从 `queue.json` 弹出；若 `drawing.activated` 落在历史屏障后尚不可见，队列已丢项但图纸仍未可见激活。
     - `N-04` [`prd.py`](file:///F:/codist/src/codist/prd.py#L528-L586)：`confirm(..., resign=True)` 在 L574 锁外取 `clock.utc_now()`，`_ensure_resign_event` 在锁外用物理 `find_event` 查重后再调 `append_planned` 并改写 `prd/PRD-0001.md`。
     - `N-05` [`drawing.py`](file:///F:/codist/src/codist/drawing.py#L418-L421)（与 `OP-04b` 印证）：注册豁免循环只比对 `f.get("code") == waive_code` 而不核 `finding_hash == expected_finding_hash`，同码多条阻塞项会被单张豁免连带放行。

3. **物理硬约束事实**：
   - **棘轮行数封顶**（[`arch/ratchet.json`](file:///F:/codist/arch/ratchet.json) 与默认 400 行顶）：`ledger_store.py` **423/423**、`supervisor_wake.py` **400/400**、`submit.py` **720/720**、`supervisor_preview.py` **400/400**、`supervisor_adhoc.py` **399/400**、`drawing.py` **1675/1676**、`dispatch.py` **789/791**、`closure.py` **1495/1500**、`review_debt.py` **1980/1985**。任何在调用点堆叠样板的方案都会撞碎行数上限。
   - **HostReview 1 MiB 硬顶与快照机制**：当前累计 diff 已达 `957,343 B`（prompt `1,001,741 / 1,048,576` 字符，仅余 `46,835` 字符）；且 [`review_channel._snapshot_code_dir`](file:///F:/codist/src/codist/review_channel.py#L769-L806) 通过 `git archive HEAD -- src/codist scripts/dispatch_session.py` 提取评审器代码——**未提交进本地 `HEAD` 的提示词瘦身代码在 HostReview 子进程中完全不会生效**。
   - **账本版本超前事实**：当前工作区账本已注册 `PRD rev54`（seq 2021）、`ARCH rev76`（seq 2022）、`plan rev43`（seq 2023）、`DRW-0065` 关图（seq 2065）以及全局文档评审生效事件 `doc_review_effective@1`（seq 2079）；而 `DRW-0064 rev3` 仍钉 `PRD rev53 / ARCH rev75 / plan rev42`。

### 2.2 五层结构性共同根因

| 根因层级 | 现行反模式 | 导致的失控后果 |
|---|---|---|
| ① 写口无契约 | `Ledger.append` 接收外部算好的 `payload` 与 `legacy_stamp(at)`，不绑定锁内视图令牌 | 41 处调用各自拼装锁、时钟和视图，漏一处即成 P1 |
| ② 三元组可丢弃 | `gate_view()` 返回裸 `tuple[datetime, list, list]`，允许 `_, _, events = gate_view()` | `registration_transaction` 丢 `visible`（`P-04`），`grant.revoke` 丢 `physical`（`F-04`） |
| ③ 子门二次开链 | 业务子门内部私自 `Ledger(root).verified_events()` 或 `store.find_event(...)` | 顶层锁内算好 `visible`，子门穿透回物理全链（`F-01`、`F-03`、`P-08`） |
| ④ 缺写后可见门 | 默认“物理 `append` 返回即代表当前时刻已生效”，立即改内存/债表/预算/队列 | 历史屏障下产生“幽灵结算”（`F-02`、`P-07`、`N-03`） |
| ⑤ 副作用无协议 + AST 门失明 | 先写 `P2-DEBT.json` 后写账本（`P-03b`）；AST 门只扫 `gate_view/legacy_stamp` 出现次数 | 完全不调 `gate_view` 的直写函数（`P-01/02/03a/06/07/08`）直接逃逸 AST 门 |

---

## 3. 全写入口清单

### 3.1 账本核心、恢复与注册事务底座（9 项）

| 入口 | 生产位置 | 写类型 | 当前锁点 | 当前视图来源 | 前件来源 | 幂等键 | CAS | 时间来源 | 写后验证 | 副作用 | 风险等级 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `Ledger.append` | [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L236-L299) | 账本核心落盘 + `HEAD.json` + 段轮转 | `self.locked()`（或 `locked=True` 继承） | `_write_history()` **物理全链** | 角色门 + schema + `_approve_ratchet/provisional`（**`N-01` 物理链**）+ `_approve_waiver` | 无（交上层） | 可选 `expected_head` | `_stamp_at`（生效后单次锁内读钟；生效前接收 `at`） | `rotate` 核物理头；无可见性核验 | 写 `ledger/current.jsonl`、`HEAD.json`、`archive/segment-*.jsonl` | **P0（核心汇点）** |
| `Ledger.append_planned` | [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L149-L155) | 账本包装写 | `with self.locked():` | `_write_history()` 物理链 | 仅转调 `append` | 无 | 无 `expected_head` | 生效后锁内读钟；生效前调 `planned_at` | 无 | 同 `append` | **P1** |
| `Ledger.record_grant` / `record_waiver` (`_record_review_fact`) | [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L305-L329) | 账本写（授权/评审豁免） | 查重在**锁外**；追加在 `append` 锁内 | `self.find_event` **未验链物理段扫描** | `ledger_core` 角色与形状 | `(type, payload_fields)` | 无 | 外生 `at` 或默认读钟（未走 `gate_view`） | 无（可返回屏障后隐藏事件） | 越权时写 `capability.denied` | **P1（已证实 `P-08`）** |
| `Ledger._record_denial` | [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L331-L343) | 审计留痕（`capability.denied`） | 继承当前锁 | `_write_history()` 物理链 | 角色越权触发 | 无（每次越权均记） | 无 | `at`（生效后传 `None` 走写钟） | 无 | 追加 `capability.denied` | 低（审计直写） |
| `Ledger.rotate` | [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py#L210-L234) | 账本段归档 + `HEAD.json` | `self.locked()` | `_scan()` + `_verify_scanned()` | `len(current) >= SEGMENT_LIMIT` | 段序号 `segment-NNNN` | `O_EXCL` 创段 + `_write_head` 原子替换 | 不产事件 | 重写 `HEAD.json` | 移动 `current.jsonl` → `archive/` | 低 |
| `_append_recovered` (`recover_ledger`) | [_ledger_recover.py](file:///F:/codist/src/codist/_ledger_recover.py#L142-L230) | 坏尾截断 + `system.recovered` | `store.locked()` | 物理段扫描 + 坏尾前缀校验 | 检测到半行/坏 UTF-8/断尾 | `(truncated_from_seq, byte_offset)` | 锁内重写 `current.jsonl` + `_write_head` | `compute_write_effective_at`（生效后）或 `format_utc_ms` | 写后整链 `verify` | 截断坏尾、更新 `HEAD.json` | 中（底层恢复特权） |
| `registration_transaction.begin` / `_Transaction.append` | [registration_transaction.py](file:///F:/codist/src/codist/registration_transaction.py#L46-L216) | 四类制品注册事务底座 | `ledger.locked()` | **`P-04`：`gate_view()` 丢弃 `visible`，暴露 `physical` 为 `tx.events`** | `tx.verify_receipt`（消费了物理 `tx.events`） | 由各注册器判 | 无显式 `expected_head`（持锁内单次提交） | `gate_view()[0]` → `legacy_stamp` | 无写后可见性标志 | 锁定候选制品字节快照 | **P0（已证实 `P-04`）** |
| `worker_runtime.authorize_worker_request` / `append_worker_event` | [worker_runtime.py](file:///F:/codist/src/codist/worker_runtime.py#L330-L367) | worker 权限门 + 事件追加 | 由调用方传 `locked` | 无（依赖调用方传 `current_task`/`registered`） | `require_role` 静态矩阵 | 无 | 无 | 透传调用方 `at` | 无 | 拒绝时先写 `capability.denied` 再抛错 | **P1（依赖上层视图）** |
| `supervisor_lease.record_capability_denied` | [supervisor_lease.py](file:///F:/codist/src/codist/supervisor_lease.py#L242-L254) | 租约/督导越权审计留痕 | 已持锁走 `append(locked=True)`，未持锁走 `append_planned` | `_write_history()` | 租约或范围拒绝触发 | 无（审计追加） | 无 | `monotonic_writes` 走写钟，否则 `LEASE_TZ` | `suppress` 吞异常防掩盖主错 | 追加 `capability.denied` | 低（审计直写） |

### 3.2 PRD / ARCH / 里程碑 / 图纸 / 激活 / 授权写入口（14 项）

| 入口 | 生产位置 | 写类型 | 当前锁点 | 当前视图来源 | 前件来源 | 幂等键 | CAS | 时间来源 | 写后验证 | 副作用 | 风险等级 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `prd.confirm` / `_ensure_resign_event` | [prd.py](file:///F:/codist/src/codist/prd.py#L512-L586) | `prd.resigned` + 改写 `prd/PRD-*.md` | **锁外查重**，`append_planned` 锁内落账，**锁外改文件** | `ledger.find_event` 未验链物理段（`N-04`） | `signature_problems` + 摘要比对 | `(prd_id, rev, digest)` | 无 | L574 锁外 `clock.utc_now()` 或 `--at` | 无 | 原地改写 `prd/PRD-*.md` `confirmation`；越权调 `_record_identity_denial`（L257） | **P1（`N-04`）** |
| `prd.register_file` | [prd.py](file:///F:/codist/src/codist/prd.py#L408-L501) | `prd.registered` + 快照 + `prd/REGISTRY.json` | `registration_transaction.begin` | **`P-04` 物理 `tx.events`** + 物理 `ledger.find_event`（L448/460/487） | `_verdict` + `sources` 覆盖门 + `_review_gate` | `(prd_id, rev, prd_hash)` | 无 `expected_head` | `tx.moment` | `_ensure_event` 物理回读 | 写 `prd/PRD-*.revN.json`、`prd/REGISTRY.json` | **P1（`P-04`/`P-08`）** |
| `arch_register.register_file` / `_commit_registration` | [arch_register.py](file:///F:/codist/src/codist/arch_register.py#L376-L465) | 快照 + `arch.registered` | `registration_transaction.begin` | **`P-04` 物理 `tx.events`** + L356 `_event_registrations` 重读账本 | `load_text` + `check_block` + `arch_ratchet` + `_placeholder_findings` | `(arch_id, rev, arch_hash)` | 无 `expected_head` | `tx.moment` | 无 | **先写** `arch/ARCH-*.revN.md` 快照，再 `tx.append`（`ADR-014`） | **P1（`P-04`）** |
| `milestones.main("confirm")` | [milestones.py](file:///F:/codist/src/codist/milestones.py#L786-L860) | `milestones.confirmed` + `docs/plan.milestones.json` | `registration_transaction.begin` | **`P-04` 物理 `tx.events`** | `check` + `upstream_pin_findings` + `arch_gate_report` + `_review_gate` | `next_rev(events)` 自增 | 无 `expected_head` | `tx.moment`（`--now` 仅加宽授权时点） | 无 | **先 `tx.append`**，再非原子 `write_text` 写 `plan.milestones.json`（L858） | **P1（`P-04` + 非原子写盘）** |
| `drawing.check_file(register=True)` / `_commit` | [drawing.py](file:///F:/codist/src/codist/drawing.py#L350-L496) | `drawing.validated` + `.revN.json` + `REGISTRY.json` + `OWNERS.json` + `archive/` | `registration_transaction.begin` | **`P-04` 物理 `tx.events`** | `validate_machine` + `revision_delta` + `fold_drawing_findings` + 豁免核验（**`N-05` 同码误豁免**） | `(drawing_id, rev, drawing_hash)` | L416 核候选源文件字节未漂移 | `tx.moment` | 无 | 代签改写 `drawings/DRW-*.md`，写 `.revN.json`、`drawings/REGISTRY.json`、`OWNERS.json`、`drawings/archive/` | **P1（`P-04`/`N-05`）** |
| `drawing.amend_file` / `_amend_commit` | [drawing.py](file:///F:/codist/src/codist/drawing.py#L797-L881) | `drawing.validated`（含 `reason`/`scope_change`）+ 派生物 | `registration_transaction.begin` | **`P-04` 物理 `tx.events`** | `amend_findings` + `candidate_receipt` | `(drawing_id, rev, drawing_hash)` | 锁内写 `.tmp` → `tx.append` → `os.replace` | `tx.moment` | 无 | 写 `.revN.json`、`drawings/REGISTRY.json`、`OWNERS.json`、`archive/` | **P1（`P-04`）** |
| `drawing_rituals.amend_apply` | [drawing_rituals.py](file:///F:/codist/src/codist/drawing_rituals.py#L211-L308) | 修正案注册 + `replace_bytes` + `task.activated` + `drawing.activated` | `registration_transaction.begin` 持同一把账本锁贯通 | `_preflight` 混用物理 `tx.events` 与 `_ordered_events` | `_preflight` 核在途为空、目标任务存在 | 注册幂等 + 激活追加 | 同一把锁内连续追加 | `tx.moment` | 无写后可见性校验 | 归档候选稿、覆盖 `drawings/DRW-*.md`、清理 `wake_packet.json` | **P1（`P-04` 传染）** |
| `drawing.record_evidence_waiver` | [drawing.py](file:///F:/codist/src/codist/drawing.py#L1125-L1154) | `evidence.waived`（或 `capability.denied`） | L1136 锁外读链跑子进程；L1145 `ledger.locked()` | **锁外旧物理 `events`** 在锁内 L1149 直接复用 | `_host_waiver` 重跑收据 + `evidence_waiver.decide` | 无（靠同快照 CAS） | `expected_head=waiver_head` | `gate_time(clock.utc_now)` | 无（可返回不可见事件） | 临时目录复跑证据，`_host_waiver` ContextVar 传递 | **P1（已证实 `P-09`）** |
| `drawing.close_drawing` | [drawing.py](file:///F:/codist/src/codist/drawing.py#L1215-L1275) | `drawing.closed` | 锁外准备豁免收据；L1234 `ledger.locked()` | `gate_view()` 取 `(gate_dt, visible, locked)` | `verify_drawing_close(visible)` + `classify_suffix` | `(drawing_id, rev, drawing_hash)` | `classify_suffix` 防冲突/重入（缺 `expected_head`） | `gate_dt` | 命中 `defer` 返回隐藏事件（未标 deferred） | 无文件副作用 | 中（需收口到 `write_tx`） |
| `drawing.reopen_drawing` | [drawing.py](file:///F:/codist/src/codist/drawing.py#L1295-L1331) | `drawing.reopened` | `with ledger.locked():` | **`P-02`：物理 `ledger.verified_events()`** | 查最新 `drawing.closed` + 有效 `grant.recorded` | 已重开则报错拒绝 | 无 `expected_head`、无 `classify_suffix` | 外生 `at`（未走 `gate_view`） | 无 | 无 | **P1（已证实 `P-02`）** |
| `drawing.rebuild_registry` | [drawing.py](file:///F:/codist/src/codist/drawing.py#L1370-L1405) | 重建 `drawings/REGISTRY.json` | 无账本锁 | `Ledger(root).verified_events()` | 核对已注册事件与归档快照 | 全量确定性投影 | `write_registry` 写盘 | 不产事件 | 无 | 改写 `drawings/REGISTRY.json` | 低（纯投影重建） |
| `activation.activate` | [activation.py](file:///F:/codist/src/codist/activation.py#L114-L136) | `drawing.activated`（或 `capability.denied`） | `with store.locked():` | **`P-01`：物理 `store.verified_events()`** | `_require_registered` + `_ensure_Milestone_open` | 当前已激活同图同版则幂等返回 | 无 `expected_head`、无 `classify_suffix` | L117 默认**锁外 `clock.utc_now()`** + `legacy_stamp` | 无（返回隐藏事件触发 `N-03`） | 无直接写盘（上层 `queue.tick` 弹队列） | **P1（已证实 `P-01`）** |
| `grant.GrantCli.record` | [grant.py](file:///F:/codist/src/codist/grant.py#L105-L133) | `grant.recorded` | 锁外预检；转调 `ledger.record_grant` | **`P-08`：物理未验链 `find_event`** | 授权字符串与 `expires_at > now` | `record_grant` 全字段匹配 | 无 | CLI `--at` 或锁外 `now_fn()` | 无 | 无 | **P1（`P-08`）** |
| `grant.GrantCli.revoke` | [grant.py](file:///F:/codist/src/codist/grant.py#L178-L197) | `grant.revoked` | `with self.ledger.locked():` | **`F-04`：`gate_view()` 丢弃 `physical`** | 在 `visible` 中匹配目标 `grant.recorded` | `visible` 内已撤销幂等返回（**漏后缀隐藏撤销**） | 无 `expected_head` | `gate_view()[0]` | 无 | 无 | **P1（已证实 `F-04`）** |

### 3.3 派工 / 提交 / 评审 / 评审债 / 里程碑收口写入口（14 项）

| 入口 | 生产位置 | 写类型 | 当前锁点 | 当前视图来源 | 前件来源 | 幂等键 | CAS | 时间来源 | 写后验证 | 副作用 | 风险等级 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `dispatch.request` / `_request_gates` | [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L389-L396) & [`L524-L545`](file:///F:/codist/src/codist/dispatch.py#L524-L545) | `dispatch.requested` | `store.locked()`（或上层 `locked=True`） | 锁内 `_write_gate` 取 `(now, at, visible, physical)`，**但 L533 `impact_gate` 二次开链读物理全链（`F-01`）** | `check_axes` + `_drawing_closed_reason` + `impact_gate` | `dispatch_id`（`_check_existing` 读物理链） | `classify_suffix`（缺 `expected_head`） | `_write_gate` → `legacy_stamp` | 无 | 无 | **P1（已证实 `F-01`）** |
| `dispatch._probe_request` | [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L574-L601) | `dispatch.deferred` 或 `dispatch.started` | 探针在锁外；L579 `store.locked()` | `_write_gate` 取 `( _, at, visible, physical)` | `_drawing_closed_reason` + `_check_start_time` | `dispatch_id` 生命周期状态机 | 无 `expected_head` | `_write_gate` | 无 | 无 | 中（需统一 `expected_head`） |
| `dispatch.end` | [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L399-L409) | `dispatch.ended` | `ledger.locked()`（或 `locked=True`） | **`P-06`：物理 `ledger.verified_events()`** | `require_initiator` + `dispatch_events`（允许消费隐藏 `started`） | `dispatch_id` | 无 `classify_suffix`、无 `expected_head` | 调用方直传 `at` | 无 | 调用前常伴随 `write_excerpt`（写 `dispatch-runs/<id>/excerpt.txt`） | **P1（已证实 `P-06`）** |
| `dispatch.once` / `_execute` | [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L648-L742) | `requested` → (`deferred` \| `started` → `ended`) + `excerpt.txt` | 三段独立加锁（请求锁、探针后启动锁、跑完后结束锁） | L675/694/700 `_check_existing` 读物理链；请求触发 `F-01`；结束触发 `P-06` | 路由轴 + 影响面门 + 生命周期序 | `(dispatch_id, fingerprint)` | 分段锁无跨段 head 校验 | `_write_gate` + `completion_at` | 无 | 锁外跑 worker 子进程；写 `dispatch-runs/<id>/excerpt.txt` | **P1（`F-01`/`P-06`）** |
| `dry_run.run` | [dry_run.py](file:///F:/codist/src/codist/dry_run.py#L346-L400) | 临时沙箱账本 + 仓内 `dispatch/<DRW>/dry-run.md` | 写 `dry-run.md` 时持真实 `store.locked()` | `_require_before_registration` 读物理 `verified_events()` | 图纸未注册 + 沙箱零改仓校验 | 覆盖同名 `dry-run.md` | 临时工作树快照比对 + 真实仓恢复防漏 | 必填参数 `at`（仅写 markdown） | 无 | 原子替换 `dispatch/<DRW>/dry-run.md` | 低（物理全链防晚干跑方向保守，建议统一视图） |
| `submit.handoff_p2` | [submit.py](file:///F:/codist/src/codist/submit.py#L462-L490) | `note.recorded`（worker P2 交接） | `with store.locked():` | **`P-03a`：物理 `_events(store)`** | `_require_active_dispatch` + 报告哈希核验 | `(dispatch_id, report_sha256, items)` | 无 `gate_view`、无 `classify_suffix` | 外生 `at`（未走 `legacy_stamp`） | 无 | 无 | **P1（已证实 `P-03a`）** |
| `submit.accept_p2` | [submit.py](file:///F:/codist/src/codist/submit.py#L525-L578) | 改 `reviews/P2-DEBT.json` + `note.closed` | `with store.locked():`（内嵌 `_p2_lock`） | **`P-03b`：读物理 `_events(store)`，`gate_view()[0]` 丢弃 `visible/physical`** | 匹配未关闭 `note.recorded` + 报告绑定 | `note_seq` 已关闭则幂等 | 无 `classify_suffix`、无 `expected_head` | `gate_view()[0]` 或外生 `at` | 无 | **先写 `reviews/P2-DEBT.json`（L572）再写账本（L573）** | **P0（已证实 `P-03b` 脏状态风险）** |
| `submit.register_code_review` / `begin_code_review` | [submit.py](file:///F:/codist/src/codist/submit.py#L648-L685) | `review.requested` | `store.locked()`（可继承上层锁） | `gate_view()` + `classify_suffix` | `task.completed` 可见且与报告/收据绑定 | `(target, dispatch_id, report_sha256)` | `expected_head` | `gate_dt` | 命中 `defer` 不重复写 | 无 | 低（T01 已修样本，可直接迁入 `write_tx`） |
| `submit.accept_code` | [submit.py](file:///F:/codist/src/codist/submit.py#L580-L646) | 验收门核验（返回放行字典供 `supervisor_wake._advance` 落 `task.accepted`） | 无（纯核验函数，调用方持锁或锁外预检） | `visible_prefix(_events(store), cutoff)` | 收据红证（**`C-01` 卡点**）+ `@2` 报告 P0/P1=0 + P2 入表核验 | 由上层 `task.accepted` 幂等 | 上层持锁重验 | `at` 注入 | 上层负责 | 不直接写盘 | 中（`C-01` 证据死锁点） |
| `review.command_request` / `_land` / `_append_event` | [review.py](file:///F:/codist/src/codist/review.py#L701-L711), [`L1285-L1308`](file:///F:/codist/src/codist/review.py#L1285-L1308), [`L1682-L1698`](file:///F:/codist/src/codist/review.py#L1682-L1698) | `review.requested` / `review.received` | `_append_event` 单次独立 `Ledger(root).append` | 锁外读物理账本判重，锁内无 `gate_view`/`classify_suffix` | 制品存在 + 评审报告校验 | `review_id`（锁外检查存在竞态） | 无 `expected_head` | `args.at` 或 `Ledger` 写钟 | 无 | `command_run` 先发布 `reviews/*.json` 及分片收据，再可选落账 | **P1（与 `F-03` 共用 `_append_event`）** |
| `review.command_tick` | [review.py](file:///F:/codist/src/codist/review.py#L1311-L1343) | 批量退避重派 `review.requested` | **锁外**调 `backoff`，循环内逐条独立加锁 `_append_event` | **`F-03 / P-10`：`review_channel.backoff` 锁外读物理链与 `review-clock.json`** | `attempt < 3` 且 `now >= next_due` 且未派发 | `dispatch_review_id`（锁外 TOCTOU 双写） | 无 | 判门用 `review-clock.json`/`--at`，盖章用账本写钟（可倒挂） | 无 | 追加 0..N 条 `review.requested` | **P0（已证实 `F-03 / P-10`）** |
| `review.command_waive` | [review.py](file:///F:/codist/src/codist/review.py#L1630-L1656) | `review.waived`（或 `capability.denied`） | 转调 `ledger.record_waiver` | **`P-08`：物理未验链 `find_event`** | 角色门 + 豁免理由/期限 | `record_waiver` 字段匹配 | 无 | `args.at` 或写钟 | 无 | 无 | **P1（`P-08`）** |
| `review_debt.argue` (+ `review.command_argue` / `argue_overdue`) | [review_debt.py](file:///F:/codist/src/codist/review_debt.py#L1562-L1615) & [review.py](file:///F:/codist/src/codist/review.py#L1885-L1910) | `finding.disputed` + 改 `reviews/P2-DEBT.json` + `.pending` | `with store.locked(), _p2_lock(root):` | **`P-07`：物理 `store._write_history()`** | P2 行存在 + 争议文档齐全 + `_filter_disputes` | `(review_id, finding_id)` | 双锁串行，无 `classify_suffix` | 外生 `at`（未走 `gate_view`） | 无（屏障后提前改 `P2-DEBT.json`） | 写 `reviews/<id>/argue/<fid>.md`、`.pending`、`reviews/P2-DEBT.json` | **P1（已证实 `P-07`）** |
| `closure.confirm` (`settle`) | [closure.py](file:///F:/codist/src/codist/closure.py#L1380-L1460) | `milestone.closed` + `docs/closure/<M>.json` | 锁外隔离沙箱复跑证据；`settle` 内 `with ledger.locked():` | `gate_view()`（显式 `--now` 时检验 `check_explicit_at` + `visible_prefix`） | `_confirm_gates` + `recheck(committed_at)` + `verify_red_timing` + `classify_suffix` | `(milestone_id, evidence_digest)` | 核物理 `head == data["ledger_head"]` 且工作树快照未变 | `gate_view()[0]` → `legacy_stamp` | `appended=True` 才写投影（但未核屏障后 `post_visible`） | 账本追加后原子替换 `docs/closure/<M>.json` | 中（结构最接近目标模型，缺 `post_visible` 与 `expected_head` 透传） |

### 3.4 督导常驻循环 / 唤醒 / 裁决 / 收敛 / 交接 / Adhoc 写入口（12 项）

| 入口 | 生产位置 | 写类型 | 当前锁点 | 当前视图来源 | 前件来源 | 幂等键 | CAS | 时间来源 | 写后验证 | 副作用 | 风险等级 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `supervisor_loop._reconcile_startup` | [supervisor_loop.py](file:///F:/codist/src/codist/supervisor_loop.py#L332-L353) | 冷启动孤儿对账：`dispatch.ended` / `dispatch.reconciled` + 补丁归档 | 锁外扫信封与 `git diff`；L344 `with store.locked():` | 锁外 `visible_prefix` + `classify_suffix`；锁内 `gate_view` 取 `(gate_at, _, physical)` 喂 `plan_startup` | `SupervisorReconcile.plan_startup`（内部按 `reconcile_at` 切可见前缀并防后缀重入） | `dispatch_id` 孤儿终态 | 锁内重算 `plan_startup`（缺 `expected_head`） | `gate_view(completion_at)` | 无 | 锁内写 `run/supervisor/patches/*.patch`；锁后写 `ops.jsonl` | 中（锁内写 patch 文件宜移至锁前内容寻址） |
| `supervisor_wake.start_dispatch` | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L365-L400) | `dispatch.requested` + `dispatch.started` + `inflight/*.json` + `budget.json` | L382 `with store.locked():` | `_write_history()` 核物理头未变（`head != run.head_hash` 即拒） | `worker.prepare` 预检 + 物理头精确相等 CAS | `dispatch_id` | 强 CAS：`physical_tail == run.head_hash` | `gate_view(lambda: at)` → `legacy_stamp` | 无（若屏障后不可见，`ActiveRun` 仍启动） | 写 `run/workers/<id>/prompt.txt`、`run/supervisor/inflight/<did>.json`、`budget.start_run`、提交线程池 | 中（屏障后派发需核 `post_visible`） |
| `supervisor_wake._poll` | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L226-L254) | 超时/强杀/静默回收写 `dispatch.ended` + 预算/失联结算 | L231 `with self.store.locked():` | `gate_view(lambda: at)` + `classify_suffix` | 进程取消完成且无隐藏终态 | `dispatch_id` | `expected_head` | `gate_at` | **`F-02`：未核 `ended` 在 `at` 是否可见即清 `self.active=None` 并结算 `budget`/`stall`/停机** | 改 `budget.json`、`stall.json`、`wake_packet.json`、`ops.jsonl` | **P0（已证实 `F-02`）** |
| `supervisor_wake._consume` | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L255-L295) | 正常信封收尾写 `dispatch.ended` + 终态推进 | L267 `with self.store.locked():` | `gate_view(lambda: at)` + `classify_suffix` | `plan_inbox_completion(visible)` | `dispatch_id` | `expected_head` | `action.event_at`（来自 `gate_at`） | L280 核 `self._visible(at)` 不可见则返回 `in_flight`（但若从 `_poll` L251 进入，`self.active` 已被提前清空！） | 结算 `budget.json`、`stall.json`、`wake_packet.json` | **P1（受 `F-02` L251 连带破坏）** |
| `supervisor_wake._advance` | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L296-L343) | `task.completed` → `review.requested` → `P2-DEBT.json` + `task.accepted` | 每步独立 `with self.store.locked():`（共 2 处锁块） | `gate_view(lambda: at)` + `classify_suffix` | 门禁子进程锁外复跑（L318）+ 锁内复核 `visible` + `accept_code` | `(target, step_event_type)` | `expected_head` | `stamp` (`gate_view`) | 依赖下一 tick 或同轮 `self._visible(at)` | L338 先调 `review_debt.add_rows` 写 `reviews/P2-DEBT.json` 再写 `task.accepted`（幂等补齐） | 中（`add_rows` 幂等，收口进 `write_tx` 更干净） |
| `supervisor_wake._task_event` / `_append_task_event` | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L344-L364) | `task.activated` | `with self.store.locked():` | `gate_view(lambda: at)` + `classify_suffix` | `next_route` 选出可激活就绪任务 | `(drawing_id, rev, task_id)` | `expected_head` | `stamp` (`gate_view`) | `defer` 时抑制重复追加 | 无 | 低（可直接迁入 `write_tx`） |
| `supervisor.SupervisorDryRunCli.record_adjudication` | [supervisor.py](file:///F:/codist/src/codist/supervisor.py#L230-L260) | 人工/督导裁决事件簇（`finding.adjudicated` / `proposal.decided` / `task.repairing` / `task.skipped` / `task.unblocked` / `grant.recorded` 等）+ `adj-*.json` | `with store.locked(), guard.store._runtime_locked():` | L237 扫物理段；**`N-02`：L252–254 把物理全链 `events` 传给 `evaluate_authority` 与 `_verify_terminal_envelope`** | 租约核验 + `ConvergenceAuthorityGate.evaluate_authority` + 终态信封核验 | `idempotency_key` / `req_fp`（`run/supervisor/adj-<sha>.json`） | `pending` → 账本追加 → `committed` 预写日志恢复协议 | `store.gate_time(read_time)` → `legacy_stamp` | 无写后可见性校验（屏障后隐藏事件仍写 `wake_packet.json`） | 写 `run/supervisor/adj-*.json`、`ops.jsonl`、`wake_packet.json`、`wake-delivered.json`、`submit.accept_code` | **P1（`N-02` + 缺 `classify_suffix`/`post_visible`）** |
| `supervisor.enforce_convergence_gate` & `_converge_guard` | [supervisor.py](file:///F:/codist/src/codist/supervisor.py#L261-L277) & [`L373-L382`](file:///F:/codist/src/codist/supervisor.py#L373-L382) | 自动止损 `task.blocked` + `wake_packet.json` | `with store.locked():`（`enforce` 同时持租约锁） | `enforce` L266 把物理 `_write_history()` 传给 `evaluate_task`（内部按 `now=at` 过滤）；`_converge_guard` L376 传 `aware_events_up_to` + `classify_suffix` | 连续失败波次 $K$ 触发止损 | `(target, blocked_code)` | `_converge_guard` 核 `live_head == runtime.head_seq` | `store.gate_time` | 命中隐藏 `task.blocked` 时复用 `hidden_blk["seq"]` | 写 `ops.jsonl`、`pending-wake-*.json`、`wake_packet.json`、`wake-delivered.json` | 中（两处重复逻辑，应收敛到同一 `write_tx`） |
| `supervisor.SupervisorCli._handover` | [supervisor.py](file:///F:/codist/src/codist/supervisor.py#L315-L338) | 租约轮转 `lease.json` + `supervisor.handover` | `with store.locked():`（内嵌 `guard.rotate` 的 `_runtime_locked`） | `store.gate_view()` 取 `(gate_dt, visible, physical)` | `HandoverPolicy.plan_commit(visible, physical)` | `(from_session, to_session, epoch+1)` | `plan_commit` 核后缀；L334 **先轮转仓外 `lease.json`**，L335 再写账本 | `gate_dt` → `legacy_stamp(plan.at)` | 无 | 改写 `$CODIST_HOME/runtime/<proj>/lease.json`、`ops.jsonl` | 中（`lease.rotate` 先于 `store.append`，若 `append` 失败租约已升 epoch） |
| `supervisor._verify_commit_lease` | [supervisor.py](file:///F:/codist/src/codist/supervisor.py#L29-L34) | 租约失配留痕 `capability.denied` | 已在 `store.locked()` 内 | `_write_history()` | 锁内复核活跃租约 `epoch`/`session_id` 漂移 | 无（审计追加） | 无 | `monotonic_writes` 走写钟，否则 `guard._at` | 无 | 追加 `capability.denied` 后重抛 `LeaseError` | 低（审计直写） |
| `supervisor_adhoc`（`_claim_write_slot` / `_start_tx` / `readonly end` / `_finalize_write_dispatch` / `_resume_locked`） | [supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py#L182-L198), [`L221-L307`](file:///F:/codist/src/codist/supervisor_adhoc.py#L221-L307), [`L343-L366`](file:///F:/codist/src/codist/supervisor_adhoc.py#L343-L366) | Adhoc 派工三事件、`capability.denied`、恢复 `drawing.activated` + `adhoc_state.json` + 仓外 `baseline/finalize` | `_state_locked` + `_with_ledger_lock` 双锁固定顺序 | `_start_tx` L264 `_has_dispatch_id` 查物理全链防撞 ID，权限查 `visible`；`_finish` 与 `_resume_locked` 均消费 `gate_view` + 后缀/写后可见性 | 排空态核验 + 写集快照审计 `_audit_changes_locked` | `dispatch_id` + `confirm_token` | `_resume_locked` 带 `expected_head`；`_start_tx`/`_finish` 持锁无 `expected_head` | `gate_time` / `gate_view` | `_resume_locked` L362 **已实现写后重算 `obs_vis` 不可见则暂停**（优秀范本！） | 写 `run/supervisor/adhoc_state.json`、`$CODIST_HOME/.../*.baseline|finalize|mirror.json`、`dispatch-runs/<id>/excerpt.txt` | 中（L362 是全仓写后可见性标杆，其余子块迁入 `write_tx` 即可减行） |
| `supervisor_preview.CustomDispatchValidator.custom_dispatch` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L345-L382) | `dispatch/custom/<id>/prompt.md` + `dispatch.requested` | L368 `with store.locked():` | **`P-05`：`pin is None` 时不调 `gate_time`；L375 `_drawing_closed_reason` 漏传 `physical=locked_all`** | `validate` + 禁写集核验 + 关图检查 | `dispatch_id`（`O_EXCL` 写 prompt + 账本查重） | 无 `expected_head` | **`P-05`：L377 用外生 `at.isoformat()` 而非 `gate_dt` 盖章** | 无 | L376 **先写 `dispatch/custom/<id>/prompt.md`**，L377 再调 `dispatch.request` | **P1（已证实 `P-05`）** |

### 3.5 纯文件 / 仓外状态副作用入口与测试夹具写入口（16 项）

> 下表不直接追加生产账本事件，但会改写受保护制品、债表、投影、评审证据、督导运行态或测试账本；若与账本视图脱节，同样会造成状态撕裂。

| 入口 | 生产位置 | 写类型 | 当前锁点 | 当前视图来源 | 前件来源 | 幂等键 | CAS | 时间来源 | 写后验证 | 副作用 | 风险等级 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `review_debt.add_rows` / `set_status` / `close_p2` | [review_debt.py](file:///F:/codist/src/codist/review_debt.py#L1617-L1855) | 改写 `reviews/P2-DEBT.json` | `_p2_lock(root)`（文件排他锁） | 无（纯表更新；由 `submit` / `supervisor_wake` / `review` 调用） | `validate_p2` schema 与状态转移闭集 | `(id, artifact)` | 锁内读改写 + 原子临时文件替换 | 调用方传入 `due`/`at` | `validate_p2` | 改写 `reviews/P2-DEBT.json` | **P1（被 `P-03b`/`P-07` 错误前置调用）** |
| `review.command_run` + `doc_review` + `review_channel.publish_run_files` | [review.py](file:///F:/codist/src/codist/review.py#L1420-L1625), [review_channel.py](file:///F:/codist/src/codist/review_channel.py#L716-L724) | 发布 `reviews/*.json`、分片收据、失败尝试 `reviews/attempts/*.fail.json` | `.publish.lock` + `rename_no_clobber` | `review_checks` / `review_inputs`（按 `visible_prefix` 读注册事实） | 受审材料哈希绑定 + 三栏/分片答卷本地验真 | 报告路径或内容哈希 | `rename_no_clobber` 禁覆盖既有正式报告 | 注入 `--at` 或评审通道时刻 | `verify_publication` 回读校验 | 写 `reviews/**`、`dispatch/<task>/review-runs/**` | 中（`review_channel.py:814/832` 含 `exec` 与进程内 monkey-patch，`OP-02/05` 必清） |
| `review_channel.HostReview` | [review_channel.py](file:///F:/codist/src/codist/review_channel.py#L1017-L1373) | 宿主评审桥：`review-result-<N>.json`、`.bridge-state.json`、`reviews/<did>[-rN].json` | `_req_lock` + 任务目录句柄钉死 | 构造时由 `worker.prepare` 钉住 `config_digest` 与 `HEAD` `code_commit` | `admit_review_request` + `BundleProducer` | `(dispatch_id, run_id, round)` | `request_sha256` + `request_sig` 防篡改 | 注入 `now` | `_probe_config_sha` + `bridge_report_allowed` | `git archive HEAD` 解包快照子进程跑 `codist.review`；写 `dispatch/<task>/**` 与 `reviews/**` | **P1（1 MiB 墙 + `HEAD` 快照约束）** |
| `supervisor_bundle.publish_bundle` / `BundleProducer` | [supervisor_bundle.py](file:///F:/codist/src/codist/supervisor_bundle.py#L220-L264) | 发布 `dispatch/<DRW>/<T>/task.diff` 与 `code-bundle.json` + 仓外签名状态 | `_PUBLISH_LOCKS` + `_pin_dir` 句柄链 | `_state.verified_ledger_events`（注：L147 未按 `at` 切 `visible_prefix`，直接取已验物理链定 active pin） | 工作树与回合基线 diff 非空 + `arch check` + 绿门隔离复跑 | `(task, dispatch_id, run_id, round)` | 写前备份 + 写后钉死句柄回读比对 + 漂移自动回滚（L228–237） | 注入 `at` | 钉死句柄二次回读 + 工作树指纹复核 | 写 `dispatch/<task>/task.diff`、`code-bundle.json` 及 `$CODIST_HOME` 宿主签名基线 | 中（L147 `_cumulative_events` 宜补 `visible_prefix`） |
| `worker.execute_prepared` | [worker.py](file:///F:/codist/src/codist/worker.py#L363-L420) | 写 `run/workers/<id>/**`、`receipt.json`、`run/inbox/<rid>.done.json` | 独占 `run_dir`（`exist_ok=False` / `open("xb")`） | 账本事件核对 `started` + 受保护核心树快照 `_snapshot` | 禁写集前后指纹零篡改 + `@2` 报告绑定 | `run_id`（`O_EXCL` 创建信封与收据） | `open("xb")` + 原子投递信封 | `started["at"]` + `completion_at` | `denylist.json` 审计 | 写 `run/workers/<id>/*`、`run/inbox/<rid>.done.json` | 低（边界清晰） |
| `supervisor_budget.SupervisorBudget` | [supervisor_budget.py](file:///F:/codist/src/codist/supervisor_budget.py#L213-L396) | 改写 `run/supervisor/budget.json`、`wake_packet.json`、`breaker_brief.md` | `budget.lock` + 目录句柄钉死 | 纯预算/熔断域状态（由 `supervisor_wake` / `intervene` 驱动） | `epoch` 单调 + `dispatch_id` 匹配 | `last_idempotency_key`（`intervene`） | `epoch + 1` + 原子 `.tmp` 替换 | 注入 `now_fn` | `_parse_run_state` 严格校验 | 写 `run/supervisor/{budget,wake_packet}.json`、`breaker_brief.md` | 中（受 `F-02` 上层误调用影响） |
| `supervisor_queue.SupervisorQueue` | [supervisor_queue.py](file:///F:/codist/src/codist/supervisor_queue.py#L310-L393) | 改写 `run/supervisor/queue.json` | `queue.lock` + `guard_queue_write`（防 Adhoc 写期改队列） | `_QueueRuntime.facts`（`aware_events_up_to`） | 图已注册、依赖拓扑无环、未激活/未关图 | `drawing_id` 去重 | `epoch + 1` + `NamedTemporaryFile` `os.replace` | `now_fn` | `N-03`：`activate` 后未核可见性即出队 | 写 `run/supervisor/queue.json` | **P1（`N-03` 与 `P-01` 联动）** |
| `supervisor_brief.BriefWriter` | [supervisor_brief.py](file:///F:/codist/src/codist/supervisor_brief.py#L374-L414) | 归档 `dispatch/briefs/YYYY-MM-DD[-NN].md` | `brief_wake_lock`（共享 `budget.lock`）+ `_pin_briefs_dir` | `extract_context`（已用 `visible_prefix`！） | `in_flight == False` + `assert_portable` 终盘脱敏门 | 同日序号 `01..999` `O_EXCL` | `O_CREAT \| O_EXCL` 绝不覆盖 | 注入 `now`（`Asia/Shanghai`） | `assert_portable` 零敏感词 | 写 `dispatch/briefs/*.md` | 低（合规良好） |
| `supervisor_preview.write_task_guidance` | [supervisor_preview.py](file:///F:/codist/src/codist/supervisor_preview.py#L225-L255) | 写 `dispatch/<DRW>/<T>/task_guidance.md` | 目录句柄钉死 + 原子替换 | `visible_prefix` 核活跃图纸任务 | 便携脱敏扫描 + 大小上限 | 同任务覆盖 | 原子 `.tmp` 替换 | 注入 `now` | 回读校验 | 写 `dispatch/<DRW>/<T>/task_guidance.md` | 低 |
| `arch_ratchet.rebuild` (`arch rebuild`) | [arch_register.py](file:///F:/codist/src/codist/arch_register.py#L468-L471) | 重建 `arch/REGISTRY.json`（及棘轮投影） | 无账本锁 | `Ledger(root).verified_events()` | 核对 `arch.registered` 与 `arch/*.revN.md` 快照哈希 | 全量确定性投影 | 原子替换 | 不产事件 | 无 | 写 `arch/REGISTRY.json` | 低（纯投影重建） |
| `plan.main("--write")` & `rebind.main("--apply")` | [plan.py](file:///F:/codist/src/codist/plan.py#L136-L171), [rebind.py](file:///F:/codist/src/codist/rebind.py#L156-L167) | 生成 `docs/PROGRESS.md`；机械重绑未确认候选图/干跑结论 | **均持 `Ledger(root).locked()`**！ | `plan_inputs.derive` / `verified_events()` | `rebind` 锁内重算 `changes == checked` CAS | 字节幂等 | `rebind` 锁内二次复算防漂移 | 无墙钟（纯派生） | `check_progress` 逐字节核对 | 写 `docs/PROGRESS.md` 或 `dispatch/<DRW>/*.md` | 低（锁纪律良好） |
| `impact.main("record --write")` | [impact.py](file:///F:/codist/src/codist/impact.py#L606-L609) | 写 `arch/impact/PRD-*__ARCH-*.revN.json` | 无锁 | `Ledger(root).verified_events()` | `validate_record` + diff 摘要校验 | `(pair, revision)` | `arch_impact.write_record` | 必填 `--at` | 无 | 写 `arch/impact/*.json` | 低 |
| `sources` (`init` / `baseline --write`) & `claims` (`init --write`) | [sources.py](file:///F:/codist/src/codist/sources.py#L308-L319), [claims.py](file:///F:/codist/src/codist/claims.py#L130-L165) | 写 `reqdiscuss/<proj>/coverage.json`、`anchor-baseline.json`、`claims.json` | 无锁（需求阶段单写者工具） | 文件系统扫描 `reqdiscuss/**/*.md` | 增量只增不删（`claims --reset` 强索 `operator@` 凭证） | 锚点 ID / 条款 ID | `claims_store.save` 原子 `.tmp` 替换（`sources._init` 直接 `write_text`） | 无墙钟 | `sources/claims check` | 写 `reqdiscuss/**` | 低 |
| `note` (`post` / `poll` / `handoff`) & `review_placeholder` (`write_placeholder` / `wake`) | [note.py](file:///F:/codist/src/codist/note.py#L198-L399), [review_placeholder.py](file:///F:/codist/src/codist/review_placeholder.py#L437-L461) | 写 `inbox/note-*.json`、水位/唤醒/接手日志、`reviews/*.placeholder.json` | `_WRITE_LOCK` / `_QUEUE_LOCK` + `os.link` `O_EXCL` | 文件系统 `mtime/size` | schema 校验 | `note_id`（硬链接防覆盖） | `os.link` 原子排他发布 | 注入 `at` / `now` | 水位延迟推进防丢 | 写 `inbox*`、`reviews/*.placeholder.json` | 低 |
| `bootstrap.init_skeleton` | [bootstrap.py](file:///F:/codist/src/codist/bootstrap.py#L54-L87) | 初始化空仓目录与 `OWNERS.json` | 无 | 文件系统存在性 | 已存在文件一律不覆盖 | 目录/文件存在即幂等跳过 | `if not exists()` | 无墙钟 | 无 | 建空目录与初始 `OWNERS.json` | 低 |
| `tests/registration_support.fixture_append` | [registration_support.py](file:///F:/codist/tests/registration_support.py#L11-L40) | 测试专用历史注册种子直写 `current.jsonl` + `HEAD.json` | `ledger.locked()` | `ledger.verified_events()` | **硬校验 `ledger.dir.parent != repo_root`** 且仅限 `REGISTRATION_EVENTS` + 打标 `registration_fixture="true"` | 无（测试种子构造） | 持锁直写 | 显式 `at` 或 `utc_now_ms()` | 无 | 仅写临时测试目录账本 | 低（保留测试种子隔离门） |

---

## 4. 目标架构：唯一权威写事务门禁（`Ledger.write_tx`）

### 4.1 模块归属与单一分层（遵守 R1/R2/R3/R4/R11）

不造跨层大泥球，严格落在 `ARCH-0001` 既有 **`ledger` 组件**的两层内（**零新增模块 ID、零新增跨层依赖边**）：

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 上层全部 19 个业务写模块（cli / service / io）                             │
│ 唯一允许的写入口：with store.write_tx(...) as tx: ...                     │
│ （禁止直接调底层落盘；禁止用 _ 丢弃 visible/physical；禁止锁内开新 Ledger）│
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ IO 事务执行层：src/codist/ledger_store.py + src/codist/_ledger_recover.py│
│ (component="ledger", layer="io"；已互引，合计释放 ~170 行棘轮空间)         │
│ - Ledger.write_tx(...) -> WriteTxSession                                │
│ - 独占持有 OS 文件锁、读取并校验物理链、锁内单次读钟、expected_head CAS    │
│ - 锁内内置批准门（_approve_ratchet/_approve_provisional 统一改吃 visible） │
│ - 物理追加 current.jsonl + HEAD.json + 段轮转 + 计算 tx.post_visible      │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ 纯数据调用（零 IO / 零墙钟）
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 纯域契约层：src/codist/ledger_time_view.py                               │
│ (component="ledger", layer="domain"，现 207/400 行，余量 193 行)          │
│ - WriteView（不可解包命名对象：gate_at, visible, physical, head_hash）   │
│ - SuffixPolicy / SuffixDecision（四类后缀处置代数）                       │
│ - evaluate_write_gate(...) / verify_post_write_visibility(...)          │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 锁边界与“三阶段三明治”铁律（遵守 R18，严禁跨锁阻塞/子进程/二次开链）

任何写操作必须拆为严格有序的三段，**账本锁内只允许纯内存计算与本地追加 `fsync`**：

1. **Phase A（锁外准备，零权威判定）**：运行耗时子进程（如 `closure` 沙箱跑证据、`drawing.record_evidence_waiver` 宿主复跑、`supervisor_wake._advance` 跑注册门禁、`dispatch.once` 通道探针与 worker 执行、`supervisor_loop._reconcile_startup` 采集 `git diff`）、或预写**内容寻址不可变快照**（文件名含内容哈希或绑定版本，重复写幂等无害）。
2. **Phase B（`with store.write_tx(...) as tx:` 锁内原子事务）**：
   - **禁止事项**：锁内严禁网络 `await`、严禁 `subprocess`、严禁 `time.sleep`、严禁调用任何会二次打开 `Ledger(root)` 的无参读盘函数（所有子门必须接收显式 `events=tx.view.visible`）。
   - **锁嵌套固定全序**（消除死锁）：若需跨文件锁协同，全局唯一加锁顺序固定为：  
     `adhoc._state_locked` / `queue._locked` $\rightarrow$ **`ledger.locked()`** $\rightarrow$ `lease._runtime_locked` / `review_debt._p2_lock` / `budget._locked`。
3. **Phase C（锁后条件结算与投影刷新）**：
   - **铁律**：只有当 `tx.outcome.post_visible is True` 时，才允许推进“反映当前可见状态”的内存/运行态副作用（如清空 `wake.active`、结算 `budget.json`/`stall.json`、从 `queue.json` 弹出已激活图、把 `P2-DEBT.json` 推进为 `accepted`/`argued`、发停机 `wake_packet`）。
   - 若 `tx.outcome.status == "appended_hidden"` 或 `"deferred_hidden"`（生效前历史屏障导致事件时间戳早于屏障前缀最大时刻，在当前观察时刻尚不可见），调用方必须走统一的 **`DEFERRED_BEHIND_BARRIER` 分支**（保持 `in_flight` / 暂停推进，等时钟越过屏障的下一 tick 自然可见并幂等收敛）！这从架构上一次性根治 `F-02`、`P-07`、`N-03`。

### 4.3 `visible` 与 `physical` 的同时消费及四类 `SuffixPolicy`

1. **用命名只读数据类 `WriteView` 替代可解包三元组**：
   - `tx.view` 是 `WriteView(gate_at: datetime, stamp_iso: str, visible: tuple[dict, ...], physical: tuple[dict, ...], expected_head: str, monotonic: bool)`，**不实现 `__iter__`**，从语法上杜绝 `now, visible, _ = gate_view()` 或 `_, _, events = gate_view()` 的丢弃式解包！
   - `registration_transaction._Transaction` 直接包装 `WriteTxSession`：**`tx.events` 固定返回 `tx.view.visible`**（根治 `P-04`），物理链仅以 `tx.physical_events` 供后缀冲突检查读取。
2. **强制声明 `SuffixPolicy`（后缀存在 `physical[len(visible):]` 时的唯一分类规则）**：
   每个写入口进入 `write_tx` 时必须显式传入四类策略之一，缺省拒绝构造：
   - **`SuffixPolicy.IDEMPOTENT_RETURN(same_write, relevant)`**（用于 `close_drawing`、`closure.confirm`、`grant.record`、`grant.revoke`、四类制品注册）：
     - 后缀命中 `conflict`（`relevant` 为真且非 `same_write`）$\rightarrow$ 立即抛/返冲突码（如 `E_HEAD_MISMATCH`），**零读钟、零追加**；
     - 后缀命中 `same_write` $\rightarrow$ **零追加幂等短路**，标记 `status="deferred_hidden", post_visible=False`（根治 `F-04` 屏障后重复写 `grant.revoked`）；
     - `visible` 内命中既有幂等事件 $\rightarrow$ **零追加幂等返回**，标记 `status="replayed_visible", post_visible=True`。
   - **`SuffixPolicy.IDEMPOTENT_DEFER(same_write, relevant)`**（用于 `supervisor_wake` 全部状态推进、`_reconcile_startup`、`adhoc._resume_locked`、`review.command_tick`）：
     - 后缀命中 `same_write` 或 `relevant` $\rightarrow$ 本轮**零追加、零状态结算**，返回 `status="deferred_hidden"`（保持 `in_flight` / `suffix_deferred`）。
   - **`SuffixPolicy.UNIQUE_LIFECYCLE(same_id_pred)`**（用于新 `dispatch.requested`、`custom_dispatch`、`adhoc._start_tx`）：
     - 无论在 `visible` 还是 `physical` 后缀中，只要 `dispatch_id` 已存在（除非是受控恢复的 `pending_adhoc_write`），一律报冲突拒绝，防止屏障后撞 ID。
   - **`SuffixPolicy.AUDIT_APPEND_ONLY`**（**仅限** `capability.denied` 与 `system.recovered` 两个安全审计事件类型白名单；业务事件传入此策略直接抛 `ValueError`）。

### 4.4 锁内唯一原子执行顺序（10 步固定流水线）

在 `Ledger.write_tx` 内部，顺序硬编码为唯一路径，任何业务模块无法颠倒：

1. **获取排他锁**：获取 `ledger/.lock`（顶层写事务禁止重入篡改视图；嵌套辅助调用只能复用父 `tx` 对象）。
2. **读取并验证物理链**：`physical = tuple(self._write_history())`，锁定物理尾哈希 `expected_head = physical[-1]["hash"] if physical else ZERO_HASH`。
3. **校验显式时间门**：调 `check_explicit_at(explicit_at)`——只要 `foundation_activated_seq(physical) is not None`（生效点已激活），任何传入非 `None` `explicit_at` 的生产调用立即以 `E_FIELD_OUT_OF_RANGE` 硬拒且**零读钟、零追加**。
4. **单次确定性算时（`gate_at`）**：
   - 生效后：在锁内**至多读一次** `clock_source()`，经 `compute_write_effective_at(observed, physical)` 算出单调不退的 `(gate_at, stamp_iso)`（同时作为判门时刻与事件盖章时刻，彻底消灭判门用 `10:01`、盖章用 `10:00` 的 `F-03` 倒挂！）；
   - 生效前：若有 `explicit_at` 则解析为 `gate_at`；否则在锁内单次读 `fallback_clock()` / `clock_source()`。
5. **派生唯一可见前缀**：`visible = tuple(visible_prefix(physical, gate_at))`。
6. **执行后缀分类门**：按声明的 `SuffixPolicy` 运行 `classify_suffix(physical, visible, ...)`；命中冲突即刻中止，命中隐藏同写即刻零追加短路。
7. **执行业务前件与可见幂等**：调用业务回调 `plan = decide_fn(tx.view)`——回调**只能拿到 `tx.view.visible` 与 `tx.view.gate_at`**；若 `visible` 已满足幂等，返回既有可见事件（零追加）。
8. **锁内内置领域批准门（统一消费 `visible`）**：对 `ratchet.allocated`、`arch.registered(provisional)`、`evidence.waived` 统一传入 **`list(visible)` 与 `stamp_iso`**（修复 `N-01` 与 `P-09`）。
9. **物理尾 CAS 与盖章落盘**：核对当前缓存尾哈希等于 `expected_head`，用第 4 步同源 `stamp_iso` 封装哈希链，追加 `current.jsonl` + `fsync` + 更新 `HEAD.json`（满段则 `rotate`）。
10. **写后可见性验真（`post_visible`）**：用 `visible_prefix(after_physical, observe_cutoff)` 检验新写入的 `seq` 是否全部可见，生成不可伪造的 `WriteOutcome(events, status, appended, post_visible, view)` 交回 Phase C。

### 4.5 文件副作用与账本事实的一致性/补偿协议

不搞脆弱的内存事后回滚，按副作用性质划分为三类确定性协议：

| 副作用类别 | 涵盖路径 | 原子顺序与崩溃恢复协议 |
|---|---|---|
| **Type-S：内容寻址/版本绑定不可变快照** | `arch/ARCH-*.revN.md`、`drawings/archive/*.revN.md`、`dispatch/custom/<id>/prompt.md`、`run/workers/<id>/prompt.txt`、`run/supervisor/patches/*.patch`、`dispatch-runs/<id>/excerpt.txt` | **先写快照（原子 `.tmp` + `os.replace` 或同哈希幂等跳过）$\rightarrow$ 再进 `write_tx` 落账**。因快照绑定版本号或 `sha256` 且同内容幂等，若落账拒绝，孤儿快照不被任何账本事件引用（无权威），或由 `try/except` 尽力清理临时新建文件。 |
| **Type-P：可重建索引与派生投影** | `prd/REGISTRY.json`、`prd/*.revN.json`、`arch/REGISTRY.json`、`drawings/REGISTRY.json`、`drawings/*.revN.json`、`OWNERS.json`、`docs/plan.milestones.json`、`docs/closure/<M>.json`、`docs/PROGRESS.md` | **先在 `write_tx` 落账（账本事件是唯一提交点）$\rightarrow$ 再用原子 `.tmp` + `os.replace` 写投影**（修复 `milestones.py:858` 的非原子 `write_text`）。若进程在落账后、写投影前崩溃，重跑同一命令命中 `IDEMPOTENT_RETURN` 时**无条件重刷投影文件**，或由 `rebuild` 从账本恢复。 |
| **Type-J：可变运行态/债务状态表** | `reviews/P2-DEBT.json`、`run/supervisor/{adj-*.json, adhoc_state.json, budget.json, stall.json, queue.json}`、`$CODIST_HOME/runtime/<proj>/lease.json` | **严禁“先改终态表、后写账本且无日志”（根治 `P-03b`、`P-07`、`N-03`）**：<br>① **`accept_p2` / `review_debt.argue`**：持 `(store.write_tx, _p2_lock)` 双锁——先在内存中校验 `validate_p2` 试算新表无误，**先落账本事件（`note.closed` / `finding.disputed`）**，再仅当 `outcome.post_visible` 为真时原子落盘 `P2-DEBT.json`；若崩溃或此前因屏障延迟，下次重入命中账本可见事件后幂等补齐 `P2-DEBT.json`。<br>② **`queue.tick` / `supervisor_wake._poll`**：仅当 `outcome.post_visible` 为真时才弹 `queue.json` 或清 `active` / 结算 `budget.json`。<br>③ **`record_adjudication` / `_handover`**：保留预写 `state="pending"` journal $\rightarrow$ `write_tx` 落账 $\rightarrow$ 写 `state="committed"` journal；`_handover` 改为先校验租约可轮转、锁内落 `supervisor.handover` 与轮转同持 `(store.locked, _runtime_locked)`，若写账本失败绝不提前推进仓外 `lease.json` epoch。 |

### 4.6 公开 API 兼容层（“兼容签名，绝不绕过门禁”）

- 保留旧公开 Python API 签名（`Ledger.append`、`Ledger.append_planned`、`Ledger.record_grant`、`Ledger.record_waiver`、`activation.activate`、`dispatch.request`、`dispatch.end`、`drawing.close_drawing`、`drawing.reopen_drawing`、`submit.handoff_p2`、`submit.accept_p2` 等），避免破坏既有调用方与历史测试导入。
- **底层收权**：把真正的物理写盘方法重命名为模块私有 `Ledger._commit_raw_unlocked(...)`，**仅允许 `WriteTxSession` 与 `_ledger_recover._append_recovered` 调用**。
- 公开的 `Ledger.append(...)`、`append_planned(...)`、`record_grant(...)`、`record_waiver(...)` 全部改为 **`self.write_tx(...)` 的薄兼容包装器**：
  - `record_grant` / `record_waiver` 改走 `write_tx(SuffixPolicy.IDEMPOTENT_RETURN(...))`，彻底废除锁外物理 `find_event`（修复 `P-08`）；
  - 直接调 `store.append(...)` 的外部旧测试夹具（生效前无 `drawing.activated(DRW-0064)`）仍自动走生效前分支（允许显式 `at`，单次读钟，保持旧回放逐字节一致）；一旦生效点激活，包装器同样强制执行锁内单调算时与显式 `at` 拒绝。
- **退役 `legacy_stamp` 样板**：因为 `write_tx` 内部根据 `monotonic` 自动处理生效前/生效后时间戳，散落在全仓 19 个模块中的 **41 处 `store.legacy_stamp(...)` 调用可全部退役删除**！

### 4.7 禁止 Monkey-Patch 与禁止直写旁路的机器检查

用“静态 AST 白名单门 + 运行时写边覆盖门”双重兜底，取代脆弱的字符串计数门：

1. **静态 AST 唯一写门检查（升级 `test_every_ledger_write_site_is_registered`）**：
   - 全仓（`src/codist/**/*.py`、`scripts/**/*.py`）扫描：
     - `_commit_raw_unlocked` 与 `ledger/current.jsonl` / `HEAD.json` 文件写打开**只允许出现在 `ledger_store.py` 与 `_ledger_recover.py`**；
     - 除 `ledger_store.py` 兼容壳外，**生产业务模块零直接调用 `.append(` / `.append_planned(`**——全部生产写点必须通过 `write_tx`（或包装了 `write_tx` 的 `registration_transaction.begin`）；
     - 扫描所有 `with ... write_tx(...)` 作用域内的 AST，**禁止在块内实例化 `Ledger(` 或调用 `.verified_events()` / `.find_event()`**（从语法上封死 `F-01` 类二次开链！）；
     - 禁止在 `src/codist/**/*.py` 中使用 `exec(`、`eval(` 或跨模块方法覆写 monkey-patch（同步落实 `OP-05`）。
2. **运行时写入口登记表与四场景矩阵强制覆盖门**：
   - 在 `ledger_time_view.py`（或测试基座）维护机器可读的 `WRITE_ENTRYPOINT_IDS` 常量（与每处 `write_tx(..., entrypoint_id="...")` 一一对应）。
   - 在测试套件运行期挂载轻量钩子统计实际触发的 `entrypoint_id` 集合，断言：**登记表 = AST 扫描到的全部 `write_tx` 站点 = 四场景（生效后时钟回拨、生效前历史屏障、同截止时刻重入、并发头推进 CAS）真实入口测试 100% 命中的站点**。新增任何写入口若不登记或未跑过四场景真实入口测试，单测直接红灯失败。

---

## 5. 分批实施与迁移（Strangler 5 批原子方案）

> **迁移总原则**：采用 Strangler（绞杀者）渐进迁移——**Batch 0 先破 1 MiB 评审墙 $\rightarrow$ Batch 1 立唯一写门禁并接管底层/注册底座 $\rightarrow$ Batch 2/3/4 按领域族接管全部 19 个写模块 $\rightarrow$ Batch 4 末尾合上 AST 禁直写闸门并退役 `legacy_stamp`**，绝不留下长期双轨。每批均可独立跑通单测、独立回滚。

### Batch 0：前置工具破墙——大基线 Diff 提示词链接化（解封 HostReview 1 MiB 上限）

- **目标与根因**：当前累计 diff `957,343 B` 距 HostReview `1,048,576` 字符上限仅余 `46,835` 字符；且 [`review_channel._snapshot_code_dir`](file:///F:/codist/src/codist/review_channel.py#L769-L806) 归档 `git archive HEAD`，必须先把已获操作员授权（`2026-12-09T21:46:40+08:00`）的大 diff 提示词链接化提交至本地 `HEAD`。
- **修改文件与行数预算**：
  - [`src/codist/review_lenses.py`](file:///F:/codist/src/codist/review_lenses.py#L368-L383)（现 **398/400** 行）：精简多行提示词常量拼接并在 `mode == "baseline"` 且 `len(diff) > 65536` 时，仅在发给 LLM 的 `prompt()` 快照副本中把内联 `diff` 替换为 `{diff_ref: {path, sha256, bytes_len}}`（**保留 `self.context["diff"]` 完整原文不变**，确保机器 `evaluate()` 行号与签名验真零退化），严格控制在 **≤ 400/400 行**。
  - `tests/test_review_lenses.py`：新增 `>64 KiB` baseline 链接化、`<64 KiB` 与 `delta` 原样内联、`evaluate()` 机器核验不变三组单测。
- **迁移入口**：评审提示词构造面（无账本写点变更）。
- **测试验证（待督导复跑验证）**：先写 `>64 KiB` 断言跑红（exit 1），实现后跑绿 `tests.test_review_lenses`、`tests.test_m6_review`、`codist.arch check`。
- **兼容与回滚**：报告 JSON schema、`code-bundle.json`、`task.diff` 磁盘字节 100% 不变；回滚只需 `git revert <Batch-0-commit>`。
- **准出条件**：`957 KiB` 级 baseline diff 构造出的 prompt 降至 `< 120 KiB`；提交入本地 `HEAD` 使 `git archive HEAD` 可见。
- **上游合同依赖**：不改 PRD/ARCH/plan；需操作员对独立前置工具提交的显式放行（已含在既有授权精神内，见 §7/§10）。

---

### Batch 1：建立 `Ledger.write_tx` 唯一写门禁 + 修复账本内嵌批准与注册事务底座（根治 `P-04 / P-08 / N-01`）

- **目标与根因**：一次性建好 `WriteView` + `SuffixPolicy` + `Ledger.write_tx`，修复 `Ledger` 内部 `_approve_ratchet` / `_approve_provisional` / `_record_review_fact` 的物理链泄漏（`N-01`、`P-08`），修复 `registration_transaction._Transaction` 丢弃 `visible`（`P-04`），并接管 `prd / arch_register / milestones` 注册写链。
- **修改文件与行数预算**：
  - [`src/codist/ledger_time_view.py`](file:///F:/codist/src/codist/ledger_time_view.py)（207/400 $\rightarrow$ **~315/400**）：新增 `WriteView`、`SuffixPolicy`、`WriteOutcome`、`evaluate_write_gate`、`verify_post_write_visibility`。
  - [`src/codist/_ledger_recover.py`](file:///F:/codist/src/codist/_ledger_recover.py)（231/400 $\rightarrow$ **~315/400**）：承接从 `ledger_store.py` 同层平移的 `_waiver_tree` / 锁内批准辅助与 `WriteTxSession` 执行体。
  - [`src/codist/ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py)（423/423 $\rightarrow$ **~395/423**，净减 ~28 行）：暴露 `Ledger.write_tx(...)`，将底层落盘收私有为 `_commit_raw_unlocked`，让 `append` / `append_planned` / `record_grant` / `record_waiver` 委托 `write_tx`，并使 `_approve_ratchet` / `_approve_provisional` 消费 `visible`。
  - [`src/codist/registration_transaction.py`](file:///F:/codist/src/codist/registration_transaction.py)（217/400 $\rightarrow$ **~245/400**）：`begin()` 内部进入 `ledger.write_tx`，`tx.events` 暴露 **`visible`**，`tx.physical_events` 供后缀冲突校验。
  - [`src/codist/prd.py`](file:///F:/codist/src/codist/prd.py)（792 行，棘轮上限 835）、[`src/codist/arch_register.py`](file:///F:/codist/src/codist/arch_register.py)（474 行，上限 500）、[`src/codist/milestones.py`](file:///F:/codist/src/codist/milestones.py)（886 行，上限 920）：消除注册链内物理 `ledger.find_event`（改查 `tx.events` + `SuffixPolicy`），修复 `prd.confirm --resign` 锁内查重（`N-04`）及 `milestones.py:858` 原子 `.tmp` 替换写盘。
- **测试验证（待督导复跑验证）**：
  - 红测：复现 `P-04`（屏障后隐藏 `arch.registered@3` 误阻断合法 `prd.register_file`）、`P-08`（`record_grant`/`record_waiver` 泄露隐藏事件）、`N-01`（屏障后隐藏 `grant.recorded` 越权批准 `ratchet.allocated`）、`N-04`（`prd.confirm --resign` 并发/屏障重入）。
  - 绿测与四场景矩阵：`tests.test_ledger_time_view`、`tests.test_prd*`、`tests.test_arch*`、`tests.test_milestones*`。
- **兼容与回滚**：`Ledger.append` 旧调用签名 100% 兼容；回滚可整体还原上述 7 个文件，零账本 schema 变更。
- **准出条件**：四类注册底座及 `Ledger` 公开写方法全部经 `write_tx` 跑通四场景矩阵，封顶文件零超限。

---

### Batch 2：接管图纸 / 激活 / 授权写族（根治 `F-04 / P-01 / P-02 / P-09 / N-03 / N-05`）

- **目标与根因**：将 `activation`、`grant`、`drawing`、`drawing_rituals`、`supervisor_queue` 全部切入 `Ledger.write_tx`，消灭锁外读钟、锁外旧视图复用与未可见即弹队列漏洞。
- **修改文件与行数预算**：
  - [`src/codist/activation.py`](file:///F:/codist/src/codist/activation.py)（156/400 $\rightarrow$ **~165/400**）：`activate` 改走 `store.write_tx(SuffixPolicy.IDEMPOTENT_RETURN)`，锁内读钟、核 `visible` 注册与关图前件、物理尾 CAS、返回 `WriteOutcome`（含 `post_visible`）。
  - [`src/codist/supervisor_queue.py`](file:///F:/codist/src/codist/supervisor_queue.py)（393/400 $\rightarrow$ **~396/400**）：`queue.tick` / `push_repair` 仅在 `activate` 确认 `post_visible=True` 时从 `queue.json` 弹出待建图（修复 `N-03`）。
  - [`src/codist/grant.py`](file:///F:/codist/src/codist/grant.py)（249/400 $\rightarrow$ **~245/400**）：`GrantCli.record` 与 `GrantCli.revoke` 统一走 `self.ledger.write_tx(SuffixPolicy.IDEMPOTENT_RETURN)`，同时消费 `visible` 与 `physical` 并加 `expected_head` CAS（根治 `F-04`）。
  - [`src/codist/drawing.py`](file:///F:/codist/src/codist/drawing.py)（1675/1676 $\rightarrow$ **~1660/1676**，净减 ~15 行）：
    - `record_evidence_waiver`（`P-09`）：锁外仅准备宿主重跑收据，锁内经 `write_tx` 用新鲜 `(gate_at, visible, physical)` 复核 `evidence_waiver.decide` + `expected_head=waiver_head` CAS；
    - `close_drawing` 与 `reopen_drawing`（`P-02`）：统一走 `write_tx`，`reopen_drawing` 只允许重开 `visible` 中已关之图并拦截后缀冲突；
    - `check_file(register=True)` L420（`N-05` / `OP-04b`）：豁免匹配增加 `finding_hash == expected_finding_hash` 精确绑定。
  - [`src/codist/drawing_rituals.py`](file:///F:/codist/src/codist/drawing_rituals.py)（309/400 $\rightarrow$ **~305/400**）：`amend_apply` 复用同一 `tx` 视图并删去 `legacy_stamp`。
- **测试验证（待督导复跑验证）**：
  - 红测：复现 `F-04`（屏障后 `grant.revoke` 重复落账）、`P-01 + N-03`（屏障后隐藏 `drawing.validated` 被提前 `activate` 及未可见弹队列）、`P-02`（屏障后隐藏 `drawing.closed` 被提前 `reopen`）、`P-09`（屏障后豁免读旧物理链）。
  - 绿测：`tests.test_m10_rituals`、`tests.test_m10_waiver`、`tests.test_drawing*`、`tests.test_grant*`。
- **准出条件**：`drawing.py` 行数 ≤ 1670（低于 1676 顶），本族全部入口通过四场景真实入口测试。

---

### Batch 3：接管派工 / 提交 / 评审 / 评审债写族（根治 `F-01 / F-03 / P-03a / P-03b / P-06 / P-07 / P-10`）

- **目标与根因**：彻底打通子门显式 `events=visible` 传递、单锁原子 `command_tick`，以及 `P2-DEBT.json` 与账本的“先账本后债表 + 可见性门禁”两阶段协议。
- **修改文件与行数预算**：
  - [`src/codist/dispatch.py`](file:///F:/codist/src/codist/dispatch.py)（789/791 $\rightarrow$ **~768/791**，净减 ~21 行）：
    - `impact_gate(root, spec, *, now, events)` 增加必传/优先消费锁内 `events=visible`（根治 `F-01`）；
    - `request`、`_probe_request`、`end`（`P-06`）、`_execute` 全部收束到 `store.write_tx`，删去 `_write_gate` 与 6 处 `legacy_stamp` 样板；`dispatch.end` 强制要求 `dispatch.started` 在 `visible` 中已成立且后缀无重复 `ended`。
  - [`src/codist/submit.py`](file:///F:/codist/src/codist/submit.py)（720/720 $\rightarrow$ **~706/720**，净减 ~14 行）：
    - `handoff_p2`（`P-03a`）改走 `store.write_tx`，仅认 `visible` 中活跃派工生命周期；
    - `accept_p2`（`P-03b`）改持 `(store.write_tx, _p2_lock)`：锁内只读 `visible` 中未关闭 `note.recorded`，先做内存 `validate_p2` 预检，**先落 `note.closed` 事件，再仅当 `post_visible=True` 时原子写 `reviews/P2-DEBT.json`**（重入命中可见 `note.closed` 时幂等补齐债表）；
    - `begin_code_review` 改调 `store.write_tx` 删去手工样板。
  - [`src/codist/review_debt.py`](file:///F:/codist/src/codist/review_debt.py)（1980/1985 $\rightarrow$ **~1976/1985**）：`argue`（`P-07`）改持 `(store.write_tx, _p2_lock)`，`_filter_disputes` 消费 `visible` + 后缀去重，**先落 `finding.disputed`，仅当 `post_visible=True` 时把 `P2-DEBT.json` 状态推进为 `argued`**。
  - [`src/codist/review_channel.py`](file:///F:/codist/src/codist/review_channel.py)（1373/1402 $\rightarrow$ **~1380/1402**）与 [`src/codist/review.py`](file:///F:/codist/src/codist/review.py)（2069/2090 $\rightarrow$ **~2078/2090**）：
    - `_already_dispatched` 与 `backoff` 支持可选传入锁内已验视图 `events=visible, physical=physical`；
    - `command_tick`（`F-03 / P-10`）先在锁外读取 `review-runs/*.json` 失败记录，随后进入**单次 `store.write_tx`**，以锁内统一 `gate_at`（生效前兼容 `args.at` / `review-clock.json` fallback；生效后拒绝 `--at` 并用唯一写钟 `gate_at` 同时判 `gate_at >= next_due` 与盖章！）结合 `visible` + `classify_suffix` 一次性追加全部到期 `review.requested`，彻底消灭双写 TOCTOU 与时间倒挂；
    - `_append_event`、`command_request`、`command_waive` 同步迁入 `write_tx`。
- **测试验证（待督导复跑验证）**：
  - 红测：复现 `F-01`（屏障后隐藏 `arch.registered` 误触发 `dispatch.once` 影响面阻断）、`F-03/P-10`（双线程并发 `command_tick` 双写 + `10:01` 判门/`10:00` 盖章倒挂）、`P-03a/b`（`accept_p2` 模拟 `append` 抛错时不污染 `P2-DEBT.json` + 屏障防穿透）、`P-06`（隐藏 `started` 不得 `dispatch.end`）、`P-07`（屏障后 `argue` 不提前改 `P2-DEBT.json`）。
  - 绿测：`tests.test_dispatch*`、`tests.test_m6_review`、`tests.test_worker_contract`。
- **准出条件**：`submit.py` ≤ 715/720、`dispatch.py` ≤ 780/791、`review_debt.py` ≤ 1982/1985；并发 `command_tick` 严格只产 1 条事件。

---

### Batch 4：接管督导常驻 / 唤醒 / 裁决 / Adhoc / 收口写族 + 合上 AST 终极封禁门（根治 `F-02 / P-05 / N-02`）

- **目标与根因**：完成最后一批督导与收口写模块迁移，修复 `F-02` 屏障后未可见即清运行态/停机（同步更正 `test_ledger_time_view.py:3759` 错误断言），退役全仓全部 `legacy_stamp`，启用 AST 禁直写门与运行时写边覆盖门。
- **修改文件与行数预算**：
  - [`src/codist/supervisor_wake.py`](file:///F:/codist/src/codist/supervisor_wake.py)（400/400 $\rightarrow$ **~386/400**，净减 ~14 行）：
    - `_poll`、`_consume`、`_advance`、`_task_event`、`start_dispatch` 5 处锁块全部换为 `self.store.write_tx(SuffixPolicy.IDEMPOTENT_DEFER)`；
    - **根治 `F-02`**：`_poll` 中写入 `dispatch.ended` 后，若 `not tx.outcome.post_visible`，**保留 `self.active` 不清空、不调 `complete_run`/`confirm_killed`、不写 `stall.json`、不调 `request_stop()`**，直接返回 `{"action": "in_flight"}`（与 `_consume` L280 语义完全对齐）；同时 L251 移入 `_finish_terminal` 可见性确认之后；L99 `_finish_budget` 改消费 `self._visible(at)`。
  - [`src/codist/supervisor_preview.py`](file:///F:/codist/src/codist/supervisor_preview.py)（400/400 $\rightarrow$ **~396/400**）：`custom_dispatch`（`P-05`）无条件走 `store.write_tx(SuffixPolicy.UNIQUE_LIFECYCLE)`，传入 `physical` 核关图、用 `tx.view.stamp_iso` 盖章并更新收据 `at`。
  - [`src/codist/supervisor.py`](file:///F:/codist/src/codist/supervisor.py)（400/400 $\rightarrow$ **~395/400**）：`record_adjudication`（`N-02`）把 `tx.view.visible`（而非物理 `events`）传给 `evaluate_authority` 与 `_verify_terminal_envelope`，并补齐 `SuffixPolicy` 与 `post_visible` 唤醒控制；合并 `enforce_convergence_gate` 与 `_converge_guard` 的重复追加样板；`_handover` 在双锁内与 `write_tx` 绑定。
  - [`src/codist/supervisor_loop.py`](file:///F:/codist/src/codist/supervisor_loop.py)（400/400 $\rightarrow$ **~396/400**）、[`src/codist/supervisor_adhoc.py`](file:///F:/codist/src/codist/supervisor_adhoc.py)（399/400 $\rightarrow$ **~388/400**）、[`src/codist/closure.py`](file:///F:/codist/src/codist/closure.py)（1495/1500 $\rightarrow$ **~1486/1500**）：统一迁入 `write_tx`，`closure.confirm` 增加 `post_visible` 为真才落 `docs/closure/<M>.json` 投影。
  - [`src/codist/ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py)：删除已零引用的 `Ledger.legacy_stamp` 方法（消除长期双轨！）。
  - [`tests/test_ledger_time_view.py`](file:///F:/codist/tests/test_ledger_time_view.py)：
    - 更正 L3759 `_matrix_wake_poll` 在 `historical_barrier` 场景下的断言（屏障后 `ended` 不可见时，当轮应返回 `{"action": "in_flight"}` 且保留 `wake.active`、零 `budget`/`stall` 提前结算；当时钟推进至越过屏障的 `other_t` 再 tick 时，零新写账本并完成 `channel_cooled` / `killed` 结算！）；
    - 上线 **AST 禁直写门**（业务模块零 `.append(` / `.append_planned(`、事务块内零二次 `Ledger(`）与 **全目录 100% 四场景运行时写边覆盖测试**。
- **准出条件**：全仓 55+ 账本写点 100% 收敛至 `write_tx`，`legacy_stamp` 调用数归 **0**，全部封顶文件行数 ≤ 上限，全量离线测试全绿。

---

## 6. 与 `OP-00`–`OP-09` 统一计划逐项对照

> 对照基准：[`docs/codist_optimal_remediation_plan.md`](file:///F:/codist/docs/codist_optimal_remediation_plan.md)（SHA-256 `29d007a5fda88a68b783f79e9faf77ea09a16c68af1d6b0bcc385d8b7d9d7746`）。

| 统一计划包 | 关系判定 | 对照结论与调整理由 |
|---|---|---|
| **OP-00**（冻结与恢复基线） | **保留（已完成前置）** | 只读基线冻结原则完全适用；本方案在此基础上把 `DRW-0064/T01` 作为首个地基收口包执行。 |
| **OP-01**（账本只追加 + 单调有效时间 + 时间门收口） | **吸收并前置（核心重叠）** | `OP-01` 明确依赖 `ledger_time_view` 作唯一时间源；本方案的 `Ledger.write_tx` 直接实现并超额完成了 `OP-01` 的写侧契约（含锁内单次读钟、可见/物理双视图、后缀分类与写后可见性）。`OP-01` 中“把历史迁移/重写彻底迁出生产模块”保留在后续独立包。 |
| **OP-02**（配置解析与评审通道执行真相统一） | **部分前置吸收 + 其余保留** | 本方案 Batch 0（`review_lenses.py` 大 diff 链接化）与 Batch 3（`review_channel.backoff` 锁内视图注入）直接打通 `OP-02` 的评审桥瓶颈；`OP-02` 中删除 [`review_channel.py:812-850`](file:///F:/codist/src/codist/review_channel.py#L812-L850) 的 `_EXEC_DIGEST_SRC` `exec(...)` 与 `_install_inproc_hooks()` monkey-patch **强烈建议随 Batch 3 或紧随 T01 后落地**，不仅消除双源配置漂移，还能为 `review_channel.py` 额外净减 ~35 行！ |
| **OP-03a / 03b / 03c**（上游切片 pin / 输入冲击锥 / 四点位失败闭合） | **保留并延期至 T01 合入后** | 正因为当前尚未实施完整切片豁免，若为 T01 升版 `DRW-0064 rev4` 会触发 `PRD rev54/ARCH rev76` 全链重钉传染（见 §7）；因此 T01 宜不升图版先合入写门禁，之后再实施 `OP-03` 解开上游演进枷锁。 |
| **OP-04a / 04b / 04c**（关图三路径 / 性质豁免 `drawing.py:420` / 门错裁决） | **吸收 `04b` 核心修复，其余保留** | 本方案 Batch 2 已直接顺手修复 `OP-04b` 点名的 [`drawing.py:420`](file:///F:/codist/src/codist/drawing.py#L420) 同码误豁免缺陷（`N-05`）及 `P-09` 豁免锁内视图刷新；其余关图/裁决契约保留在 `OP-04`。 |
| **OP-05**（真实代码行数棘轮、禁作弊 AST 门、二次分配死锁修复） | **强协同（吸收禁作弊纪律，延期扩容机制）** | 本方案严格遵守 `OP-05` 的“禁分号堆叠、禁删注释换额度、禁 `exec`/monkey-patch”纪律；由于 `Ledger.write_tx` 通过消除重复样板使所有封顶文件**净减行数**，本次收敛**不需要触发 `AC-210` 二次棘轮扩容**，从而完美绕开了 `OP-05` 指出的二次扩容死锁！ |
| **OP-06**（写集权限去白名单化 + 核心禁写表） | **保留（高度印证本轮根因）** | 第四次修复正是因为 `supervisor_adhoc` 的 8 路径白名单与图纸 `declarations.writes` 充当了硬白名单才卡死在 `review_channel.py`；在 `OP-06` 正式落地前，T01 通过操作员显式授权跨出声明写集（严守 `forbidden` 禁写集）即可对齐 `AGENTS.md` §6 口径。 |
| **OP-07a / 07b**（文档评审分片收据 / 代码本地 bundle + HostReview 桥） | **部分前置（Batch 0 破 1 MiB 墙），其余保留** | Batch 0 的 >64 KiB 大基线 diff 链接化直接修补了 `OP-07b` HostReview 桥在自举大任务上的 1 MiB 提示词溢出缺陷。 |
| **OP-08a / 08b**（督导租约/唤醒/在途恢复 / 轮次止损与临时通道） | **吸收写侧原子性与 `F-02` 修复，其余保留** | `OP-08a` 的在途对账、预算介入与唤醒一致性直接受益于 Batch 4 修复 `F-02`（屏障后未可见禁清 `active`/禁提前结算 `budget`）及 `_handover` 双锁原子化。 |
| **OP-09a / 09b / 09c**（M10A 逐笔清债 / **DRW-0064 收口顺序** / M10 终验） | **必须调整 `OP-09b` 顺序！** | `OP-09b` 原计划把整个 `DRW-0064` 放在 `OP-01`–`OP-08` 之后收口，**此顺序存在反向依赖矛盾**：`DRW-0064/T01` 是 `OP-01`–`OP-09a` 全部账本写入（注册、豁免、裁决、关图、收口）的底层事务地基。**必须拆分为两段**：① **`DRW-0064/T01`（全写入口统一收敛）立即前置为第 1 执行包**，合入 PR #6；② **`DRW-0064/T02`（任务谱系与 `BLOCK_CODE_TABLE@3`）保留在 `OP-08b / OP-09b` 位置**执行。 |

---

## 7. 合法性 / 绕过矩阵

> 遵照操作员指示：“尽量合法；不合法也可以；确定方案可行时可直接绕过 Codist 规则，但必须把绕过写得显式、可审计，不能把绕过伪装成合规。”

| 关键动作 | 当前 Codist 规则 / 合同 | 可否纯合法完成 | 纯合法路径与真实代价 | 推荐最小显式绕过点（若纯合法代价过高/死锁） | 授权类型与留痕方式 | 风险与回滚 | 影响面（PRD/ARCH/图/pin/账本/评审/PR #6） |
|---|---|---|---|---|---|---|---|
| **① Batch 0 提示词链接化在 HostReview 中生效** | `review_channel._snapshot_code_dir` 用 `git archive HEAD` 快照评审器；`AGENTS.md` §9 施工轮运行期禁同工作区写 Git | **可（分步合法）** | 在**无在途施工轮**（排空态）由督导先落地并 `git commit` Batch 0（仅 `review_lenses.py` + `test_review_lenses.py`），再开跑 T01 施工/评审。代价：PR #6 多 1 个独立前置工具 commit。 | 无需绕过（严禁在 worker 运行期写 Git；必须在排空态独立提交）。 | 援引既有授权 `operator@2026-12-09T21:46:40+08:00` 记入 commit message 与 `status.md`。 | 极低；`git revert` 单提交可回滚。 | 仅新增 1 个工具 commit 进 PR #6；不改 PRD/ARCH/图/账本。 |
| **② 修改 `DRW-0064 rev3` 未声明的联动写文件（`review_channel.py`、`arch_register.py`、`milestones.py`、`test_review_lenses.py`）** | `AGENTS.md` §6 允许禁写集内超声明写集并说明理由；**但** `supervisor_adhoc` `write_scope` 与 `ownership.judge_file`（[`ownership.py:745`](file:///F:/codist/src/codist/ownership.py#L745)）按图纸声明属主拦截 `E_SCOPE_DRIFT` | **理论上可升图版，但级联代价失控** | 纯合法需 `drawing amend` 升 `DRW-0064 rev4`；但因账本已有 `PRD rev54`、`ARCH rev76` 及 `seq 2079 doc_review_effective@1`，`REQ-37` 强制新图重钉 `PRD rev54 + ARCH rev76`，触发 `impact@2` 全量评估 + `DRW-0064 rev4` 分片 `doc_review` + 干跑重绑，极易陷入新死锁。 | **最小显式绕过（推荐）**：**不升 `DRW-0064 rev4`**；由督导在排空专属工作区按操作员专项授权执行写集（严守 `DRW-0064` `forbidden` 红线，绝不碰 `clock.py`/`channel_adapter.py`/`ledger/**` 等禁区）；发布 `code-bundle.json` 时如实将超声明文件列入 `code_facts.undeclared`，由评审 `break` 栏逐文件核查并给出 `P3` 知情记录。 | 操作员专项写集豁免授权 `operator@<ts>:t01-unified-write-gate-scope#DRW-0064/T01`；落 `grant.recorded` + `dispatch/DRW-0064/T01/report.md` 写集对照表。 | 低（文件均在 `forbidden` 外，且受 HostReview 全量审查）；`git checkout -- <files>` 可回滚。 | **不改 PRD/ARCH/图纸/pin**；账本记 1 条 `grant.recorded`；评审报告 `undeclared` 如实披露。 |
| **③ 新增模块 vs 复用既有 `ledger` 模块** | `arch_model.check_completeness` 要求 `src/codist/*.py` 每个非私有或已登记模块均在 `ARCH-0001.md` `modules[]` 中 | **复用既有模块 100% 合法** | 放入既有 `ledger_time_view.py` + `ledger_store.py` + `_ledger_recover.py`（均已登记在 `ARCH rev75/76` `ledger` 组件内），`arch check` 零违规、零代价！若新建 `ledger_write_gate.py`，则必须升 `ARCH rev77` 并跑过 `seq 2079` 全量 ARCH 基线文档评审。 | **无需绕过**（强烈推荐复用上述 3 个既有 `ledger` 模块；不新建未登记 `.py` 文件）。 | 无需额外绕过授权。 | 零风险。 | **零 ARCH 改动、零 pin 漂移**。 |
| **④ 封顶文件行数合规（R1 棘轮）** | `arch/ratchet.json` 与默认 400 行硬上限；`AC-210` 二次扩容存在单次分配死锁 | **100% 合法** | 通过 `Ledger.write_tx` 收拢样板 + 把 `ledger_store.py` 内部 50+ 行批准/快照辅助平迁至同层 `_ledger_recover.py`（余量 169 行），所有封顶文件行数**净减**，完全不需要申请棘轮扩容。 | **无需绕过**（严禁分号拼接或删注释凑行）。 | `arch check` 机器门直接验真。 | 零风险。 | 不改 `arch/ratchet.json`，不追加 `ratchet.allocated`。 |
| **⑤ 更正 `test_ledger_time_view.py:3759` 的 `F-02` 冲突测试断言** | `DRW-0064` `must_not`：“不得删断言/改判据换绿” | **合法（修错误测试预期）** | L3759 是前轮 worker 自己写错的测试（把屏障后不可见 `ended` 提前结算断言成了期望行为，直接被评审抓出 `F-02` P1）。将其改为“屏障前断言 `in_flight` + 零提前结算，越过屏障后再断言 `channel_cooled/killed` 完整结算”，断言强度只增不减。 | 无需绕过；在 `report.md` 与评审简报中显式说明 L3759 属于修复 `F-02` 缺陷对应的冲突断言更正。 | 评审 `@2` `biz`/`break` 栏显式复核。 | 零风险。 | 仅改 `tests/test_ledger_time_view.py`；AC-236 `c1–c4` 实名测试只增不减。 |
| **⑥ `C-01 / F-05` 历史原红证遗失下的 `submit.accept_code` 验收** | [`worker_receipt._verify_red_evidence`](file:///F:/codist/src/codist/worker_receipt.py#L381-L400) 硬核原 `C-01` `.out` 文件存在、哈希匹配且 `mtime_ns < impl_mtime_ns`；[`evidence_waiver.py:18`](file:///F:/codist/src/codist/evidence_waiver.py#L18) 不支持豁免红证缺失 | **纯机器路径已死锁，不可纯合法过门** | 原 `C-01-d0f2261c-unittest.out` 已在跨机迁移中物理遗失；任何重造旧红证或篡改 `mtime` 均违反 `AGENTS.md` §8「不伪造」铁律。 | **最小显式绕过（必选，操作员已授权）**：**绝不伪造旧 `.out` 文件**；保留 Batch 1–4 本次新采集的真实红测输出供人工与评审核验；在 T01 最终代码与 HostReview `@2`（P0/P1=0）全部通过后，由督导凭操作员豁免授权记录 `grant.recorded` + `note.recorded(kind="historical_red_evidence_waived")` + `operator.override` / 受控督导验收事件完成 `task.accepted`（或对 `worker_receipt` 增加仅认账本已验 `grant.recorded(scope.kind="red_evidence_waiver@1")` 的显式可审计豁免分支）。 | 操作员显式历史证据豁免授权（见 `2026-12-10T01:47:51+08:00` 节）；账本永久留痕 `grant.recorded` + `note.recorded`（写明遗失文件名与原记录 `sha256 af4ed40f...406`）。 | 若未来跑 `closure confirm` 复核 `closure_red_receipt`，需认同一条账本授权（见 §8）。回滚：撤销豁免事件或补跑独立修复图。 | 账本显式留痕 `operator-waived`，零伪造文件；不影响代码运行正确性。 |

---

## 8. 证据豁免与债务处置

### 8.1 `C-01 / F-05` 历史红证缺失的诚实登记协议（`operator-waived`）

1. **三不铁律**：
   - **不伪造**：不手工编写假 `.out` 文本凑哈希（物理上亦不可能碰撞 SHA-256 `af4ed40f...`）；
   - **不倒填**：不使用 `os.utime` / PowerShell 改写文件 `mtime_ns` 伪装“早于实现代码”；
   - **不冒充**：不把当前已经绿灯的 `C-02` 输出或临时注释业务代码跑出的假红输出冒充为 T01 初始 `C-01` 历史原红证。
2. **标准登记三件套（落账 + 落盘可复核）**：
   - **账本授权事件**：由督导录入一条 `grant.recorded`，`authorization` 绑定 `operator@2026-12-10T01:47:51+08:00:waive-c01-lost-red-receipt#DRW-0064/T01`，`reason` 如实载明跨机交接遗失原文件及 `gates.log` 历史登记摘要；
   - **账本备忘与收口衔接**：录入一条 `note.recorded`（绑定 `DRW-0064/T01`）并在 `dispatch/DRW-0064/T01/c01-operator-waiver.json` 固化结构化凭证（包含遗失原路径、原登记 `sha256`、操作员授权锚点、替代验证矩阵 `Batch 1–4` 的新红证路径与 `sha256`）；
   - **收口门一致性提醒**：注意 [`closure.py:1156`](file:///F:/codist/src/codist/closure.py#L1156) 在未来 `M10C` 里程碑收口时还会调 `closure_red_receipt.collect_red_evidence`。因此应在 `OP-04b / OP-09b`（或本次受控收口前）让 `worker_receipt` 与 `closure_red_receipt` **统一认账本中有效未撤销的 `operator@` 红证豁免 `grant.recorded`**，并在 `closure` 三栏报告中将其归入 **`waived`（豁免栏）而非 `verified`（实证栏）**，做到账实完全相符。

### 8.2 可临时降级为债务的缺口 vs 绝对不可绕过的安全底线

| 分类 | 具体条目 | 处置方式与清偿条件 |
|---|---|---|
| **可临时豁免 / 降级为债务的过程严谨性项** | ① `C-01` 初始跨机遗失红证；<br>② `DRW-0064 rev3` `declarations.writes` 未预列 `review_channel.py` / `arch_register.py` / `milestones.py` 3 个联动文件；<br>③ `review_channel.py` 存量 `exec` / `_install_inproc_hooks`（若不在 Batch 3 一并清除，可挂入 `OP-02` 清偿）；<br>④ 累计 `code-bundle` 包含多轮修复的 30+ 路径而非单轮净快照。 | 凭操作员显式授权放行，记入账本 `grant.recorded` 与 `docs/TODO.md`；分别在 **Batch 1–4 新采集真实入口红证**、`OP-06`（写集去白名单化）与 `OP-02`（通道执行单一真相）中彻底清偿。 |
| **绝对不可绕过的 6 条安全底线** | ① **账本哈希链、`prev_hash`、`HEAD.json` 与段完整性（`codist.ledger verify` = 0 错）**；<br>② **生效点后锁内单次读钟、单调 `effective_at`、硬拒外部显式 `at`**；<br>③ **前件只吃 `visible`、后缀冲突硬拒、物理尾 `expected_head` CAS、未可见禁结算运行态/债表**；<br>④ **零伪造测试输出、零删改 AC-236 实质断言、零 `skip`/`expectedFailure` 逃课**；<br>⑤ **严守核心禁写边界（不手改 `ledger/**`、`REGISTRY.json`、评审报告原文、`clock.py`、`arch_clock.py`、`process_tree.py`）**；<br>⑥ **正式 HostReview `@2` 独立评审 P0 = 0、P1 = 0**。 | **零豁免**：任一条不满足均不得验收、不得合入 PR #6。 |

---

## 9. 验收与止损

### 9.1 最终验收命令与测试矩阵（全部「待督导复跑验证」）

实施完成 Batch 0–4 后，必须按序跑通以下 7 道门禁（退出码均须为 `0`）：

1. **图纸原定绿门全集（AC-236 `C-02`–`C-08`）**：
   - `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time`
   - `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max`
   - `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner`
   - `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix`
   - `{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume`
   - `{python} -m unittest tests.test_m10_rituals tests.test_ledger_time_view`
2. **新增根治专项门（必须在 `test_ledger_time_view.py` 中实名落地并全绿）**：
   - **17 项历史缺陷回归集**：逐条覆盖 `F-01`–`F-04`、`P-01`–`P-10`、`N-01`–`N-05` 的真实入口正反例（含双线程并发 `review.command_tick` 屏障竞态测试、`accept_p2` 写账本失败零脏债表测试、`_poll` 屏障后 `in_flight` 保持与越障结算两步测试、`registration_transaction` 屏障下四类注册测试）；
   - **全写入口×四场景矩阵门**：覆盖 `WRITE_ENTRYPOINT_IDS` 全部生产写入口 × `{rollback, historical_barrier, same_cutoff_reentry, concurrent_head_advance}`，且运行时写边钩子断言 **覆盖率 = 100%**；
   - **AST 禁直写与禁动态补丁门**：断言业务模块零直调 `.append(` / `.append_planned(`、`legacy_stamp` 残留 = `0`、`write_tx` 块内零二次 `Ledger(`。
3. **架构、棘轮、时钟密封与规则一致性门**：
   - `{python} -m codist.arch check arch/ARCH-0001.md --root .`（核分层依赖无环、模块完整性、所有封顶文件行数 ≤ 上限、时钟密封无违规）
   - `{python} -m codist.rules check --root .`
   - `{python} -m codist.portability check --root .`（零本机绝对路径、主机名或凭据残留）
   - `{python} -m codist.ledger verify --root .`
4. **全仓离线回归全集**：
   - `{python} -m unittest discover -s tests -t .`（全量通过，零 `skipped` 篡改、零 `unexpectedSuccess`）
5. **独立通道正式累计 HostReview `@2`**：
   - 在干净排空态生成最新累计 `code-bundle.json`（确认链接化后 prompt `< 200 KiB`），经正式独立评审通道产出 `@2` 报告并校验 `{python} -m codist.review check <report>` 通过，且 **P0 = 0、P1 = 0**。

### 9.2 三项清零标准

- **P0/P1 清零标准**：最新正式 HostReview `@2` 报告中 `open` 状态的 P0=0、P1=0；P2 如有必须全部经 `handoff_p2` / `accept_p2` 合法登记入 `reviews/P2-DEBT.json` 且带明确 owner 与 due。
- **旧 finding 不复发标准**：`D-06ab8c23`、`D-5a38d9a2`、`D-8aace9bf` 三份正式报告中的全部历史 finding 以及 `r4` 止损报告中的 `P-01`–`P-10` 均有对应的真实入口回归测试常驻守护。
- **新旁路零遗漏标准**：`WRITE_ENTRYPOINT_IDS` 注册表、AST 扫描到的 `write_tx` 调用集、运行时四场景测试触发集三者集合严格相等（差集为空），且 `ledger_store.py` / `_ledger_recover.py` 之外不存在任何底层写链调用。

### 9.3 硬止损信号（出现任一条立即停机汇报，严禁硬闯）

1. **新跨禁区冲突**：发现任何修复动作需要触碰 `DRW-0064` `forbidden` 红线文件（如 `clock.py`、`arch_clock.py`、`arch_cas.py`、`channel_adapter.py`、`process_tree.py` 或受保护账本/注册表原件）。
2. **棘轮超限**：任一 `src/codist/*.py` 文件在不使用分号堆叠、不删有效注释的前提下超出 `arch/ratchet.json` 或 400 行上限。
3. **历史回放漂移**：生效前历史夹具回放（`PRE_T01_FULL_REPLAY`）或真实仓 `codist.ledger verify` 出现哪怕 1 字节的哈希或折叠结果漂移。
4. **提示词仍逼近上限**：Batch 0 落地后，累计 `code-bundle` 构造的评审 prompt 仍超过 `512 KiB`（安全水线，硬顶的 50%），或机器 `evaluate()` 因链接化丢失行号核验能力。
5. **同一批次连续两次自审未清零 P0/P1**：按收敛纪律立即停机，不进入第 3 次盲修循环。
6. **版本/账本状态异常**：工作区账本头、租约 `epoch` 或 Git `HEAD` 与督导开工前快照出现非预期并发推进。

---

## 10. 仍需操作员拍板的 A/B（共三项）

### 拍板 1：超声明写集（`review_channel.py` / `arch_register.py` / `milestones.py`）的合规路径
- **选项 A（强烈推荐）**：**不升版 `DRW-0064 rev4`**。凭操作员专项授权在 `DRW-0064 rev3` 禁写集（`forbidden`）安全边界内放行这 3 个漏声明联动文件（及 `test_review_lenses.py`），在 `code-bundle.json` `undeclared` 与评审 `break` 栏如实披露并记账本 `grant.recorded`。**优点**：彻底避开 `REQ-37` 强制重钉 `PRD rev54 + ARCH rev76 + seq 2079 doc_review` 的全链级联泥潭，立即聚焦根治代码。
- **选项 B**：走纯形式合法路径，先 `drawing amend` 升 `DRW-0064 rev4`，同步重钉 `PRD rev54` 与 `ARCH rev76`，跑完 `impact@2` 与新图分片 `doc_review` 后再改代码。**缺点**：前置仪式链路极长且随时可能踩中 `OP-03/OP-07a` 尚未修复的文档评审继承阻塞。

### 拍板 2：唯一写门禁的模块落点
- **选项 A（强烈推荐）**：**零新增模块**。纯域代数落 [`ledger_time_view.py`](file:///F:/codist/src/codist/ledger_time_view.py)（余量 193 行），IO 事务会话与锁内批准落同层已互引的 [`ledger_store.py`](file:///F:/codist/src/codist/ledger_store.py) + [`_ledger_recover.py`](file:///F:/codist/src/codist/_ledger_recover.py)（余量 169 行）。**优点**：100% 符合现有 `ARCH-0001` `ledger` 组件分层，`arch check` 直接全绿，零 `ARCH rev77` 基线重审成本。
- **选项 B**：新增独立文件 `src/codist/ledger_write_gate.py`，升级 `ARCH-0001` 至 `rev77` 并跑通 `seq 2079` 生效后的全量 ARCH 基线文档评审。**缺点**：督导此前尝试 `ARCH rev77` 已在 `a25848e0...fail.json` 触发评审继承阻断。

### 拍板 3：Batch 0（提示词链接化破 1 MiB 墙）与 `C-01` 历史红证豁免的落地方式
- **选项 A（强烈推荐）**：
  1. 在当前排空态先将 **Batch 0（`review_lenses.py` >64 KiB baseline diff 链接化 + 单测）作为独立前置工具 commit 提交入本地 `HEAD`**（使 `git archive HEAD` 对 HostReview 立即生效，并与业务写门禁改动清晰隔离）；
  2. 对遗失的 `C-01` 初始红证按 **§8.1 诚实登记 `operator-waived`（账本 `grant.recorded` + `note.recorded`）**，同时强制 Batch 1–4 每批在改实现前留存真实入口新红证。
- **选项 B**：不提交 Batch 0、不改 `review_lenses.py`，改为拆分并提前合入部分文件以重置 Git diff 基线来躲避 1 MiB 墙。**缺点**：拆碎未完成验收的 T01 违反单任务原子合入原则，且未来任何大范围重构仍会再次撞上 1 MiB 硬顶。
