# M4.2 设计：设计链架构门（arch@3 / plan-milestones@2 / impact@1 / placeholder@1）

> 性质：**设计件**。本轮施工（A2）的实现与本文件一一对应；本文件先于任何注册写定。
> 基线：分支 `main`、HEAD `eafb6cf`、账本 **170** 条、`PRD-0001` rev19（101 REQ / 125 AC）。
> 本轮**不写真实账本、不提交 Git、不改已注册产物**（`prd/**`、`drawings/**`、`arch/ARCH-0001.md` rev3、
> `docs/plan.milestones.json` rev9 全部保持原样）。ARCH rev4 与 plan rev10 只以**候选**形式落在
> `dispatch/M4/A2/`，注册演练在临时副本里做。
> 权威顺序：PRD（REQ-91…101 / AC-110…125）> 讨论记录（`reqdiscuss/codist/2026-11-05-architecture-milestones.md`）
> > 督导口径（工单 §3）。三者冲突处以 PRD 为准，差异在 §11 记录。

## 0. 一句话结论

把「需求 → PRD → 架构 → 里程碑 → 图纸」这条链上原来只有图纸侧有门的部分补齐：ARCH 升 `@3`
（签字、11 个设计点、造/买、层自确认、回滚、内容快照），计划升 `plan-milestones@2`（ARCH 引用块 +
规模提示），新增 `impact@1`（成对影响面记录，缺记录按 major，四条解除通道）与
`placeholder@1`（可枚举评审占位 + 历史评审债务），四个阻塞点共用同一份 hold 判定；
`(PRD rev19, ARCH rev4)` 这一对用 `bootstrap: true` 记录先行，不参与阻塞。

## 1. 对照表（REQ → 覆盖方式 → AC）

| REQ | 覆盖方式 | 机器门（命令 / 函数） | AC |
|---|---|---|---|
| REQ-91 里程碑确认必须引用已注册且已签字 ARCH | 计划机器块 `arch{id,rev,hash}`；`milestones confirm` 五条判据 | `codist.milestones confirm` → `milestones.arch_gate()`；`codist.milestones check` | AC-110 |
| REQ-92 ARCH 技术选型 11 个设计点 | 机器块 `technology[]`，每项 `{point, decision, reason}` 或 `{point, na:true, reason}` | `codist.arch check/register` → `arch_schema.check_technology()` | AC-111 |
| REQ-93 造/买与开源复用 | 机器块 `build_buy[]`，七个必填键 | `arch_schema.check_build_buy()` | AC-112 |
| REQ-94 层集合由项目声明 | 机器块 `layers[]` 升对象数组 `{id,role,definition,depends_on[],rejects[]}`；检查器只读声明集合 | `arch_layers.check()`、`arch_model.check()`（不再读全局常量） | AC-113 |
| REQ-95 架构签字与代签 | 机器块 `confirmation{by,at,capability_ref?,reason?}`，不进 `arch_hash` | `arch_schema.check_confirmation()` | AC-114 |
| REQ-96 内容快照、回滚、stale 按内容 hash | `arch/<id>.rev<n>.md` 快照 + 事件 `snapshot{path,sha256}`；`rollback_of`；`arch rebuild` | `arch_snapshot.verify()/rebuild()`；`drawing_arch_pin` 的 stale | AC-115 / AC-116 |
| REQ-97 影响面记录（成对、三级、证据、人只能加宽） | `arch/impacts/<pair>.json`（`impact@1`）；确定性 diff 候选集 | `arch_impact.load_records()/diff_blocks()/validate_record()`；CLI `codist.impact` | AC-117 / AC-118 |
| REQ-98 三档处置、四个阻塞点、四条通道、复验债务 | `arch_impact.check_hold()` 单一判定面；`arch/grants/*.json`；`arch/impacts/REVERIFY-DEBT.json` | `check_hold()` 在里程碑确认 / 图纸注册 / 派工请求 / 里程碑收口四处调用 | AC-119 / AC-120 |
| REQ-99 里程碑双输入与规模提示 | 计划 `scale_hint`；`derive_count()`；切分理由写草案正文 | `milestones.check_scale()` | AC-121 |
| REQ-100 评审占位与历史债务 | `reviews/<id>.rev<n>.placeholder.json`（`placeholder@1`）；`reviews/REVIEW-DEBT.json` | `review_placeholder.require_record()`；`review_debt.check()`；CLI `codist.review_placeholder` | AC-122 / AC-123 |
| REQ-101 契约版本化、码 + fix + 变异测试、三×四×四矩阵 | 四个 schema 版本；码进闭集；每门一条变异测试 | `tests.test_arch_schema_versions` / `tests.test_impact_matrix` 等 16 个模块 | AC-124 / AC-125 |
| REQ-72 制品评审（占位形态） | 同 REQ-100：占位可枚举 + 提示词返回当前会话 | `review_placeholder.wake()`（note `kind=review`） | AC-122（M5 机器化后由 17 码取代） |

### 1.1 明确不做（及理由）

| 不做 | 理由 |
|---|---|
| 自动生成架构 / UML / 图形化 | 讨论记录 §15；生成器最多出候选，门在注册口 |
| 「架构好坏 / 切分粒度 / 选型是否合理」的机器判定 | PRD REQ-92/99 明写由评审判断；机器只判可计算项 |
| `review.jsonl`、17 码、p0–p3、`accepted`、评审裁决 | 归 M5；本轮只做到「占位或评审记录二者之一」 |
| 新事件类型 | REQ-96 明写回滚复用 `arch.registered`；影响面/占位是注册产物，不进账本 |
| PRD 原地回滚 | 只能新 revision；本轮 PRD 不升版 |
| `drawing_task.py` 的通用 `#39` 判据 | 会造成 12 张图返工；归 A3（见 §9 交接） |
| DSH 发送 / 新开 DSH 会话 | 占位只把提示词打到 stdout + 一条 note 唤醒当前会话 |

### 1.2 顺延（及到期）

| 事项 | 到期 | 说明 |
|---|---|---|
| 夹具隔离（`closure._needs_isolation` 扩到 `--root tests/fixtures/*`） | A3 | PRE-M4 决策 (b)；本轮不跑 `closure check` |
| `#39` 通用「machine run 必须断言内容」 | A3 | 本轮每个新门只做「抽掉判据 → 码消失」的变异测试 |
| 评审机器化（17 码 / p0–p3 / accepted） | M5 | M4 只留占位与债务清单 |
| `arch check` 接线 drivers/ADR/棘轮（A4 G-2） | M5 议题 | PRE-M4 §2 的结论：无新 REQ 授权前不接 |
| `arch/<id>.rev3.md` 历史快照（rev3 无快照） | 督导复核后可选 | 见 §5.3 的 legacy bridge；本轮不伪造快照 |

## 2. 契约形状（逐字段）

四个新版本一律：**新增字段只增不改**；旧版本只读兼容，新注册 fail-closed。

### 2.1 `codist/arch@3`（`arch/ARCH-0001.md` 机器块）

```jsonc
{
  "schema": "codist/arch@3",              // 必填；新注册只认这个值
  "arch_id": "ARCH-0001",                 // ARCH-\d{4}
  "revision": 4,                          // 正整数
  "title": "...",
  "prd": {"id": "PRD-0001", "rev": 19, "hash": "<64 hex>"},   // 必须钉最新已登记 rev
  "components": [{"id": "..."}],          // @2 形状不变
  "layers": [{                            // @3：对象数组（@2 只有 id）
    "id": "domain",
    "role": "domain",                     // domain|service|io|delivery|other
    "definition": "…",                    // 非空
    "depends_on": ["service"],            // 声明集合内的层 id 数组（可为空）
    "rejects": ["…"]                      // 至少一条非空反例说明
  }],
  "modules": [{"id": "...", "component": "...", "layer": "..."}],
  "technology": [                         // 11 项，缺一即拒
    {"point": "language_runtime", "decision": "…", "reason": "…"},
    {"point": "data_storage", "na": true, "reason": "…"}      // 二选一
  ],
  "build_buy": [{
    "need": "…", "options": ["…"], "chosen": "…", "license": "…",
    "maintenance": "…", "exit_cost": "…", "rejected_reason": "…"
  }],
  "confirmation": {                       // 必填；不进 arch_hash
    "by": "operator",                     // operator|supervisor
    "at": "2026-11-05T23:52+08:00",       // 带时区 ISO-8601
    "capability_ref": "…",                // by=supervisor 必填非空
    "reason": "…"                         // by=supervisor 必填非空
  },
  "rollback_of": 3,                       // 可选正整数（< revision），进 arch_hash
  "drivers": [ ... ], "conflict_rule": "…", "adrs": [ ... ],
  "current_state": [{"claim": "…", "evidence": [{"path": "…", "line": 1}]}]
}
```

- **11 个设计点（闭集，顺序即文档顺序）**：`language_runtime` 语言/运行时、`framework_libraries`
  框架与库、`oss_reuse` 开源复用、`frontend_api_boundary` 前后端与 API 边界、`data_storage`
  数据存储、`deployment_topology` 部署拓扑、`extension_points` 可扩展/插件点、`concurrency_model`
  并发模型、`security_boundary` 安全边界、`observability` 可观测性、`configuration` 配置方式。
- 每项恰好一项 `{point, decision, reason}` 或 `{point, na:true, reason}`；`decision` 非空、`na` 必须
  `true`（`false` 视为既没写决定也没写 na）、`reason` 非空。未知 `point` / 重复 `point` 都拒。
- `layers` 必须覆盖：至少一个 `role=domain`，至少一个 `role=delivery`。`depends_on` 只能引用
  声明集合里的层；`modules[].layer` 必须落在声明集合里；新增层必须有 `rejects` 反例
  （本实现对**所有**声明层都要求 `rejects`，统一口径，不给「存量层免写」留洞）。
- `confirmation` 从内容 hash 里排除（`content_digest` 与 `prd_hash` 同一口径），改签字不改内容。
- 只读兼容：`@1`、`@2` 走 `validate_read()`，不按 `@3` 追加必填；`arch register` / `arch check`
  对 `@1`/`@2` 报 `E_ARCH_SCHEMA`（新注册必须 `@3`）。

### 2.2 `codist/plan-milestones@2`（`docs/plan.milestones.json`）

```jsonc
{
  "schema": "codist/plan-milestones@2",
  "prd": {"id": "PRD-0001", "rev": 19, "hash": "<64 hex>"},
  "arch": {"id": "ARCH-0001", "rev": 4, "hash": "<64 hex>"},   // 新增：ARCH 引用块
  "scale_hint": {                                              // 新增
    "mode": "percent",            // percent | target_count | na
    "percent": 20,                // mode=percent 时必填，1..100
    "base": "req_ac_count",       // mode=percent 时必须是这个基数
    "target": 6,                  // mode=target_count 时必填，正整数
    "derived_count": 6,           // 三种模式都必填；必须等于 len(milestones)
    "rationale": "…"              // 必填非空
  },
  "milestones": [{"id","scope","after","from_state","to_state"}],
  "requirement_milestone": {"REQ-01": "M1", ...}
}
```

- 草案输入机器块 `codist-milestones@2` 在 `@1` 之上新增 `arch` 与 `scale_hint`；
  `confirm` 只接受 `@2`，`check` 接受 `@1`（只读兼容，现值不变）。
- 推导：`percent` → `ceil(100 / percent)`；`target_count` → `target`；`na` → 不推导，
  `derived_count` 必须等于 `len(milestones)`。**X% 只用于推导个数**，没有任何「每个里程碑必须
  X%」的判据（`tests.test_milestone_scale` 用极不均匀的里程碑分布证明这一点）。
- `@1` 计划（现值 rev9）只读：`plan --check` 不变。

### 2.3 `codist/impact@1`（`arch/impacts/<pair>.json`）

```jsonc
{
  "schema": "codist/impact@1",
  "pair": {"prd_id": "PRD-0001", "prd_rev": 19, "arch_id": "ARCH-0001", "arch_rev": 4},
  "level": "minor",                   // none|minor|major
  "affected": {
    "components": ["review", "spec-arch"],
    "modules": ["arch_impact", "..."],
    "milestones": ["M4", "M5"],
    "drawings": []
  },
  "evidence": {
    "diff_sha256": "<64 hex>",        // sha256(canonical(diff))
    "summary": "…",                   // 非空
    "diff": { ... },                  // 确定性 diff 全量
    "verified_content": true          // 生成时是否按内容重算（false 只用于 legacy 基线）
  },
  "rationale": "…",
  "decided_by": "supervisor",         // operator|supervisor
  "capability_ref": "…",              // decided_by=supervisor 必填
  "revert_of": 18,                    // 可选：通道②的 PRD 回滚声明（被回滚的 prd rev）
  "bootstrap": true,                  // 可选：自举对，不参与阻塞
  "at": "2026-11-05T23:52+08:00",
  "revision": 1                       // 同一对内的记录序号，正整数
}
```

- **同一对取 `revision` 最大的一条生效，不叠加**；同一对出现重复 `revision` 直接拒（不是"后者覆盖"）。
- **缺记录按 major**（fail-closed）；非法 `level` 拒。`affected` 四个键都必填、元素必须
  **排序去重**（确定性的要求，避免同一语义两种字节）。
- **候选集由确定性 diff 得到**，人只能加宽：
  - 候选 `components` = 组件增/删；
  - 候选 `modules` = 模块增/删/换层（`layer` 或 `component` 变化）；
  - 候选 `drawings` = 已注册图里引用到「被删/换层」模块的那些；
  - `flags` = 顶层段落变化（`layers`/`technology`/`build_buy`/`drivers`/`components`/`modules`）。
  - 校验：候选集合 ⊆ `affected`（`E_IMPACT_AFFECTED_NARROW`）；`flags` 非空时
    `affected.milestones` 必须非空（段落级变化必须点名里程碑）。
- `evidence.diff_sha256` 必须等于 `sha256(canonical(evidence.diff))`；能按内容重算 diff 时
  （两侧内容都拿得到）还要求重算值逐字节等于记录里的 `diff`，否则拒（`E_IMPACT_EVIDENCE`）。
- 记录是**注册产物**，不进账本（M5 需要审计时再升事件闭集）。

### 2.4 `codist/placeholder@1`（`reviews/<id>.rev<n>.placeholder.json`）

```jsonc
{
  "schema": "codist/placeholder@1",
  "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 4, "hash": "<64 hex>"},
  "reason": "…",
  "target_milestone": "M4",
  "prompt": "…",                      // 必须逐字节等于 review_placeholder.prompt_for(...)
  "created_by": "supervisor",         // operator|supervisor
  "at": "2026-11-05T23:52+08:00"
}
```

- **注册门只判存在与形状**：`placeholder@1` 或评审记录（`reviews/<id>.rev<n>.review.json`，其
  `artifact{kind,id,rev,hash}` 必须与本次注册的一致）二者之一必须存在，都缺
  → `E_PLACEHOLDER_MISSING`。不判评审质量、不读评审结论。
- 提示词是固定模板；`show` 打到 stdout 返回当前会话，`wake` 额外写一条 note
  （`kind=review`、`affects_current=true`）。**不新增 DSH 发送、不新开 DSH 会话。**
- 债务清单 `reviews/REVIEW-DEBT.json`（`codist/review-debt@1`）：`items[]` 每条
  `{artifact{kind,id,rev,hash}, status, owner, due, target_milestone, reason}`，可枚举条数；
  指向不存在的制品 → `E_REVIEW_DEBT_UNKNOWN`。

### 2.5 旧版只读兼容边界

| 旧版 | 边界 | 谁来保证 |
|---|---|---|
| `codist/arch@1` / `@2` | `validate_read()` 不报 schema 错；不按 `@3` 要求 `technology/build_buy/confirmation`；`layers[].id` 仍是合法形状 | `tests.test_arch_schema_versions` |
| `codist/plan-milestones@1` | `milestones check` 接受；`confirm` 只接受 `@2`；`plan --check` 输出不变 | `tests.test_milestone_arch_gate` |
| `codist/drawing@1`–`@6` | 整段 ARCH pin / hold / 占位门**不判**（`@6` 以下没有 pin；`@6` 有 pin 但 hold 判定受「生效点」与「自举」约束） | `tests.test_drawing_arch_pin`（存量）+ `tests.test_arch_unblock` |
| 历史 `arch.registered`（seq152，无 `snapshot`） | payload 校验按"必填子集 + 可选 snapshot"；`arch rebuild` 把它标成 legacy，不要求快照、不删 | `tests.test_arch_snapshot` |
| 历史 `milestones.confirmed`（seq166/168/170，无 `arch`） | 同上：`arch` 是可选键，出现时才校验形状 | `tests.test_arch_schema_versions` |

## 3. 码表（新码 → 触发条件 → fix → 锁住它的测试）

新码全部登记进 `src/codist/drawing_codes.py` 的 `DRAWING_CODES`（图纸/A​RCH 码表闭集）并同步
`docs/DRAWING-CODES.md`（该文档是常量的投影，`tests/test_drawing_codes_have_fix.py` 逐行比对）。
`flow_model.BLOCKED_CODES` **不动**（那是 task/loop 的 blocked 码，影响面 hold 不是它的成员）。

| 码 | 触发条件 | fix（文档同文） | 锁它的测试 |
|---|---|---|---|
| `E_ARCH_TECH_MISSING` | 11 个设计点缺项 | 按 §2.1 的 11 个 `point` 补齐 | `test_arch_selection` |
| `E_ARCH_TECH_SHAPE` | `decision` 空 / `na:false` / `reason` 空 / 未知或重复 `point` | 每项写 `{point,decision,reason}` 或 `{point,na:true,reason}` | `test_arch_selection` |
| `E_ARCH_BUILD_BUY_MISSING` | 造/买表缺失或为空 | 每个自造/复用决策登记一行 | `test_arch_build_buy` |
| `E_ARCH_BUILD_BUY_SHAPE` | 缺 `need/options/chosen/license/maintenance/exit_cost/rejected_reason` 任一 | 补该键（`options` 是非空数组） | `test_arch_build_buy` |
| `E_ARCH_CONFIRMATION_MISSING` | 无 `confirmation` 或缺 `by`/`at` | 补 `{by,at[,capability_ref,reason]}` | `test_arch_confirmation` |
| `E_ARCH_CONFIRMATION_BY_INVALID` | `by` 不是 `operator`/`supervisor` | 改成 `operator` 或 `supervisor` | `test_arch_confirmation` |
| `E_ARCH_CONFIRMATION_SOURCE` | `by=supervisor` 缺 `capability_ref` 或 `reason` | 补 capability_ref 与理由（代签可追溯） | `test_arch_confirmation` |
| `E_ARCH_ROLLBACK_SHAPE` | `rollback_of` 不是 `1..revision-1` 的正整数 | 指向一个更早的 revision | `test_arch_rollback` |
| `E_ARCH_LAYER_DEFINITION` | `@3` 层对象缺 `definition`/`depends_on`/`rejects` 或为空 | 补定义、依赖规则与至少一条反例 | `test_arch_layers_declared` |
| `E_ARCH_LAYER_ROLE` | 声明集合缺 `domain` 或 `delivery` 角色，或 `role` 非法 | 补一个领域层与一个交付层 | `test_arch_layers_declared` |
| `E_ARCH_SNAPSHOT_MISSING` | `@3` 事件无 `snapshot`，或快照文件不存在 | 重新 `arch register`（写快照后才 append 事件） | `test_arch_snapshot` |
| `E_ARCH_SNAPSHOT_HASH` | 快照文件 sha256 ≠ 事件 `snapshot.sha256` | 恢复快照原字节，或按正文重新注册 | `test_arch_snapshot` |
| `E_MS_ARCH_MISSING` | 计划块没有 `arch` 引用 | 补 `arch{id,rev,hash}` | `test_milestone_arch_gate` |
| `E_MS_ARCH_UNKNOWN` | 账本没有该 `arch.registered` | 先 `arch register`，或把 rev 改成已注册版本 | `test_milestone_arch_gate` |
| `E_MS_ARCH_HASH` | `arch.hash` ≠ 事件的 `arch_hash` | 从 `arch/REGISTRY.json` 复制当前 hash | `test_milestone_arch_gate` |
| `E_MS_ARCH_STALE` | 引用的 rev 不是该 ARCH 最新已注册 rev | 重钉最新 rev 并重新确认 | `test_milestone_arch_gate` |
| `E_MS_ARCH_HOLD` | 当前 `(prd,arch)` 对有未解除 hold | 走四条通道之一，或等影响面判定为非 major | `test_milestone_arch_gate` / `test_arch_impact_gate` |
| `E_MS_SCHEMA_NOT_REGISTERABLE` | `confirm` 收到 `@1` 草案 | 升 `codist-milestones@2`（补 `arch` 与 `scale_hint`） | `test_milestone_arch_gate` |
| `E_MS_SCALE_MISSING` | 草案缺 `scale_hint` | 补 `scale_hint`（X% 或目标个数 + rationale） | `test_milestone_scale` |
| `E_MS_SCALE_SHAPE` | 模式/字段不合法（`percent` 越界、`base` 不是 `req_ac_count`、`derived_count` 非正整数、`rationale` 空） | 按 §2.2 修字段 | `test_milestone_scale` |
| `E_MS_SCALE_MISMATCH` | `derived_count` ≠ 实际里程碑个数（或 percent/target 推不出它） | 调里程碑个数或改提示值 | `test_milestone_scale` |
| `E_IMPACT_SHAPE` | 记录缺字段/类型不对/`at` 无时区 | 按 §2.3 补字段 | `test_arch_impact` |
| `E_IMPACT_LEVEL` | `level` 不在 `none|minor|major` | 改成闭集里的等级 | `test_arch_impact` |
| `E_IMPACT_DUP_REVISION` | 同一对两条记录 `revision` 相同 | 换一个更大的 `revision` | `test_arch_impact` |
| `E_IMPACT_EVIDENCE` | `diff_sha256` 与重算不符，或记录 `diff` 与按内容重算不符 | 用 `codist.impact diff` 重算并整条重写 | `test_arch_impact_diff` |
| `E_IMPACT_AFFECTED_NARROW` | `affected` 少了候选集里的项，或段落级变化没点名里程碑 | 加宽 `affected`（不能删） | `test_arch_impact_diff` |
| `E_IMPACT_AFFECTED_UNSORTED` | `affected.*` 未排序或含重复 | 排序去重 | `test_arch_impact` |
| `E_IMPACT_MISSING` | 该对没有任何有效记录（按 major 处理） | 补一条 `impact@1` 记录 | `test_arch_impact_gate` |
| `E_IMPACT_HOLD` | 阻塞点被 hold 挡住 | 走 §6 的四条通道之一 | `test_arch_impact_gate` / `test_arch_unblock` |
| `E_IMPACT_GRANT_SHAPE` | 独立任务授权记录缺 scope/owner/到期/能力来源 | 按 §6 通道④补字段 | `test_arch_unblock` |
| `E_IMPACT_GRANT_EXPIRED` | 授权已过期（`expires_at` ≤ 注入时钟） | 重新授权 | `test_arch_unblock` |
| `E_IMPACT_DEBT_MISSING` | 受影响且已完工的图纸没有复验债务条目（owner/到期） | 在 `arch/impacts/REVERIFY-DEBT.json` 补一条 | `test_arch_impact_gate` |
| `E_PLACEHOLDER_MISSING` | 注册时占位与评审记录都不存在 | 写 `reviews/<id>.rev<n>.placeholder.json`，或补评审记录 | `test_review_placeholder` |
| `E_PLACEHOLDER_SHAPE` | 占位形状不合法（字段/kind/hash/prompt 模板不符） | 按 §2.4 重写占位 | `test_review_placeholder` |
| `E_PLACEHOLDER_CREATOR` | `created_by` 不是 `operator`/`supervisor` | 改成授权角色 | `test_review_placeholder` |
| `E_REVIEW_RECORD_STALE` | 评审记录的 `artifact{kind,id,rev,hash}` 与本次注册不一致 | 补本次 revision 的评审记录或占位 | `test_review_placeholder` |
| `E_REVIEW_DEBT_SHAPE` | 债务清单形状不合法 / 条目缺 owner 或到期 | 按 §2.4 修字段 | `test_review_debt` |
| `E_REVIEW_DEBT_UNKNOWN` | 债务条目指向不存在的制品 / 条数为 0 | 改成真实已注册制品；清账前不许删条目 | `test_review_debt` |

变异测试（AC-125 / `#39` 本轮部分）：每个新门至少有 1 条「抽掉判据函数后该码消失」的用例——
`test_arch_selection`（`check_technology`）、`test_arch_build_buy`（`check_build_buy`）、
`test_arch_confirmation`（`check_confirmation`）、`test_arch_layers_declared`（`arch_layers.check`）、
`test_milestone_arch_gate`（`arch_gate`）、`test_milestone_scale`（`check_scale`）、
`test_arch_impact_gate`（`check_hold`）、`test_arch_unblock`（`channels`）、
`test_review_placeholder`（`require_record`）、`test_review_debt`（`review_debt.check`）、
`test_arch_impact_diff`（`candidates`/`validate_record`）、`test_arch_snapshot`（`verify`）。
`test_impact_matrix` 汇总三档 × 四通道 × 四制品类型的格，并断言每个新码都带可执行 fix。

## 4. 门与顺序（四个阻塞点的判定次序，fail-closed）

四个阻塞点**共用** `arch_impact.check_hold()`；每个点的前置判定不同：

| 阻塞点 | 判定顺序 | fail-open 的一侧 |
|---|---|---|
| 里程碑确认 `milestones confirm` | ① 草案 `@2` 形状 → ② PRD pin → ③ `arch` 存在/已注册/已签字/hash 最新 → ④ hold → ⑤ scale_hint 推导一致 → ⑥ 才写 `plan.json` + 事件 | 账本读不到 → 退 2，不写产物（fail-closed） |
| 图纸注册/升版 `drawing check --stage full` | ① 结构/语义既有门 → ② `@6` pin（已注册、三方 hash）→ ③ 模块/层是 ARCH 声明集合的子集 → ④ stale（内容 hash + 生效点 + 影响面）→ ⑤ hold → ⑥ 才 append | `@6` 以下整段不判（只读兼容）；**已注册内容的精确重放**不过注册门（见 §12.2） |
| 派工请求 `dispatch once` | ① spec 形状 → ② hold（major 全挡；minor 只挡受影响目标）→ ③ 执行 | 账本读不到 → 抛 `DispatchError`，不跑命令 |
| 里程碑收口 `closure confirm` | ① 既有证据收集 → ② hold（major 全挡；minor 只挡受影响里程碑）→ ③ append | 证据有 gaps → 退 2（既有行为） |

fail-closed 的共同落点：**任何一处「拿不到判据」都算不通过**。具体地——记录缺失 → major；
记录非法 → 视为缺失（major）；快照缺失 → `arch rebuild` 拒；账本读不了 → 门退 2；
时钟不可注入的判定一律不接受（`now` 通过参数/`--now` 注入）。

## 5. 生效点与 stale

1. **adoption point（规则何时开始生效）**：账本里**第一条** `arch.registered` 且
   `payload.schema == "codist/arch@3"` 的事件。它之前的一切（`@1/@2` ARCH、12 张存量图、
   plan rev1–9）都是 legacy，影响面门与占位门**不判**，不追溯判红。
2. **stale（`E_ARCH_STALE`）**：只有同时满足三条才触发
   - `pin.hash != 最新已注册 revision 的 arch_hash`；
   - 该图纸**在生效点之后**注册/升版（判据：本图已注册的 `drawing.validated` seq 晚于最新
     `arch.registered` seq；未注册的新图视为"之后"）；
   - 影响面**要求本图调整**：`none` 不触发；`minor` 只对受影响集合触发；`major` 对未完工图触发
     （已完工 = 有 `drawing.closed` 且其后无 `drawing.reopened`，豁免；重开后恢复阻塞）。
3. **回滚同内容不 stale**：`pin.hash == 最新内容 hash` 时整条 stale 不触发（与版本号无关）。
4. **已注册图不追溯**：上述 seq 判据；`@6` 之前没有 pin，整段不判。
5. 记录缺失按 major；`bootstrap: true` 的自举对不参与阻塞。
6. 门只判可计算项；架构好坏、切分粒度、选型合理性一律进评审占位（M5 机器化）。

## 6. 四条解除通道与独立任务豁免（记录形状）

| 通道 | 判据（机器可验） | 记录 |
|---|---|---|
| ① 新 PRD + 新 ARCH 均注册，且该对判定非 major | 当前 `(prd_rev, arch_rev)` 严格大于被 hold 的对，且该对有有效记录且 `level != major` | 该对的 `impact@1` 记录 |
| ② PRD 回滚 | 记录带 `revert_of: <prd_rev>`；该 rev 已注册，且其 `prd_hash` 等于**当前**最新 PRD 的 `prd_hash`（内容真的回去了） | 同一份记录上的 `revert_of` |
| ③ 再升版后判定非 major | 当前对的 `prd_rev` 大于被 hold 的对、`arch_rev` 相同，且该对 `level != major` | 该对的 `impact@1` 记录 |
| ④ operator 授权的独立任务 | `arch/grants/<grant_id>.json`：`{schema:"codist/impact-grant@1", grant_id, task, scope{drawings[],milestones[]}, owner, capability_ref, at, expires_at, reason}`；只放行 `task` 自身，**不清除**全局 hold | 授权记录 |

- 过期（`expires_at` ≤ 注入 `now`）→ `E_IMPACT_GRANT_EXPIRED`；缺字段 → `E_IMPACT_GRANT_SHAPE`。
- 越权通道（自己声明 `none`、把 `bootstrap` 抄到别的对上、拿 grace 当授权）一律拒。
- 「已完工图纸的复验债务」：`arch/impacts/REVERIFY-DEBT.json`
  `{schema:"codist/reverify-debt@1", items:[{drawing_id, revision, owner, due, reason}]}`；
  受影响且已完工却没有条目 → `E_IMPACT_DEBT_MISSING`。

## 7. 记录存放、命名与"最新一条"判据

| 记录 | 路径 | 命名 | 排序/生效 |
|---|---|---|---|
| 影响面 | `arch/impacts/` | `<prd_id>.rev<prd_rev>__<arch_id>.rev<arch_rev>.json`（第 1 条）；同对第 n>1 条用 `…r<n>.json` | **读记录体里的 `pair` 与 `revision`**，取 `revision` 最大者；文件名只是定位提示，不参与排序；重复 `revision` 拒 |
| 独立任务授权 | `arch/grants/` | `<grant_id>.json`（`G-…`） | 按 `grant_id` 排序 |
| 复验债务 | `arch/impacts/REVERIFY-DEBT.json` | 固定文件 | 条目按 `drawing_id` 排序 |
| 占位 | `reviews/` | `<id>.rev<n>.placeholder.json` | 一条制品一条，无排序问题 |
| 评审债务 | `reviews/REVIEW-DEBT.json` | 固定文件 | 条目按 `(kind,id,rev)` 排序 |
| ARCH 快照 | `arch/` | `<arch_id>.rev<n>.md` | 按 `(arch_id, revision)`；`arch/REGISTRY.json` 是投影 |

所有进记录的集合**写前排序去重**；`affected.*` 未排序即拒（`E_IMPACT_AFFECTED_UNSORTED`）。
**不许靠文件系统顺序**：同一对的多条记录按 `revision` 判；`os.scandir` 顺序不参与任何判定。

## 8. 测试矩阵（3 档 × 4 通道 × 4 制品类型 + 回滚/占位/层/签字/生效点）

`tests/test_impact_matrix.py` 用同一份「假账本 + 假影响面记录」把下表跑成正/反例：

| 档 | 通道 | PRD | ARCH | 里程碑 | 图纸 |
|---|---|---|---|---|---|
| `none` | 无（无 hold） | 注册不阻塞 | 注册不阻塞 | confirm 通过 | 新图 pin 旧 rev 不 stale |
| `minor` | ①新对 | 新 PRD 注册放行 | 新 ARCH 注册放行 | 受影响里程碑重确认 | 受影响图必须重钉 |
| `minor` | ③再升版 | 再升版后非 major 放行 | 同左 | 放行 | 放行 |
| `major` | ②回滚 | `revert_of` 命中当前 hash 才放行 | 回滚是新 revision | 放行 | 未完工图仍需重钉 |
| `major` | ④独立任务 | — | — | 只放行授权里程碑 | 只放行授权图，全局 hold 不清 |
| `major` | 越权 | 自判 `none` 无效 | 无效 | 拒 | 拒；已完工图豁免但记债务 |

另加：回滚正反例、占位正反例、层集合扩展正反例、签字缺失/代签无来源反例、生效点前后对比。

## 9. 文件清单与事件预算

**真实仓库事件预算：+2**（`arch.registered` rev4、`milestones.confirmed` rev10）——本轮**不写**，
留给督导在复核后写。临时副本演练里的 +2 只落在 `%TEMP%`。

| 类别 | 文件 |
|---|---|
| 改 | `src/codist/arch_schema.py`、`arch_model.py`、`arch_layers.py`、`arch.py`、`arch_register.py`、`milestones.py`、`drawing_arch_pin.py`、`drawing_checks.py`、`drawing_codes.py`、`dispatch.py`、`closure.py`、`note.py`、`ledger_core.py` |
| 新增 | `src/codist/arch_snapshot.py`、`arch_impact.py`、`impact.py`、`review_placeholder.py`、`review_debt.py` |
| 新增测试 | `tests/test_milestone_arch_gate.py`、`test_arch_selection.py`、`test_arch_build_buy.py`、`test_arch_layers_declared.py`、`test_arch_confirmation.py`、`test_arch_rollback.py`、`test_arch_snapshot.py`、`test_arch_impact.py`、`test_arch_impact_diff.py`、`test_arch_impact_gate.py`、`test_arch_unblock.py`、`test_milestone_scale.py`、`test_review_placeholder.py`、`test_review_debt.py`、`test_arch_schema_versions.py`、`test_impact_matrix.py` |
| 改测试 | `tests/arch_support.py`（`@3` 化）、`test_arch_schema.py`、`test_arch_register.py`、`test_drawing_arch_pin.py`（如需要） |
| 文档 | `docs/DRAWING-CODES.md`（新码投影）、`docs/MILESTONES.draft.md` **不改**（候选另存） |
| 记录 | `arch/impacts/PRD-0001.rev19__ARCH-0001.rev4.json`、`arch/impacts/REVERIFY-DEBT.json`、`arch/grants/`（空目录不建） |
| 占位 | `reviews/ARCH-0001.rev4.placeholder.json`、`reviews/MILESTONES.rev10.placeholder.json`、`reviews/PRD-0001.rev19.placeholder.json`（校正形状）、`reviews/REVIEW-DEBT.json` |
| 候选 | `dispatch/M4/A2/ARCH-0001.rev4.md`、`dispatch/M4/A2/MILESTONES.rev10.draft.md` |

**不动**：`prd/**`、`drawings/**`、`arch/ARCH-0001.md`、`docs/plan.milestones.json`、
`docs/MILESTONES.draft.md`、`docs/TODO.md`、`docs/HANDOFF_TWO_MACHINES.md`、`ledger/**`、
`tests/fixtures/{close-cycle,amend-cycle,scope-change}`。

`#39` 交接：本轮每个新门只做「抽掉判据函数 → 该码消失」的变异测试；「machine run 的
`output_sha256` 必须由真实内容断言」这类通用判据留 A3，不动 `drawing_task.py` 既有语义
（避免 12 张图返工）。

## 10. 自举：`(PRD rev19, ARCH rev4)`

- 这一对用**记录先行**：先写 `arch/impacts/PRD-0001.rev19__ARCH-0001.rev4.json`
  （`bootstrap: true`），工具只校验形状，**不参与阻塞**；生效点（adoption point）从**下一对**起
  （即账本里出现第一条 `@3` 的 `arch.registered` 之后开始判 hold，但自举对这一对永远豁免）。
- 为什么必须自举：否则引入这条规则的 `(rev19, rev4)` 自己会因为"没有历史记录"被判 major，
  于是 rev4 无法注册、里程碑无法确认——规则锁死引入它的那一轮。
- 为什么 `bootstrap` 不是万能钥匙：只有 `pair` 精确等于 `(PRD-0001 rev19, ARCH-0001 rev4)` 时
  才被接受（其余对写 `bootstrap` → `E_IMPACT_SHAPE`），所以它不能拿来给别的对开后门。
- 本轮的级别选 **`minor`**：rev4 对 12 张存量图是纯增量（模块只增、层 id 不变），但 M4/M5 的
  需求归属被 PRD rev19 重切过（REQ-91…101 落 M4、评审机器化落 M5），所以受影响集合是
  `milestones=[M4,M5]`、`drawings=[]`。选 `none` 会把「里程碑要重新确认」说成「无需调整」，
  与实际不符；选 `major` 会要求 12 张图重钉，而它们的内容确实不受影响（纯增量的模块集合仍是
  超集）。理由与候选集写在记录本体里。

## 11. 与讨论记录 / 督导口径的差异

| 差异 | PRD / 督导口径 | 本实现 | 理由 |
|---|---|---|---|
| 通道②的回滚字段 | 讨论记录写「PRD 回滚（新 revision + `revert_of`）」，REQ-98 只写「新 revision + `revert_of`」 | `revert_of` 落在 **`impact@1` 记录**上，指向被回滚的 prd rev；机器核验「该 rev 的 `prd_hash` == 当前最新 PRD 的 `prd_hash`」 | PRD 机器块是 `codist/prd@2`，本轮契约只升 `arch/plan-milestones/impact/placeholder`；给 PRD 加 `revert_of` 等于动 PRD schema，超出本轮授权。写在影响面记录上同样可机器验证，且不动已注册的 PRD 契约 |
| 层的「领域层/交付层」 | REQ-94 只写"至少覆盖领域层与交付层" | 用 `role` 字段表达（`domain|service|io|delivery|other`），要求至少一个 `domain` + 一个 `delivery` | 需要一个机器可判的编码；`role` 是声明集合的一部分，进 `arch_hash` |
| `affected.milestones` 的机器候选 | REQ-97 的机器候选只列「模块增删、换层、组件/驱动/选型变化」 | 里程碑候选无法机器推导；改为「段落级 `flags` 非空 ⇒ `affected.milestones` 必须非空」 | 机器只判可计算项（督导口径 §6）；但段落级变化必须点名里程碑，避免"不点名就默认无影响" |
| `bootstrap` 的适用范围 | 督导口径 §3.5「自举对不参与阻塞」 | 只对 `(PRD-0001 rev19, ARCH-0001 rev4)` 生效 | 防止 `bootstrap` 被当成通用豁免 |
| 占位门的生效范围 | REQ-100 写"注册时" | 对 `@3` 之后的注册生效（adoption point 之后） | 与 §5 的生效点一致：不能让引入规则的这一轮反过来把所有历史夹具判红 |
| 快照的历史缺口 | REQ-96 要求"能凭事件与快照重建任一已注册 revision" | `@3` 起强制；`@2` 的历史 rev3 无快照 → `arch rebuild` 标 legacy（不要求、也不伪造） | 伪造 rev3 快照等于"猜"，违反 fail-closed；rev3 正文仍在 git 与 `arch/ARCH-0001.md` |

## 12. 实现与设计的对齐（施工中定下的四处细节）

### 12.1 `milestones check` 保持纯函数

`check` 不读账本（`tests/test_cli_exit.py` 用 mock 锁住这条不变量），所以确认门拆成两段：
`check` 判形状 + 规模提示（纯函数）；`confirm` 在**拿到写者锁之后**再判 ARCH 与 hold。
好处是 `check` 仍可离线跑、且锁被占用时退 4（不是先判内容再抢锁）。

### 12.2 已注册内容的精确重放不过注册门

`drawing check` 对 `(drawing_id, revision, drawing_hash)` 已精确登记在账本里的块，
跳过「评审占位门」与「影响面 hold 门」（`drawing_arch_pin._registered_exactly`）。
理由：占位门与 hold 门是**注册门**，重放不是注册；否则 12 张存量图要在 `--stage list`
时被追溯判红，等于用新规则惩罚历史。新 revision（内容变了）照常过门。

### 12.3 只读扫描 `prd_revision scan` 的 stale 口径

`prd_revision._arch_stale_findings` 原来只看版本号。M4.2 起：**生效点之后**改用与
`check_arch_pin` 同一处判据（`drawing_arch_pin.stale_between`：内容 hash + 影响面 +
生效点）；生效点之前保持历史口径（只看版本号），不清算旧图。两处共用同一个函数，
不再维护两份 stale 语义。

### 12.4 `impact status` 在生效点之前只说"还没生效"

真实仓库现在还没有 `@3` 的 `arch.registered`，所以 `codist.impact status` 输出
「生效点 seq=None，等级 None，hold=False」，退 0 —— 规则尚未生效，而不是"缺记录按 major"。
`arch.registered` rev4 写入账本的那一刻起，同一个命令就会给出等级与受影响集合。

## 13. codex 复评后收紧的五处（比设计更严，方向一致）

| 收紧点 | 为什么 | 落点 |
|---|---|---|
| 派工/图纸拿不到"本图模块集合"时 `modules=None` → minor 下按挡住处理 | 畸形声明（`architecture` 缺失、`modules` 非数组、条目缺 id）不能被当成"没有模块"，否则 minor 的模块级判据失效 | `dispatch._drawing_modules`、`arch_impact.check_hold` |
| `revert_of` 必须绑正文身份（revision + 注册 `prd_hash`），不只是语义内容 | 否则放两份"内容相同但不是注册正文"的文件就能伪造回滚解除 hold | `arch_impact.verify_revert`（六步） |
| 影响面目录里"不认识的 schema / 读不动的 json"按污染处理 → major | 静默跳过会让更宽松的旧记录重新生效 | `arch_impact.load_records_with_problems` |
| `@3` 事件必须有 `snapshot`；legacy 物化正文（含空文件）存在就必须与事件 hash 对得上 | 缺快照与"改过的历史正文"都能伪造 diff | `arch_snapshot.registry_document`、`ledger_core._validate_arch_payload` |
| 同一 `(arch_id, revision)` 不同内容 → `E_ARCH_REVISION_REWRITTEN`，且 `already` 重放不写快照 | 同版本改写会覆盖快照、把旧事件打成 hash 不符 | `arch_register.register_file` |

另外两处 fail-closed：`dispatch`/`closure` 的账本读失败不再当成"尚未生效"（派工抛
`DispatchError("io")`、收口退 2）；`active_grants(root, None)` 在存在授权时按"不可用"处理
（没有时钟就不放行），不再抛异常。

**已知残留（P2，owner=supervisor / 到期=M5）**：`drawing_arch_pin._stale_applies` 把
"`_drawing_modules()` 返回 `None`"折成空集，只读 `prd_revision scan` 在"图纸模块声明畸形"时
可能漏报 `E_ARCH_STALE`。注册/升版主路径先过 `drawing_schema` 的 `ARCH_REQUIRED` 结构门
（畸形块到不了影响面门），派工侧已 fail-closed；收口方式是把"`modules is None` 且
`affected.modules` 非空"判成 stale（1 行改动），到期在 M5 与结构门是否放宽一起决定。


