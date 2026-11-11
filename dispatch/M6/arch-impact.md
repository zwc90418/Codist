# ARCH-0001 影响复核：PRD rev30 增量（M5C + M6）

> 独立架构复核（只读）。输入：`prd/PRD-0001.md` rev30 机器块（REQ-124…139 新增、REQ-15/18/19/57/108 改写，其余 118 条当基线）、`reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md`、`reqdiscuss/codist/2026-11-11-m6-review.md`、`arch/ARCH-0001.md` rev15 机器块、`src/codist/` 模块清单、`docs/M6-REVIEW-REQUIREMENTS.md` §1/§3/§12（设计输入，非权威）。

## 结论先行

1. **必须升 rev16，这不是判断题。** ARCH rev15 钉 PRD rev29（`ARCH-0001.md:541`），而 `prd/REGISTRY.json` 已登记 rev30（`at=2026-11-11T12:59:22Z`，`prd_hash=c2b9b9bb…`）。`arch check` 的 `check_prd`（`arch_schema.py:455-480`）会报 **`E_ARCH_PRD_NOT_LATEST`**。光为重钉就得升版，与 M6 内容无关。
2. **不需要新增组件。** 现有 13 个组件够用；M6 的评审面新增 **7 个模块**，全部落在既有组件 `review` 与 `adapters` 里。REQ-124/125/126 落在既有 `spec-drawing` / `ownership`，只需改判据与一个常量。
3. **任务里的三个字段在 ARCH@3 不存在，必须更正口径**：没有 `forbidden_edges`；组件没有 `layer` / `path_prefix` / `responsibility`（层是**模块**属性，ARCH §2；组件的必填面只有 `id` + `req_refs`，REQ-118）。下文按「组件 id + 模块 layer」给，`path_prefix` 仅作建议，不是 ARCH 字段。
4. **有 4 处 R2/R3 风险必须先写进 rev16 正文**，否则 M6 一定长出第二套阶段判定与第二套严重度表（见 §2d）。
5. **rev16 真正的工作量不是加 7 个模块，是补 `components[].req_refs`**：REQ-118 对「未注册的新版本」生效（`arch_schema.py:403-425`），rev15 的 13 个组件一个 `req_refs` 都没有，升版即被自己的门拒。

## 1. 新增能力落在哪个层/组件（0 个新组件）

| 能力 | 组件 | 模块（新增/现状） | layer | 依据 |
|---|---|---|---|---|
| 评审工具唯一入口 | `review` | 新增 `review` | cli | REQ-127：`codist.review` 七子命令、进 `__main__.FORWARD`、doctor 无 `SKILL_DRIFT`；CLI 只解析不判 |
| 报告契约 `review@2` | `review` | 新增 `review_schema` | domain | REQ-130 形状/上限（64KB、40 条、600 字）、稳定排序、`@1` 只读；REQ-108/138 |
| 报告校验编排 | `review` | 新增 `review_checks`(service) + `review_model`(domain) | service / domain | REQ-128 三轴、REQ-129 input 哈希与 coverage/stale |
| 四类 rubric | `review` + 既有 `spec-arch`/`spec-drawing`/`gates`/`closure` | 新增 `review_rubric`(domain)；机器前置复用 `arch_review`/`checklist`/`drawing_checks`/`milestones`/`closure`/`impact_prd` | domain / service | REQ-132…136；rubric 文本与码表要进报告哈希，属合同数据而非提示词 |
| finding 与三道门 | `review` | `review_model` 持 P0–P3 与门禁**唯一表**；改 `review_placeholder`/`review_debt`(service)；`closure`/`dispatch` 只消费 | domain / service | REQ-15/18/57/131 |
| 全局 reviewer 通道 | `adapters` | 新增 `review_channel`(io，adapter 角色)；优先级/退避/预算的**纯判定**进 `review_model`(domain) | io / domain | REQ-19：1–5 组、探针、15m/1h/3h、不造调度器 |
| 争议合同 | `review` | **不建模块**：三段、状态机、`BLOCK_VERDICT_CONFLICT`、「裁决前状态不变」写进 `review_model`；实现归 M7 | domain | REQ-137/139 |
| 报告落盘 | `review` | 新增 `review_store`(io)；若沿用 `review_placeholder` 既有 `reviews/` 路径可先不建，但写者必须唯一 | io | REQ-127/130：文件 + sha256 进事件 |

合计 **7 个新模块、0 个新组件**。评审报告是证据文件（ARCH §5 已把 `reviews/` 列为真值），故写盘必须经 io，不能塞进 `review_checks`(service)。

## 2. 层边界：哪些必须改、哪些不能加

**(a) 没有 `forbidden_edges`。** ARCH@3 的边界只有三处表达：`layers[].depends_on`（机器可读）、`layers[].rejects`（文本）、正文 §3 的六条允许/禁止边（人读）。M6 没有一条能力需要改这六条：`review`(service) → `ledger`/registry(io) 合法；`domain` 不读盘、不取钟不变。

**(b) 不建议本版新增 `forbidden_edges` 字段。** 那是 `arch@3 → @4` 的契约变更，要 ADR，而且今天没有消费者。要表达「评审 domain 不许读字节/算哈希」，写进 `layers[review 相关].rejects` 即可。

**(c) rev16 必须补的三条边界规则：**

1. **评审只读只约束 reviewer，不约束督导侧写事件。** `review`(cli) 与 `review_checks`(service) 不得 append 账本；`request/receive/tick/argue/waive` 的写入只走督导侧 gates 单一写者。否则新增第七个写者，撞 ARCH §6「只有督导 append」与 V9。
2. **哈希在 service/io，判据在 domain。** 报告 `input` 的字节哈希只能由 `review_checks` 经 io 算；`review_schema` 只判形状、上限、排序、集合闭包。让 domain 读字节即撞 `layers.domain.rejects`。
3. **通道是 adapter，不是 service。** `review_channel` 只能被 cli/service 调用；探针失败要按 R6 分类，不得把「通道不可用」报成业务拒绝；`reviewers.json` 不含密钥（R20），运行时加载并输出生效摘要（R13）。

**(d) 4 处 R2/R3 风险，点名：**

- **R3-1 阶段双权威**：`next_model`（dispatch, domain）已按 REQ-32/102 算阶段；REQ-128 的 `stage` 轴不能再算一遍。要么 review 单向复用 `next_model` 的阶段函数（跨组件 domain import 无环即可），要么把阶段下沉到共享 domain。不裁决，M6 必然两套。
- **R3-2 门禁表三分**：注册门在 `review_placeholder`、收口门在 `closure`、派工门在 `dispatch`。REQ-131 要求三处读同一张 P0–P3 表 → 表只能有一个 domain 主人（建议 `review_model`），三处只消费。
- **R3-3 评审记录判定双家**：REQ-78/79/80/81 的 atomicity / arch_fit / blind_extraction 已在 gates 的 `checklist`(domain)；M6 若在 review 里重写一遍，就有两处在判「评审记录是否可核」。
- **R2-1 组件环**：R3-3 若让 review 引入 `checklist`、gates 又引入 review 的门表，就形成模块级 2-环，撞 §3 规则 6。解法二选一：门表与评审记录判定归同一侧单向引入，或按 §3 规则 6 把共享类型下沉 `ledger` domain。

**(e) 事件闭集是硬约束。** `ledger_core.EVENT_TYPES`（`ledger_core.py:61-150`）已有 `review.requested/received/waived`、`finding.resolved/disputed/adjudicated`，但**缺 `review.failed` 与 `finding.argued`**——REQ-19 与 REQ-137 明确要这两个。加法按 ADR-002 走闭集路径（D4：4 文件 + 能力表 + payload 校验）。另：`review.waived`（已存在）与 M6 稿里的 `finding.waived` 是两个名字还是一个事实，**必须先定**（R4/R12 命名唯一），否则账本会出现同义事件。ARCH `current_state` 里「事件闭集不扩」那句在 M6 之后会变成假话，rev16 必须改。

## 3. 现有 ARCH 已经够用的部分（明确不需要新组件）

| 需求 | 现成承载 | 结论 |
|---|---|---|
| REQ-124 tech 只比显式声明 | `spec-drawing`：`drawing_checks`(service，`drawing_checks.py:1479/1547`)、码表 `drawing_codes`(domain，`:480`) | 改判据输入，不新增模块 |
| REQ-125 created 免方法级 AST | `spec-drawing`：`drawing_checks`(service，`:1133-1158`)、码 `E_CREATED_COVERAGE` 在 `drawing_codes`(`:476`) | 同上；`created` 集合来自图纸声明，不读实现 |
| REQ-126 `@7` 强制注册 | `ownership`：`declarations.MIN_REGISTERABLE_SCHEMA`（现 6，`LATEST_SCHEMA=7`，`declarations.py:30/33`） | 改常量 + 迁移夹具，不动组件 |
| PRD 六问 / 影响面 | `spec-prd` `prd_checks`/`prd_consistency`、`spec-sources` `anchor_claims`、`spec-arch` `impact_prd` 与 `arch_impact`（REQ-97 复用 `impact@1`） | 复用 |
| ARCH 双线 | `spec-arch` `arch_review.fit_findings`（REQ-79）、`arch_schema.check_component_reqs`（REQ-118 的 `W_ARCH_REQ_UNCOVERED` 就是「REQ 无组件」候选集） | 复用；但「组件无层归属」候选与 ARCH@3 冲突（层在模块上），要改写问法 |
| 里程碑评审 | `gates` `milestones`(service) + `plan` `plan_model` + `closure`（`to_state` 可证） | 复用 |
| 图纸评审 | `spec-drawing` `drawing_checks`/`drawing_arch`/`drawing_artifact` | 复用 |
| 机器前置「判不了的」清单 | `review` `evaluate`（REQ-68 的 `review.pending[]`） | 复用，禁止造第二份候选集 |
| 「待评审」动作 | `dispatch` `next_model` 的 `review_record` 缺口 → 升级成 action | 改既有，不新建 |

## 4. 结论：升 rev16，清单与禁区

**要新增的组件：无（0 个），13 个组件与 6 个层 id 一律不变。**

新增模块（req_refs 是**组件**字段，这里给的是认领建议，不进模块）：

| id | component | layer | responsibility | 建议计入组件的 req_refs |
|---|---|---|---|---|
| `review` | review | cli | 唯一入口七子命令、退出码、`FORWARD` 注册 | REQ-127 |
| `review_schema` | review | domain | `review@2` 形状/上限/排序/`@1` 只读 | REQ-108, 130, 138 |
| `review_model` | review | domain | 三轴、coverage、stale、P0–P3 与统一门禁表、finding 生命周期与争议合同 | REQ-15, 18, 128, 129, 131, 137, 139 |
| `review_rubric` | review | domain | 四类 rubric 的码表、问题集、提示词哈希输入 | REQ-132…136 |
| `review_checks` | review | service | 只读校验编排：制品字节哈希、registry/账本取 stage、逐条跑机器前置 | REQ-127, 129, 134…136 |
| `review_store` | review | io | `reviews/` 报告落盘（原子 rename、按 sha256 幂等） | REQ-127, 130 |
| `review_channel` | adapters | io（adapter 角色） | `reviewers.json` 加载校验（1–5 组、无密钥）、探针、串行回退、超时与预算 | REQ-19 |

须改（不是新增）的模块：`ledger_core`(domain，事件闭集+能力表+payload)、`declarations`(ownership, domain，MIN 6→7)、`drawing_checks`/`drawing_selfproof`/`drawing_arch`/`drawing_codes`(spec-drawing)、`review_placeholder`(service，注册门读统一表、`pass-with-notes` 可注册、`@1` 不作许可)、`review_debt`(service，P2 债 owner/due)、`closure`(service，收口门扩到任何制品)、`dispatch`(service，派工门)、`__main__`(cli)/`doctor`(tooling，FORWARD / `SKILL_DRIFT` / 配置生效摘要)、`arch_review`/`arch_schema`(spec-arch)。

**rev16 必做的三件文书（比代码更容易漏）：**
1. 13 个组件补 `req_refs`（REQ-118 对未注册新版本生效，`arch_schema.py:403-425`；rev15 现在全缺，升版即拒）。
2. `prd` 重钉 rev30（`c2b9b9bb…`，注册时以 `arch check` 实算为准）。
3. 先落 `(PRD rev30, ARCH rev16)` 的 `arch/impacts/` 记录（REQ-97：缺记录按 major，`arch_impact` fail-closed）。

**不得触碰：** 组件集合与六个层 id；§3 的六条允许边；ADR-001…016（只可追加，R10）；`technology` 11 点、`build_buy` 七键、`confirmation` 口径；已注册 rev3–rev15 正文与 `@1`–`@5` 老图（不回溯）；事件名只加不改、码表只加不删（R12）。

**不确定 / 缺证据：**
- **`arch/REGISTRY.json` 只有 rev3/rev4 两条**，而账本有 rev3–rev15 的 `arch.registered`。索引与事件不一致，rev16 能否注册成功取决于 rebuild 口径（是否只认带 snapshot 的事件）——**没读 `arch_snapshot` 的重建分支，不下结论**。
- 报告落盘路径与 `reviews/` 写者未定（M6 稿只写「文件 + sha256 进事件」），`review_store` 的必要性取决于此。
- 四类 rubric 是否共用一份码表未定；若共用，`review_rubric` 可与 `review_schema` 合并（D4 预算）。
- **impact 等级我不判**：rev30+rev16 的 affected 含 DRW-0016/0017 与 7 个新模块，等级由督导判，不由复核编。
