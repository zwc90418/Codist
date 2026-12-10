## 结论先行

五文件冻结实现**已完整满足 `AC-230/c1..c3`**，前序 11 项代码问题全部闭合，CLI/督导可达的真实账本路径上**无新增可复现 P0/P1**（仅存 1 条需三图交错重开手工拼账的纯内存折叠边界，属非阻断 P2/P3）。多轮不收敛**主因并非代码失控，而是工具链与证据路由失配（D，45%）叠加图纸跨任务切分歧义（B，25%）**：`supervisor_bundle` 按当次脏工作树拍基线致跨轮漏绑（B30）与零改动拒发，且 `DRW-0059` 顶层 `forbidden` 误封 `dispatch/**` 与宿主 HMAC 准入锁共同阻断 worker 发布（B31）。**推荐方案 A**：由宿主按 `HEAD` 基线与已注册图纸 3 文件声明权威重建累计 `task.diff` / `code-bundle.json`，跑独立正式 `@2` 评审并将 2 项已批未声明文件按 P2 记债后由督导验收 `T02`，零改码止损。

---

## 一、五问逐条调查

### 1. 代码收敛性

**结论**：当前冻结五文件**已满足 `AC-230/c1..c3`**，行数与架构分层守住硬顶，历史轮次检出的 11 项代码问题全部闭合；**在生产入口可达的账本历史上无新增 P0/P1**。静态深查仅发现 **1 条纯内存合成账本边界**（多抢占图栈底 `drawing.reopened`，不违反 `AC-230`，定性 P2/P3）与 **1 项正式 `@2` 声明差集事实**（2 个督导已批未声明文件必出 P2 `BREAK_UNDECLARED_FILE`，转收口债不阻断放行）。

#### 1.1 冻结实现与 `AC-230` 核对

| 核查项 | 状态 | `file:line` 证据与核实结论 |
|---|---|---|
| 五文件冻结快照与行数硬顶 | 满足 | [supervisor_resume.py:1-300](file:///F:/codist/src/codist/supervisor_resume.py#L1-L300)（300/400，`domain` 层零 I/O 零墙钟）、[supervisor_wake.py:1-400](file:///F:/codist/src/codist/supervisor_wake.py#L1-L400)（400/400，净增 0）、[supervisor_authority.py:1-400](file:///F:/codist/src/codist/supervisor_authority.py#L1-L400)（400/400，净增 0）、[supervisor.py:1-400](file:///F:/codist/src/codist/supervisor.py#L1-L400)（400/400，净增 0）、[test_supervisor_resume.py:1-516](file:///F:/codist/tests/test_supervisor_resume.py#L1-L516)（23 个离线测试，零 `skip`）；哈希与 [code-bundle.candidate.json:19-44](file:///F:/codist/run/workers/2432ebb4289f4c9680a869d011a1086f/code-bundle.candidate.json#L19-L44) 完全一致。 |
| `AC-230/c1` 无匹配裁决续停 | 满足 | [supervisor_resume.py:71-152](file:///F:/codist/src/codist/supervisor_resume.py#L71-L152) 默认 fail-closed 返回 `Disposition.PAUSED`；[supervisor_wake.py:141](file:///F:/codist/src/codist/supervisor_wake.py#L141)、[supervisor_wake.py:175](file:///F:/codist/src/codist/supervisor_wake.py#L175)、[supervisor_wake.py:267-271](file:///F:/codist/src/codist/supervisor_wake.py#L267-L271) 落 `wake_packet.json` 停机，不进入 [supervisor_wake.py:166](file:///F:/codist/src/codist/supervisor_wake.py#L166) `_launch`；覆盖见 [test_supervisor_resume.py:92-116](file:///F:/codist/tests/test_supervisor_resume.py#L92-L116)。 |
| `AC-230/c2` 拒绝不派与错键拒写 | 满足 | [supervisor_resume.py:47-59](file:///F:/codist/src/codist/supervisor_resume.py#L47-L59) 全量散列六维 `[dispatch_id, run_id, ended_seq, drawing_id, revision, task_id]`；[supervisor_authority.py:259](file:///F:/codist/src/codist/supervisor_authority.py#L259) 限定 `supervisor` 角色；[supervisor_resume.py:267-285](file:///F:/codist/src/codist/supervisor_resume.py#L267-L285) 与 [supervisor.py:29-30](file:///F:/codist/src/codist/supervisor.py#L29-L30)、[supervisor.py:238-255](file:///F:/codist/src/codist/supervisor.py#L238-L255) 在账本锁+租约锁双锁内重验实时终态信封（路径、SHA-256、`file_id`、`parse_done_envelope` 内部双 ID 与 `propose_pending`），错配/已拒后重批一律拒 `E_FIELD_OUT_OF_RANGE`；覆盖见 [test_supervisor_resume.py:118-175](file:///F:/codist/tests/test_supervisor_resume.py#L118-L175)。 |
| `AC-230/c3` 获准单次续派与幂等 | 满足 | 同键重放走 [supervisor.py:241-243](file:///F:/codist/src/codist/supervisor.py#L241-L243) `committed` 幂等返回；获准首轮派发绑定 `expected_head`（[supervisor_wake.py:166](file:///F:/codist/src/codist/supervisor_wake.py#L166)、[supervisor_wake.py:185](file:///F:/codist/src/codist/supervisor_wake.py#L185)）；后继请求落账（含 `dispatch.reconciled` 中断后继）后，[supervisor_resume.py:129-132](file:///F:/codist/src/codist/supervisor_resume.py#L129-L132) 与 [supervisor_resume.py:212-221](file:///F:/codist/src/codist/supervisor_resume.py#L212-L221) 折叠为 `ALREADY_RESUMED`，二次重启在 [supervisor_wake.py:165](file:///F:/codist/src/codist/supervisor_wake.py#L165) 停于 `repair` 零再派，旧 `dispatch.ended` 原始字节不变；覆盖见 [test_supervisor_resume.py:177-246](file:///F:/codist/tests/test_supervisor_resume.py#L177-L246)。 |
| 前序 11 项代码发现闭合 | 满足 | `astra-r1`（4 P1 + 1 P2）、`astra-r2`（4 代码 P1）及 [D-c0afa71d8be444589c129bb23cfa06f2.json:53-89](file:///F:/codist/reviews/D-c0afa71d8be444589c129bb23cfa06f2.json#L53-L89) 的 `F-03` P1（[supervisor_resume.py:198-202](file:///F:/codist/src/codist/supervisor_resume.py#L198-L202) 改调 `_parse_iso_aware` 过滤无时区 `at`）、`F-04` P2（[supervisor_resume.py:185-189](file:///F:/codist/src/codist/supervisor_resume.py#L185-L189) 校验 `envelope_file_id` 双 `int` 序列）、`F-05` P3（[supervisor_resume.py:252-264](file:///F:/codist/src/codist/supervisor_resume.py#L252-L264) 复用 `supervisor_judge.open_dispatch_signal`）全部修复并有回归测试锁定（[test_supervisor_resume.py:248-516](file:///F:/codist/tests/test_supervisor_resume.py#L248-L516)）。 |

#### 1.2 唯一残余静态边界与最小必要反例（不以“看起来可以”替代判断）

- **位置**：[supervisor_resume.py:106-116](file:///F:/codist/src/codist/supervisor_resume.py#L106-L116) 对照 [deferred_resume.py:89-106](file:///F:/codist/src/codist/deferred_resume.py#L89-L106)。
- **机理**：r3a 按 [astra-r2.md:13](file:///F:/codist/dispatch/DRW-0059/T02/astra-r2.md#L13) 建议，用单条 `drawing.*` 事件前后的栈顶活动图 `before/after = context.active_registration()[0]` 维护 `preemptors`。但 `DrawingContext._activations` 是有序栈、`active_registration()` 只返回**栈顶**未关图纸。当存在两张抢占图 `B`、`C` 且 `C` 居栈顶时，对栈底已关闭的 `B` 落 `drawing.reopened(B)` 会把 `B` 从 `_closed` 移除（恢复未关闭态），但此时 `before == after == C`，`line 115` 的 `after != before` 为假，`B` 未重新加入 `preemptors`。
- **最小 7 步合成反例**（设暂停终态绑定 `A=DRW-0059 rev1/T02`，`A/B/C` 均已 `drawing.validated`，在 `D-1` `dispatch.ended(propose_pending)` 之后追加）：
  1. `drawing.activated(B, rev=1)` → `preemptors={"B"}`；
  2. `drawing.closed(B)` → `preemptors=set()`, `_closed={"B"}`；
  3. `drawing.activated(C, rev=1)` → `preemptors={"C"}`, `_activations=[A, B, C]`；
  4. `drawing.reopened(B)` → `_closed=set()`（`B` 已重开未关），但 `before == after == C`，`B` 漏入 `preemptors`；
  5. `drawing.activated(A, rev=1)` → `_activations=[B, C, A]`，`activated == expected_pin` 不触发 `line 110` 暂停返回；
  6. `drawing.closed(C)` → `preemptors.discard("C")` 使 `preemptors=set()`；
  7. `proposal.decided(proposal_id, "approved")` → `fold_terminal_disposition` 返回 `Disposition.GRANTED`（此时抢占图 `B` 在 `DrawingContext` 中仍未再次关闭）。
- **定性与可执行建议**：
  1. **不构成 T02 的 P0/P1**：`AC-230`（[DRW-0059.md:357-385](file:///F:/codist/drawings/DRW-0059.md#L357-L385)）不涉及多图嵌套重开；且生产入口 [activation.py:98-100](file:///F:/codist/src/codist/activation.py#L98-L100) 对同 `(id, rev)` 幂等返回既有激活事件，串行施工流不会产生该序列。
  2. **不要为此单开盲修轮**：仅在未来确因其他阻断项重编 `supervisor_resume.py` 时，于 `line 115` 补判 `kind == "drawing.reopened" and body["drawing_id"] != drawing_id and body["drawing_id"] in context._activations` 即可。

---

### 2. 多轮根因

**结论**：剩余与历史震荡的主因是 **D 工具链/证据路由失配（45%）**，核心诱因是 **B 图纸契约与跨任务切分歧义（25%）**，次要诱因是 **A 前两轮代码边界遗漏（20%）**，放大器是 **C 手工对抗审与宿主 `@2` 通道切换带来的口径漂移（10%）**。到 r3b 后生产代码其实已经收敛，r3c 与 r4 的全部消耗均由工具链缺陷驱动。

| 类别 | 权重 | 角色 | 关键证据与具体表现 |
|---|---|---|---|
| **D 工具链 / 证据路由** | **45%** | **主因** | ① `codex --sandbox workspace-write`（[channel_adapter.py:119](file:///F:/codist/src/codist/channel_adapter.py#L119)）致 Windows `TemporaryDirectory` 报 `WinError 5`（B1/B9）；② worker 建仓内副本绕沙箱，触发 [worker.py:52-54](file:///F:/codist/src/codist/worker.py#L52-L54) `rglob("REGISTRY.json")` 扫中 `run/` 内 54 个文件误判 `failed / BLOCK_WORKER_DENYLIST`（B28，`seq=1723`）；③ 旧失败终态在 [supervisor_wake.py:141-145](file:///F:/codist/src/codist/supervisor_wake.py#L141-L145) 抢先停机拦死 `redispatch-list.json`（B29）；④ [supervisor_bundle.py:389](file:///F:/codist/src/codist/supervisor_bundle.py#L389) 按当次脏工作树拍基线，致 `D-349f46...` 只绑 1 个测试文件产出假全绿（B30）；⑤ `L1.forbidden` 含 `dispatch/**` 与宿主零改动拒发锁死 r4（B31）。 |
| **B 契约 / 设计歧义** | **25%** | **核心诱因** | ① **T02/T03 写集倒挂**：[DRW-0059.md:1094-1107](file:///F:/codist/drawings/DRW-0059.md#L1094-L1107)（`W-02` 负例 `EP-02`）要求 T02 在持租约写入口拒 `E_FIELD_OUT_OF_RANGE`，却把 `supervisor.py` 与终端裁决服务划给依赖 T02 的 T03（[DRW-0059.md:435,504-524](file:///F:/codist/drawings/DRW-0059.md#L435)），T02 声明写集仅列 3 文件（[DRW-0059.md:413-417](file:///F:/codist/drawings/DRW-0059.md#L413-L417)），逼迫 T02 跨出写集改 `supervisor_authority.py` 与 `supervisor.py`；② `AC-230` 未预定义同轮多提案归属与跨图抢占重开细则。 |
| **A 代码质量** | **20%** | **早期诱因** | r1 漏了源事件坐标自洽与 `pending` 恢复竞态（[astra-r1.md:7-14](file:///F:/codist/dispatch/DRW-0059/T02/astra-r1.md#L7-L14)）；r2 新写的双锁重验与时间函数带入锁外取时窗口及无时区 `at` 的 `TypeError`（[astra-r2.md:9-15](file:///F:/codist/dispatch/DRW-0059/T02/astra-r2.md#L9-L15)、`D-c0afa` `F-03`/`F-04`）。r3b 后代码缺陷清零。 |
| **C 评审口径漂移** | **10%** | **放大器** | r1/r2 因宿主评审会话中断（`aborted`）改用手工内存对抗审（`astra-r1`/`r2`），专攻合成账本序列；r3a 切回宿主 `@2` 改审 AST 异常与未声明文件；r3c 又因 B30 退化为无 `--prior-review` 的单测试文件 baseline 审（[review_channel.py:1345-1355](file:///F:/codist/src/codist/review_channel.py#L1345-L1355)），造成每轮焦点跳跃。 |

- **影响面四阶迁移链**：
  `r1 恢复纯折叠（3+1 文件）` → `r2 裁决双锁与 pending 恢复（扩至第 5 文件 supervisor.py）` → `r3a/r3b/r3c 异常硬化完成，但连撞 B28 误杀终态 → B29 手工重激活 → D-201f36 中断对账 → B30 脏树基线只绑测试文件` → `r4 零改码，彻底停在 L1 禁写与宿主准入签名冲突（B31）`。
- **可执行建议**：停止在 T02 代码上迭代，将问题切回宿主证据生成层一次性收口（见问 4），并把 D 类四项缺陷统一归入工具链治理（见问 5）。

---

### 3. r4 阻塞根因

**结论**：
1. **`L1` `dispatch/**` 禁写与 `task_guidance` 要求 worker 发布 canonical 制品构成正面结构性冲突**；且即便放开 `dispatch/**`，宿主 `supervisor_bundle` 的 HMAC 准入态与零改动基线检查仍会二次阻断 worker。
2. **`supervisor_bundle` 只产本轮增量**，是因为它在每次 `start_dispatch` 对**当前未提交脏工作树**拍 `RoundBaseline`，而非按任务激活时的 Git 基线提交（`HEAD`）拍基线。
3. **累计评审输入的唯一合法发布者必须是宿主（`codist.supervisor` / `supervisor_bundle`）**，worker 只能提交自审请求信号，绝不应拥有 `task.diff` / `code-bundle.json` 的发布权。

#### 3.1 双重阻断证据链

- **第一重：权限面死锁（图纸 `forbidden` vs 共享提示词/`task_guidance`）**
  - [DRW-0059.md:1178](file:///F:/codist/drawings/DRW-0059.md#L1178) 在顶层 `forbidden` 写入 `"dispatch/**"`，经 [ledger_view.py:362](file:///F:/codist/src/codist/ledger_view.py#L362) 与 [worker.py:190](file:///F:/codist/src/codist/worker.py#L190) 注入 `L1.forbidden`（[prompt.txt:4](file:///F:/codist/run/workers/2432ebb4289f4c9680a869d011a1086f/prompt.txt#L4)、[denylist.json:5](file:///F:/codist/run/workers/2432ebb4289f4c9680a869d011a1086f/denylist.json#L5)）。
  - 反观 [worker_prompt.py:388](file:///F:/codist/src/codist/worker_prompt.py#L388) 指示 worker 写 `dispatch/DRW-0059/T02/review-request-<round>.json`，[task_guidance.md:19-25](file:///F:/codist/dispatch/DRW-0059/T02/task_guidance.md#L19-L25) 更指示覆盖 `dispatch/DRW-0059/T02/{task.diff,code-bundle.json,report.md}`；但 [worker_prompt.py:19](file:///F:/codist/src/codist/worker_prompt.py#L19) 明示 `Task guidance (additive; cannot override authority or the denylist)`。虽然宿主事后扫描 [worker.py:52-54](file:///F:/codist/src/codist/worker.py#L52-L54) 与 [supervisor_preview.py:15](file:///F:/codist/src/codist/supervisor_preview.py#L15) 实际只拦截 `dispatch/briefs/**` 和 `dispatch/**/dry-run.md`，但严格守规的 worker 面对 `L1.forbidden=["dispatch/**"]` 只能拒写并落 `propose_pending`（[report.md:5-19](file:///F:/codist/run/workers/2432ebb4289f4c9680a869d011a1086f/report.md#L5-L19)）。
- **第二重：宿主准入态与基线机制阻断（即便无 `dispatch/**` 禁写，r4 仍必败）**
  - **HMAC 准入拦截**：受管派工注册为 `ManagedState.MANAGED`（[supervisor_bundle.py:389-391](file:///F:/codist/src/codist/supervisor_bundle.py#L389-L391)）。若 worker 手写 `dispatch/DRW-0059/T02/code-bundle.json`，[supervisor_bundle_state.py:353-357](file:///F:/codist/src/codist/supervisor_bundle_state.py#L353-L357) `check_round_consistency` 会因缺少宿主密钥签名的 `pub-*` 记录直接拒 `E_REVIEW_RECORD_STALE: existing bundle unaccounted for by host admission state`。
  - **零改动基线拒发**：[supervisor_wake.py:384](file:///F:/codist/src/codist/supervisor_wake.py#L384) → [supervisor_bundle.py:389](file:///F:/codist/src/codist/supervisor_bundle.py#L389) `capture_baseline`（[supervisor_bundle.py:127-130](file:///F:/codist/src/codist/supervisor_bundle.py#L127-L130)）在每次派工启动时扫描**当次脏工作树**作为 `RoundBaseline`。多轮不提交时，前轮改动被吞入后轮基线，`_extract_snapshot`（[supervisor_bundle.py:163-171](file:///F:/codist/src/codist/supervisor_bundle.py#L163-L171)）只比较相对当次启动的变化：在 r3c 只产出末轮改动的 1 个测试文件（[code-bundle.json:5-12](file:///F:/codist/dispatch/DRW-0059/T02/code-bundle.json#L5-L12)），在 r4 零改动轮则直接抛 `E_FIELD_OUT_OF_RANGE: /changed: no real workspace changes since round baseline`。
  - **候选声明失真**：worker 按 [task_guidance.md:20](file:///F:/codist/dispatch/DRW-0059/T02/task_guidance.md#L20) 生成的 [code-bundle.candidate.json:10-49](file:///F:/codist/run/workers/2432ebb4289f4c9680a869d011a1086f/code-bundle.candidate.json#L10-L49) 把全部 5 文件填进 `declared`（使 `undeclared=[]`），与宿主权威 [supervisor_bundle.py:131-137](file:///F:/codist/src/codist/supervisor_bundle.py#L131-L137) 从已注册图纸解析的 3 文件 `declared` 不符。
- **可执行建议**：废弃“让 worker 代写 `task.diff` / `code-bundle.json`”的做法；累计评审包统一由宿主按任务基线提交（`HEAD`）与已注册图纸声明权威构建。

---

### 4. 最小合法恢复方案

**结论**：**唯一推荐方案 A（宿主核验冻结五文件与候选 diff 后，按 `HEAD=e1119a0f` 基线 + 已注册图纸 3 文件 `declared` 权威重建 canonical `task.diff` 与 `code-bundle.json`，跑独立正式 `@2` baseline 评审并将未声明 2 文件按 P2 记债后由督导完成验收）**。

#### 4.1 四方案横向对比

| 维度 | **A 宿主核验后权威发布 canonical bundle（推荐）** | **B 调整证据路径 denylist 例外** | **C 评审桥直读 `run/` 候选** | **D 改图升 rev3 / 拆新任务后再审** |
|---|---|---|---|---|
| **合规性** | **合规**：严守 `REQ-203` 宿主唯一产包权，如实暴露 2 个 `undeclared` 文件受审，零改生产代码。 | **当前单用无效**：改已派工图的 `forbidden` 撞冻结规则（[supervisor_authority.py:345-347](file:///F:/codist/src/codist/supervisor_authority.py#L345-L347)），且解不开宿主零改动拒发与 `pub-*` 签名锁。 | **违法（否决）**：击穿 `REQ-203`（`T01`/`T04`）宿主防自报隔离边界，纵容 worker 伪造 `declared=[]` 掩盖爆炸半径。 | **合规但昂贵**：消耗 `DRW-0059` 修图预算（已用 1/3）或需 `operator.override` 解冻已派工 T02，为纯证据问题空转。 |
| **触碰禁写模块** | **0 个**（不改任何 `src/`、`tests/`、`drawings/`）。 | 需改 `DRW-0059.md` 或 `worker.py`（禁改）。 | 需改 `review_channel.py` / `supervisor_bundle.py`（禁改）。 | 需改 `DRW-0059.md` 并重走图纸评审/代签/注册。 |
| **避开 `seq=1735` 死锁** | **直接绕开**：无需重批已 `denied` 的 `D-5d74...`（[supervisor_resume.py:277](file:///F:/codist/src/codist/supervisor_resume.py#L277)），不撞 `B29` 与 `K=2` 阶梯（当前已 `1/2`）。 | 仍需第 5 轮派工，必撞 `B29` 与 `K=2` 风险。 | 同左。 | 升版重激活后仍需重跑整轮 worker。 |
| **适用定位** | **当前 `T02` 立即止损收口**。 | 归入后续工具链专项修复（仅放行 `review-request-*.json` 与 `report.md`，不放行 `code-bundle.json`）。 | **永不采用**。 | 仅用于后续独立工具链修复图（不阻塞 `T02`）。 |

- **方案 A 关键防呆要求（绝不可原样复制候选清单）**：
  [code-bundle.candidate.json:10-49](file:///F:/codist/run/workers/2432ebb4289f4c9680a869d011a1086f/code-bundle.candidate.json#L10-L49) 的 `diff_path` 指向 `run/workers/...` 且 `declared` 误填了 5 文件。宿主发布时**必须**用 [supervisor_bundle.py:131-137](file:///F:/codist/src/codist/supervisor_bundle.py#L131-L137) `resolve_declared_paths`（3 文件）与 [code_bundle.py:92-123](file:///F:/codist/src/codist/code_bundle.py#L92-L123) `build_bundle` / `verify_bundle` 权威产出 `dispatch/DRW-0059/T02/task.diff` 与 `dispatch/DRW-0059/T02/code-bundle.json`（使 `changed` 为 5 文件、`undeclared` 如实为 `["src/codist/supervisor.py", "src/codist/supervisor_authority.py"]`），再调用独立通道执行 `codist.review run --type code --mode baseline --stage build --task DRW-0059/T02`，对产出的 P2 落账 `reviews/P2-DEBT.json`，最后对齐 `M10B` 既有督导验收判例（[current.jsonl:1650-1653](file:///F:/codist/ledger/current.jsonl#L1650-L1653)、[current.jsonl:1685-1686](file:///F:/codist/ledger/current.jsonl#L1685-L1686)、[current.jsonl:1704-1705](file:///F:/codist/ledger/current.jsonl#L1704-L1705)）提交五文件并追加 `task.completed` → `task.accepted`。

---

### 5. 止损与推广

**结论**：
1. **`B28`、`B29`、`B30`（连同本次 r4 的 `B31` 与诱因 `B1/B9`）应合并为同一个“多轮施工—宿主自审—终态结算”工具链调查**，无需拆成三个孤立调查。
2. **修复切分必须与 `DRW-0059/T03` 去重**：`T03`（`AC-231`）已覆盖仓外 `TEMP/TMP`（`c2`）与派前运行期不可读目录容错（`c3/c4`），剩余 4 个缺口（`worker._protected` 事后扫描排除 `run/`、旧终态与显式重派优先级、`supervisor_bundle` 任务级累计基线、图纸 `forbidden` 误封 `dispatch/**` 校验）在 `T03` 之后合并入单张工具链修复图。

#### 5.1 为什么合并为一个调查

五者是同一条未提交多轮修复链上的单向因果链：
`B1/B9（沙箱 TEMP 拒写）` → worker 建 `run/` 内拷仓 → `B28（worker._protected 全盘扫 REGISTRY.json 误判 failed）` → `B29（WakeService._settle 先于 redispatch-list 拦截旧终态，逼出手工重激活与跨 dispatch 续修）` → `B30（supervisor_bundle 按当次脏树拍基线 + 跨 dispatch 丢 --prior-review，末轮只绑 1 个文件）` → 发起零改码补审轮 → `B31（DRW forbidden 封死 dispatch/** + 宿主零改动拒发）`。拆开调查会导致 `worker.py`、`supervisor_wake.py`、`supervisor_bundle.py` 与图纸模板各自打补丁、二次互撞。

#### 5.2 Go / No-Go 清单

- **`T02` 受理前 Go/No-Go（缺一 No-Go）**：
  1. 五文件字节哈希与行数核验等于冻结基线（`300/400/400/400/516`），无其他未声明源码改动；
  2. `dispatch/DRW-0059/T02/task.diff` 与 `code-bundle.json` 由宿主按 `HEAD=e1119a0f` + 注册图纸 3 文件 `declared` 权威生成，`undeclared` 精确含 `supervisor.py`、`supervisor_authority.py`，`code_bundle.verify_bundle` 退出 0；
  3. 独立通道（异于施工通道 `openai/gpt-5.4`）产出绑定该 `code-bundle.json` 的正式 `codist/review@2` 报告，`conclusion` 为 `pass` 或 `pass-with-notes`，`P0=0, P1=0`；
  4. 报告中全部未清 `P2`（含 2 条 `BREAK_UNDECLARED_FILE`）已带 `owner` 与合法 `due` 登记入 `reviews/P2-DEBT.json`，且 [review_checks.py:1116-1136](file:///F:/codist/src/codist/review_checks.py#L1116-L1136) 的 `dispatch` 门与 `closure` 门全绿；
  5. 督导实跑 `C-04`、`C-05`、`C-06`、`arch check` 全绿，无在飞 worker；
  6. 精确暂存并提交 T02 五文件生成干净 `HEAD`，再落 `task.completed` 与 `task.accepted`（绑定新 commit 与累计 `@2` 报告）。

- **`T03` 派发前 Go/No-Go（缺一 No-Go）**：
  1. `DRW-0059/T02` 已落账 `task.accepted`（满足 [DRW-0059.md:435,440](file:///F:/codist/drawings/DRW-0059.md#L435) 前置条件）；
  2. **工作树已干净提交**：`T03` 写集包含 `supervisor.py` 与 `supervisor_wake.py`（[DRW-0059.md:516-530](file:///F:/codist/drawings/DRW-0059.md#L516-L530)），严禁带着 T02 未提交工作树派 `T03`（否则直接复发 `B30` 基线污染）；
  3. **预置 `B31` 防护**：`DRW-0059` rev2 顶层 `forbidden` 仍含 `"dispatch/**"`（[DRW-0059.md:1178](file:///F:/codist/drawings/DRW-0059.md#L1178)）——`T03/task_guidance.md` **严禁**再写任何要求 worker 覆盖 `dispatch/**/code-bundle.json` 或 `task.diff` 的越权指令；若 T03 worker 在首轮代码写完后同样因 `L1.forbidden` 停于 `propose_pending`，督导直接按方案 A 宿主权威发包验收，不派二轮空跑；
  4. 清理 `run/workers/22f0f6...` 等历史残留临时拷仓与不可枚举测试目录，防止派前撞 `B27`/`B28`；
  5. 确认主备通道非冷却、`supervisor check-config --json` 全绿后，再落 `task.activated(DRW-0059/T03)`。

- **若建议再派一轮，为何不是盲修的严格判据**：
  当前**不应**再派 T02 代码轮。**唯有**独立累计 `@2` 评审在五文件中新检出真实可复现的 **P0/P1** 时才允许再派一轮；且派前必须先：① 将当前五文件纳入已知基线或修通任务级基线（防 `B30`）、② 移除矛盾 `task_guidance`（防 `B31`）、③ 处理 `seq=1735` 旧终态与 `ConvergenceLadder` `1/2` 阈值授权（防 `B29` 与 `K=2` 误封），以**单点反例 + 精确 `file:line` + 预期红转绿断言**派发，方非盲修。

---

## 二、推荐方案与验收句

### 推荐方案（方案 A：宿主权威累计发包 + 独立 `@2` 验收）

1. **所需授权**：
   - 操作员确认（或既有 `M10B` 交接承继授权下明确留痕）：批准督导对 `DRW-0059/T02` 采用宿主权威重建累计 `code-bundle.json` + 独立正式 `@2` 累计评审完成验收，并确认 `src/codist/supervisor.py`、`src/codist/supervisor_authority.py` 两项净增 `0` 行的跨界薄接线作为已披露 `P2` 收口债登记入 `reviews/P2-DEBT.json`（随收口图纸归档/对齐清零，不改 T02 冻结代码）。
2. **逐字可执行验收句**：
   - **验收句 1（冻结与清单绑定）**：`五文件工作树字节 SHA-256 与冻结值完全一致；dispatch/DRW-0059/T02/task.diff 与 code-bundle.json 由宿主按 HEAD=e1119a0f 基线与已注册 DRW-0059 rev2 声明（declared=3 文件、changed=5 文件、undeclared=2 文件）生成并通过 code_bundle.verify_bundle 校验。`
   - **验收句 2（独立正式评审与清债）**：`独立评审通道对上述累计 code-bundle.json 产出 schema=codist/review@2、mode=baseline 正式报告，conclusion ∈ {pass, pass-with-notes} 且 P0=0、P1=0；报告中全部未清 P2（含 F-01/F-02 BREAK_UNDECLARED_FILE）已带 owner 与有效 due 落盘 reviews/P2-DEBT.json，review_checks.gates 的 dispatch 与 closure 门均返回 pass。`
   - **验收句 3（门禁复核与落账）**：`C-04、C-05、C-06 与 arch check 实跑退出码均为 0；五文件单独提交生成新 HEAD 后，账本顺序追加 DRW-0059/T02 的 task.completed 与 task.accepted，codist.next 指向 DRW-0059/T03。`
3. **四条绝不放宽的边界**：
   - **不伪造 `declared`**：严禁把 `supervisor.py` 与 `supervisor_authority.py` 塞进 `code-bundle.json` 的 `declared` 伪装零越界；
   - **不放行单文件增量前报**：严禁拿仅绑定 1 个测试文件的 [D-349f462a398b4233a251f54da86706c1.json](file:///F:/codist/reviews/D-349f462a398b4233a251f54da86706c1.json) 充当 T02 累计验收依据；
   - **不打破独立评审铁律**：严禁督导自签 `@2` 报告或使用与施工同厂商/同模型通道出报告（[supervisor_authority.py:306-308](file:///F:/codist/src/codist/supervisor_authority.py#L306-L308)）；
   - **不开放评审桥读 `run/`**：严禁让 `HostReview` 或 `submit` 接受无宿主准入校验的 worker 私有目录候选。

---

## 三、风险与不做事项

### 主要风险与缓释

1. **`T03` 重撞 `DRW-0059` 顶层 `forbidden: ["dispatch/**"]` 风险**：`DRW-0059` rev2 的顶层 `forbidden` 在 `T03` 期间依然生效。缓释：`T03` 严禁在 `task_guidance.md` 要求写任何 `dispatch/**` 宿主文件；若 `T03` worker 因 `L1.forbidden` 无法投递 `review-request-1.json` 而停在 `propose_pending`，首轮即切宿主权威累计 `@2` 评审，绝不空跑二轮。
2. **未提交工作树污染 `T03` 基线风险**：`T03` 与 `T02` 共享 `supervisor.py`、`supervisor_wake.py`。缓释：强制把“T02 五文件已 `git commit` 且工作树干净”列为 `T03` 派发硬前置。
3. **收敛阶梯误熔断风险**：`DRW-0059/T02` 在 `ConvergenceLadder` 中已有 1 次失败计数（`D-c0afa...` `seq=1723` `failed`），阈值 `K=2`（[supervisor_converge.py:259](file:///F:/codist/src/codist/supervisor_converge.py#L259)）。缓释：直接走方案 A 宿主发包评审，不启动无谓的第 5 次 worker 派工。

### 明确不做事项

- **不做**针对 T02 冻结五文件的第 5 轮预防性重构（包括不为三图嵌套 `reopened` 合成序列单独重开代码轮）；
- **不做**原样拷贝 [code-bundle.candidate.json](file:///F:/codist/run/workers/2432ebb4289f4c9680a869d011a1086f/code-bundle.candidate.json) 到 `dispatch/DRW-0059/T02/code-bundle.json`；
- **不做**放宽 `worker` 对 `code-bundle.json` / `task.diff` 的写权限或让评审桥读取 `run/workers/**`；
- **不做**在 `T02` 未提交落账前提前激活或派发 `T03`；
- **不做**把 `B28`/`B29`/`B30`/`B31` 混入在施 `DRW-0059` 顺手偷修，一律待 `T03` 验收后按合并工具链调查单独立项治理。
