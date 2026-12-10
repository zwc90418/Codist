# DRW-0064/T01 一轮有界修复后新 P1 的独立只读调查

> 角色：独立只读调查 worker（agy / gemini-4-neon-xhigh / xhigh）。
> 派工：`D-adhoc-6fc293755c1147d3`；运行：`754bdbdd7a854475983dfae50a367d74`；seq 2112–2114，outcome=`returned`。
> 原始答复 SHA-256：`7aa484a6d6a885b235c6d554cc0500b7e0c498ec0d856a548189d380394d1b41`；本文件仅清理机器路径链接并移除宿主回执 JSON，不改调查结论。
> 调查为静态文件阅读，未运行命令、测试、扫描或 Git，未修改仓库文件。

> 说明：本报告基于静态代码阅读与既定证据文件完成，**未运行任何命令、测试、扫描或 Git 操作**，亦未修改任何仓库文件。

---

## 1. 结论

**两条 P1（F-01、F-02）均已证实为真缺陷**，**两条 P2（F-03、F-04）亦已证实为真缺陷**；另发现 F-02 同源波及 `drawing register`（[drawing.py](src/codist/drawing.py#L409-L414)）。

- **共同根因**：两条 P1 共享 REQ-210 结构性缺口——锁外观察时刻与物理全链被直接带入后续放行及不可逆副作用（F-01 暖交接锁外判门且先于账本锁轮换租约；F-02 门禁裁决从物理全链选候选且未核验候选属于连续可见前缀）。测试矩阵与 AST 门漏覆这两条真实入口，致门禁失守。
- **GO / NO-GO**：当前累计包验收 **NO-GO**（阻塞 `AC-236/c1`、`AC-236/c3`）；在取得操作员新一轮显式有界修复授权后，按**方案 A** 一次性清零 F-01~F-04 并补齐矩阵/AST 门为 **有条件 GO**。

---

## 2. 逐条证据表

| Finding | 严重度 | `file:line` | 最小触发序列 | 错误结果 | 把握等级 |
|---|---|---|---|---|---|
| **F-01** | P1 | [supervisor.py](src/codist/supervisor.py#L319-L335)<br>[supervisor_handover.py](src/codist/supervisor_handover.py#L278-L285)<br>[ledger_store.py](src/codist/ledger_store.py#L149-L154) | 地基 `DRW-0064` 已生效（10:00），租约 `epoch=1/sup-1/k1`；10:02 落账未结当前风险 `note.recorded(kind="risk", affects_current=True)`；时钟回拨至 `10:01` 后执行暖交接 `handover --to-session sup-2`。 | 锁外 `plan_warm(..., now=10:01)` 截断排除 10:02 风险并放行；`guard.rotate` 先将仓外 `lease.json` 不可逆改为 `epoch=2/sup-2`；随后 `append_planned` 持锁改盖有效时刻 `10:02` 落账 `dangling_count=0`。 | **已证实** |
| **F-02** | P1 | [closure.py](src/codist/closure.py#L1196-L1198)<br>[gate_adjudication.py](src/codist/gate_adjudication.py#L194-L207)<br>[gate_adjudication.py](src/codist/gate_adjudication.py#L233-L246) | 复现 [test_m10_adjudication.py](tests/test_m10_adjudication.py#L253) 夹具：10:00 注册(seq1)+有效授权(seq2，10:10 过期)；10:02 无关事件(seq3，屏障)；seq4 匹配 `finding.adjudicated@2(gate_wrong)` 原始 `at=10:01`（有效 `eff=10:02`）；在 `10:01` 查收口。 | `fold_findings` 从物理全链选出 seq4；`decide` 仅比原始 `10:01<=10:01`、用可见前缀验 seq1/seq2，**未确认 seq4 自身在可见前缀内**，误放行并把 `gap` 改为 `False`（同源波及 [drawing.py](src/codist/drawing.py#L409-L414) 传物理 `tx.events` 给 `fold_drawing_findings`）。 | **已证实** |
| **F-03** | P2 | [closure_debt.py](src/codist/closure_debt.py#L405-L408)<br>[test_ledger_time_view.py](tests/test_ledger_time_view.py#L331-L340) | 已核验账本按 seq 本地日期为 `[12-05, 12-06, 12-05]`，调用 `closure_debt.check(today=12-05, check_at=None)`。 | `visible_prefix(events, None)` 放行全链后再逐行按 `parse_at(at).astimezone().date() <= today` 过滤，保留不连续的 `[seq 1, seq 3]`；AST `time_value` 未追踪 `.date()`，门禁漏报。 | **已证实** |
| **F-04** | P2 | [supervisor_loop.py](src/codist/supervisor_loop.py#L336-L346)<br>[supervisor_reconcile.py](src/codist/supervisor_reconcile.py#L359-L361) | 观察前缀内本地轮次 `started`，未来屏障后已有 `dispatch.reconciled`；保留死 PID 的 inflight 元数据、**无信封文件**，且 `diff_provider` 抛错。 | L343 在锁外抢先调 `diff_provider(root)` 采集补丁并因 Git I/O 报错中断启动，早于 L346 `plan_startup` 排除已有隐藏物理终态。 | **已证实** |

### F-01 专题判定

1. **真实可触发与精确状态演进**：最小序列如上表。两个时点：`t1 = 10:01:00Z`（[supervisor.py](src/codist/supervisor.py#L319) 锁外 `clock.utc_now()`，驱动 L334 `plan_warm` 与 `guard.rotate` 及 L335 `OpsLog`）、`t2 = 10:02:00Z`（[ledger_store.py](src/codist/ledger_store.py#L152-L154) 与 [L266-L267](src/codist/ledger_store.py#L266-L267) 持锁后由 `compute_write_effective_at` 盖章）。租约在落账前已被推进至 `epoch=2 / sup-2 / k2`。此外，即便无时钟回拨，L319 读历史与 L335 持锁之间亦存在**并发写者追加未结事项的 TOCTOU 窗口**，且 `append_planned` 遇 `LedgerBusy`/损坏失败时造成租约与账本脑裂；同函数 L328 `--takeover` 亦存在“锁外快照缺 10:02 风险 + 先轮换后落账脑裂”。
2. **根因归属**：**两者叠加**。仅修时点而不锁内重验仍留并发窗口与先轮换脑裂；仅移动 `guard.rotate` 而不以锁内 `gate_view()` 重验仍按 `10:01` 误放行；若把 `guard.rotate` 挪到 `store.append` 之后，则 CAS/跨项目冲突失败会留下已提交的幻影 `supervisor.handover` 事件（破坏 [test_supervisor_handover.py](tests/test_supervisor_handover.py#L1044)）。
3. **正确事务边界与不变式**：
   - `--check` 保持免锁只读。写路径（暖交接与 `--takeover`）须先持 `with store.locked():`（外账本锁、内 runtime 租约锁，严格遵循 [record_adjudication](src/codist/supervisor.py#L236) 与 [enforce_convergence_gate](src/codist/supervisor.py#L265) 既定锁序，零死锁；[record_capability_denied](src/codist/supervisor_lease.py#L249-L251) 已内置 `store._owns_lock()` → `locked=True` 支持）。
   - 锁内单次 `gate_dt, visible, physical = store.gate_view()`（`Ledger(root, clock_source=clock.utc_now)`），锁内重读 `wake_pkt`/`pending`，以 `(visible, gate_dt)` 重验 `plan_warm`/`plan_takeover`（地基生效后 `visible == physical` 且 `gate_dt >= max_eff`；地基前额外以 `classify_suffix(physical, visible, ...)` 否决隐藏后缀中的冲突 `supervisor.handover` 或隐藏未结风险/在途，而隐藏 `note.closed`/`dispatch.ended`/`proposal.decided`/`finding.adjudicated` 不在 `visible` 内绝不能解阻）。
   - `plan` 通过且账本已核验可写后，仍在 `store.locked()` 内调用 `guard.rotate(..., expected_epoch=existing.epoch, current_lease_key=..., now=gate_dt)`（保住 epoch/CAS 冲突零落账），随后立刻 `store.append("supervisor.handover", ..., plan.payload, at=store.legacy_stamp(plan.at), locked=True)`，并用 `gate_dt` 记 `OpsLog`。不改历史事件原文，不破坏 `HandoverPolicy` 纯域签名与既有无未结事项路径。
4. **防“仅移到另一锁外点”证明**：测试必须用并发钩子在 `store.locked()` 进入瞬间（锁外状态已读完、锁内 `gate_view()` 尚未执行）插入未结风险或推进账本头，证明暖交接拒绝且 `lease.json` 未变更，同时用 `CountingClock` 断言提交路径仅锁内单次读钟。

### F-02 专题判定

1. **隐藏 `gate_wrong` 清除 gap 的精确分支**：[closure.py](src/codist/closure.py#L1196) 传物理全链 `events` → [fold_milestone_findings](src/codist/gate_adjudication.py#L296) → [fold_findings](src/codist/gate_adjudication.py#L233) 从物理全链筛选 `candidates`（含 seq4）→ L242 调 [decide](src/codist/gate_adjudication.py#L194-L207)：L195 只验原始 `10:01 <= 10:01` 通过，L197 `visible_prefix` 得到 `[seq1, seq2]` 并完成注册与授权校验，但全程未核验 `event` 自身位于 `seq_list` → 返回放行投影 → L246 改写 `gap=False, adjudicated_by_seq=4`。**且 [drawing.py](src/codist/drawing.py#L409-L414) 把物理 `tx.events`（见 [registration_transaction.py](src/codist/registration_transaction.py#L52)）直接传给 `fold_drawing_findings`，存在完全相同的隐藏解阻漏洞。**
2. **三种修复落点比较与消费者影响**：
   - *仅改调用方（如只改 `closure.py`）*：漏掉 `drawing register`、`verify_drawing_close` 直接调用及未来 `prd`/`arch` 消费者，违背 R3/R4。
   - *仅在 `fold_findings` 切候选集*：直接调 `decide`（如 [closure_debt.py](src/codist/closure_debt.py#L314) `decide_debt`）与 `verify_drawing_close` 仍可接收隐藏事件。
   - *推荐：在唯一域权威 [gate_adjudication.py](src/codist/gate_adjudication.py#L171-L282) 双层闭环（与 [evidence_waiver.py](src/codist/evidence_waiver.py#L179-L191) 及 [L277-L306](src/codist/evidence_waiver.py#L277-L306) 完全同构）*：(a) `decide` 用 `visible_prefix_times(..., verify_at)` 核验 `event`（含 `seq`、type、actor、object、payload、at）确在可见前缀内，且以有效时刻 `adj_eff` 校验授权窗口 `is_active_window(gat, gexp, at=adj_eff)`；(b) `fold_findings` 与 `verify_drawing_close` 在入口统一按 `verify_at` 切出 `visible_prefix`，只从 `visible` 选候选并传入 `decide`。一次覆盖 **milestone / drawing register / drawing close / closure_debt / 未来 prd 与 arch 全部消费者**，且 `closure.py`、`drawing.py` 0 行增量。
3. **“隐藏只能否决、不能解阻”与历史合法裁决兼容**：`gate_wrong` 属解阻事实，不在可见前缀即拒绝；无倒置合法历史裁决满足 `adj_eff == adj_at <= verify_at`，100% 落在可见前缀内且窗口语义不变；含倒置屏障的历史在核验时刻推进到屏障时刻（10:02）后恢复可见并按有效时刻校验授权窗口。
4. **必测场景**：见第 5 节 F-02 测试矩阵（同截止点、历史屏障、无关后缀、隐藏同键裁决、倒置越窗与 `[*events, *events]` 幂等重放）。

---

## 3. 根因链与门禁失效原因

### 共同根因链

```
症状：官方复核 D-f3a7d687 fail（AC-236/c1、AC-236/c3 均报 missing-condition；P1×2 + P2×2）
  ↓
触发：时钟回拨（10:02→10:01）进入暖交接；历史屏障（10:02）后夹带原始 at=10:01 的 gate_wrong；
      closure_debt 省略 check_at 按本地日期筛选；冷启动死 PID 缺信封且隐藏终态遇 diff_provider 失败
  ↓
直接原因（共享机制）：
  1) 写路径锁外观察时点与副作用提前：_handover 未收口到 Ledger.locked() + gate_view()，先 rotate 后 append_planned
  2) 放行消费入口混用物理全链：gate_adjudication.fold_findings/decide 与 closure_debt.check 未统一只消费连续可见前缀
  3) 冷启动副作用提前：_reconcile_startup 把 diff_provider 移到 plan_startup 排除隐藏物理终态之前
  ↓
门禁与测试失效原因（四重盲区）：
  1) 23×4 写矩阵漏入口：_LEDGER_WRITE_SITES (L154) 虽登记 supervisor._handover，
     但 test_write_paths_share_gate_view_invariants (L4608-4635) 未纳入 supervisor.handover；
     test_every_ledger_write_site_is_registered (L4750) 仅核对字符串登记表，不校验矩阵覆盖率。
  2) 隐藏解阻反例漏类型：test_hidden_facts_never_unblock (L4641-4749) 仅覆盖 4 类事件
     (evidence.waived / drawing.reopened / note.closed / grant.issued)，完全遗漏 finding.adjudicated@2(gate_wrong)。
  3) C-04 与旧六项回归为点状/纯域覆盖：C-04 (L1741) 对 handover 仅测纯域 scan_dangling，
     未打到 CLI 真实写入口 _handover；旧六项 (test_f01~test_f06) 仅锁 D-923b7e74 的六个点位；
     L3075 冷启动隐藏终态用例始终保留了信封文件且 mock diff_provider 返回空字节，绕开了 L343 分支。
  4) AST 门语义与派生缺口：time_comparisons (L331-340) 既无法识别“锁外传 now / 锁内 append_planned”
     的事务边界分裂，也无法识别“物理全链选候选再调 is_at_or_before”，同时漏追踪 .date() 派生值。
```

### 矩阵遗漏确认与最小补证方式

**确认遗漏**：当前矩阵确实遗漏了 `supervisor.handover` 与 `gate_adjudication.fold_findings`（以及同源的 `fold_drawing_findings`）真实入口。最小补证（**不删任何既有 case、不降断言**）：
1. `test_write_paths_share_gate_view_invariants`（[test_ledger_time_view.py](tests/test_ledger_time_view.py#L4608-L4639)）扩列加入 `("supervisor", "handover_warm", ...)` 与 `("supervisor", "handover_takeover", ...)`（23×4 → **25×4**），并增断言限制门控写路径不得走锁外 `append_planned`。
2. `test_hidden_facts_never_unblock`（[test_ledger_time_view.py](tests/test_ledger_time_view.py#L4641-L4749)）增补 `kind="finding.adjudicated@2"` 子用例，同时验证 `closure`（`fold_milestone_findings`）、`drawing register`（`fold_drawing_findings`）与 `decide`。
3. 在 `time_value`（[test_ledger_time_view.py](tests/test_ledger_time_view.py#L331-L333)）把 `"date"` 加入传播属性集合，并附带正反例自测与全仓零越界断言。

---

## 4. 方案 A / B 比较与推荐

| 维度 | **方案 A（推荐）：现有模块内补唯一不变式/单一入口** | **方案 B（备选）：拆分交接事务至新服务模块 / 调任务边界** |
|---|---|---|
| 核心改动 | `supervisor_handover.py` 补纯域后缀校验与规划辅助 + `supervisor.py:_handover` 用 `nullcontext()/store.locked()` 收口事务；`gate_adjudication.py` 统一可见前缀；`ledger_time_view.py` 补日期前缀/同日助手 + `closure_debt.py`、`closure.py:1415` 委托调用；`supervisor_loop.py` 复用 `physical` 提前跳过隐藏终态补丁采集。 | 新建薄服务模块（如 `supervisor_handover_tx.py`）承接锁内交接编排与租约原子提交，或拆分 `DRW-0064/T01` 另立修复任务/升版 `DRW-0064` rev4。 |
| 写集边界 | **100% 落于 `DRW-0064/T01` 已声明 53 文件写集内**，零越界、零禁写命中。 | 新建模块越出 T01 声明写集，且触发 `ARCH-0001` 模块分层登记（`arch.module.provisional`）与图纸 `amend` 升版。 |
| 代价与影响面 | 最小 diff（仅 6~7 个生产文件 + 1 个测试文件）；保护全部消费者无 API 破坏。 | 需走架构临时登记/图纸升版/重新激活审批链，周期与协调成本显著更高。 |
| 主要风险 | `supervisor.py`（400/400）、`closure_debt.py`（428/428）、`supervisor_loop.py`（400/400）均为 **0 行余量**，须严格通过提取纯域辅助与去重守住上限，不得分号压缩或删注释。 | 范围扩大易引入与并行 Remediation V3（`DRW-0065`）的冲突与基线漂移。 |

**推荐**：优先采用 **方案 A**；仅当实际落地证明 `supervisor.py` 在**不增加分号压缩、不删注释**前提下无法守住 ≤400 行时，按止损条件立即停工，向操作员申请切换 **方案 B**。

### 方案 A 文件级写集与行数预算

| 文件路径 | 在 T01 声明写集内？ | 当前行数 | 上限预算 | 预计变更与净行数 | 单函数上限评估 |
|---|---|---|---|---|---|
| [src/codist/supervisor_handover.py](src/codist/supervisor_handover.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L405)） | 373 | ≤400 | 增纯域后缀否决/统一提交规划辅助（+15~22 行 → ≤395） | ≤40（远 ≤150） |
| [src/codist/supervisor.py](src/codist/supervisor.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L395)） | 400 | **≤400** | `_handover` 用 `nullcontext()/store.locked()` 锁内 `gate_view()`+重验+合并 warm/takeover 重复 `rotate`/留痕（净 ≤0 行 → **400**；严禁新分号压缩/删注释） | `_handover` ≤25（远 ≤150） |
| [src/codist/gate_adjudication.py](src/codist/gate_adjudication.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L407)） | 352 | ≤400 | `decide`、`fold_findings`、`verify_drawing_close` 统一可见前缀与有效时刻窗口（+12~18 行 → ≤370） | `decide` ≤60（远 ≤150） |
| [src/codist/ledger_time_view.py](src/codist/ledger_time_view.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L373)） | 190 | ≤400 | 增 `visible_prefix_on_local_date` 与 `same_utc_day`（+14~20 行 → ≤210） | ≤20（远 ≤150） |
| [src/codist/closure_debt.py](src/codist/closure_debt.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L386)） | 428 | **≤428** | L407 原地替换为 `visible_prefix_on_local_date(events, today)`（净 0 行 → **428**） | `check` 35 行（远 ≤150） |
| [src/codist/closure.py](src/codist/closure.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L385)） | 1498 | **≤1500** | F-02 需 0 行；仅因 F-03 AST 门扩追 `.date()` 命中 L1415，原地委托 `time_view.same_utc_day`（净 0 行 → **1498**） | 不变（≤150） |
| [src/codist/supervisor_loop.py](src/codist/supervisor_loop.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L397)） | 400 | **≤400** | L336 复用 `physical`，L343 仅对无物理终态的死 PID 缺信封孤儿调 `diff_provider`（净 0 行 → **400**） | `_reconcile_startup` 22 行（远 ≤150） |
| [tests/test_ledger_time_view.py](tests/test_ledger_time_view.py) | 是（[DRW-0064.md](drawings/DRW-0064.md#L418)） | 5137 | 无 ratchet 上限 | 修 AST 门 + 同步写点/时间源登记表 + 新增全部 F-01~F-04 正反例与矩阵扩展 | 单测试函数 ≤120 |

> 注：`tests/test_supervisor_handover.py`、`tests/test_m10_adjudication.py`、`tests/test_m10_debt.py`、`tests/test_supervisor_loop.py` **均不在 T01 声明写集内**，方案 A 保持零改动，只作为回归套运行。

### 授权边界

- 操作员此前授予的一轮有界修复授权（`operator@2026-12-09T13:43:02+08:00:t01-one-bounded-repair#DRW-0064/T01`）已消耗并止损（见 [adjudication-hostreview-r1-stop.md](dispatch/DRW-0064/T01/adjudication-hostreview-r1-stop.md)）。
- **执行方案 A**：必须由操作员授予**新一轮显式有界修复授权**（明确覆盖 F-01~F-04 与一轮止损，绑定新 `task_guidance` / 授权锚点），由督导按 `.codist/agents.json` 派发 code worker 施工，再走零改动官方 HostReview 复核；**不需要**升版 `DRW-0064` 或扩展写集。
- **若需转方案 B（新增文件/越出 53 文件写集）**：须先经操作员授权走 `DRW-0064` 合法 `amend`（升 rev4）及必要的 `arch.module.provisional` 登记，不得借“超出声明写集”绕过范围或架构门。

---

## 5. 必须新增 / 保留的测试与验证命令

### 必须保留（零删除、零 skip、零降断言）
- 全部既有 C-02~C-08 测试、原 `D-923b7e74` 六项回归（`test_f01`~`test_f06`）、既有 23×4 写矩阵、4 项隐藏解阻测试、`_LEDGER_WRITE_SITES` 与 `_LEDGER_TIME_SITES` 完整登记检查（同步更新被修改的两个精确站点，严禁删项或放松扫描器）。
- 既有 `test_supervisor_handover.py`、`test_m10_adjudication.py`、`test_m10_debt.py`、`test_supervisor_loop.py` 全量回归。

### 必须新增（全部落于 [tests/test_ledger_time_view.py](tests/test_ledger_time_view.py)）

| 对应缺陷 | 必增用例（反例封闭 + 正例不误杀） | 关键断言（如何证伪） |
|---|---|---|
| **F-01** | 1. **回拨反例**：地基后 `10:02` 未结风险 + 时钟回拨 `10:01` → 暖交接拒绝<br>2. **锁内重验并发反例**：在 `store.locked()` 进入瞬间（锁外读后、锁内 `gate_view` 前）向账本追加未结风险/在途派工 → 暖交接拒绝<br>3. **锁竞争/CAS 冲突反例**：账本锁被占(`LedgerBusy`)时 `lease.json` 零修改；锁内 `guard.rotate` CAS/跨项目冲突时账本零新增 `supervisor.handover`<br>4. **地基前隐藏关闭反例**：`10:00` 风险 + `10:02` 屏障 + `10:01` 隐藏 `note.closed` → `10:01` 仍拒、`10:02` 放行<br>5. **正例**：无未结事项暖交接成功（`ev["at"]` 与 `OpsLog` 均等于 `gate_dt`、`CountingClock` 单次读钟、历史字节不变）；`--check` 免锁只读；`--takeover` 回拨下快照含 `10:02` 风险<br>6. **矩阵扩展**：`handover_warm`、`handover_takeover` 并入 25×4 矩阵 | 用例 2 直接证伪“仅把判断搬到另一锁外点”；用例 1/3 证伪租约先于账本门禁轮换；用例 5 证明不误杀合法暖交接与历史回放。 |
| **F-02** | 1. **历史屏障隐藏同键 `gate_wrong`**：`10:00` 注册+授权 + `10:02` 屏障 + `10:01` 匹配 `gate_wrong` → `10:01` 查 `closure`（`fold_milestone_findings`）、`drawing.check_file(register=True)`（`fold_drawing_findings`）、`verify_drawing_close`、`decide` 全部拒绝，gap/block 保持<br>2. **同截止点推进**：同账本在 `10:02` 核验合法消除 gap<br>3. **无关后缀不误杀**：`10:00` 合法 `gate_wrong` 后接 `10:02` 无关事件，`10:01` 仍合法放行<br>4. **倒置有效时刻越授权窗**：授权 `10:00..10:01:30` + `10:02` 屏障 + 原始 `10:01` 裁决，`10:02` 按 `adj_eff=10:02` 判过期拒绝<br>5. **幂等重放**：`[*events, *events]` 与二次调用结果逐字段一致<br>6. 并入 `test_hidden_facts_never_unblock(kind="finding.adjudicated@2")` | 覆盖 4 类真实消费入口，证明隐藏 `gate_wrong` 永不解阻且不误杀合法历史裁决。 |
| **F-03** | 1. 本地日期 `[12-05, 12-06, 12-05]` 调 `closure_debt.check(today=12-05)` 仅保留连续前缀 `[seq 1]`（排除 `seq 3`），正例 `[12-05, 12-05]` 完整保留<br>2. AST `time_comparisons` 单元反例：拦截 `parse_at(e["at"]).astimezone().date() <= today` 与 `require_at(a).date() != require_at(b).date()`；全仓 `production_time_comparisons(root) == []` | 封闭不连续日期洞并证明 AST 门对 `.date()` 派生比较生效且全仓零越界。 |
| **F-04** | 1. **反例**：观察前缀 `started` + 未来屏障后隐藏 `dispatch.reconciled`（及 `dispatch.ended`）+ 死 PID + **无信封** + `diff_provider` 注入必抛 `RuntimeError` → 启动跳过、`diff_provider` 0 次调用、无补丁落盘<br>2. **正例**：真实无物理终态的死 PID 缺信封孤儿仍调 `diff_provider` 并落账 `dispatch.reconciled` 与归档补丁 | 证明隐藏终态不再触发多余 Git I/O，同时不误杀真实崩溃孤儿恢复。 |

### 授权施工与验收阶段离线验证命令（本班未执行）

```powershell
# 1. 核心时间视图、矩阵、AST 门与新正反例（含 C-02~C-08）
{python} -m unittest tests.test_ledger_time_view -v

# 2. 受影响域与入口既有回归套（未改动原测试文件）
{python} -m unittest tests.test_supervisor_handover tests.test_m10_adjudication tests.test_m10_debt tests.test_supervisor_loop tests.test_supervisor_recovery_boundaries tests.test_supervisor_recovery_projection tests.test_supervisor_resume tests.test_m10_rituals -v

# 3. 架构分层、R1 行数与单函数上限、图纸门禁
{python} -m codist.arch_ratchet check --root .
{python} -m codist.arch check arch/ARCH-0001.md --root .
{python} -m codist.drawing check drawings/DRW-0064.md --root .
```

---

## 6. P2 处置建议与修复顺序

- **F-03（与 P1 部分同根，必须本轮同步修复）**：[closure_debt.py](src/codist/closure_debt.py#L407) 直接破坏 `AC-236/c3` 的连续可见前缀不变式及 R17 单一时间所有者，在官方报告中已构成 `AC-236/c3` 的 `missing-condition` 事实依据；AST 门漏追 `.date()` 属直接关联防回归门禁。**不得豁免或顺延。**
- **F-04（独立副作用顺序回归，建议本轮一并清零）**：与 P1 不同根，是 T01 重排冷启动时把 `diff_provider` 挪到 `plan_startup` 之前引发的 I/O 顺序缺陷；改动仅在 `supervisor_loop.py` 复用既有变量（0 净增行），一并修复成本极低，避免带 open P2 进入收口。
- **推荐修复顺序（单轮有界修复内按依赖推进）**：
  1. **先补基座与探测器**：`ledger_time_view.py` 增日期前缀/同日助手 + `tests/test_ledger_time_view.py` 增强 AST 门 `.date()` 追踪（先红后绿，立即扫出全仓包括 [closure.py](src/codist/closure.py#L1415) 在内的所有 `.date()` 比较）。
  2. **修 F-02（P1）**：`gate_adjudication.py` 统一 `decide`/`fold_findings`/`verify_drawing_close` 可见前缀约束 + 补齐全部 F-02 与 `test_hidden_facts_never_unblock` 测试。
  3. **修 F-01（P1）**：`supervisor_handover.py` + `supervisor.py:_handover` 收口锁内事务边界 + 扩展 25×4 矩阵与并发/回拨/CAS 反例测试。
  4. **修 F-03 & F-04（P2）**：`closure_debt.py:407`、`closure.py:1415`、`supervisor_loop.py:336-343` + 对应正反例与登记表更新。
  5. **全套离线验证与架构/ratchet 检查** → 冻结新 `code-bundle.json` → 零改动官方 HostReview 复核。

---

## 7. 风险、不做事项与一轮止损条件

### 关键风险与缓解
1. **零余量天花板风险**：`supervisor.py`（400/400）、`closure_debt.py`（428/428）、`supervisor_loop.py`（400/400）均无余量。缓解：纯逻辑下沉至有余量的纯域模块（`supervisor_handover.py` 余 27 行、`ledger_time_view.py` 余 210 行、`gate_adjudication.py` 余 48 行），绝不用分号压缩或删注释凑行数。
2. **AST 扩追 `.date()` 触发额外命中**：已静态预判 [closure.py](src/codist/closure.py#L1415) 会被命中（[ledger_store.py](src/codist/ledger_store.py#L92) 与 [drawing.py](src/codist/drawing.py#L1169) 走 `.date().isoformat()` 若仅追 `"date"` 则不误伤）。实施第一步先跑 AST 门摸清精确全仓命中集，若出现 T01 写集外命中立刻止损上报。
3. **写点表/时间源表计数同步**：`_LEDGER_WRITE_SITES`（55/61）与 `_LEDGER_TIME_SITES`（100/101）严格精确比对；`_handover` 由 `append_planned` 改为 `gate_view`+`legacy_stamp`、`closure_debt.py:407` 移除 `parse_at` 时须同步更新精确登记表与计数。
4. **锁内 `rotate` 后极端磁盘 I/O 残余窗口**：持 `store.locked()` 且已验真账本与载荷后再 `guard.rotate`，已关闭全部业务拒绝、时钟回拨、并发冲突与 `LedgerBusy` 脑裂窗口；仅残余极端磁盘满导致 `append` 抛 `OSError` 的底层硬件故障窗口，不为此超纲引入重型两阶段租约日志。
5. **旁路观察备案（记入待办，本轮不扩面）**：写点表显示 [prd.py](src/codist/prd.py#L147)（`_ensure_resign_event`）与 [supervisor_adhoc.py](src/codist/supervisor_adhoc.py#L379)（`resume_once`）仍使用 `append_planned`，建议督导记入 `docs/TODO.md` 后续单独复核，不混入本轮扩面；另注意 `supervisor_wake` 单跑存在基线已登记的 25 失败 / 3 错误，勿误判为本轮回归。

### 明确不做事项
- 不缩减 REQ-210 / AC-236 任何条款；不豁免 F-03 / F-04 任一 P2。
- 不删除既有测试、不加 `skip` / `expectedFailure`、不降低断言强度。
- 不增加 `force` / 环境变量后门；不改写历史账本或既有事件原文。
- 不放宽 AST 门、校验器或 `arch/ratchet.json` 上限；不靠多语句分号压缩或删注释规避行数预算。

### 一轮止损条件（触发任一条即停工，交操作员裁决）
1. 在不增分号压缩、不删注释前提下，任一目标文件超行数预算（`supervisor.py` >400、`closure.py` >1500、`closure_debt.py` >428、`supervisor_loop.py` >400）或任一函数 >150 行。
2. AST 门扩追 `.date()` 后暴露超出 T01 53 文件声明写集的生产违规点。
3. 新一轮有界修复后的零改动官方 HostReview 仍给出 P0/P1，或原 `D-923b7e74` 六项中任一项复发。
4. 实施中发现必须新增模块（触发 `ARCH-0001` 变更）、升版 `DRW-0064` 或触碰既有历史账本。

```json
```
