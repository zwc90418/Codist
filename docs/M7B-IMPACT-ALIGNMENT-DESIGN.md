# M7B 设计稿（Rev5 定稿候选）：需求变更冲击锥与无自锁对齐流

> 性质：**里程碑设计定稿候选（Rev5）**（插在已收口的 M7 与未出图的 M8 之间，编号 `M7B`，沿用 `M5B` / `M5C` 先例）。
> 本文不是需求讨论记录（不放 `reqdiscuss/`、不直接产锚点）；操作员拍板后，由 `T0` 将需求条款切入 `reqdiscuss/codist/` 并走正式注册门。
> 前置核对：已通读 `docs/TODO.md`、`reviews/P2-DEBT.json`、`docs/M2-INPUT-GAPS.md`、`docs/M2-EXECUTABILITY-DESIGN.md` §8、`docs/M2-DESIGN-REVIEW.md` §5、`docs/HANDOFF_TWO_MACHINES.md` 状态段；逐条处置见 **§5**。
> Rev5 变更：操作员明确授权 **M7B 不新增冷启动实验**；教学记录复用已提交的 `dispatch/RUN10B/run.json`，并挂 `M7B-NO-COLDSTART` 教学债（operator 授权、带到期），不伪造新 run。另修正：T3 必须把 T0 的 `impact@1` 升级为 `@2`（否则 rev34→35 的 REQ-66/126/129 没有锥）；T4 的“新图”豁免只给新 `drawing_id`，不再覆盖新版本；T6 补 `REVIEW-DEBT` / `RUN-DEBT` 门；`debt_due` 支持 `M7B` 锚；`inputs[]` 规定排序。另**主动砍掉 4 处范围**（ARCH/图纸 `--resign`、`codist.next` 接入、六表债务汇总器、`remedy_registry` 产品模块），并保留**全量余量表（§2.3）**。详见 **§6**。

---

## 0. 设计初衷与核心原则

**初衷**：用 AI Agent 开发中大型项目时，需求变动是常态，但单轮 Agent 极易只打局部补丁（原地加分支、留双路径、跨层硬调），忽略上下游契约和二阶波及范围，几次需求迭代后“楼盖到一半开始斜”。因此**每次需求变动必须经过影响面审查与下游对齐**，这条防线不放宽。

**现存病灶**：

1. **无关变动全链传染**：改一条未来里程碑需求或 `out_of_scope`，ARCH、评审记录整份重钉；
2. **静态门拦住收敛动作本身**：W1（`minor` hold 挡 `milestones confirm`）、C7（纯重钉空差集被拒）、六处 AC 收紧的“先改 PRD 还是先改代码”死锁、`planned` 模块落盘即 `E_ARCH_MODULE_UNMAPPED`；
3. **变更通道搭便车连坐**：ARCH 侧例外表的 `due` 绑 `arch_rev`（rev21 一次引爆 107 条）、修老图被 `MIN_REGISTERABLE_SCHEMA=7` 逼着重写整张图；
4. **契约二阶传导靠人工填 `affected`**。

**总纲（三条同向 fail-closed 规则）**：

- **切片等价**：上游 pin 只有在双端已注册快照齐备、消费切片逐项相等时才免重钉；不可证即阻断。
- **冲击锥钉死输入**：`impact@2` 记录存下本次计算的**输入清单**（每项 `(kind,id,rev,hash)`）；校验只按这份清单重算。施工改源码、之后注册无关图纸，都不改变哈希。
- **无自锁靠可执行证明**：全仓产出码由 AST 扫描给出；每个跨制品状态码都要在临时根里被真实触发、再用真实 CLI 解除，全程零 `operator.override`。

---

## 1. 工作量评估

| 维度 | 规模 | 说明 |
|---|---|---|
| 串行任务 | **7 个（`T0`–`T6`）** | `T0`/`T6`：worker 交草稿与证据 → 督导签署落账；`T1`–`T5`：纯代码施工轮 |
| 新增生产模块 | **6 个（目标 1,150–1,350 行；硬上限合计 1,740 行）** | `debt_due`、`slice_digest`、`impact_cone_inputs`、`impact_cone`、`impact_points`、`alignment`，每个 `≤ 360` 行；单模块上限是防膨胀的**天花板**，不是估算 |
| 既有模块改动 | **约 16 个** | 10 个零余量文件只许净增 ≤ 0（§2.3 指定抽取目标）；其余在余量内 |
| 新增测试 | **7 个测试文件 + 1 个测试支持模块 + 2 个夹具（约 2,300–2,900 行）** | 见 §3 `T0` 第 4 条清单 |
| 总工时 | **约 24–32 小时有效会话工时（4–5 个工作日）** | 单任务 3–5 小时，含 `astra` r1/r2 复审与全量 3,400+ 测试回归 |

| 任务 | 角色 | 工时 | 核心交付 |
|---|---|---|---|
| **T0** 契约立项与图纸注册 | Worker 草稿 + **督导签署** | 3.5–4.5 h | `PRD rev35`、`ARCH rev26`（复用 rev25 棘轮锚，预登记 6 个 `planned` 模块）、计划确认（`REQ-153..157 → M7B`）、`DRW-0022` 严格门注册激活 |
| **T1** 搭便车解耦 | 代码 Worker | 3.5–4.5 h | 抽 `OTHER_CODES` 腾余量；`arch check` CLI 放行在建模块；ARCH 侧三张例外表改双锚到期；老图 `amend` 的显式 `legacy_schema` |
| **T2** 切片摘要与历史回填 | 代码 Worker | 4.0–5.0 h | `slice_digest.verify_upstream_pin` 唯一入口；订阅集来源写死；修 `out_of_scope` 污染；真实快照实算 golden |
| **T3** 钉死输入的冲击锥 | 代码 Worker | 4.0–5.0 h | 抽点位判定到 `impact_points`；`contract_cone` 带 `inputs[]` 清单；`impact@2` 唯一强门 |
| **T4** 对齐流与 `kind:align` | 代码 Worker | 3.5–4.5 h | `alignment.py`；fail-closed 局部隔离；新图注册策略；可解析 `retires[]` |
| **T5** 全码扫描与跃迁证明 | 代码 Worker | 3.0–4.5 h | AST 全码扫描 + 三分类冻结；按场景族触发→解除的可执行证明；六处 AC 实证 |
| **T6** 转正与收口 | Worker 草稿 + **督导签署** | 2.5–3.5 h | `ARCH rev27` 六模块转 `existing`、`doctor` 零漂移、`milestone.closed(M7B)` |

---

## 2. 架构与硬约束（所有任务必守）

### 2.1 权威与层级

1. **Worker 不写账本**：`register` / `confirm` / `activate` / `closure confirm` 一律由督导执行；`T0`/`T6` 的 worker 只交草稿、只读检查结果与干跑记录。
2. **层级**（以 `arch/ARCH-0001.md` 为准，已实测）：
   - `domain`（纯函数，零 I/O、零时钟）：`slice_digest`、`impact_points`、`alignment`、`debt_due`，以及既有的 `codes`、`declarations`、`closure_model`、`arch_layers`、`arch_schema`。
   - `io`：`impact_cone_inputs`，以及既有的 `plan_inputs`、`arch_evidence`、`review_store`、`arch_clock`。
   - `service`：`impact_cone`，以及既有的 `closure`、`arch_impact`、`drawing_prd`、`review_debt`。
   - `cli`：既有的 `code_registry`、`impact`、`drawing`、`portability`。**`domain`/`io`/`service` 一律不得 import `cli`**。
3. **新错误码的落点**：图纸侧新码进 `drawing_codes.DRAWING_CODES`（余量由 `T1` 第 0 步腾出）；ARCH/影响面侧新码由所在新模块的 `finding()` 产出。“码是否存在”的唯一权威是 `T5` 的 AST 扫描，不再要求“对应模块有公开码表”。

### 2.2 单一事实来源

- 上游 pin 等价判定全仓唯一入口 `slice_digest.verify_upstream_pin(...)`。
- 任务类型闭集以 `drawing_schema.TASK_KINDS` 为准（现值 `build | fix | integration | baseline | repair | fix-only`，`T4` 加入 `align`）。
- 新增公开码、CLI 子命令或旗标时，同一任务内同步 `docs/capability-baseline.json`（含 `ratchet.total`）与 `tests/test_code_capability_trace.py::FROZEN_BASELINE_DIGEST`。

### 2.3 规模余量表（2026-11-21 实测，`arch/ratchet.json` 许可上限；不在表内的文件上限 400）

**零余量文件的统一规则**：只许净增 ≤ 0。需要加逻辑时，先把下表“抽取目标”整块搬进指定新模块（行为不变，既有测试一字不改），再加调用。收据里写明每个文件改前/改后行数；`arch check` 是唯一判据。

| 文件 | 当前 / 上限 | 余量 | 涉及任务 | 规定做法 |
|---|---|---:|---|---|
| `drawing_codes.py` | 808 / 808 | **0** | T1、T4 | `T1` 第 0 步：把 `OTHER_CODES`（L670 起，非图纸入口的终态码）整块迁到 `codes.py`（domain，余量 296），原处留一行再导出，腾出约 100 行供本里程碑新图纸码使用 |
| `arch_impact.py` | 1768 / 1768 | **0** | T3、T4 | `T3` 第 0 步：把纯判定 `_channel_available` / `_point_hold` / `_gate_of`（L1335–L1454）搬进 `impact_points.py`，腾出约 115 行 |
| `prd_revision.py` | 1559 / 1559 | **0** | T2 | `_changed_keys` / `_glossary_terms` / `impact_report` / `changed_refs`（L79–L171）搬进 `slice_digest.py` 作为唯一 diff 实现，原处留再导出 |
| `review_checks.py` | 1831 / 1831 | **0** | T2 | `_check_pins` 的逐 pin 比对体换成一次 `verify_upstream_pin` 调用，天然净减 |
| `arch_schema.py` | 489 / 489 | **0** | T2 | 不改。`check_prd` 的“未注册候选必须钉最新”保持原样；已注册 ARCH 的路径在 `arch_evidence.py`（io，余量 295）处理 |
| `arch_layers.py` | 400 / 400 | **0** | T1 | `_due_revision` 与 L389–L393 的比较换成 `debt_due` 调用，净增 ≤ 0；闭合里程碑与日期由调用方注入 |
| `drawing_schema.py` | 1011 / 1011 | **0** | T1、T4 | 只做同行修改：`TASK_KEYS` 加 `legacy_schema`，`TASK_KINDS` 加 `align` |
| `drawing_checks.py` | 2362 / 2362 | **0** | T1 | `@7` 任务级子检查取版本号的位置换成 `declarations.effective_task_schema(...)` 调用；若需额外行，先把同等行数的纯辅助函数迁到 `declarations.py` |
| `drawing.py` | 1473 / 1473 | **0** | T4 | 只做同行修改：`amend --reason` 选项加 `align` |
| `closure_model.py` / `review_debt.py` / `next*.py` / `milestones.py` / `review_store.py` / `drawing_registry.py` / `impact.py` | 均为 0 | **0** | — | **本里程碑不碰**（逻辑放 `closure.py`、新模块或新 CLI） |
| `closure.py` | 1218 / 1440 | 222 | T1、T4 | 收口侧新增判定都放这里（service） |
| `drawing_arch_pin.py` | 715 / 727 | 12 | T2 | `_content_key` / `_same_content` 换成 `verify_upstream_pin`，净减 |
| `arch_register.py` | 476 / 493 | 17 | T1 | 传 `allow_planned_on_disk=False`（显式） |
| `declarations.py` | 302 / 400 | 98 | T1 | `legacy_schema` 判定放这里 |
| `drawing_prd.py` / `arch_evidence.py` / `arch_clock.py` / `arch_review.py` / `plan_inputs.py` / `codes.py` / `code_registry.py` / `arch_model.py` / `arch.py` | 均有余量 | ≥ 98 | 各任务 | 正常改动，仍受 400 行上限 |

---

## 3. 七个串行任务说明书

### 任务 `T0`：契约立项、架构预登记与施工图纸注册

- **分工**：Worker 草稿与只读检查 → `astra` 只读评审 → 督导签署、注册、确认、激活。
- **Worker 写集**：`reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md`（新建）、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`、`docs/anchors.baseline.json`、`prd/PRD-0001.md`、`arch/ARCH-0001.md`、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`、`docs/MILESTONES.draft.md`、`drawings/DRW-0022.md`、`dispatch/DRW-0022/dry-run.md`、`reviews/*.review.json`。
- **督导注册落盘**（官方 CLI 生成）：`prd/PRD-0001.rev35.json`、`prd/REGISTRY.json`、`arch/ARCH-0001.rev26.md`、`arch/REGISTRY.json`、`docs/plan.milestones.json`、`docs/PROGRESS.md`、`drawings/DRW-0022.rev1.json`、`drawings/REGISTRY.json`、`OWNERS.json`、`ledger/current.jsonl`、`ledger/HEAD.json`。
- **禁区**：`src/codist/**`、`tests/**`、`arch/ratchet.json`、`arch/ratchet-baselines/**`。
- **实施**：
  1. **PRD rev35**：5 个 `##` 锚点 → `REQ-153..157` 与 `cases` 型 `AC-179..183`；同步修订 `REQ-66`（`out_of_scope` 不污染全量 REQ）、`REQ-126`（老图 `amend` 时未改动的历史任务可标显式 `legacy_schema`）、`REQ-129`（消费切片等价不判 stale；订阅集来源见 T2）。
  2. **ARCH rev26**：散文区原样保留 rev25 的基线标记行（命中 `arch_ratchet.py:210` 的 `marker == parent_marker`，不需要新基线文件和 grant）；预登记 6 个 `planned` 模块并列入 `target_state[]`：`debt_due`（`spec-arch`/`domain`）、`slice_digest`（`gates`/`domain`）、`impact_points`（`spec-arch`/`domain`）、`alignment`（`gates`/`domain`）、`impact_cone_inputs`（`spec-arch`/`io`）、`impact_cone`（`spec-arch`/`service`）；组件 `req_refs` 认领 `REQ-153..157`；写 `ADR-018`。
  3. **计划**：新增 `M7B`（`after: ["M7"]`），`requirement_milestone` 显式写 `REQ-153..157 → M7B`；`M8` 改 `after: ["M7B"]`；`scale_hint.target = 12`、`derived_count = 12`，`rationale` 写 157 REQ / 183 AC / 12 个里程碑。
  4. **DRW-0022**（`@7`，6 个施工任务对应 T1–T6）：`architecture.modules[]` 给每个涉及模块写 `path_prefix: "src/codist/<mod>.py"`；各任务的 `declarations.created` 与 `deliverables[].name` 逐字列出以下 **10 个**测试侧路径，保证默认严格门 `E_AC_UNREACHABLE` 为 0（禁 `--no-strict`）：
     - `tests/test_gate_decoupling.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/test_impact_cone.py`、`tests/test_alignment_flow.py`、`tests/test_gate_liveness.py`、`tests/test_six_ac_tightening_e2e.py`
     - `tests/gate_remedies.py`（测试支持模块）
     - `tests/fixtures/slice-digest/history-golden.json`、`tests/fixtures/emitted-codes.json`
- **影响面记录交接**：T0 只落 `@1`（现有 `arch_impact.load_records` 只认 `codist/impact@1`，见 `src/codist/arch_impact.py:22`）。T3 第 1 步把 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 升级为 `@2`；这是 T3 唯一的 `arch/**` 写例外。否则 rev34→35 的 `REQ-66/126/129` 修改只在 `@1` 里，T3 的 `(prd35, arch27)` 新对比较不到 PRD 差异，锥会漏掉。
- **验收（全部 exit 0）**：`sources check --prd`、`claims check --prd --strict`、`prd check`、`arch check`、`milestones check`、`plan --check`、`drawing check drawings/DRW-0022.md`（默认严格）、`ledger verify --full`、`unittest discover -s tests -t .`。

---

### 任务 `T1`：搭便车解耦

- **写集**：`src/codist/codes.py`、`src/codist/drawing_codes.py`（净增 ≤ 0）、`src/codist/debt_due.py`（**新建**，domain，`≤ 200` 行）、`src/codist/arch_model.py`、`src/codist/arch.py`、`src/codist/arch_register.py`、`src/codist/arch_layers.py`（净增 ≤ 0）、`src/codist/arch_clock.py`、`src/codist/arch_review.py`、`src/codist/closure.py`、`src/codist/plan_inputs.py`、`src/codist/declarations.py`、`src/codist/drawing_schema.py`（只同行改）、`src/codist/drawing_checks.py`（净增 ≤ 0）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_gate_decoupling.py`（**新建**）。
- **禁区**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`src/codist/portability.py`、`src/codist/review_debt.py`、`src/codist/closure_model.py`。
- **实施**：
  0. **腾余量**：`OTHER_CODES` 从 `drawing_codes.py` 整块迁到 `codes.py`，`drawing_codes.py` 留一行再导出；`terminal_rows()` 与 `docs/DRAWING-CODES.md` 逐字同步测试保持全绿。
  1. **在建模块只在 CLI 宽松**：`arch_model.check_completeness(..., allow_planned_on_disk: bool = False)` 默认严格；只有 `codist.arch check` 传 `True`，对“已登记 `planned` 且在 `target_state` 内”的落盘文件报 `W_ARCH_PLANNED_MATERIALIZED`（warning，exit 0）。`arch register` 显式传 `False`；收口沿用严格。
  2. **双锚到期，只改真正绑版本号的三张表**：
     - 实测：`REVIEW-DEBT.json`、`P2-DEBT.json`、`RUN-DEBT.json`、`PORTABILITY-EXEMPTIONS.json` 的 `due` 本来就是 `YYYY-MM-DD` 硬日期（`review_debt._parse_date`、`portability.DUE_FORMAT`），已有到期码，**不改**。
     - 绑 `arch_rev` 的只有三处：`arch/layers-allowlist.json`（`arch_layers._due_revision`）、`arch/clock-allowlist.json`（`arch_clock.py:95–115`）、`arch/ratchet.json` 行内可选 `due`（`arch_review.check_ratchet`）。
     - `debt_due.py` 提供 `parse_due(value)` 与 `is_overdue(due, closed_milestones, today)`：新格式 `"M<N>[A-Z]?@YYYY-MM-DD"`，**里程碑已收口或日期已过，任一成立即逾期**；存量整数 `due` 只读兼容（当前三表均无此类条目）；新增条目写整数报 `E_DEBT_DUE_BINDS_REV`。
     - 收口：`closure.py` 经 `plan_inputs`（io）读三张表的原始行，交给 `debt_due` 判定；锚在本里程碑或已逾期的条目存在即拒收口。`closure_model.py` 不动。
     - 六表汇总器已砍，但 `RUN-DEBT` 不能悬空：`closure.py` 同时读 `drawings/RUN-DEBT.json`，`run_debt.load` 的 `malformed` 或 `is_expired` 为真即拒收口；`REVIEW-DEBT` 由 T6 的 `codist.review_debt check` 覆盖。这不是恢复汇总器，只补两张会被收口漏掉的表。
  3. **老图 `amend` 显式继承**：顶层升 `@7`（`MIN_REGISTERABLE_SCHEMA = 7` 不变）；父版本中未改动的历史任务可带 `"legacy_schema": "codist/drawing@<父版>"`，`declarations.effective_task_schema` 去掉该字段后与父快照同名任务逐字节比对，相同则按父版规则验，不同报 `E_LEGACY_TASK_MODIFIED`；`rev1` 新图出现该字段即拒。父快照由调用方注入（`declarations` 是 domain）。
- **不做（本轮裁掉）**：ARCH/图纸 `--resign`（理由见 §6）。
- **测试（`tests/test_gate_decoupling.py`）**：默认严格 vs CLI warn；双锚三态（升 ARCH 不阻断 / 里程碑收口即阻断 / 长期不收口但过了日期也阻断，含 `M7B@...`）；收口拒绝锚在本里程碑的例外；`legacy_schema` 正例、篡改反例、新图禁用；`OTHER_CODES` 迁移后 `code_registry.KNOWN_REJECT_CODES` 不变。
- **验收**：`unittest tests.test_gate_decoupling tests.test_arch_models_declared tests.test_code_capability_trace tests.test_drawing_codes_have_fix tests.test_layers -v` → 0；`arch check` → 0（余量表全部满足）；全量全绿。

---

### 任务 `T2`：切片摘要、订阅集与真实历史回填

- **写集**：`src/codist/slice_digest.py`（**新建**，domain，`≤ 350` 行）、`src/codist/prd_revision.py`（净增 ≤ 0）、`src/codist/review_checks.py`（净增 ≤ 0）、`src/codist/arch_evidence.py`、`src/codist/drawing_arch_pin.py`、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_slice_digest.py`（**新建**）、`tests/test_slice_digest_backfill.py`（**新建**）、`tests/fixtures/slice-digest/history-golden.json`（**新建**，脚本实算生成）。
- **禁区**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`src/codist/review_debt.py`、`src/codist/review_store.py`、`src/codist/arch_schema.py`。
- **实施**：
  1. **四类 pin 的判定口径**：
     - `prd`：`req_slice_digest` 覆盖顶层 `schema`、该 REQ 规范体、正文命中的完整 `glossary` 词条、关联 AC 完整对象（`criterion/verify/cases/setup`）。`out_of_scope` 与未被引用的术语只计各自条目，不再把全部 REQ 判变（修 `prd_revision.py:131-134` 与术语回退全量的问题）。
     - `arch`：`arch_consumer_digest` 覆盖顶层 `schema`、被消费模块的映射行、所属组件定义（不含与订阅集无关的 `req_refs`）、完整 `layers` 依赖图（本轮有意按全局契约处理：任何层图变化都会使所有 ARCH pin 失效，因为层图是全仓方向约束；按组件可达层切片顺延 M8，§5 记残差）、相关 `adrs[]`、`target_state` 相关行，以及 `technology[]` + `build_buy[]`（消费方声明了 `tech` 取命中项；未声明则整表纳入）。
     - `milestones`：**严格相等**——只比 pin 的 `(rev, hash)` 与账本 `milestones.confirmed` 事件的 `(revision, plan_digest)`，**不读工作区 `docs/plan.milestones.json`**。理由：实测账本只存 `plan_digest`，历史计划正文没有快照，切片比较无从做起；补快照要改零余量的 `milestones.py`，不值得（影响窗口只在“评审完成→注册”之间，且 `plan_digest` 是**整份计划**的：窗口内任何计划变更都会让所有在途评审重做，不只受影响的图；接受为 M7B 的全局代价，M8 再做切片）。
     - `drawing`：图纸自身的评审绑定整图 `drawing_hash`；只有跨图 `ref` / `depends_on` 的消费方用 `drawing_export_digest`（被引用入口签名、解析链、目标任务的完成契约）。
  2. **订阅集来源写死（不得用评审报告的 `coverage` 代替）**：
     | 消费方 | 订阅集 |
     |---|---|
     | 图纸评审 / 图纸 pin | 该图 `scope.req_refs` + `scope.ac_refs` |
     | ARCH 评审 / 已注册 ARCH 的 PRD pin | ARCH `components[].req_refs` 的并集 + 这些 REQ 链接的 AC |
     | PRD 评审 | PRD 全集（等价于整版相等） |
     | 里程碑评审 | 整份计划（严格相等） |
  3. **唯一入口** `verify_upstream_pin(kind, pinned_block, latest_block, subscription) -> PinVerdict`：`review_checks._check_pins`、`drawing_arch_pin._stale_applies`、`arch_evidence.check_prd_pin` 三处调用。
     - `arch_evidence.check_prd_pin`（io）：判断该 ARCH 是否已注册（读账本）；未注册候选仍走 `arch_schema.check_prd` 原规则（必须钉最新，`test_arch_schema.py:128`、`test_arch_register.py:305` 不变）；已注册的读两版 PRD 注册产物，订阅集取 ARCH 组件 `req_refs`，切片等价报 `W_ARCH_PRD_BEHIND_CLEAN`（warning），不等价才报 `E_ARCH_PRD_NOT_LATEST`。
     - 未知 `kind`、非结构化快照（如 `test_m6_review.py:1526` 的假快照）、残缺旧快照、空订阅集（非 `pin_only`）一律 `equivalent=False`，原错误码原样保留（含 `AC-154/c2`）。
  4. **真实历史回填**：`test_slice_digest_backfill.py` 遍历 `prd/PRD-0001.rev1..34.json` 与 `arch/ARCH-0001.rev3..25.md` 的全部相邻对，结果与**脚本实算**的 `history-golden.json` 逐项比对；文档不手写任何预期区间（实测例：ARCH rev8–15 为 82 模块，rev15→16 增至 89）。另对现存全部 `reviews/*.review.json` 只读跑一遍，断言通过/拒绝集合与改动前一致。
- **验收**：`unittest tests.test_slice_digest tests.test_slice_digest_backfill tests.test_m6_review tests.test_review_debt_retro tests.test_arch_schema tests.test_arch_register tests.test_prd_revision tests.test_layers -v` → 0；`arch check` → 0；全量全绿。

---

### 任务 `T3`：钉死输入的契约冲击锥与 `impact@2`

- **写集**：`src/codist/impact_points.py`（**新建**，domain，`≤ 300` 行）、`src/codist/impact_cone_inputs.py`（**新建**，io，`≤ 200` 行）、`src/codist/impact_cone.py`（**新建**，service，`≤ 350` 行，自带 CLI `{python} -m codist.impact_cone`）、`src/codist/arch_impact.py`（净增 ≤ 0）、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`（`@1 → @2` 升级，唯一 `arch/**` 写例外）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_impact_cone.py`（**新建**）。
- **禁区**：`prd/**`、`arch/**`（唯一例外：`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 的 `@1 → @2` 升级；不得改 `arch/ARCH-0001*.md` / `arch/REGISTRY.json`）、`drawings/**`、`ledger/**`、`src/codist/impact.py`（零余量，`cone` 子命令改由 `codist.impact_cone` 提供）。
- **实施**：
  0. **腾余量**：`arch_impact.py` 的 `_channel_available` / `_point_hold` / `_gate_of` 整块迁入 `impact_points.py`，`arch_impact` 改为调用；既有四点位测试一字不改。
  1. **先补 T0 的 `@1` 锥**：读 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`（T0 的 `@1`），按 `(prd34, arch25) → (prd35, arch26)` 重算 `cone`，把同一路径升级为 `@2`；保留 T0 的认领与 `three_defenses` 事实，`cone.inputs[]` 必须覆盖 rev34→35 的 REQ-66/126/129。`{python} -m codist.impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 必须 0；旧 `@1` 历史仍可读。若 T0 的 `@1` 缺 `three_defenses` 或证据路径，T3 必须补齐并交 `astra` 复审，不得静默降级。此步是 T3 **唯一**的 `arch/**` 写操作。
  2. **锥的输入集合在记录时钉死**：
     - `impact_cone.compute(inputs)` 的输入**只能是一份显式清单**：上一对与当前对的 PRD、ARCH，以及记录时刻所有已注册图纸的最新版本，每项 `(kind, id, rev, hash)`。不读工作区源码，不读之后注册的图纸。
     - `impact@2` 记录必填 `cone{inputs[], sha256, status, first_order, second_order}`，`sha256` 覆盖 `inputs[]` 与计算结果；`inputs[]` 必须按 `(kind, id, rev, hash)` 字典序排序后再算，排序不稳定则哈希不稳定。`arch_impact.load_records` 同时接受 `@1`（只读历史）与 `@2`（可写）；`@1` 不得新建。
     - `codist.impact_cone check` 与四个点位只按记录里的 `inputs[]` 重算，并逐项核对每个钉住的版本仍有对应注册事件（账本只追加，正常情况下恒成立；不成立即篡改）。**之后注册任何图纸、施工改任何源码，都不改变哈希。**
  3. **一阶与二阶的口径**：
     - **新增 REQ/AC 不进锥**：它们没有既有制品依赖，由正常的里程碑归属与出图流程处理（缺归属由既有 `E_MS_REQ_ORPHAN` 拦）。
     - **修改或删除的 REQ/AC**：认领集合 = 旧快照认领 ∪ 新快照认领（ARCH `components[].req_refs`、图纸 `scope` / `traces`）；**两侧都为空**才置 `status = "degraded_unknown"`。
     - **二阶**：沿已注册图纸的 `wiring`、`produces → consumes`、跨图 `ref` / `depends_on`，以及同组件模块与关联 ADR 求反向闭包。
     - 任一输入快照缺失或解析失败 → `degraded_unknown`。
     - 工作区 AST 反向导入只作为 `source_callers_hint[]` 写进冲击单，不进哈希、不参与隔离判定；不扫全仓字符串字面量。
  4. **唯一强门**：`prd register` / `arch register` 不因下游影响面阻塞（沿用既有规则）。凡 `(prd_rev, arch_rev)` 新对存在修改或删除的 REQ/AC，必须落盘 `arch/impacts/<pair>.json`，`schema: "codist/impact@2"`（历史 `@1` 只读兼容）。四点位：缺记录报 `E_IMPACT_HOLD`；`cone.sha256` 不符报 `E_IMPACT_CONE_MISMATCH`；`three_defenses.contract_break` 未逐项覆盖 `second_order` 或证据路径不存在报 `E_IMPACT_CONE_UNANSWERED`；三者均退 2。
- **测试（`tests/test_impact_cone.py`）**：
  - T0 的 `rev35/26 @1` 升 `@2` 后 `check --pair` 0；`@1` 仍可读，但新建 `@1` 被拒；
  - `inputs[]` 乱序写入后 `sha256` 仍稳定（重排后同哈希）；
  - 记录后改源码、加导入 → `impact_cone check` 仍 0；
  - **记录后注册一张无关新图 → 仍 0**（P0 回归用例）；
  - 删除一条被旧图认领的 REQ → 从旧快照定位认领方，不判 `degraded_unknown`；
  - 修改一条新旧两侧都无人认领的 REQ → `degraded_unknown`；
  - 篡改 `sha256`、漏答二阶、证据路径不存在 → 精确错误码、退 2。
- **验收**：`unittest tests.test_impact_cone tests.test_arch_impact_diff tests.test_impact_prd_readonly tests.test_impact_matrix tests.test_layers -v` → 0；`{python} -m codist.impact_cone check` → 0；`arch check` → 0；全量全绿。

---

### 任务 `T4`：对齐流与可解析 `kind: align`

- **写集**：`src/codist/alignment.py`（**新建**，domain，`≤ 340` 行）、`src/codist/impact_points.py`、`src/codist/arch_impact.py`（净增 ≤ 0）、`src/codist/drawing_schema.py`（只同行改）、`src/codist/drawing.py`（只同行改）、`src/codist/drawing_prd.py`、`src/codist/closure.py`、`src/codist/drawing_codes.py`（用 T1 腾出的余量）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_alignment_flow.py`（**新建**）。
- **禁区**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`src/codist/next.py`、`src/codist/next_model.py`、`src/codist/closure_model.py`。
- **实施**：
  1. **待对齐集合**：`alignment.pending(cone, events)` = 锥内 `first_order ∪ second_order` 的图纸/任务中，尚无已受理 `align` 任务覆盖的部分。
  2. **局部隔离（fail-closed）**：`impact_points` 在 `drawing_register` / `dispatch_request` 判定：
     - 记录缺失、校验不过、或 `status != "complete"` → 常规 `build` / `fix` 一律冻结（`E_ALIGNMENT_REQUIRED`）；
     - 记录有效且 `complete` 时，只冻结与待对齐集合有交集的目标。
     - 收敛动作永远放行：`impact_cone record`、`arch register`、`milestones confirm`、`drawing amend --reason align`、`kind: "align"` 任务的派工与评审。
  3. **记录之后才注册的图纸**（不在 `cone.inputs[]` 里，不影响哈希）：
     - 若是锥内图纸的新版本：只能经 `drawing amend --reason align`；
     - **新 `drawing_id`**（不含任何既有图的新版本）：必须钉当前对的 PRD/ARCH（既有“新版本钉最新”规则）；**自身 `scope` 可以包含被改的 REQ**（它是按新契约写的）；但其跨图 `depends_on` / `ref` 指向待对齐集合时报 `E_ALIGNMENT_REQUIRED`，直到被依赖方对齐完成。
     - **既有图纸的新版本**：不得借“新版本”豁免新增/修改被锥覆盖的 REQ/AC；只新增**不在锥内**的新 REQ/AC 可正常 amend；若 scope/ac_refs 新增或修改了锥覆盖条款，必须 `drawing amend --reason align` 并落 `impact@2`，否则 `E_ALIGNMENT_REQUIRED`。
  4. **`kind: "align"` 与可解析 `retires[]`**：`TASK_KINDS` 加 `align`。`declarations.retires` 必须是非空对象数组，只允许四种谓词：
     - `absent_symbol {path, symbol}`：收口时 AST 确认符号已删；
     - `absent_literal {path, literal}`（`literal` 长度 ≥ 3）：收口时确认文本已不含；
     - `absent_file {path}`：收口时确认文件已删；
     - `additive_only`：注册时由 `slice_digest` 判定本任务认领的变更是否纯增量（只新增 REQ/AC 或在既有 `cases` 末尾追加），只要改或删了既有条款就报 `E_ALIGN_RETIRE_REQUIRED`。
     - 注册时：`drawing_prd._unreachable_ac_findings` 对 `align` 任务认领的目标 AC 豁免“目标已可达”（免 `--no-strict`）；收口时：`closure.py` 要求目标 AC 实跑通过且全部 `retires[]` 成立。
- **不做（本轮裁掉）**：接入 `codist.next`（`next.py` / `next_model.py` 余量为 0，顺延 M8 与督导运行时一起做；现阶段 `next` 已按 REQ-102 报告缺失的影响面记录）。
- **测试（`tests/test_alignment_flow.py`）**：`degraded_unknown` 全冻结 vs `complete` 精准放行；记录后**新 `drawing_id`** 认领被改 REQ 可注册、依赖待对齐图则被拒；**既有图纸新版本**新增被锥覆盖的 REQ 被拒，只新增锥外新 REQ 放行；伪造 `additive_only` 被拒；`align` 从“注册时新 AC 未通过”到“删旧符号、改实现后收口通过”全闭环。
- **验收**：`unittest tests.test_alignment_flow tests.test_arch_impact_gate tests.test_milestone_hold tests.test_drawing_amend tests.test_layers -v` → 0；`arch check` → 0；全量全绿。

---

### 任务 `T5`：全码扫描与可执行跃迁证明

- **写集**：`tests/gate_remedies.py`（**新建**，测试支持模块）、`tests/fixtures/emitted-codes.json`（**新建**）、`tests/test_gate_liveness.py`（**新建**）、`tests/test_six_ac_tightening_e2e.py`（**新建**）、`tests/test_code_capability_trace.py`；允许为修复真实自锁做最小改动的生产文件：`slice_digest.py`、`impact_points.py`、`alignment.py`、`impact_cone.py`、`impact_cone_inputs.py`、`debt_due.py`、`closure.py`、`arch_evidence.py`、`drawing_prd.py`（零余量文件仍按 §2.3）。
- **禁区**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`。
- **实施**：
  1. **AST 全码扫描（唯一权威）**：扫描 `src/codist/*.py` 中所有匹配 `^(E|W)_[A-Z0-9_]+$` 或 `^BLOCK_[A-Z0-9_]+$` 的字符串常量（宁多勿漏，含码表、条件表达式和 `finding()` 实参）。数量由扫描给出，文档不写死。实测已知 `KNOWN_REJECT_CODES` 不覆盖 `E_ARCH_PRD_NOT_LATEST`，所以不以它为全集。
  2. **三分类，每个码恰好一类**（全部在测试侧，不新增产品模块）：
     - `STATE_GATES`（`tests/gate_remedies.py`，显式列出）：解除需要改变另一个制品的注册状态、账本事实，或需要时间/里程碑推进。每条写 `scenario`（场景族 ID）与 `remedy`（真实 CLI 序列）；预算封顶类 `BLOCK_*` 标 `human_decision_only=True`，`remedy` 写操作员决定命令。
     - `CORRUPT_ENV`（同文件，显式列出）：账本或环境损坏，`remedy` 为 `ledger recover` / `arch rebuild` / `doctor`。
     - `EDIT_CANDIDATE`（`tests/fixtures/emitted-codes.json` 冻结清单）：只改当前提交的候选输入即可通过。
     - 断言：扫描集合 = 三类并集，且两两不相交。新增任何码都必须改其中一处，评审 diff 可见。
  3. **可执行跃迁证明**（取代集合不相交断言与手填前置边）：按场景族在临时根构造状态，每族至少覆盖：
     - F1 PRD 改无关条款（断言不触发任何状态码）；
     - F2 PRD 改已认领 REQ → 缺 `impact@2` → 记录 → 冻结冲突派工 → `align` 修订 → 解除；
     - F3 `impact@2` 被篡改或漏答 → 重新记录 → 解除；
     - F4 已注册 ARCH 的被订阅 REQ 真变化 → `E_ARCH_PRD_NOT_LATEST` → 注册新 ARCH → 解除；图纸 `E_ARCH_STALE` → `align` 修订 → 解除；
     - F5 评审因真切片变化 stale → 重评 → 解除；
     - F6 双锚例外：未到期不阻断、里程碑收口阻断、过日期阻断 → 清例外 → 解除；
     - F7 `degraded_unknown`（无人认领的修改）→ 注册认领它的 ARCH → 解除；快照损坏 → `CORRUPT_ENV` 路径 → 解除；
     - F8 收口被未完成的 `align` 挡住 → 完成并满足 `retires` → 收口通过。
     - 每族断言：(a) 该族声明的每个 `STATE_GATES` 码都被真实触发（触发它的入口即记为它的 `blocked_points`，由测试生成，不手填）；(b) `remedy` 序列每条命令 exit 0；(c) 每步之后活跃状态码集合不增，序列结束为空；(d) 全程账本 `operator.override` 计数为 0。
     - 覆盖断言：`STATE_GATES` 中每个非 `human_decision_only` 的码至少被一个场景族真实触发。
  4. **六处 AC 收紧实证**：`tests/test_six_ac_tightening_e2e.py` 在隔离根中演练 `TODO.md` L96–113 的 AC-08 / 48 / 69 / 70 / 81 / 111：升版收紧 → 已收口老图不追溯 → `align` 任务落实现 → 收口全绿。
- **验收**：`unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace -v` → 0；全量全绿。

---

### 任务 `T6`：转正、技能同步与收口

- **分工**：Worker 草稿、技能同步、收据与教学记录 → `astra` 只读评审 → 督导执行 `arch register`、`plan --write`、`closure confirm --milestone M7B`。
- **写集**：`arch/ARCH-0001.md`、`arch/ARCH-0001.rev27.md`、`arch/REGISTRY.json`、`arch/impacts/PRD-0001.rev35__ARCH-0001.rev27.json`、`reviews/ARCH-0001.rev27.review.json`、`skills/codist-drawing/SKILL.md`、`skills/codist-review/SKILL.md`、`docs/WORKER.md`、`docs/PROGRESS.md`、`docs/TODO.md`、`docs/teaching/M7B.json`、`docs/closure/M7B.json`、`dispatch/DRW-0022/T01..T06/receipt.md`、`ledger/current.jsonl`、`ledger/HEAD.json`。
- **棘轮基线**：T1–T4 的抽取会让 `drawing_codes.py`、`arch_impact.py`、`prd_revision.py`、`review_checks.py` 等文件行数下降。`T6` 用降低后的实测行数生成 `arch/ratchet-baselines/ARCH-0001.rev27.json`（新标记），并由督导写一条 `grant.recorded` 绑定这次额度变化（只降不升，符合 R1 棘轮方向）。
- **实施**：六模块 `planned → existing` 并补 `file:line` 证据；同步 skill 与 `WORKER.md`（`codist.impact_cone`、`kind: align`、`legacy_schema`、双锚格式），`doctor` 无 `SKILL_DRIFT`；收口；勾销 `TODO.md` 对应条目。
- **M7B 教学记录（操作员授权不新跑冷启动）**：`docs/teaching/M7B.json` 的 `rerun` **复用已提交的 RUN10B**，`run_id: "RUN10B"`、`wall_hits: 3`、`baseline: false`、`previous_run: "RUN10"`、`previous_hits: 2`、`record.path: "dispatch/RUN10B/run.json"`（sha256 按实际文件计算）。同时 `debt` 加一条 `M7B-NO-COLDSTART`：`owner: "operator"`、`due: "2026-12-31"`、`status: "waived"`、`waiver.authorization: "operator@2026-11-21:M7B-no-coldstart"`、`waiver.expires_at: "2026-12-31T23:59:59+08:00"`、`reason: "操作员明确不在 M7B 新跑冷启动；复用 RUN10B，不伪造新 run"`。这满足 `teaching@1` 的结构，但不把 RUN10B 冒充成 M7B 新代码的冷启动；复审若判定复用不成立，必须改成 `teaching.py` 的显式 `operator_waiver`，不得静默删 `rerun`。
- **终验（12 道门禁全部 exit 0）**：
  1. `{python} -m unittest discover -s tests -t .`
  2. `{python} -m codist.prd check prd/PRD-0001.md`
  3. `{python} -m codist.sources check --prd prd/PRD-0001.md`
  4. `{python} -m codist.claims check --prd prd/PRD-0001.md --strict`
  5. `{python} -m codist.arch check arch/ARCH-0001.md`（且无 `W_ARCH_PLANNED_MATERIALIZED`）
  6. `{python} -m codist.milestones check`
  7. `{python} -m codist.impact check` 与 `{python} -m codist.impact_cone check`
  8. `{python} -m codist.doctor`
  9. `{python} -m codist.closure check --milestone M7B`
  10. `{python} -m codist.plan --check`
  11. `{python} -m codist.portability check --all` 与 `{python} -m codist.ledger verify --full`
  12. `{python} -m codist.review_debt check`（`REVIEW-DEBT` 不再悬空；`RUN-DEBT` 已在 `closure check` 里由 T1 的 malformed/expired 门覆盖）

---

## 4. 派工手册

1. **串行**：`T0`（草稿 → 评审 → 督导注册并提交）→ `T1` → … → `T5`（每轮：worker 改代码与定向测试 → `astra` 只读评审，P0/P1/P2 清零 → 宿主跑全量与 `arch check` → 提交）→ `T6`。
2. **每轮收据必须带余量对照**：§2.3 中本任务碰过的文件，改前/改后行数各一列。
3. **终验抽检**（交回我时）：注册无关图后 `impact_cone check` 仍 0；改源码后仍 0；临时加一个未分类的 `finding("E_FAKE", ...)`，`test_gate_liveness` 必红；抽查 `history-golden.json` 与真实快照一致。

---

## 5. 既有待办对照表

| 待办 / 缺口（来源） | 处置 | 落点或理由 |
|---|---|---|
| `HIST-P2-01` 历史补审（`reviews/P2-DEBT.json` L42） | 不做（已关闭） | 2026-11-17 已由 `review_debt` 独立补审类别关闭 |
| `test_review_sandbox.py` 的 `E_PORT_PATH` | 不做（已关闭） | `b84a59f` 已修，`portability check --all` 实测 0 待清理 |
| PRD 升版连坐 ARCH / 评审重钉（C7、ARCH rev9–15） | 覆盖 | T2 |
| `out_of_scope` / 未引用术语污染全量 REQ | 覆盖 | T2 |
| ARCH 侧例外 `due` 绑 `arch_rev`（rev21 引爆 107 条） | 覆盖 | T1 双锚，只改真正绑版本号的三张表 |
| 修老图被迫整图重写 `@7`（A①） | 覆盖 | T1 `legacy_schema` |
| `planned` 模块落盘即阻塞 | 覆盖 | T1 |
| 六处 AC 收紧搁置（`TODO.md` L96–113） | 覆盖 | T4 + T5 |
| 契约二阶波及与删除 REQ 溯源（`M2-INPUT-GAPS` D-3） | 覆盖 | T3 |
| 门禁互锁无结构级防回归 | 覆盖 | T5 |
| 里程碑 pin 的切片比较 | 顺延 M8 | 需要计划正文快照；`milestones.py` 零余量。本轮按 `(rev, plan_digest)` 严格相等 |
| `codist.next` 显示对齐命令 | 顺延 M8 | `next*.py` 零余量；随督导运行时一起做，届时把 `tests/gate_remedies.py` 的 `remedy` 提升为产品模块供 `next` 消费 |
| ARCH / 图纸零升版重签 | 不做 | 历史上需要重签的只有 PRD（`prd confirm --resign` 已存在，账本已有 10 条 `prd.resigned`）；ARCH 跟版本由 T2 消除 |
| 督导运行时、代码三遍评审、冷启动专项、账本多段轮转 | 顺延 M8 / M9；M7B 不新跑冷启动 | 操作员授权：教学记录复用 RUN10B + `M7B-NO-COLDSTART` 教学债（T6）；不伪造新 run |
| `debt_due` 锚在 `M7B` | 覆盖 | T1 格式放宽为 `M<N>[A-Z]?@YYYY-MM-DD`；`M7B@...` 可判“已收口即逾期” |
| `REVIEW-DEBT` / `RUN-DEBT` 不进 closure | 覆盖 | T6 加 `review_debt check`；T1 在 closure 读 `RUN-DEBT` 的 malformed/expired；不恢复六表汇总器 |
| `layers` 全图导致 ARCH pin 全局失效 | 接受为残差 | T2 明确 `layers` 是全仓方向契约，不属于“无关变动”；按组件可达层切片顺延 M8 |
| 75 条 REQ 原子性拆分、C5 结构重复细判 | 本轮不做 | 等 M7B 切片机制落地后再做，避免旧门禁下的重钉风暴 |
| 启动器 `bin/codist`、`M2-DESIGN-REVIEW` §5、旧机凭据 | 不做 | 已被 REQ-49 取代 / 已关闭 / 仓外运维 |

---

## 6. 评审与复核处置表

| 评审意见 | 实测 | 处置 |
|---|---|---|
| **P0** 锥的输入集合是动态的，注册无关图会改哈希 | 属实 | T3：记录存 `inputs[]`，只按清单重算；T3 加“注册无关图仍 0”用例；T4 第 3 条写明记录之后注册的图纸怎么判 |
| **P1** `remedy_point not in blocked_points` 对同入口码必炸，且命名空间不同 | 属实 | 删掉该断言和手填前置边；`blocked_points` 由触发测试生成；只保留可执行跃迁证明 |
| **P1** “对应模块公开码表”无落点；`code_registry` 是 cli，domain 不能导入 | 属实（`code_registry`=cli，`codes`=domain） | AST 扫描为唯一权威；分类表放测试侧，产品侧不新增 `remedy_registry` |
| **P1** T2 漏 `arch_evidence.py`；订阅集来源未定 | 属实（`arch_evidence.py:97` → `arch_schema.check_prd`） | 补入写集；订阅集来源写成表，禁止用 `coverage` 代替 |
| **P1** `closure_model` 906/906、`review_debt` 1988/1988 零余量 | 属实，且**不止这两个**：实测 10 个要碰的文件余量为 0 | 新增 §2.3 余量表，逐文件给抽取目标；`closure_model` / `review_debt` 本轮不碰 |
| **P1** 锥没有计划输入，“按里程碑隔离新 REQ”落不了地；只查当前认领 | 属实 | 新增 REQ 不进锥；修改/删除取旧 ∪ 新认领，两侧都空才 `degraded_unknown` |
| **P2** 测试文件是 7 个不是 6 个 | 属实 | T0 列全 10 个测试侧路径（7 测试 + 1 支持模块 + 2 夹具） |
| **P2** `E_IMPACT_HOLD`、`E_REVIEW_RECORD_STALE` 其实在 `KNOWN_REJECT_CODES` 里 | 属实（实测 True / True，`E_ARCH_PRD_NOT_LATEST` 为 False） | 删除错误描述；码数由扫描给出，文档不写死 |
| **P2** 双锚格式与 portability 日期格式冲突 | 属实，且发现范围本就过宽 | 实测四张日期表已有硬日期，不改；双锚只用于三张绑 `arch_rev` 的 ARCH 侧表 |
| **P2** 里程碑切片不能读工作区计划文件 | 属实；并发现历史计划正文无快照 | 里程碑 pin 改为与账本 `(revision, plan_digest)` 严格相等，切片顺延 M8 |
| **P1** M7B 教学 `rerun` 缺失会挡收口 | 属实：`teaching.require_increment` 对 `rerun` 调 `field()`，缺键即 `E_FIELD_MISSING` | 操作员授权不新跑；T6 复用 RUN10B + `M7B-NO-COLDSTART` 教学债；不伪造新 run |
| **P1** T0 的 `impact@1` 没接进 T3 的 `@2` 强门 | 属实：`arch_impact.py:22` 只认 `@1`；T0 的 rev35/26 是唯一记录 rev34→35 的 PRD 修改 | T3 第 1 步把该路径升 `@2`，写集/禁区做单文件例外；补 `check --pair` 用例 |
| **P2** “新版本”被放进新图豁免 | 属实：T4 原文写“新图或新版本” | 豁免只给新 `drawing_id`；既有图新版本改锥覆盖条款必须 `--reason align` + `@2`；补测试 |
| **P2** 六表汇总器砍掉后 REVIEW/RUN 债悬空 | 属实：closure 只读 P2；T6 原 11 道门无 `review_debt check` | T6 加到 12 道并加 `review_debt check`；T1 在 closure 读 RUN-DEBT malformed/expired |
| **P3** 工作量估算与单模块上限相加不一致 | 属实：目标 1,150–1,350，上限合计 1,740 | 写明单模块硬上限是防膨胀天花板，不是估算 |
| **P3** `debt_due` 不支持 `M7B` 锚 | 属实：原格式只到 `M<N>` | 放宽为 `M<N>[A-Z]?@YYYY-MM-DD`；补 `M7B` 三态用例 |
| **P3** `inputs[]` 未规定排序 | 属实 | T3 明确按 `(kind,id,rev,hash)` 字典序排序后再算 `sha256` |
| 主动裁剪 | — | 裁掉 ARCH/图纸 `--resign`、`codist.next` 接入、六表汇总器、`remedy_registry` 产品模块（理由见 §5） |
