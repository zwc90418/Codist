# DRW-0059/T02 累计终审新 P1 定向调查：时间投影、journal 重放与声明写集裁决

> 角色：只读独立调查 worker（未修改仓库源码、测试、账本、注册表、图纸、评审报告或运行状态；全部动态复现与原型实测均在仓外临时目录执行）。  
> 调查对象：`reviews/D-99c200b6c26242f39f45fb9e23d63f91.json`（针对累计包 `b67b8813645bde928e43b4d07f2205bfcb522a14636d1fc2d002dccb84cd80de` / `task.diff` `2f051fffd68ee6b9f345fcfcf040ae23f24b086006f08d21181c4dd3277a04e0` 的正式 `mode=baseline` `codist/review@2` 报告，结论 `fail`）。

---

## 结论

1. **真伪与定性总判**：
   - **F-01（P1，真缺陷）**：`src/codist/supervisor_resume.py:224-234` 的 `terminal_commit_time` 取**整本账本全事件**与当前观测时钟的最大值，经 `src/codist/supervisor.py:248,255` 赋给 `proposal.decided.at`。当账本存在无关超前事件（哪怕仅超前 `+3s`、完全处于 `src/codist/doctor.py:37` 的 `FUTURE_TOLERANCE = 5s` 合法容差内，或如 `tests/test_supervisor_resume.py:696` 超前 `+30m`）时，在 `t0` 提交的合法获准裁决被推迟到未来时点；下一 tick（`t0` 或 `t0+2s`）`src/codist/supervisor.py:127` 调 `aware_events_up_to` 将该 `proposal.decided` 过滤掉，冷启动继续返回 `trigger="propose_pending"`，违反 `drawings/DRW-0059.md:48`“下一次 tick 即消费该裁决”。
   - **F-03（P1，真缺陷；且方案 A 存在尾部无时区残留漏洞，应选方案 B）**：`src/codist/supervisor_authority.py:393` 在 r5 中把 `verify_journal_entry` 的时间检查扩成对**所有事件、所有动作**硬拒无时区 `at`，而普通裁决首次规划（`supervisor_authority.py:83,264,368`）通过 `_ordered_events` 跳过无时区历史记录并成功提交，导致同一幂等请求立即重放报 `E_FIELD_OUT_OF_RANGE`（`/journal` 冲突）。**仓外实测进一步证伪方案 A 的完备性**：若历史无时区记录恰好位于普通裁决前的账本末尾（`snap_seq < seq <= base_seq`），方案 A（仅检查 `snap_seq < seq <= base_seq`）在首次提交成功后重放**仍会报 `/journal` 冲突**；**方案 B**（重放对 `seq <= base_seq` 复用首次规划同一 `_ordered_events(..., now=rec_at)` 核对 `snap_seq`，仅对 `terminal_resume` 施加无时区硬拒）在中间、末尾、提交后三种无时区位置及终态裁决重放上全部零误伤。
   - **F-05 / F-06（P1，单纯以“未在 `T02.declarations.writes` 声明”定 P1 属评审误判/过度升级；但本轮诱因含真实行为外溢，且 `finding.adjudicated` 不能单独放行 `conclusion="fail"` 的代码报告）**：按 `prd/PRD-0001.md:2019`（REQ-161）、`:5710`（AC-187/c1）、`:329,2743`（REQ-16 / AC-170/c5）与 `dispatch/M10/defect-log.md:43`（B17），`declared` 仅作影响面评审基线，不作允许写集白名单。本轮被升 P1 的直接诱因是 `supervisor_authority.py:393` 与 `supervisor.py:255` 确实破坏了普通裁决重放与下一 tick 恢复行为（且收尾轮 `task_guidance.md` 覆盖掉了五文件授权说明）。督导可对旧报告 `D-99c200b6…` 记录 `finding.adjudicated` 作审计驳回留痕；但代码侧核实 `WakeService._advance`（`supervisor_wake.py:289-290,356-359`）、`submit.accept_code`（`submit.py:715`）与 `AuthorityPolicy._eval_accept_review`（`supervisor_authority.py:305,309`）**均不因 `finding.adjudicated` 放行 `conclusion="fail"` 或 `status="open"` 的 P1 报告**。根治路径是修净 F-01/F-03/F-04 消除跨动作副作用并在 `task_guidance.md` 保留 REQ-161 范围说明，使新累计 `@2` 报告自然回到 P3/P2（`conclusion="pass-with-notes"`）；若仍被迫改图，只能沿 `DRW-0059` rev2（`T04`）先例 `amend --reason repair` 追加新 `repair` 任务 `T05`（不触及 REQ-178 四禁区，但耗 1 次改图预算且需跑文档 `@2` 评审，不推荐作首选）。
   - **P2（F-02 / F-04，真缺陷，强烈建议本轮同批顺手修净）**：两项均在现有五文件内以 **0 行净增**闭合（`supervisor_wake.py` 400→400，`supervisor_authority.py` 400→400），消除无人值守按 `wake.evidence` 裁决必败的操作陷阱与 R17 双真值隐患，零额外评审轮次成本。
2. **同根性与第五边界有界结论**：
   - F-01、F-03、F-04 **同根**，均源于 r5 为修无时区双轨而引入的“未过滤全量 `events` vs 按时点过滤 `ordered`/`visible`”R17 时间语义分裂；F-02 属独立的唤醒包/裁决证据接缝漏传（R15）。
   - 全链路排查发现 **2 处邻近边界**并已在同一最小原型内一并闭合：① **第五同类运行期边界** `src/codist/supervisor_wake.py:128`（同进程连续多 tick 下 worker 落 `continue` 提案并已退出 `future.done()` 时，`_dispatch_signal` 抢在 `_poll` 对账 `dispatch.ended` 前触发暂停，导致唤醒包同时丢失 `proposal_id` 与信封 `evidence`）；② **存量静态门禁回归** `src/codist/supervisor.py:255`（改动第 255 行导致字面量 `"current.jsonl"` 脱开 `tests/test_plan_segments.py:72` 行级白名单，当前工作树实测 `tests.test_plan_segments` 失败 1 项；改用 `ledger_store.CURRENT_SEGMENT` 即 0 行清零）。另有下游只读约束 `src/codist/doctor.py:37,228`（`FUTURE_TOLERANCE = 5s`）须在测试用例设计中显式对齐。除此之外，T02 恢复链路无其它未收敛同类边界。
3. **写集、行数与放行结论（Conditional GO）**：
   - 修复严格收敛在 T02 现行五文件内，仓外原型实测行数：**`supervisor_resume.py` 396 行（≤400）、`supervisor_wake.py` 400 行（净增 0）、`supervisor_authority.py` 400 行（净增 0）、`supervisor.py` 400 行（净增 0）**、`tests/test_supervisor_resume.py` ~840 行。
   - **禁止无条件放行**：任何代码或单测改动均使当前累计包 `b67b8813…` 与 `task.diff` `2f051fff…` 立即 stale 作废；必须完成「五文件修复与门禁全绿 → 宿主相对 Git HEAD 重建累计 diff/bundle 并 `stage_cumulative_bundle` → 正式证据收尾轮 `authorize_cumulative_bundle` 跑 `mode=baseline` `@2` 复审达 `P0=0, P1=0` 且 `conclusion in {pass, pass-with-notes}` → `completed → reviewing → accepted`」方可受理。

---

## F-01/F-03 事实链与动态复现

### 1. F-01：全前缀最大时间把获准裁决推向未来，下一 tick 仍暂停（判定：**真**）

#### 源码事实链
1. `src/codist/supervisor_resume.py:224-234`：`terminal_commit_time(events, observed_at)` 遍历**整本账本全部 `events`**，将 `head_time` 取为 `max(observed_at, *(parsed for row in events))`，完全未区分事件是否属于目标任务的终态因果链。
2. `src/codist/supervisor.py:248,255`：`record_adjudication` 在 `terminal == True` 时以 `at = terminal_commit_time(events, read_time())` 作为 `now=at` 规划并写入 `proposal.decided.at`。
3. `src/codist/supervisor.py:127,385`：下一轮 `supervisor run` 在 `at_tick` 调用 `runtime.facts(at_tick)` → `supervisor_resume.aware_events_up_to(raw, at_tick)`（`supervisor_resume.py:237-249`），丢弃所有 `parsed > at_tick` 的事件。
4. `src/codist/supervisor_wake.py:131,134`：`WakeService._tick` 在过滤后的事件集上看不到未来的 `proposal.decided`，`paused_disposition` 仍折叠为 `Disposition.PAUSED`（`decision=None`），再次写唤醒包 `trigger="propose_pending"` 并停机。
5. `tests/test_supervisor_resume.py:693-710`：既有 `test_clock_lagged_aware_prefix_recovers_and_dispatches` 在第 696 行注入 `t0 + 30m` 的无关 `note.recorded`（`affects_current=False`），第 702 行在 `t0` 批准后，第 707 行直接跳到 `t0 + 1h` 才跑 `cold_tick()`，掩盖了 `[t0, t0 + 30m)` 窗口内冷启动持续假停的缺陷。
6. **下游预检接缝补充事实（`doctor.py:37,226-232`）**：`WakeService._launch` → `worker.prepare`（`src/codist/worker.py:256`）会调用 `doctor.preflight(root, "worker", now=stamp)`，其中 `_future_check` 对**原始全账本**强制检查 `row["at"] <= now + timedelta(seconds=5)`。这意味着：
   - 当无关事件超前幅度在 `(0, 5s]` 硬件时钟漂移容差内（如 `+3s` / `+4s`）时，`doctor.preflight` 本允许立即派工，唯独被现行 `terminal_commit_time` 卡死在 `propose_pending`（`t0` 与 `t0 + 2s` 下一 tick 均无法恢复）；
   - 当人工注入 `+30m` 超前事件时，收紧 `terminal_commit_time` 后 `t0` / `t0 + 2s` 的 `aware_events_up_to` 与 `fold_terminal_disposition` 立即变为 `granted`（不再误判 `propose_pending`），而真实子进程启动仍受 `doctor.py` 5 秒容差守卫保护。

#### 仓外动态复现结果
在仓外临时目录对未改动源码实测两组场景：
- **场景 1A（无关便笺超前 `+3s`，处于 `doctor` 5s 容差内）**：`t0 = 2026-12-05T00:53:00.595699+00:00`，追加 `ahead-3s-note`（`at = 2026-12-05T02:53:03.595699+02:00`，`affects_current=False`），在 `t0` 执行 `adjudicate("approved")`：
  - 落账 `proposal.decided.at = "2026-12-05T08:53:03.595699+08:00"`（被推迟 `+3s`）；
  - 在 `t0` 与下一默认节拍 `t0 + 2s` 分别执行 `cold_tick()`：**两次均返回 `{"action": "wake", "trigger": "propose_pending"}`**，`dispatch.requested` 总数停留在 `1`。
- **场景 1B（复现 `test_supervisor_resume.py:696` 超前 `+30m`）**：在 `t0` 批准后，`proposal.decided.at` 被推至 `t0 + 30m`；在 `t0 + 2s` 执行 `cold_tick()` 同样返回 `trigger="propose_pending"`。

#### 收紧口径（“相关终态链时间 + 当前时钟”且保留时钟滞后正例）
`terminal_commit_time(events, observed_at, target=None)` 分两步执行：
1. **全量时区完整性不降级**：仍对 `observed_at` 与 `events` 全部记录逐条校验 `_parse_iso_aware(row.get("at")) is not None`，任一无时区/畸形时间立即抛 `TerminalDecisionError`（保持与 `aware_events_up_to` 及写门 `validate_append_at` 对齐）。
2. **仅对目标终态因果链取上界**：当传入 `target = "<DRW>/<T>"` 时，仅纳入会影响 `resident_attempts(events)[target]` 与 `fold_terminal_disposition` 的五类因果事件取 `max(observed_at, ...)`：
   - `drawing.*`（决定活动图版 pin、关图/重开与抢占栈）；
   - 归属本任务的 `task.*`（`drawing_id` 匹配或为空，且 `object.id` / `payload.task_id` 指向本任务）；
   - 本任务的 worker `dispatch.*`（`_worker_request(row, target)` 及其 `dispatch_id` 关联的 `started` / `ended` / `reconciled`）；
   - 本次暂停终态区间 `seq <= ended.seq` 内作用域匹配本任务的 `proposal.raised`；
   - `proposal_id` 命中本终态六维键 `terminal:<64hex>` 或本任务上述提案 ID 的 `proposal.decided`（确保并发晚到 `denied` 仍被纳入时点上界，不破坏 `test_initial_approval_sees_denial_committed_after_its_clock_read`）。
   - 无关 `note.*`、其它任务事件、无关提案/授权一律不推高 `commit_time`；而当**本任务终态链自身**超前于滞后的本地裁决时钟（如终态链在 `t0 + 3s` `+02:00`、裁决时钟在 `t0`）时，返回值精确推至 `t0 + 3s`，使首次到达 `ended.at` 的 tick 即可立即消费批准并重派。

---

### 2. F-03：普通裁决首次成功、同键重放因历史无时区事件报 `/journal`（判定：**真**）

#### 源码事实链与仓外动态复现
1. **首次普通裁决路径**：`src/codist/supervisor.py:255` 对 `terminal == False`（如 `prd_sign`、`arch_change`、`adjudicate_finding`）不调 `terminal_commit_time`，直接进 `AdjudicationRecorder.plan`（`src/codist/supervisor_authority.py:368-369`）。`AuthorityPolicy.evaluate`（第 264 行）与 `plan`（第 368 行）均调用 `_ordered_events(events, now=moment)`（第 83 行），该函数以 `(m := _parse_iso_aware(ev.get("at"))) is not None` **静默过滤历史无时区事件**，首次提交成功落账（退出码 `0`，`state="committed"`）。
2. **同键重放路径**：再次提交相同请求与 `idempotency_key` 时，`src/codist/supervisor.py:240` 调用 `supervisor_authority.verify_journal_entry`（`src/codist/supervisor_authority.py:393`）。r5 将原先仅作用于 `snap_seq < int(ev["seq"]) <= bseq` 的条件改成了：
   `any((m := _parse_iso_aware(ev.get("at"))) is None or (snap_seq < int(ev["seq"]) <= bseq and m <= rec_at) for ev in events)`
   导致**账本任意位置（`seq <= snap_seq`、`snap_seq < seq <= bseq` 或 `seq > bseq`）只要有一条无时区记录，所有裁决类型的重放一律抛 `AuthorityError("E_FIELD_OUT_OF_RANGE", "/journal", ..., "conflict")`**。
3. **三种无时区位置的仓外实测对比**（普通 `prd_sign` 裁决）：
   - `mid_naive`（无时区 `note` 在 `seq=8`，其后有带时区事件 `seq=9`，`snap_seq=9, base_seq=9`）：首次 `rc=0`，现行重放 `rc=2`（`/journal` 冲突）；
   - **`tail_naive`（无时区 `note` 在 `seq=8` 且为裁决前最后一条事件，`snap_seq=7, base_seq=8`）**：首次 `rc=0`（`_ordered_events` 跳过 `seq=8`，故 `snap_seq=7 < base_seq=8`），现行重放 `rc=2`（`/journal` 冲突），**且方案 A 在此场景下 `option_A_would_conflict == True` 依然冲突**；
   - `post_commit_naive`（普通裁决在 `base_seq=7` 已成功提交后，`seq=8` 出现无时区记录，即 `D-8a6ee5f97f7f4579bb02f695926cd7ea` F-02）：首次 `rc=0`，现行重放 `rc=2`（`/journal` 冲突）。

#### F-03 三种修法对比表（方案 A vs 方案 B vs 方案 C）

| 评估维度 | 方案 A：仅检查 `snap_seq < seq <= base_seq`（回退 HEAD 原式） | **方案 B（推荐）：重放对 `seq <= base_seq` 复用 `_ordered_events` 核对 `snap_seq` + 仅 `terminal_resume` 检无时区** | 方案 C：C1 普通裁决也硬拒无时区 / C2 改 journal schema 存额外指纹 |
|---|---|---|---|
| `mid_naive`（`seq <= snap_seq == base_seq`）普通重放 | 通过 | **通过** | C1 首次即拒（破坏兼容）；C2 通过 |
| **`tail_naive`（`snap_seq < seq <= base_seq` 末尾无时区）普通重放** | **失败（误报 `/journal` 冲突！）** | **通过（`ord_b[-1].seq == snap_seq` 恒成立）** | C1 首次即拒；C2 通过 |
| `post_commit_naive`（`seq > base_seq` 后置无时区）已提交重放 | 通过 | **通过（普通与已提交 `terminal_resume` 均幂等返回）** | C1 失败或改契约；C2 通过 |
| `terminal_resume` 的 `pending` 未落账遇无时区事件 | 若无时区在 `<= snap_seq` 或 `> base_seq`，`verify_journal_entry` 不拦（退化，打红 `test_supervisor_resume.py:685`） | **通过（`state == "pending"` 时对 `seq <= head_seq` 硬拒 `/journal`，保持第 685 行断言全绿）** | 视实现而定 |
| `shifted_forward_base_seq` 篡改防护（`test_supervisor_authority.py:3213`） | 通过 | **通过（前移跨过合法带时区事件必使 `ord_b[-1].seq != snap_seq`）** | 通过 |
| 行数与兼容性代价 | `supervisor_authority.py` +0 行，但留有 `tail_naive` 与终态 `pending` 漏洞 | **`supervisor_authority.py` 400→400（净增 0 行），不改 schema，不改 M9 普通裁决契约** | C1 违反 R12 破坏 M9 存量调用方；C2 扩 journal 结构 |

**结论：选方案 B**。原因：首次规划计算 `snap_seq` 的唯一权威就是 `_ordered_events(events[:bseq], now=rec_at)`（同时锁入 `decision.input_hash` 的 `events_digest`）；重放使用同一函数验证 `snap_seq` 才能在数学上保证“首次能规划落盘的日志，同账本前缀重放 100% 等价通过”。

---

## F-05/F-06 裁决口径

### 1. 是否属于评审误报（契约核实）
- **定性结论**：**仅因 `src/codist/supervisor.py` 与 `src/codist/supervisor_authority.py` 不在 `DRW-0059/T02` 的 `declarations.writes` 中就判为阻断级 P1，违反 PRD 明文契约，属于严重度误升（评审误报）**；但本轮 `D-99c200b6…` 之所以从 `D-8a6ee5f9…` 的 **P3**（及 `cumulative-r2` 的 **P2**）跳升为 **P1**，直接诱因是这两处未声明改动在本轮**确实引发了跨入口破坏（F-01 与 F-03）**，且证据收尾轮覆盖后的 `dispatch/DRW-0059/T02/task_guidance.md` 删去了五文件合法接线依据。
- **权威条文依据**：
  1. **REQ-161**（`prd/PRD-0001.md:2019`）：“派工合同、沙箱及提交门均不得设置允许写集：新增或修改业务代码、拆分模块、补测试夹具和修关联引用均不受路径白名单限制，**`declared` 仅用于影响面评审，不作为允许写集拦截合法施工**。”
  2. **AC-187/c1**（`prd/PRD-0001.md:5710`）：“新建模块、拆分业务代码或补测试夹具通过禁止写集核查，不要求路径白名单。”
  3. **REQ-16 & AC-170/c5**（`prd/PRD-0001.md:329,2743`）：“`undeclared` 非空时 `break` 栏须给出或明确引用至少一条指向该 `undeclared` 改动的 finding（**可为 P3 结论性 finding 表示已核查判定不影响**）。”
  4. **defect-log B17 & A11**（`dispatch/M10/defect-log.md:21,43`）：操作员 2026-12-03 明确纠正将 `declarations` 当允许写集的做法，确立未声明合法关联改动不构成越权、无需为补 `writes` 反复单独升图（A11 口径为接受改动、按需记范围同步债）。

### 2. `finding.adjudicated` 的合法裁决口径与**关键消费端限制**
1. **历史失败报告上的合法落账口径**：
   - 督导持有效租约可通过 `codist.supervisor adjudicate` 对 `reviews/D-99c200b6c26242f39f45fb9e23d63f91.json` 的 `F-05`、`F-06` 合法写入 `finding.adjudicated`（`src/codist/supervisor_authority.py:268,294-297,373-377`）：
     - `request`: `{"action": "adjudicate_finding", "target": "DRW-0059/T02", "drawing_id": "DRW-0059", "task_id": "T02", "fid": "F-05", "review_id": "D-99c200b6c26242f39f45fb9e23d63f91", "review_report_path": "reviews/D-99c200b6c26242f39f45fb9e23d63f91.json", "reason": "依据 REQ-161/AC-187/AC-170-c5 与 defect-log B17，declared 仅用于影响面评审而非允许写集；T02 需在 supervisor.py 与 supervisor_authority.py 挂接持租约裁决入口，F-01/F-03 行为回归另轮修复"}`
     - 顶层参数：`verdict = "dismissed"`（属于 `src/codist/submit.py:30` `_CLOSING_VERDICTS`），`evidence_paths = ["reviews/D-99c200b6c26242f39f45fb9e23d63f91.json", "prd/PRD-0001.md", "dispatch/M10/defect-log.md"]`。
   - 权限核验：首次裁决（`disputes=0 < 2`）不触碰 REQ-178 禁区④（二次 argue）；`BREAK_UNDECLARED_FILE` 不在 `src/codist/gate_adjudication.py:21-60` 的四类不可裁决闭集内。
2. **关键代码事实警告（不得误判为可凭 `finding.adjudicated` 强行验收 `fail` 报告）**：
   - 经逐行核查全部四个验收消费点，**`finding.adjudicated` 不能将一份 `conclusion == "fail"` 且 `status == "open"` 的 `@2` 代码报告变为可受理依据**：
     - `src/codist/supervisor_wake.py:356-359`（`_classify_findings`）：仅当报告内 `norm["status"] == "argued"` 时才参考账本 `closed`（`finding.adjudicated`）；而 `baseline` 报告中 finding 恒为 `status="open"`（`review_lenses.py:214,394`），仍会被归入 `blocking`；
     - `src/codist/supervisor_wake.py:289-290` 与 `src/codist/submit.py:715`：硬检 `report_doc["conclusion"] == "fail"` 与 `review_schema.check_release_basis`（`review_schema.py:772-773`），`fail` 一律拒收；
     - `src/codist/supervisor_authority.py:305,309`（`_eval_accept_review`）：硬检 `check_release_basis` 及 `any(f.get("severity") in ("P0", "P1") and f.get("status") != "resolved")`；
     - `src/codist/gate_adjudication.py:211-212`：REQ-188 `@2` 门禁裁决仅接受 `E_*/BLOCK_*` 门禁码，且明文规定 `review_wrong 只进入 rubric 校准，不得解除机器门禁阻断`。
   - 因此，**下一轮新累计包的正式 `@2` 复审本身必须产出 `P0=0, P1=0`（`conclusion="pass"` 或 `"pass-with-notes"`）**。只要修净 F-01/F-03/F-04 使两接线文件不再改变普通裁决与无关时间行为，并在 `dispatch/DRW-0059/T02/task_guidance.md` 保留清晰的五文件接线与 REQ-161/AC-170-c5 口径说明（与 `D-8a6ee5f97f7f4579bb02f695926cd7ea` 完全同构，同模型 `gpt-6.2-astra` 在无跨动作回归且可见指导书时已实测判 P3），即可在不改图的前提下合规拿绿（若判 P2 则按常规列入 `receipt.review.handoff` 落 L4 债表）。

### 3. 若仍须改图：frozen 任务下的唯一可行路径与四禁区核查
- **为何禁止原地改 T02**：账本实测 `supervisor_authority._drawing_work_facts(events, "DRW-0059")` 返回 `frozen = {'T01', 'T02', 'T04'}`。`AuthorityPolicy._eval_repair_amend`（`src/codist/supervisor_authority.py:346`）对任何 `ftid in frozen` 强制比对 `canonical_bytes(b_tasks[ftid]) != canonical_bytes(c_tasks[ftid])`，原地往 `T02.declarations.writes` 加文件必报 `E_SCOPE_FROZEN: /tasks/T02`。
- **frozen 下的唯一合法改图路径（仅在新 `@2` 复审修净行为后仍将 `BREAK_UNDECLARED_FILE` 判 P1 时作为兜底）**：
  - 完全复用本图 rev1→rev2（账本 seq 1641–1653 新增 `T04` 承接 `T01`）与 `DRW-0058` rev2（seq 1655–1661 新增 `T04` 承接 `T02`）的已验证先例：保持 `T01`–`T04` 机器块逐字节不变，通过 `codist.drawing amend --reason repair` 升 `DRW-0059` rev3，**新增 `kind: "repair"` 任务 `T05`**（`traces` 仍在 `REQ-204 / AC-230` 内，`declarations.writes` 完整声明五文件，`architecture.modules` 增列已在 `arch/ARCH-0001.md:2837` 注册为 `existing` 的 `supervisor_authority`），验收 `T05` 后同批结清 `T02`。
- **是否触及操作员四禁区（REQ-178）**：
  - **不触及任何一条操作员专属禁区**：① 不改 PRD；② 不改 ARCH（`supervisor_authority`、`supervisor`、`supervisor_wake` 均已在 `ARCH-0001` 登记）；③ 不缩减 `scope`、不豁免 P2、且实测 `DRW-0059` 当前 `used_amends = 1 < effective_amend_budget = 3`（不触及 REQ-39 预算上限调整）；④ 不涉及二次 argue。
  - 仅需使用操作员现行无人值守承继授权串先记一条 `repair_amend@1` 的 `grant.recorded`（`drawing_rituals.py:225-228`），并为候选图 rev3 跑一轮正式文档 `@2` 评审（`drawing_rituals.py:87-89`）及注意 B16 激活事件顺序。因流程成本远高于五文件原位修复，**仅作后备兜底，不作首选**。

---

## P2 处置建议

| 编号 | 缺陷摘要与仓外复现事实 | 建议处置 | 成本与风险评估 |
|---|---|---|---|
| **F-02**（`supervisor_wake.py:168`） | **真缺陷**。实测 `start_paused()` 默认含 `continue` 提案时，第 134 行先命中 `_dispatch_signal`，产出的 `wake_packet.json` 含 `proposal_id="terminal:8b9e9f..."`，但 `evidence=["run/supervisor/ops.jsonl"]`；按该 `evidence` 调 `adjudicate("approved")` 直接被 `supervisor_resume.py:363` 拒收（`E_FIELD_OUT_OF_RANGE: evidence does not match the ended dispatch envelope path and sha256`）。同时第 128 行在同进程连续多 tick 且 `self.active.future.done()` 为真时还会抢在 `_poll` 对账前发无 ID 唤醒包。 | **本轮一并修复** | **成本极低**：仅改 `supervisor_wake.py:128,134,168` 三行表达式，**净增 0 行（400→400）**，不扩写集。<br>**不修风险高**：无人值守督导或操作员直接按 `wake_packet` 字段构造裁决请求必然失败，与第 271 行 `_terminal` 分支行为自相矛盾。 |
| **F-04**（`supervisor_authority.py:383`，R17） | **真缺陷**。实测构造 `requested.at = t0`、`ended.at = t0+10s`，以 `now = t0+5s` 直接调用 `AdjudicationRecorder().plan(...)`，返回 `allowed=True` 且规划 `proposal.decided`，但 `record.snapshot.ledger_seq == 9 < ended.seq == 10`（快照尚未看到派工结束却已批准该结束事件）。 | **本轮一并修复** | **成本极低**：在 `supervisor_authority.py:383-384` 直接复用 F-01 的 `terminal_commit_time(events, moment, decision.target) <= moment` 守卫，并将 `terminal_attempt` 与 `adjudication_payload` 统一改为消费 `ordered`，**净增 0 行（400→400）**。<br>**不修风险高**：与 F-01/F-03 同属 R17 双真值根因，留存易在下次 baseline 评审被再次聚焦，且增加 M10C 前清债负担。 |

> 附：上一轮 `D-8a6ee5f97f7f4579bb02f695926cd7ea` 已登记入 `docs/TODO.md:1189-1191` 的其余观察项中，`T02-R5-P2-JOURNAL-REPLAY` 随本轮 F-03 方案 B **直接根治销账**；`T02-R5-P2-WAKE-ID` 与 `T02-R5-P2-QUEUE-TIME` 在本次正式终审 `D-99c200b6…` 未再构成阻断或重提，维持既有 M10C 前清债台账即可，不在本轮额外改动无关分支。

---

## 最小修复设计

全部改动严格限制在现行冻结五文件内，不新增模块、不扩 `undeclared` 清单、不压单行分号：

1. **`src/codist/supervisor_resume.py`（F-01，实测 `384 → 396` 行，硬顶 400）**：
   - 将 `terminal_commit_time(events: Sequence[Event], observed_at: datetime, target: str | None = None) -> datetime` 扩展可选 `target` 参数（`target is None` 时保留原全列表 `max` 以兼容第 642 行无类型纯单测）：
     - 第一步对全部 `events` 校验 `_parse_iso_aware(row.get("at")) is not None`（无时区事件仍一律抛 `TerminalDecisionError`）；
     - 第二步当 `target` 非空时，定位 `att = terminal_attempt(events, target)`、`end_ev = matching_end(events, att.request) if att else None` 及六维 `terminal_proposal_id`，仅在 `row` 属于：① `drawing.*`、② 本任务 `task.*`、③ 本任务 worker `dispatch.*`、④ `seq <= end_ev["seq"]` 且 `_proposal_scope(row, target) is not None` 的 `proposal.raised`、⑤ `proposal_id` 属于本任务提案或本终态六维键的 `proposal.decided` 时更新 `head_time = max(head_time, parsed)`。
   - 折叠内部 3 处纯跨行参数换行（第 199–201、207–209、217–219 行），全文件保持零分号、自然缩进共 **396 行**。
2. **`src/codist/supervisor.py`（F-01 接线 + `test_plan_segments` 修复，实测 `400 → 400` 行，净增 0）**：
   - 第 248 行与第 255 行两处 `_checked_time(supervisor_resume.terminal_commit_time, events, read_time(), eff_req.target, err_cls=sa.AuthorityError, path="/events")` 传入 `eff_req.target`；
   - 第 255 行将未登记字面量 `"current.jsonl"` 替换为已导入常量 `ledger_store.CURRENT_SEGMENT`，消除 `tests.test_plan_segments` 白名单回归。
3. **`src/codist/supervisor_authority.py`（F-03 方案 B + F-04 单一 `ordered` 真值，实测 `400 → 400` 行，净增 0）**：
   - **第 383–384 行（F-04）**：当 `terminal == True` 时，在 `try` 块内先核验 `supervisor_resume.terminal_commit_time(events, moment, decision.target) <= moment`（同时拦截 `events` 中任何无时区事件、晚于 `moment` 的并发 `denied` 以及 `moment < ended.at` 的早产调用），通过后对 `terminal_attempt(ordered, decision.target)` 与 `adjudication_payload(ordered, ...)` 统一传入与 `snapshot` 同源的 `ordered`；
   - **第 393 行（F-03 方案 B）**：将时间校验子句替换为：
     `((int(ord_b[-1]["seq"]) if (ord_b := _ordered_events([ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int and int(ev["seq"]) <= bseq], now=rec_at)) else 0) != snap_seq) or (rec.get("action") == supervisor_resume.ACTION and any(_parse_iso_aware(ev.get("at")) is None for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int and int(ev["seq"]) <= (head_seq if ent.get("state") == "pending" else bseq)))`。
4. **`src/codist/supervisor_wake.py`（F-02 + 第 128 行连续多 tick 边界，实测 `400 → 400` 行，净增 0）**：
   - 第 128 行：`self.active.future.done()` 为真时跳过运行期 `_dispatch_signal` 直入 `self._poll(at, events)` 先完成 `.done.json → dispatch.ended` 对账与终态唤醒包生成；
   - 第 134、167–168 行：向 `_dispatch_signal` 透传 `ended`，当 `ended and disposition and signal[1] == disposition.proposal_id` 且存在 `envelope_path` 时，向 `self.pause(...)` 传入 `evidence=[envelope_path]`（与第 271 行 `_terminal` 完全一致）。

---

## 测试矩阵与写集

### 1. 最小写集与行数预算核对表（仓外原型实测通过）

| 文件 | 角色与声明状态 | 当前行数 | 修改后实测行数 | 硬顶 / 预算 | 结果 |
|---|---|---:|---:|---:|---|
| `src/codist/supervisor_resume.py` | T02 `declared`（D-04） | 384 | **396**（+12） | ≤ 400 | 达标（余 4 行） |
| `src/codist/supervisor_wake.py` | T02 `declared`（D-05） | 400 | **400**（+0） | ≤ 400（净增 ≤0） | 达标 |
| `src/codist/supervisor_authority.py` | T02 既有接线（`undeclared` 不新增） | 400 | **400**（+0） | ≤ 400（净增 ≤0） | 达标 |
| `src/codist/supervisor.py` | T02 既有接线（`undeclared` 不新增） | 400 | **400**（+0） | ≤ 400（净增 ≤0） | 达标 |
| `tests/test_supervisor_resume.py` | T02 `declared`（D-06） | 755 | **~840**（+85） | 不受 `arch` 治理 | 达标 |

> 明确不触碰：`doctor.py`、`worker.py`、`supervisor_loop.py`、`supervisor_adhoc.py`、`tests/test_plan_segments.py`、图纸、账本、注册表及 `reviews/**`。

### 2. 回归测试矩阵（全部落 `tests/test_supervisor_resume.py`）

| 覆盖项 | 用例场景 | 核心正/反断言 | 独立红灯反证 |
|---|---|---|---|
| **F-01 / 下一 tick 立即消费** | 暂停终态后追加超前 `+4s`（带 `+02:00` 偏移、在 `doctor` 5s 容差内）的无关 `note.recorded` 与别任务事件，在 `t0` 批准后保持时钟为 `t0`（及 `t0+2s`）跑 `cold_tick()`；另测 `+30m` 无关便笺下 `t0` 的 `aware_events_up_to` + `fold()` | `proposal.decided.at == t0`；`t0` 处 `cold_tick()["action"] == "dispatch"`（`dispatch.requested == 2`）；`+30m` 下 `fold(aware_events_up_to(events, t0)).state == "granted"` | 回退 `terminal_commit_time` 为全账本 `max`，`t0` 与 `t0+2s` 必退回 `propose_pending` 变红 |
| **F-01 / 时钟滞后终态链正例** | 暂停终态链自身（`requested/started/proposal/ended`）位于 `t0 + 3s`（`+02:00`），且另含 `+30m` 无关便笺；以滞后时钟 `t0` 执行首次批准与同键重放，再在 `t0 + 3s` 跑 `cold_tick()` | `proposal.decided.at == t0 + 3s`（未被 `+30m` 污染，也不早于 `ended.at`）；`snapshot.ledger_seq == ended.seq`；重放 `replayed == True`；`t0 + 3s` 首次可见终态的 tick 即返回 `"dispatch"` | 若 `terminal_commit_time` 只取 `observed_at` 不含终态链，则 `snapshot.ledger_seq < ended.seq` 或裁决早于 `ended.at` 变红 |
| **F-03 / 普通裁决三位置幂等重放** | 构造 `mid_naive`（无时区后接带时区）、`tail_naive`（末尾无时区，`snap_seq < base_seq`）、`post_commit_naive`（提交后追加无时区）三组账本，提交证据齐全的普通 `prd_sign` 后以原幂等键重放；另测已 `committed` 的 `terminal_resume` 后置无时区重放 | 三组首次 `rc == 0`、同键重放 `rc == 0` 且 `replayed == True`、`committed_events` 逐项一致；同时保留 `pending` 态 `terminal_resume` 遇无时区报 `/journal`（第 678 行用例原样绿） | 现行代码三组全红；若用方案 A，`tail_naive` 必报 `/journal` 变红 |
| **F-02 / 唤醒包证据直通裁决 + 同进程收尾** | 读取 `start_paused()`（含默认 `continue` 提案）及连续多 tick 同进程收尾产出的 `wake_packet.json`，直接以 `wake["proposal_id"]` 与 `wake["evidence"]` 调用 `adjudicate("approved")` | `wake["evidence"] == [ended["payload"]["excerpt"]["envelope_path"]]`；直接消费 `wake` 字段裁决 `rc == 0` 且落账 `proposal.decided` | 回退 `supervisor_wake.py:128,168`，`wake["evidence"]` 退回 `ops.jsonl` 且裁决报 `E_FIELD_OUT_OF_RANGE` 变红 |
| **F-04 / 直接调用 `plan` 早产时钟拦截** | 取合法暂停事件流，令 `requested.at < mid_now < ended.at`（以及 `ended.at < mid_now < later_denial.at`），直接调用 `AdjudicationRecorder().plan(...)` | 抛出 `AuthorityError("E_FIELD_OUT_OF_RANGE")`，绝不产出 `snapshot.ledger_seq < ended.seq` 的批准记录 | 回退 `supervisor_authority.py:383-384` 为裸传 `events` 即产出分裂快照变红 |

必跑验证集（仓外原型已实测通过）：`C-04`、`C-05`、`C-06`、`tests.test_supervisor_resume`、`tests.test_supervisor_authority`、`tests.test_supervisor_converge`、`tests.test_supervisor_p2_042`、`tests.test_supervisor_wake -k test_three_triggers`、`codist.arch check arch/ARCH-0001.md`、`codist.drawing check drawings/DRW-0059.md`，以及 `supervisor.py` 零未登记 `current.jsonl` 引用核对。

---

## go/no-go 与残余风险

### 1. 累计包失效与强制重建/@2 复审流程
- **旧包作废确定性**：现行 `dispatch/DRW-0059/T02/code-bundle.json`（`b67b8813…`）与 `task.diff`（`2f051fff…`）按 SHA-256 精确锁定五文件字节，且对应正式报告 `reviews/D-99c200b6c26242f39f45fb9e23d63f91.json` 结论为 `fail`。一旦落盘任何修复字节，旧累计包与宿主发布凭证立即触发 `E_REVIEW_RECORD_STALE` 作废；普通修复轮的轮内自审仅相对上一轮脏工作树捕获局部增量，不能替代相对 Git HEAD 的全量累计包评审。
- **唯一合规放行闭环**：
  1. **修复施工轮**：更新 `dispatch/DRW-0059/T02/task_guidance.md`（写明 F-01/F-03[方案B]/F-02/F-04 修复口径、五文件行数硬顶及 REQ-161/AC-187/AC-170-c5 未声明接线说明），派发修复 worker 落地代码与测试并通过轮内自审后，按规以 `propose_pending` 停机交回宿主；
  2. **宿主重建并签署新累计包**：确认无在途派工且 `DRW-0059/T02` 为 `active`，相对当前 Git HEAD 重建五文件 `task.diff` 与 `code-bundle.json`，写入宿主发布记录并执行 `supervisor_bundle.stage_cumulative_bundle`；同时在收尾轮 `task_guidance.md` 中**保留**五文件 REQ-161 接线依据说明；
  3. **正式证据收尾轮 `@2` 复审与受理**：派发不改五文件字节的证据收尾轮（宿主自动 `authorize_cumulative_bundle`），跑齐 `C-04/C-05/C-06` 门禁证据并触发 `round=1` 正式 `mode=baseline` `codist/review@2` 复审；**仅当新正式报告 `P0=0, P1=0` 且 `conclusion in {"pass", "pass-with-notes"}`（任何开放 P2 完整列入 `receipt.review.handoff`）** 时，方可以 `ready_to_accept` 退出并由督导按单 tick 推进 `completed → reviewing → accepted`。

### 2. go/no-go 判定与残余风险
- **总体判定：Conditional GO（有条件放行派工修复，严禁跳过重建累计包与正式 `@2` baseline 复审直接受理）**。
- **放行前置条件**：
  1. 督导确认采纳 F-01 相关终态链时间收紧、F-03 方案 B、以及 P2 F-02/F-04 同轮闭合口径；
  2. 修复后实测四生产文件均 `<= 400` 行且 `arch check` 退出码 `0`；
  3. 重建累计包后的新一轮正式 `@2` 报告 `P0/P1 == 0`。
- **残余风险与应对**：
  1. **LLM 评审员对 `undeclared` 的自由裁量波动风险（低～中）**：虽然消除 F-01/F-03 跨动作副作用并在 `task_guidance.md` 保留 REQ-161 说明后，同一评审模型 `gpt-6.2-astra` 在 `D-8a6ee5f9…` 已实测将这两处 `undeclared` 判为 P3（`cumulative-r2` 判 P2），但 baseline 评审提示词（`review_lenses.py:377`）本身只强制要求 `undeclared` 有 `break` finding、未硬编码最高档位。若新累计 `@2` 报告在零行为缺陷前提下仍将纯声明差异误判 P1，届时再启用上文核实的 `DRW-0059` rev3 新增 `T05(kind="repair")` 兜底路径（预算余量 `2/3`，不触碰操作员禁区）。
  2. **全量套件既有红底噪隔离**：`tests/test_supervisor_wake.py` 存在 B14 登记的 27 项既有夹具红（直写 bundle 未经 admission），而 `tests/test_plan_segments.py` 除 `supervisor.py:255`（本方案已消除）外仍有 7 处存量未登记项（B25）；门禁验收应按 B25/B27 规矩比对相对基线 `added=0`。
