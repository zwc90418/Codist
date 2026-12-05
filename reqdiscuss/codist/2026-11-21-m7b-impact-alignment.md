# M7B 需求变更冲击锥与无自锁对齐流（2026-11-21）

来源：操作员拍板 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md`（Rev5 定稿候选），用于 `PRD-0001` rev35 的需求立项输入；五个 `##` 小节分别对应 `REQ-153` 至 `REQ-157`，并同步修订既有条款 `REQ-66`、`REQ-126` 与 `REQ-129`。

## 冲击锥钉死输入与 impact@2

- 凡 `(prd_rev, arch_rev)` 新对存在修改或删除的 REQ/AC，必须落盘 `schema: "codist/impact@2"` 的影响面记录，并作为下游四点位的唯一强门；既有 `codist/impact@1` 记录仅保留只读兼容，不得用于新建。
- `impact@2` 记录必须包含 `cone{inputs[], sha256, status, first_order, second_order}`，其中 `cone.inputs[]` 必须在记录时刻钉死上一对与当前对的 PRD、ARCH 以及当前全部已注册图纸的最新版本，每项记录 `(kind, id, rev, hash)` 并按 `(kind, id, rev, hash)` 字典序排序后再计算 `cone.sha256`。
- 校验工具与四个影响面点位必须仅按记录内的 `cone.inputs[]` 重算哈希，并逐项核对每个钉住版本在账本中仍有对应注册事件；记录落盘之后施工修改源码或注册无关新图纸，不得改变已落盘记录的 `cone.sha256`。
- 新增的 REQ/AC 不得进入冲击锥，必须由正常的里程碑归属与出图流程处理；修改或删除的 REQ/AC 必须按旧快照认领并集新快照认领计算一阶认领集合（含 ARCH 组件 `req_refs` 与图纸 `scope`/`traces`），仅当两侧认领均为空、或任一输入快照缺失或不可解析时，才必须将 `cone.status` 置为 `degraded_unknown`。
- 二阶冲击集合必须沿已注册图纸的 `wiring`、`produces → consumes`、跨图 `ref`/`depends_on` 以及同组件模块与关联 ADR 求反向闭包；工作区 AST 反向导入只允许作为 `source_callers_hint[]` 写入参考，不得进入 `cone.sha256` 或隔离判定，不得扫全仓字符串字面量。
- `three_defenses.contract_break` 必须逐项覆盖 `second_order` 且所引证据路径必须存在；缺记录、`cone.sha256` 不符或二阶未逐项作答时，四个影响面点位必须拒绝并返回退出码 2。

## 上游切片等价与订阅集来源

- PRD、ARCH 与图纸的上游 pin 等价判定必须统一通过唯一领域入口 `slice_digest.verify_upstream_pin(kind, pinned_block, latest_block, subscription)` 完成，不得在各检查器中各自实现第二套比对逻辑。
- 消费方订阅集来源必须写死，不得用评审报告的 `coverage` 代替：图纸评审与图纸 pin 的订阅集为该图 `scope.req_refs` 与 `scope.ac_refs`；ARCH 评审与已注册 ARCH 的 PRD pin 的订阅集为 ARCH `components[].req_refs` 并集及其关联 AC；PRD 评审的订阅集为 PRD 全集；里程碑评审按整份计划与账本 `milestones.confirmed` 的 `(revision, plan_digest)` 严格相等判定，不得读取工作区计划文件。
- `prd` 切片摘要必须覆盖顶层 `schema`、订阅 REQ 规范体、正文命中的完整 `glossary` 词条与关联 AC 完整对象；修改 `out_of_scope` 或未被订阅 REQ 引用的术语只影响其自身条目，不得污染全量 REQ（同步修订 REQ-66）。
- `arch` 切片摘要必须覆盖顶层 `schema`、被消费模块映射行、所属组件定义（不含与订阅集无关的 `req_refs`）、完整 `layers` 依赖图、相关 `adrs[]`、`target_state` 相关行以及 `technology[]` 与 `build_buy[]`；`drawing` 自身评审绑定整图哈希，仅跨图 `ref`/`depends_on` 消费方按出口切片摘要判定。
- 上游 pin 只有在双端已注册快照齐备且消费切片逐项相等时才可免重钉、不判 stale（同步修订 REQ-129）；未知 `kind`、非结构化快照、残缺旧快照或非 `pin_only` 的空订阅集必须一律判定为不等价（fail-closed）；已注册 ARCH 的 PRD pin 切片等价给 warning，不等价必须拒绝，未注册候选 ARCH 仍必须钉最新已注册 PRD。

## 无自锁对齐流与 kind:align

- 四个影响面点位（`milestone_confirm`、`drawing_register`、`dispatch_request`、`milestone_close`）的纯判定必须收敛至 `impact_points` 并执行 fail-closed 局部隔离：影响面记录缺失、校验不通过或 `cone.status != "complete"` 时，必须冻结所有常规 `build`/`fix` 的图纸注册与派工请求；记录有效且为 `complete` 时，仅冻结与待对齐集合有交集的目标。
- 收敛动作必须始终放行，不得被影响面阻塞自锁，包括影响面记录、ARCH 注册、里程碑确认、`drawing amend --reason align` 与 `kind: "align"` 任务的派工及评审。
- 记录落盘之后新注册的图纸不得影响既有锥哈希，并必须按对象区分策略：全新 `drawing_id` 必须钉当前最新 `(prd, arch)` 且自身 `scope` 可认领被改 REQ，但其跨图 `depends_on`/`ref` 指向待对齐集合时必须拒绝；既有图纸的新版本若在 `scope`/`ac_refs` 新增或修改了被锥覆盖的 REQ/AC，必须走 `drawing amend --reason align` 并配 `impact@2`，不得借新版本豁免，仅新增锥外新 REQ/AC 可正常 amend。
- 任务类型闭集必须新增 `align`；每个 `kind: "align"` 任务必须在 `declarations.retires` 提供非空对象数组，且只允许四种可解析谓词：`absent_symbol{path,symbol}`、`absent_literal{path,literal}`（`literal` 长度不少于 3）、`absent_file{path}` 与 `additive_only`；声称 `additive_only` 但经 `slice_digest` 判定修改或删除了既有 REQ/AC 条款时，注册门必须拒绝。
- 注册阶段 `align` 任务对其认领的目标 AC 豁免“目标已可达”（不得要求 `--no-strict`）；收口阶段必须实跑目标 AC 通过且全部 `retires[]` 成立；全仓所有跨制品状态拒绝码必须经 AST 扫描三分类与可执行跃迁证明，确保零 `operator.override` 下均可触发并经真实 CLI 解除。

## 双锚债务到期与收口门禁

- 绑定 `arch_rev` 的三张 ARCH 侧例外表（`arch/layers-allowlist.json`、`arch/clock-allowlist.json` 与 `arch/ratchet.json` 行内可选 `due`）必须改用双锚到期格式 `M<N>[A-Z]?@YYYY-MM-DD`，由独立领域模块 `debt_due` 统一解析与判定，不得继续以架构版本号作为到期基准；新增条目写整数版本号必须拒绝。
- 双锚到期判定必须按注入的已收口里程碑集合与注入日期执行“任一成立即逾期”：所锚里程碑已收口或注入日期已过约定日期，即必须判定为逾期；存量整数 `due` 仅作只读兼容。
- 既有四张采用 `YYYY-MM-DD` 硬日期的债表（`REVIEW-DEBT.json`、`P2-DEBT.json`、`RUN-DEBT.json`、`PORTABILITY-EXEMPTIONS.json`）必须保持原有硬日期口径，不得改写其到期格式。
- 里程碑收口服务 `closure` 必须通过 IO 入口读取三张 ARCH 侧例外表并由 `debt_due` 判定，存在锚在本里程碑或已逾期的条目时必须拒绝收口；收口同时必须检查 `drawings/RUN-DEBT.json`，发现 `malformed` 或 `is_expired` 为真时必须拒绝收口。

## 旧图 amend 显式 legacy_schema 与在建模块 CLI 放行

- 顶层图纸注册门必须继续强制 `codist/drawing@7`（同步修订 REQ-126）；对已注册旧版图纸执行 `amend` 时，未改动的历史任务可显式声明 `"legacy_schema": "codist/drawing@<父版>"`，领域模块 `declarations` 剥离该字段后与调用方注入的父版本快照同名任务逐字节比对，完全一致则按父版本规则校验该任务，存在任何改动必须拒绝（`E_LEGACY_TASK_MODIFIED`）。
- `rev1` 新图不得出现 `legacy_schema` 字段，出现即必须拒绝；父版本快照必须由调用方注入给 `declarations`，领域模块不得自行读盘。
- `arch_model.check_completeness` 必须默认严格（`allow_planned_on_disk=False`）：`arch register` 必须显式传 `allow_planned_on_disk=False`，里程碑收口必须沿用严格模式，禁止未转正的 `planned` 模块落盘后直接注册或收口。
- 仅 `codist.arch check` CLI 允许传 `allow_planned_on_disk=True`，对已在 ARCH 中登记为 `planned` 且列入 `target_state` 的落盘源码文件报 `W_ARCH_PLANNED_MATERIALIZED` 警告并保持退出码 0；未登记或未列入 `target_state` 的源码文件在任何入口均必须拒绝。
