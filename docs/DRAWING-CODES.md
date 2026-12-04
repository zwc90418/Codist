# 图纸校验终态码表

本表投影 `src/codist/drawing_codes.py` 的 `terminal_rows()`，包括码、组、fix 与归属任务。
规模由闭集常量决定，本文件不写数字；`tests/test_drawing_codes_have_fix.py` 逐行比对。

`drawing` 闭集里的码由校验器以 `drawing_finding` 发出。9.x 收录其他入口终态码与历史收据说明。

## 8.1 结构

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_BLOCK_MISSING` | 8.1 结构 | 在正文后加恰好一个 ```codist-drawing 围栏，围栏内放 JSON 对象 | DRW-0001（存量） |
| `E_BLOCK_DUPLICATE` | 8.1 结构 | 删掉多余围栏，只保留一个 codist-drawing 块 | DRW-0001（存量） |
| `E_BLOCK_NOT_JSON` | 8.1 结构 | 按 JSON 语法修正：去掉注释与尾逗号，检查引号与括号配对 | DRW-0001（存量） |
| `E_DOC_BOM` | 8.1 结构 | 以 UTF-8 无 BOM 重新保存文件 | DRW-0001（存量） |
| `E_SCHEMA_UNKNOWN` | 8.1 结构 | 把 schema 改成 "codist/drawing@1" | DRW-0001（存量） |
| `E_FIELD_MISSING` | 8.1 结构 | 按 path 指向的位置补上该必填字段 | DRW-0001（存量） |
| `E_FIELD_UNKNOWN` | 8.1 结构 | 删掉未定义字段，或改成正确字段名（常见：deps → depends_on） | DRW-0001（存量） |
| `E_TYPE_MISMATCH` | 8.1 结构 | 按 message 把该字段改成声明的类型（字符串 / 整数 / 数组 / 对象） | DRW-0001（存量） |
| `E_FIELD_OUT_OF_RANGE` | 8.1 结构 | 按 message 改正长度、条数或取值范围；删除多余项或补足最小条数 | DRW-0001（存量） |
| `E_SCOPE_EMPTY` | 8.1 结构 | 补 scope{req_refs:[...],ac_refs:[...]}，两侧都非空、不重复，列出本图负责的条目 | DRW-0001（存量） |

## 8.2 标识

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_ID_FORMAT` | 8.2 标识 | 改成 DRW-0001 / T01 / EP-01 / W-01 / ADR-001 / M1 形状 | DRW-0001（存量） |
| `E_ID_DUPLICATE` | 8.2 标识 | 给重复的 id 重新编号，并同步 depends_on、wiring、created_by 等引用 | DRW-0001（存量） |
| `E_REVISION_NOT_MONOTONIC` | 8.2 标识 | 把 revision 改成 drawings/REGISTRY.json 里最大 revision + 1 | DRW-0001（存量） |
| `E_REVISION_REWRITTEN` | 8.2 标识 | 同 revision 的机器块已存在且哈希不同：恢复旧内容，或升 revision 后重签 | DRW-0001（存量） |

## 8.3 图

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_DEPENDS_UNKNOWN` | 8.3 图 | 把 depends_on 改成已存在的 task_id，或补上被依赖的那个任务 | DRW-0001（存量） |
| `E_DEPENDS_CYCLE` | 8.3 图 | 删一条依赖边打破环，并在 order_reason 写明为什么是这个顺序 | DRW-0001（存量） |
| `E_ENTRY_UNREACHABLE` | 8.3 图 | 让它依赖某个已连接任务，或删掉它；entry 必须是唯一无依赖任务 | DRW-0001（存量） |
| `E_INTEGRATION_MULTIPLE` | 8.3 图 | 只保留一个 kind:"integration"，其余改成 kind:"build" | DRW-0001（存量） |
| `E_INTEGRATION_NOT_LAST` | 8.3 图 | 在集成任务的 depends_on 补齐所有其他 task_id，并在 steps 加入每个入口的 e2e 命令 | DRW-0001（存量） |
| `E_PRD_HASH_MISMATCH` | 8.3 图 | 重跑 codist prd register / check，把 registry、账本与产物里的 prd_hash 复制进 prd.hash | DRW-0001（存量） |

## 8.4 追溯

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_TRACE_EMPTY` | 8.4 追溯 | 补 traces{prd:{id,rev,hash},req_refs:[...],ac_refs:[...]}，至少 1 个 req + 1 个 ac | DRW-0001（存量） |
| `E_TRACE_UNKNOWN` | 8.4 追溯 | 把引用改成 PRD 里存在的 REQ-xx / AC-xx，或先在 PRD 里补该条 | DRW-0001（存量） |
| `E_TRACE_OUT_OF_SCOPE` | 8.4 追溯 | 把该条加进 scope 对应数组，或留给负责它的里程碑图纸 | DRW-0001（存量） |
| `E_TRACE_REQ_UNCOVERED` | 8.4 追溯 | 加一个任务，或把该 REQ 挂到已有任务的 traces.req_refs 上 | DRW-0001（存量） |
| `E_TRACE_AC_UNCOVERED` | 8.4 追溯 | 加一个任务，或把该 AC 挂到已有任务的 traces.ac_refs 上 | DRW-0001（存量） |

## 8.5 架构

`E_ARCH_CLOCK_STRUCTURE` 的修复方式是恢复 `src/codist/clock.py` 的核准字节、精确文件名和普通文件身份，并移走同名遮蔽条目。修改时钟源码时必须在同一代码变更中更新 `CLOCK_SEAL` 并走评审。封印只覆盖核准源码和同目录遮蔽检查，运行期 monkeypatch、`exec` 及 import 劫持在门禁范围之外。

`@6` 起新注册必须把 `architecture.arch{arch_id,revision,hash}` 钉到一份**已注册**的 ARCH（REQ-82 / AC-101）。门是 fail-closed：`arch.registered` 事件按 `(arch_id,revision)` 查不到 → `E_ARCH_PIN_UNKNOWN`；`pin.hash`、事件 `arch_hash`、`arch/<id>.md` 正文块按 `arch_register` 同口径重算的 hash 三方任何一处不符（含正文被改而事件没变）→ `E_ARCH_PIN_HASH`；`E_ARCH_STALE` **不是版本号驱动**（M4.2 起）：pin 的内容 hash ≠ 最新已注册内容 hash、且本图在**生效点之后**注册/升版、且影响面**要求本图调整**（`none` 不触发 / `minor` 只对受影响集合 / `major` 未完工图，已完工图豁免、重开后恢复）三条同时成立才报；回滚到同一内容时 hash 相等，旧 pin 不报 stale。图纸 `modules[].id` 不在 ARCH 的模块集合 → `E_ARCH_MODULE_UNKNOWN`；`layers[].id` 或 `modules[].layer` 不在 **ARCH 自己声明的层集合**（`@3` 的对象数组；`@2` 只有 id，按历史六层只读兼容）→ `E_ARCH_LAYER_UNKNOWN`。`@1`–`@5` 没有 pin，按声明版本只读兼容；`@5` 出现 `arch` 仍按 `E_FIELD_UNKNOWN` 拒。`audit` 对 `@5` 及更早按 `@5` 体检（不跑 pin），对 `@6` 按 `@6` 体检（跑 pin）；`prd_revision scan` 只读报告“pin 的 ARCH 已过期”（`E_ARCH_STALE`）。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_ARCH_DECL_MISSING` | 8.5 架构 | 在 declarations 补上 message 点名的键，并按 §5 的表写全形状 | DRW-0001（存量） |
| `E_ARCH_DECL_NA_NO_REASON` | 8.5 架构 | 补 reason：为什么该声明不适用；不接受 {"status":"na"} 空理由 | DRW-0001（存量） |
| `E_ARCH_REF_UNKNOWN` | 8.5 架构 | 先在 layers / modules 里声明该 id，或把引用改成已存在的 id | DRW-0001（存量） |
| `E_LAYER_VIOLATION` | 8.5 架构 | 改调用方向，或改 layers 的 may_depend_on 并写 ADR 说明 | DRW-0001（存量） |
| `E_CEILING_INVALID` | 8.5 架构 | 填正整数：{"file_lines":400,"type_members":15,"method_lines":60} | DRW-0001（存量） |
| `E_ORPHAN_AUTHORITY` | 8.5 架构 | 加一条 wiring 把调用方接到该 authority，或删掉这项能力 | DRW-0001（存量） |
| `E_AUTHORITY_DUPLICATE` | 8.5 架构 | 只留一个任务声明该 authority，另一个改成消费方并删掉重复项 | DRW-0001（存量） |
| `E_AUTHORITY_EMPTY` | 8.5 架构 | 补 declarations.authority_of:["模块id#符号"]，写清本任务交付的能力 | DRW-0001（存量） |
| `E_ARCH_PIN_UNKNOWN` | 8.5 架构 | 先 arch register 一份 ARCH，再把 architecture.arch 的 arch_id/revision 改成账本里已有的 arch.registered 事件；缺 pin 或指向未注册版本一律不注册 | A5 |
| `E_ARCH_PIN_HASH` | 8.5 架构 | pin.hash、arch.registered 事件的 arch_hash、arch/<id>.md 重算值必须三方一致；ARCH 正文改过就重新 arch register，图纸跟着重钉 | A5 |
| `E_ARCH_STALE` | 8.5 架构 | 上游 ARCH 已升版则图纸升 revision 并把 architecture.arch.revision/hash 重钉到最新已注册 revision；若同版（pin 与最新同 revision）切片对不上则核对 architecture.adr 编号（两位/三位等价）与 modules/req_refs 订阅，同版不要升 revision | A5 |
| `E_ARCH_MODULE_UNKNOWN` | 8.5 架构 | 把 architecture.modules[].id 改成 ARCH 里存在的模块 id，或先在 ARCH 里登记该模块 | A5 |
| `E_ARCH_LAYER_UNKNOWN` | 8.5 架构 | 把 layers[].id / modules[].layer 改成 ARCH 六层闭集 domain/service/io/cli/adapter/agent 里的层 | A5 |
| `E_ARCH_MODE` | 8.5 架构 | 声明 standard 或 minimal | C4 |
| `E_ARCH_BLOCK_JSON` | 8.5 架构 | 将 ARCH 文件保存为 UTF-8，修正机器块为合法 JSON 对象 | C4 |
| `E_ARCH_MINIMAL_LIMIT` | 8.5 架构 | minimal 最多三个组件、单部署、无并发；否则选 standard | C4 |
| `E_ARCH_MINIMAL_WAIVER` | 8.5 架构 | 填写 minimal 豁免与非空理由 | C4 |
| `E_ARCH_BOUNDARY_MISSING` | 8.5 架构 | 为组件补一条边界反例 | C4 |
| `E_ARCH_CLOCK_READ` | 8.5 架构 | 修复缺失源码；改用注入时钟或登记有效的限期例外 | C4 |
| `E_ARCH_CLOCK_STRUCTURE` | 8.5 架构 | 恢复 clock.py 的核准字节和精确文件名，移除同名遮蔽条目。有意改动须同步更新 CLOCK_SEAL 并走评审 | C8-A |
| `E_ARCH_COMPONENT_UNKNOWN` | 8.5 架构 | 引用已声明的组件 ID | C4 |
| `E_ARCH_DRIVER` | 8.5 架构 | 声明至少一条驱动，按契约填写场景、优先级和预算 | C4 |
| `E_ARCH_EVIDENCE_KIND` | 8.5 架构 | 为真实证据声明合法类型 | C4 |
| `E_ARCH_EVIDENCE_MISSING` | 8.5 架构 | 声明至少一条带证据的现状断言 | C4 |
| `E_ARCH_EVIDENCE_UNKNOWN` | 8.5 架构 | 引用仓库内实际存在的证据 | C4 |
| `E_ARCH_GAP_INCOMPLETE` | 8.5 架构 | 写全差距的现状、目标、owner 与期限 | C4 |
| `E_ARCH_GAP_MISSING` | 8.5 架构 | 声明现状与目标之间的差距 | C4 |
| `E_ARCH_LAYER_IMPORT` | 8.5 架构 | 移除未获基线豁免的越层导入，改用已允许的依赖方向 | C4 |
| `E_ARCH_LAYER_IMPORT_INPUT` | 8.5 架构 | 修复不可扫描的 Python 源码或越层允许清单格式 | C4 |
| `E_ARCH_LAYER_IMPORT_OVERDUE` | 8.5 架构 | 移除到期例外对应的越层导入 | C4 |
| `E_ARCH_MIGRATION_ORDER` | 8.5 架构 | 按原切片顺序和期限排列迁移步骤 | C4 |
| `E_ARCH_MIGRATION_STEP` | 8.5 架构 | 写全迁移切片及连续步骤 | C4 |
| `E_ARCH_MODULE` | 8.5 架构 | 补齐模块声明 | C4 |
| `E_ARCH_MODULE_DUPLICATE` | 8.5 架构 | 每个源码模块只映射一次 | C4 |
| `E_ARCH_MODULE_GHOST` | 8.5 架构 | 将 planned 模块列入目标态 | C4 |
| `E_ARCH_MODULE_MISSING_FILE` | 8.5 架构 | 提供源码或将模块声明为 planned 并列入目标态 | C4 |
| `E_ARCH_MODULE_STATUS` | 8.5 架构 | 声明 existing 或 planned | C4 |
| `E_ARCH_MODULE_UNMAPPED` | 8.5 架构 | 为漏项补 existing 映射 | C4 |
| `E_ARCH_PLAN_ONLY_CLAIM` | 8.5 架构 | 以实现或物化产物证明现状，不引用计划代替 | C4 |
| `E_ARCH_PRD_HASH` | 8.5 架构 | 钉到账本登记的 PRD 内容 hash | C4 |
| `E_ARCH_PRIORITY` | 8.5 架构 | 为架构驱动填写正整数优先级 | C4 |
| `E_ARCH_RATCHET` | 8.5 架构 | 修复规模基线、源码或不完整的审批 | C4 |
| `E_ARCH_RATCHET_GROWTH` | 8.5 架构 | 退回基线或提供足额授权 | C4 |
| `E_ARCH_RATCHET_NEW` | 8.5 架构 | 移除新增违规或将新文件降到行数上限以内 | C4 |
| `E_ARCH_TARGET_MISSING` | 8.5 架构 | 声明目标态及有效的模块和需求引用 | C4 |
| `E_ARCH_TYPE` | 8.5 架构 | 按 ARCH 契约修正字段类型 | C4 |
| `W_ARCH_BUDGET_UNCALIBRATED` | 8.5 架构 | 实测预算后记录校准结果 | C4 |
| `W_ARCH_LAYER_IMPORT_STALE` | 8.5 架构 | 从越层允许清单删除源码中已不存在的导入边 | C4 |
| `W_ARCH_RATCHET_APPROVED` | 8.5 架构 | 复核审批依据与行数上限 | C4 |
| `W_ARCH_SCOPE_UNRESOLVED` | 8.5 架构 | 在钉住的 PRD 中确认层与模块契约对应的需求 | C4 |
| `E_ARCH_MODULE_UNREADABLE` | 8.5 架构 | 指向包含可读 src/codist Python 模块的工作区；不能用空目录核验模块映射 | C4 |

## 8.6 接线

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_WIRING_DANGLING` | 8.6 接线 | 改成已声明的 entrypoint:EP-xx 或 模块id#符号 | DRW-0001（存量） |
| `E_WIRING_NO_E2E` | 8.6 接线 | 补 e2e{cmd,expect_exit}：真跑入口命令，不是单测 | DRW-0001（存量） |
| `E_WIRING_NO_NEGATIVE` | 8.6 接线 | 补 negative{cmd,expect_exit}：畸形输入必须被拒绝 | DRW-0001（存量） |
| `E_ENTRYPOINT_NO_E2E` | 8.6 接线 | 补 e2e{cmd,expect_exit}，cmd 与 invoke 一致 | DRW-0001（存量） |

## 8.7 步骤

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_STEP_NON_CONTIGUOUS` | 8.7 步骤 | 把 steps[].n 从 1 重排到 N，不留空号、不重复 | DRW-0001（存量） |
| `E_STEP_NO_RUN` | 8.7 步骤 | 补 run{id,cmd,expect_exit}；cmd 用 {python} -m ... | DRW-0001（存量） |
| `E_DONE_WHEN_NO_FAIL` | 8.7 步骤 | 在 done_when.fail 写至少一条“看着绿但不算过”的反例断言 | DRW-0001（存量） |
| `E_CMD_NOT_PORTABLE` | 8.7 步骤 | 改成 {python} -m ... + 仓库相对 POSIX 路径，去掉盘符、绝对路径与 ~ | DRW-0001（存量） |
| `E_RED_EXPECT_ZERO` | 8.7 步骤 | 把该步 run.expect_exit 改成 1（red 的收据是失败），或去掉 intent:red 改成绿灯步骤 | DRW-0001（存量） |
| `E_RED_NO_EXPECT` | 8.7 步骤 | 补 expect:"失败且原因匹配：<具体原因>"，说明红在哪、为什么不是测试自身写错 | DRW-0001（存量） |

## 8.8 其他

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_EVIDENCE_UNKNOWN` | 8.8 其他 | 把 done_when.evidence / produces.step 改成某个 step 的 run.id，或补上对应 run | DRW-0001（存量） |
| `E_FORBIDDEN_INVALID` | 8.8 其他 | 改成仓库相对 POSIX glob，如 ".git/**"，不要绝对路径或 .. | DRW-0001（存量） |

## 8.9 确认

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_CONFIRMATION_MISSING` | 8.9 确认 | 补 confirmation{"by":"operator","at":"<UTC>","drawing_hash":"<当前重算值>"} | DRW-0001（存量） |
| `E_CONFIRMATION_STALE` | 8.9 确认 | 机器块改过了：把 confirmation.drawing_hash 更新为重算值并重新确认 | DRW-0001（存量） |
| `E_CONFIRMATION_BY_INVALID` | 8.9 确认 | 改成 by:"operator"，或给 supervisor 补覆盖本图的 capability_ref | DRW-0001（存量） |

## 8.10 声明与版本

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_SCHEMA_UNSUPPORTED` | 8.10 声明与版本 | 把 schema 改成已登记版本：@1–@6 只读兼容，新图首次注册必须 @7；未知版本不猜 | T01 |
| `E_DECL_UNKNOWN` | 8.10 声明与版本 | 删掉未登记的声明键，或按三件套（REQ/AC + 可复跑收据 + schema 版本升位）先登记它 | T01 |
| `E_DECL_NOT_REGISTERED` | 8.10 声明与版本 | 补齐三件套：一条 REQ/AC、一条可复跑收据、一次 schema 版本升位 | T01 |
| `E_REGISTRY_MISMATCH` | 8.10 声明与版本 | 以账本为准：删掉或重建 drawings/REGISTRY.json 的冲突条目，必要时恢复账本事件对应的内容 | T01 |
| `E_CHECK_MISSING` | 8.10 声明与版本 | 首次注册必须 codist/drawing@7 且六项检查模块齐全；已注册的 @6 及以下只读兼容，不用于新注册；补齐 message 点名的模块或版本后重跑 | T01 |

## 8.11 属主

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_OWNER_UNKNOWN` | 8.11 属主 | 给该路径派生属主：模块 path_prefix、模块测试、OWNERS 表或 created 声明 | T02 |
| `E_OWNER_DUPLICATE` | 8.11 属主 | 只保留一个属主：删掉重复的模块声明或 OWNERS 条目，或按 DEC-01 移交表让出 | T02 |

## 8.12 裁决

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_DECISION_INCOMPLETE` | 8.12 裁决 | 补全五段 gap / options / decision / owner / revisit；缺哪段补哪段 | T03 |
| `E_DECISION_MISSING` | 8.12 裁决 | 给每个未被声明覆盖的缺口补一条 DEC-nn 记录，并让 decision_refs 指到它 | T03 |
| `E_DECISION_REOPENED` | 8.12 裁决 | 不要重开已裁决的缺口：引用原 DEC-nn，或新开一个 id 并写明推翻条件 | T03 |

## 8.13 八问

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_CHECKLIST_MISSING` | 8.13 八问 | 按八问补答案：属主、错误码、顺序、幂等、锁、配置、确定性、证据 | T04 |
| `E_CHECKLIST_DANGLING` | 8.13 八问 | 把答案指到真实存在的 REQ/AC 或 DEC-nn；指不到就先补那条 | T04 |
| `E_FIELD_NO_REQUIREMENT` | 8.13 八问 | 给该必填字段补一条 REQ 认领，或删掉该字段 | T04 |
| `E_PREREQUISITE_UNKNOWN` | 8.13 八问 | prerequisite 只能是 prd_registered / task_accepted / milestone_confirmed / package_installed | T04 |

## 8.14 里程碑

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_MILESTONE_UNKNOWN` | 8.14 里程碑 | 把 milestone 改成 docs/plan.milestones.json 里已确认的 id | T05 |
| `E_MILESTONE_NOT_READY` | 8.14 里程碑 | 先收口前置里程碑，或按 DEC-10 的引导期例外登记收口器图 | T05 |

## 8.15 关系与干跑

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_STEP_USES_LATER_ENTRYPOINT` | 8.15 关系与干跑 | 把该步骤移到创建该入口的任务之后，或在 depends_on 补上创建者。签名按模块 + 子命令 + 旗标逐字比较；同一子命令不同旗标不是同一条边。 | T07 |
| `E_ENTRY_CREATED_TWICE` | 8.15 关系与干跑 | 一个入口只能有一个 created_by；把另一个改成消费方 | T07 |
| `E_MODULE_UNREACHABLE` | 8.15 关系与干跑 | 给该模块加一条 wiring，或删掉这个没有入口的模块 | T07 |
| `E_DRY_RUN_MISSING` | 8.15 关系与干跑 | 先写 dispatch/<图纸>/dry-run.md 再首次注册 | T07 |
| `E_DRY_RUN_OPEN` | 8.15 关系与干跑 | 把 dry-run.md 里每条缺口标成已处置（有落点或 DEC） | T07 |
| `E_BASELINE_MUST_NOT` | 8.15 关系与干跑 | baseline 任务的 must_not 必须写「不得改实现」 | T07 |

### 包初始化不是模块（`E_MODULE_UNREACHABLE` / `E_WIRING_UNREACHABLE`）

`architecture.modules[].id` 不是“目录里有这个文件”的清单，而是**必须被 wiring 的
`module#attr` 端点触达**的模块：`E_MODULE_UNREACHABLE` 看有没有任何一条 wiring 的
`from`/`to` 写成 `该 id#...`；`E_WIRING_UNREACHABLE` 再从每个入口做 BFS，要求每个
声明模块至少有一个节点（`id#...` 或裸 `id`）被某个入口走到。两条合起来只说明一件事：
先有可接线的符号，才配一条模块声明（`drawing_relations` 对同 `path_prefix` 的旧图有
兼容分支；新图不要依赖它）。

`__init__` 是包的初始化文件，正常没有可接线的 `module#attr` 端点。RUN9 的
`id="__init__"`（`path_prefix` 指向 `src/codist/__init__.py`）没有任何 wiring，
于是同时丢了 `E_MODULE_UNREACHABLE` 与 `E_WIRING_UNREACHABLE`。判定代码没有
“`__init__` 特殊禁令”：给它编一条 `__init__#...`（或裸 `__init__`）边可能让
finding 消失（同 `path_prefix` 的旧图兼容分支也可能兜住），但那只是把 finding
藏起来，不是包初始化真的有了可接线能力。

- 包的实际能力按**文件级模块 id** 声明：`ledger`（`src/codist/ledger.py`）、
  `review_checks`（`src/codist/review_checks.py`）……每个 id 都要能接上
  `ledger#main` / `review_checks#bind_inputs` 这样的端点。
- 包初始化只在 `modules[].path_prefix` 里体现：如果确实要登记包目录，用包目录
  （形如 `src/<pkg>`）作为承载模块的 `path_prefix`，不要让 `__init__.py` 单独占一条
  `id=__init__`。
- 找不到 wiring 端点的模块，删掉这条模块声明；不要为了让 check 变绿补一条假边。

## 8.16 严判与自证

`@3` 起生效（REQ-62 / REQ-69 / REQ-71）：交付物必须回指 REQ，认领的 command 型 AC 必须被本任务步骤实际执行；图纸声明必须与事实一致；显式声明的产物必须有人生产、有人消费、顺序成立。`@4` 起 `architecture.entrypoints[]` 可以用 `ref` 引用别的已注册图纸里已登记的入口：被引用入口必须真实、可读、未被改写，本图与被引用图之间必须有依赖边，引用链不得回到本图。`@5` 起创建形式的入口用 `resolution_by` **有序字符串数组**声明多跳解析链（REQ-90 / AC-109）：第 i 项必须是入口可达链上第 i 个外部属主（首次触达、去重、去掉 `created_by`），最多 8 跳，顺序不符/漏跳/多跳/重复/未知任务/成环都拒；`@1–@4` 仍是单字符串，只读兼容。

**`@5` 的引用理由（`ref.reason`，operator 2026-11-04T19:18 的 A 授权）**。写明非空 `ref.reason` 且能证明目标属于**更早或同里程碑**时，可以引用已注册入口并省略 handover 边。直接目标与引用链最终入口都必须与本图同里程碑，或属于本图的前置闭包。闭包取自 `docs/plan.milestones.json` 的 `after` 关系，计划其他位置的并行分支不影响这项证明。划分表读不到、格式非法、前置未声明或成环、任一 `milestone` 缺失或不在表中、目标与本图并行或目标更晚，都会因顺序不可证触发 `E_ENTRY_REF_NO_DEPENDENCY`。缺 reason 或 reason 为空分别触发 `E_ENTRY_REF_NO_DEPENDENCY` 或 `E_ENTRY_REF_CONFLICT`。以下两种引用形态各有自己的 `resolution_by` 规则。

- **有 wiring 的引用**（本图有模块承载该入口的落地符号）：`resolution_by` 仍按 `E_ENTRY_REF_CONFLICT` / `E_ENTRY_REF_RESOLUTION` / `E_RESOLUTION_ORDER` 的老口径判，不放宽；
- **纯消费的引用**（本图没有该入口的 wiring）：`resolution_by` **可省略**（解析归属只在有本地承载符号时才有意义），由 `ref.reason` 承担说明义务；但“允许省略”不等于“填了免检”——填了仍按原口径判类型、未知任务、重复与凑数。

其余校验一律保持：目标图/版本必须已注册、入口必须存在、创建者从原图读、整链逐跳复核（hash/schema/声明序）、环与链长上限拒绝。`@4` 出现 `ref.reason` 仍按未定义字段拒（`E_FIELD_UNKNOWN`），旧语义不扩。

**消费既有命令不等于创建入口（`E_ENTRY_RELABELED`）**：某个创建形式的入口与**另一张已注册图**里的入口**同属一个 CLI 家族**（同一个显式 `{python} -m <module>` 的模块根；参数/子命令可以不同，剥掉 `[...]` 可选段），而本图既没有声明或接收该 CLI 模块（`architecture.modules[].path_prefix` 映射到该模块或其子模块，或本图 `handover` 里有一条 `{module,to_drawing=本图}`，其 `module` 经 `path_prefix` 映射后与入口模块是**同一个完整模块名**）、这条入口也没有本图 wiring 时，唯一的作用就是让既有步骤命令通过 `E_STEP_CMD_UNRESOLVED`——这必须写成 `ref`（`created_by` 从原图读），写成 `created_by` 就是给既有入口换属主。判据是“同 CLI 家族”（A6a，operator 2026-11-04 选“扩”）：逐字同签名（同模块 + 同参数）是家族的特例；同一 CLI 的**不同**子命令/旗标（`--write` 与 `--check`、`--stdout`、`--help`）同属家族，不再留给评审兜底。家族只在**显式 `{python} -m <module>`** 上成立：裸可执行命令（`rm -rf x`）的首 token 不是本仓 CLI 模块、`unittest` 是运行器白名单、模块根不同（如 `codist.plan` 与 `codist.plan_model`）的入口，都不进家族索引。反过来，同一张图内的不同子命令、模块根不同的入口、以及本图已声明模块 / 已接收 `handover`（`to_drawing=本图`）/ 有 wiring 的入口都不算“重贴标签”。豁免只认形状完整且能精确对上的证据：`ref` 不是字典或缺 `drawing_id/revision/entrypoint`、`handover` 缺/错 `to_drawing` 或 `module` 未声明/映射不出完整模块名（basename 相同不算）、wiring 的 `from` 不是 `entrypoint:<本入口 id>` 时都不豁免本码（形状问题由各自的 `E_ENTRY_REF_*` / 结构码另报）。`@5`/`@6` 都判，`check` 与 `audit` 共用 `run_checks`（对照表由 `drawing.load_registered_entrypoints` 提供，只收已注册且可信的图）。`tests/test_entry_relabel.py` 锁住正例（ref、本图声明模块、handover 接收、wiring、不同模块、同图不同子命令）与反例（同签名或同模块不同子命令 + `created_by` 被拒；裸命令、`unittest`、`codist.plan`/`codist.plan_model` 不同族；malformed `ref`/handover/wiring 不豁免），以及 `--help`/`--stdout` 形态的边界。

**`e2e` 的两条出路（M6 N2）**：`e2e.cmd` 与 `invoke` 同签名 → 直接放行；入口是真实 CLI 时，只认**一种 covers 形状**：`e2e.target` 是 `tests.x[.Case[.method]]`（只允许字母、数字、下划线、点；不许空白/引号/方括号/`::`/`-` 开头），`e2e.cmd.strip()` **逐字节等于** `{python} -m unittest <target>`，且 `e2e.covers` 等于 invoke 模块或以“模块.”开头；三条都成立才放行并给一条 `W_E2E_COVERS_DECLARED`（warning，不 block）。**不做任何命令解析**：pytest、`-v`、`--help`、`-V`、`--`、引号、方括号、`@文件`、第二个 token 都因与规范命令不相等而报 `E_E2E_MISMATCH`；covers 出口不承诺支持 pytest，想用 pytest 的图纸写同签名 e2e 或改 unittest 入口。旧图不带 covers 时行为不变（同签名过、不同签名拒）。`covers` 只声明这条测试证明哪个模块，不证明测试内容真的覆盖它——这句由 warning 留给人看。**这条门禁只校验受支持的显式命令形状**：收口必须核对实际执行记录，确认目标用例真的执行，不能只凭退出码 0、收集数量或“全跳过”结果验收；模块覆盖关系仍需评审确认。

`W_` 开头的是 warning 码（只提醒，不单独改变拒绝/放行口径），单独列在下面的 warning 表。

“已声明模块”的解析口径（`E_STEP_CMD_UNRESOLVED`）：`architecture.modules[].path_prefix` 既可以是包目录（`src/codist/demo` → `codist.demo`），也可以是单文件（`src/codist/plan.py` → `codist.plan`）；两种都按点号模块名参与判定。判定实现只做“`src` 前缀剥离 + 目录拼接 + `.py` 后缀剥离”，不做 `path_prefix` 的最长前缀归属判定（写权仍由 `ownership` 单独判）。`tests/test_drawing_selfproof.py::ModuleResolutionTest` 锁住文件/目录前缀都解析、未声明模块仍拒。

### discover 证据口径（`E_AC_NOT_EXECUTED` 的唯一放宽方向）

整仓 `unittest discover` 覆盖它 `-s/-t/-p` 范围内能发现的用例：当一条 AC 的 `verify.cmd` 是**恰好一个**、来源文件能被解析出来且确实落在该范围内的 unittest 目标时，认领它的任务里有一个 `{python} -m unittest discover ...` 步骤就算执行过它（P0 口径，`tests/test_deliverable_trace.py::DiscoverCoverageTest` 锁住）。

判据（三条都是“读层给事实、纯函数判”）：

| 条件 | 算执行 | 不算 |
|---|---|---|
| `discover` 是 `-m unittest` 后第一个位置参数 | 是 | `-v discover` 里的 discover 是测试名，不是子命令 |
| 步骤只带 `-s/--start-directory`、`-t/--top-level-directory`、`-p/--pattern`，且 **`-t` 是 `.`（仓库根）** | 是 | 带 `-k`、`-f/--failfast` 或未知选项；`-t` 不是 `.`（模块导入名会变，与 AC 的模块身份对不上） |
| `-s` 是**真实存在的包链**（从仓库根到 `-s` 每层都是包） | 是 | `-s` 不是包、是文件、是绝对路径 → 不认 |
| 目标是**纯点号模块名**（没有类/方法属性段、不是 `.py` 路径、没有 `./` 前缀） | 是 | 属性级目标、路径目标、`./`/绝对路径目标、包名目标 → 不认 |
| 来源文件由读取层按**导入边界**解出：逐段按**真实目录项的大小写**匹配，包优先于同名模块，非包目录不可穿 | 是 | 解不出来（大小写不符、文件不存在、导入失败）→ 不认 |
| 来源文件**严格**落在 `-s` 之内、basename 按**大小写敏感**匹配 `-p`（默认 `test*.py`；`-p` 的 `[]`/`?` 是 glob，原样保留） | 是 | 范围外、或不匹配 pattern |
| 整条链（模块 + 途经的每个 `__init__.py`）都不含 `load_tests` 字样 | 是 | 有 `load_tests`（函数/赋值/别名，或读不出来）→ 不认 |
| AC 的目标恰好一个、且不带会改变收集范围的选项（`-k`、`-f` 等） | 是 | 多目标；`-v/-q` 这类只影响输出的旗标不进签名 |
| 目标自己也是 discover | 只有 `-s/-t/-p` 完全相同的步骤才算 | 范围不同（含只差 `-t`） |
| 单模块步骤 `{python} -m unittest tests.test_x` | 不覆盖“整仓 discover”这条目标 | —— |

反例（都被 `DiscoverCoverageTest` 锁住）：`-s tests/unit` 不覆盖 `tests.test_arch_schema`；`-p test_arch*.py` 不覆盖 `tests.test_layers`；`-p '[!t]*.py'` 不覆盖 `tests.test_arch_schema`（字符类不是“可选段”）；`tests.test_arch_schema.NeverDefined`（属性段）、`tests.TEST_ARCH_SCHEMA`（大小写）、`./tests.test_arch_schema`（前缀）、`tests/test_arch_schema.py`（路径）、`tests`（包）、`-t tests`（顶层不是 `.`）、`-s tests/fixtures`（不是包）、`-f`、带 `load_tests` 的模块/包，全都不算。**全绿只证明“已收集的测试通过”，不证明“指定的 AC 被收集”**；拿不到可证事实时由显式步骤执行该 AC。

**已知的保守误拒**（宁可不认）：路径形式目标、类/方法级目标、包目标、namespace 包、`-t` 不是 `.` 的步骤、Windows 上大小写不匹配的 `-p`（本仓库用 `fnmatchcase`，比 unittest 的 `fnmatch` 严）。这些都要求写显式步骤，不会把没跑的测试算成跑过。

### block 码

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_DELIVERABLE_NO_REQ` | 8.16 严判与自证 | 给交付物补 req_refs:["REQ-xx"]，或登记 infrastructure{owner,reason}；任务的 traces.req_refs 每条都要有交付物认领 | DRW-0005 |
| `E_AC_NOT_EXECUTED` | 8.16 严判与自证 | 把 AC 的 verify.cmd 原样放进认领它的任务的某一 step.run.cmd；或把该 AC 从 traces.ac_refs 摘掉 | DRW-0005 |
| `E_ENTRY_CREATOR_UNKNOWN` | 8.16 严判与自证 | 把 created_by 改成本图存在的 task_id，或补上创建该入口的任务 | DRW-0005 |
| `E_ENTRY_CREATOR_NOT_AUTHORITY` | 8.16 严判与自证 | 把 created_by 改成 wiring.to 的 authority 属主，或在入口上声明 resolution_by 写清解析归属 | DRW-0005 |
| `E_ENTRY_CROSS_AUTHORITY` | 8.16 严判与自证 | 把该入口的调用链收回到 created_by 的符号内，或在入口上声明 resolution_by 记录双属主 | DRW-0005 |
| `E_RESOLUTION_ORDER` | 8.16 严判与自证 | resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等：按期望顺序重写数组，漏的补上、多的删掉、换序的改回来 | DRW-0005 |
| `E_RESOLUTION_CHAIN` | 8.16 严判与自证 | resolution_by 只能是本图真实 task_id、不重复、不含 created_by、不超过 8 跳，且入口可达链不得成环；先断开回边再声明 | DRW-0005 |
| `E_STEP_CMD_UNRESOLVED` | 8.16 严判与自证 | 把步骤命令改成某入口的 invoke、已声明模块 path_prefix 下的模块，或 unittest 运行器；新增命令先登记入口或模块 | DRW-0005 |
| `E_WIRING_UNWALKED` | 8.16 严判与自证 | 在创建者或其下游任务的步骤里跑该入口的 invoke，或删掉这条没人走的 wiring | DRW-0005 |
| `E_E2E_MISMATCH` | 8.16 严判与自证 | 把 e2e.cmd 改成与 invoke 同一个命令（可带 [-flag] 可选段）；或写 e2e.target=tests.x[.Case[.method]]、e2e.cmd 逐字节等于 {python} -m unittest <target>、e2e.covers=<invoke 指向的模块>；否则 e2e 证明不了入口本身 | DRW-0005 |
| `E_ENTRY_REF_SELF` | 8.16 严判与自证 | 把 ref.drawing_id 改成别的已注册图纸；本图不能引用自己的入口 | DRW-0005 |
| `E_ENTRY_REF_UNKNOWN_DRAWING` | 8.16 严判与自证 | 把 ref.drawing_id 改成 drawings/REGISTRY.json 里已注册的图，或先把被引用图注册 | DRW-0005 |
| `E_ENTRY_REF_UNKNOWN_REVISION` | 8.16 严判与自证 | 把 ref.revision 改成该图已登记且产物可读的 revision；产物缺失先重跑被引用图的 check | DRW-0005 |
| `E_ENTRY_REF_UNKNOWN_ENTRY` | 8.16 严判与自证 | 把 ref.entrypoint 改成该 revision 图里真实存在的入口 id | DRW-0005 |
| `E_ENTRY_REF_CREATOR_UNKNOWN` | 8.16 严判与自证 | 先修被引用图：把该入口的 created_by（及字符串 resolution_by）改成原图里真实存在的 task_id | DRW-0005 |
| `E_ENTRY_REF_NO_DEPENDENCY` | 8.16 严判与自证 | 在本图 handover[] 写一条 to_drawing=<被引用图>，或让被引用图 handover[] 指向本图 | DRW-0005 |
| `E_ENTRY_REF_CYCLE` | 8.16 严判与自证 | 缩短引用链，别让图之间互相引用；环上留一条自己创建的入口 | DRW-0005 |
| `E_ENTRY_REF_CONFLICT` | 8.16 严判与自证 | 引用形式只写 {id,kind,ref,resolution_by,auth,limits,e2e}：删掉 created_by/invoke、按被引用入口的 kind 对齐、resolution_by 写成非空字符串数组 | DRW-0005 |
| `E_ENTRY_REF_RESOLUTION` | 8.16 严判与自证 | resolution_by 只写真实认领本入口 wiring.to 的本图 task_id：去掉重复与凑数、补上缺的属主任务 | DRW-0005 |
| `E_ENTRY_RELABELED` | 8.16 严判与自证 | 消费既有命令不等于创建入口：把该入口改成 ref{drawing_id,revision,entrypoint}（创建者从原图读），或把该 CLI 模块声明进本图 architecture.modules、写一条 handover{module,to_drawing=本图} 接收该模块、补一条本图 wiring，或把步骤换成本图入口能解析的命令；同 CLI 家族（含同签名与不同子命令）+ created_by 是给既有入口换属主 | DRW-0005 |
| `E_ARTIFACT_UNPRODUCED` | 8.16 严判与自证 | 给该产物补显式 produces（deliverables[].produces）、入口声明或 authority 符号；显式 consumes 指向的产物必须找得到生产者 | DRW-0005 |
| `E_CONSUME_OUTSIDE_DEPENDENCY` | 8.16 严判与自证 | 把生产者任务加进消费者的 depends_on（传递闭包内即可），或把消费它的步骤移到生产者之后 | DRW-0005 |
| `E_STEP_CONSUMES_BEFORE_PRODUCE` | 8.16 严判与自证 | 把生产该产物的步骤移到消费步骤之前，或把 produces[].step 指到更早的 run.id | DRW-0005 |
| `E_ARTIFACT_UNUSED` | 8.16 严判与自证 | 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免 | DRW-0005 |
| `E_TRACE_WITHOUT_ARTIFACT` | 8.16 严判与自证 | 给 traces 里每条 REQ 找一条带 produces 且 req_refs 回指它的交付物；或把该 REQ 从 traces 摘掉 | DRW-0005 |

### warning 码

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `W_ARTIFACT_UNUSED_EXEMPT` | 8.16 严判与自证 | 豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed | DRW-0005 |
| `W_ORDER_DECLARED_ONLY` | 8.16 严判与自证 | 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序 | DRW-0005 |
| `W_E2E_COVERS_DECLARED` | 8.16 严判与自证 | e2e 用 target + 逐字节规范 unittest 命令声明了它证明的模块；确认 covers 正是 invoke 指向的模块、且这条测试真的覆盖它；能同签名时优先同签名 | DRW-0005 |

## 8.16.1 重开（REQ-74）

已收口的图被 `drawing.reopened` 重开后重新取得写权，但写权边界不回到“随便改”：重开后只能新增 `kind=repair` / `kind=fix-only` 的任务；已受理任务（`task.accepted`）与收口版本逐字一致（整任务冻结）；收口时已 `handover` 给别的图/任务的模块，不能在重开后的新块里直接重新声明为自有（要收回必须写新的 `handover`，`to_drawing` 指回本图，并留一条 `operator.override`：`scope={drawing_id, module}`，含 `reason` / `capability_ref`；只写图内 `capability_ref` 不算批准）。判定读的是账本事件与收口 revision 的已注册产物：产物缺失/被改写时 fail-closed，不拿未注册内容当证据。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_REOPEN_TASK_KIND` | 8.16.1 重开（REQ-74） | 重开后只能新增 kind=repair / fix-only 的任务；build/integration 等要等重新收口后另开图或按 REQ-74 授权 | DRW-0004 |
| `E_REOPEN_ACCEPTED_CHANGED` | 8.16.1 重开（REQ-74） | 把已受理任务整体恢复为收口版本原样（traces / expected / done_when / steps / deliverables 都不能改）；repair 只能新增任务，不能改写或删除已受理任务 | DRW-0004 |
| `E_REOPEN_OWNER_RECLAIM` | 8.16.1 重开（REQ-74） | 不要把已移交模块重新声明为自有；要收回必须写新的 handover（to_drawing=本图）并留一条 operator.override（scope={drawing_id, module}，含 reason/capability_ref），只写图内 capability_ref 不算批准 | DRW-0004 |

## 8.17 体检（audit，只读）

`{python} -m codist.drawing audit <DRW-xxxx|path> [--json] [--root PATH]` 给**已注册**的图出“升级前体检单”：把**版本门**按体检规则版本打开（块本身与 `drawing_hash` 一字不动）——`@1`–`@4` 老图按 `codist/drawing@5`，`@5` 按 `@5`，`@6` 按 `@6`（会跑 ARCH pin 门）——跑结构 / 标识 / 装配（声明闭集、八问、裁决记录、关系层）/ 语义（追溯、架构、接线、步骤、严判、引用、入口换属主、产物闭包）/ PRD 一致性，输出 `{drawing, revision, schema, as_if_schema, path, findings[]}`。`schema` 是图上声明的版本，`as_if_schema` 是本次按哪版规则跑的——老图不会因为体检结果被误读成“历史上违规”，`@6` 的 pin 门也不会被误套到 `@5` 老图上。

三条边界（`tests/test_drawing_audit.py` 锁住）：

- **只读**：不 append 账本事件、不写 `drawings/<id>.rev<n>.json`、不改 `REGISTRY.json`；
- **只排除注册态**：`revision` 单调性、同版本改写、里程碑前置/冻结与 scope 划分（`prd_revision`）、属主物化（`ownership`）、dry-run、首次注册必须 `@6`、`confirmation` 签名都不在体检范围——它们是“能不能注册”的门，不是“图本身长什么样”的规则。**其余装配层检查照跑**（`declarations` / `checklist` / `decision` / `drawing_relations`），版本门（结构、声明闭集、任务合同、语义层）按上面的体检规则版本判；`@6` 的 ARCH pin（三方 hash、stale、模块/层集合）属于“图对架构的声明是否真实”，`audit` 对 `@6` **照跑**，对 `@5` 及更早不跑。检查器加载不到**直接报错**（CLI exit 3），不给“少了检查”的干净报告。所以 `audit` 的 0 仍**不等于**注册一定过；`AUDIT_CHECK_MODULES` 与 `CHECK_MODULES` 的差集由测试锁住，新增检查器不会悄悄漏检；
- **结构错短路**：图本身残缺时只报结构错，不在错数据上继续产生噪音。

退出码与 `check` 一致：0 没有 block 级 finding / 2 有 / 3 输入或内部错误。

## 8.18 变更与依赖（REQ-34/35/36/38/40）

图纸升 revision、`drawing amend`、跨图依赖与 skip/resume 共用这一组码。判定分两层：**差集门**只在 full（以及 `amend`）里跑，比较对象是**上一版已注册、账本核得过的内容**：任务取自 `drawings/<id>.rev<n-1>.json`（字节 `sha256` 与 `drawing_hash` 都要对上该 `(id, rev)` 的 `drawing.validated`），scope 由上一版任务的 traces 反推（注册过的图两个方向都成立：scope 全覆盖、traces 不越界），milestone 只认同版本事件的 `payload.milestone`（封装 hash 覆盖它）；旧事件没有 `milestone` 时退回 `drawing_hash` 对得上的已注册正文（当前 md / 历史快照），再没有就 fail-closed——不拿当前工作树的同名块或未经核验的 registry 字段冒充上一版。重放**不补写事件**（真账本不因校验长胖）；旧 revision 想继续 amend，先用普通 `check` 升一版，新事件自带 milestone。

- **冻结（REQ-34 / AC-44）**：上一版里已被 `task.activated` / `task.completed` / `task.accepted` / `dispatch.requested` 触达的任务，在新 revision 里必须还在，且 `traces` / `expected` / `done_when.evidence` 逐字不变——删掉、换 id、改这三处都报 `E_REVISION_DROPS_ACCEPTED`。没被派发的任务可自由增删改。
- **scope 增删（REQ-35 / AC-52）**：scope 仍只有 `req_refs` / `ac_refs` 两键；缩减时顶层 `scope_change.removed_refs[]` 必须为每个被移出的条目写全 `ref` / `to` / `approved_by` / `at`（缺一段、少一条、多一条都报 `E_AMEND_OUT_OF_SCOPE`）。被移出的条目若仍被冻结任务的 `traces` 引用，报 `E_SCOPE_FROZEN`。`amend --reason scope` 把 `added_refs` / `removed_refs`（含四段去向）写进 `drawing.validated` 的 `scope_change`；**普通升 revision 只要 scope 真有增删也照样写**（`reason:"scope"`）——REQ-35 的“每次变更留一条范围记录”不区分入口。`scope_change` 是审计记录，不参与 `scope` 覆盖计算。
- **跨图依赖（REQ-36 / AC-53）**：`depends_on` 每项写 `Txx`（本图）或 `DRW-xxxx/Txx`（另一张图）。目标图必须已注册、目标任务必须存在，否则 `E_DEPEND_UNKNOWN_DRAWING`；跨图写法指向本图、或形状不是这两种之一，同样拒绝。跨图边参与全局环判定（`E_DEPENDS_CYCLE`），排序只看 `depends_on`，图号不参与。
- **amend（REQ-38 / AC-50 / AC-51）**：`--reason repair` 只允许新增 `kind=repair` / `kind=fix-only` 的任务，且新任务的 `traces` 必须在 scope 内（越界报 `E_AMEND_OUT_OF_SCOPE`）；动 scope 或 milestone 报 `E_SCOPE_FROZEN` 并提示转操作员；已派发/已受理任务的变化仍按冻结报 `E_REVISION_DROPS_ACCEPTED`。通过后写 rev n+1、REGISTRY 与 `drawing.validated{reason:"repair"}`，旧 revision 的产物与事件字节不动。
- **skip/resume（REQ-40 / AC-56）**：`task.skipped` 带 `kind`（`superseded` / `deferred`）、`capability_ref`、`reason`，`superseded` 还要带 `superseded_by`；只有 `deferred` 能被 `task.resumed` 复活（换 `pending`，id 不变，顺序仍由 `depends_on` 定）。任何 revision 的依赖指向 skipped 任务都报 `E_DEPEND_SKIPPED`；`superseded` 的边按 `superseded_by` 自动改指，改指得到真实任务就不算违规。skip/resume 事件 fold 不了（复活 superseded、缺 `superseded_by`）同样报 `E_DEPEND_SKIPPED`。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_REVISION_DROPS_ACCEPTED` | 8.18 变更与依赖（REQ-34/35/36/38/40） | 把上一版已派发/已受理的任务原样留在新 revision 里：id、traces、expected、done_when.evidence 都不改；确实要删就另开一张图，别用升 revision 绕过冻结 | T01 |
| `E_SCOPE_FROZEN` | 8.18 变更与依赖（REQ-34/35/36/38/40） | scope / milestone / 已派发任务的改动不能靠 amend 顺带完成：先把这些字段恢复成上一版，要改就由 operator 授权重开或另开图（amend 只允许 repair/fix-only 的新增任务） | T04 |
| `E_AMEND_OUT_OF_SCOPE` | 8.18 变更与依赖（REQ-34/35/36/38/40） | repair 新增任务的 traces 只能落在本图 scope 内；scope 缩减必须写全 scope_change.removed_refs 里每条的 ref/to/approved_by/at，且旧任务不得再认领已移出的条目 | T04 |
| `E_AMEND_DROPS_ACCEPTED` | 8.18 变更与依赖（REQ-34/35/36/38/40） | 上一版已受理任务块实质变更或被删且未确认：恢复任务块，或由操作员确认清单后加 --ack-drop-accepted 再跑同一条 drawing amend（不解除冻结门） | REPAIR-01/F02 |
| `E_DEPEND_UNKNOWN_DRAWING` | 8.18 变更与依赖（REQ-34/35/36/38/40） | 把 DRW-xxxx/Txx 改成已注册图纸里真实存在的任务，或改用本图的 Txx；跨图依赖不能指向本图，也不能指向未注册的图/任务 | T03 |
| `E_DEPEND_SKIPPED` | 8.18 变更与依赖（REQ-34/35/36/38/40） | 把 depends_on 改成 skipped 任务的接手任务（superseded_by），或删掉这条边；superseded 不会复活，deferred 未 resume 前不是已清账的依赖；skip/resume 事件本身 fold 不了（复活 superseded、缺授权字段）也报这个码 | T05 |

## 8.19 设计链（M4.2：arch@3 / plan-milestones@2 / impact@1 / placeholder@1）

设计链四个契约的新码（REQ-91…101 / AC-110…125）。ARCH 侧是**注册门**（`arch check` /
`arch register`）：技术选型 11 点、造/买七键、签字与代签来源、`rollback_of` 形状、层声明、
内容快照与同版本不许改写；里程碑侧是**确认门**（`milestones confirm`）：ARCH 已注册/已签字/
hash 最新、规模提示推导一致；影响面侧是 `impact@1` 记录与四个阻塞点的 hold（`E_IMPACT_HOLD`）；
占位侧是注册前的「占位或评审记录二者之一」。每个码都带可执行 fix，且每个新门都有一条
「抽掉判据函数后该码消失」的变异测试（`tests/test_impact_matrix.py` 汇总）。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_ARCH_TECH_MISSING` | 8.19 设计链（M4.2） | 按 §2.1 的 11 个 point 补齐 technology：语言运行时/框架与库/开源复用/前后端与 API 边界/数据存储/部署拓扑/可扩展点/并发模型/安全边界/可观测性/配置方式 | M4.2（A2） |
| `E_ARCH_TECH_SHAPE` | 8.19 设计链（M4.2） | 每项写 {point,decision,reason} 或 {point,na:true,reason}：point 取自闭集，reason 非空，na 只能 true 或省略 | M4.2（A2） |
| `E_ARCH_BUILD_BUY_MISSING` | 8.19 设计链（M4.2） | build_buy 必须是非空数组：每个自造/复用决策登记一行（能复用的不自行开发） | M4.2（A2） |
| `E_ARCH_BUILD_BUY_SHAPE` | 8.19 设计链（M4.2） | 每行恰好七个键 need/options/chosen/license/maintenance/exit_cost/rejected_reason，options 是非空数组，其余非空字符串 | M4.2（A2） |
| `E_ARCH_CONFIRMATION_MISSING` | 8.19 设计链（M4.2） | ARCH 机器块补 confirmation{by,at}：by 取 operator 或 supervisor，at 是带时区的 ISO-8601 | M4.2（A2） |
| `E_ARCH_CONFIRMATION_BY_INVALID` | 8.19 设计链（M4.2） | confirmation.by 只能是 "operator" 或 "supervisor" | M4.2（A2） |
| `E_ARCH_CONFIRMATION_SOURCE` | 8.19 设计链（M4.2） | supervisor 代签必须写 capability_ref 与非空 reason：谁、凭什么、什么时候 | M4.2（A2） |
| `E_ARCH_ROLLBACK_SHAPE` | 8.19 设计链（M4.2） | rollback_of 写成小于本次 revision 的正整数（指向被回滚的 revision）；回滚是新 revision | M4.2（A2） |
| `E_ARCH_LAYER_DEFINITION` | 8.19 设计链（M4.2） | @3 的每层写 {id,role,definition,depends_on,rejects}：定义非空、depends_on 只引用已声明层、rejects 至少一条反例 | M4.2（A2） |
| `E_ARCH_LAYER_ROLE` | 8.19 设计链（M4.2） | 层集合至少要有一个 role=domain 与一个 role=delivery 的层；role 取自闭集 | M4.2（A2） |
| `E_ARCH_SNAPSHOT_MISSING` | 8.19 设计链（M4.2） | arch.registered 必须带 snapshot{path,sha256}，且 arch/<id>.rev<n>.md 存在；重新 arch register | M4.2（A2） |
| `E_ARCH_SNAPSHOT_HASH` | 8.19 设计链（M4.2） | 快照文件被改过或不是注册内容：恢复原字节，或按当前正文重新 arch register（不猜历史内容） | M4.2（A2） |
| `E_ARCH_REVISION_REWRITTEN` | 8.19 设计链（M4.2） | 同一 (arch_id, revision) 已注册且内容 hash 不同：改内容要升 revision，回退要写新 revision + rollback_of | M4.2（A2） |
| `E_MS_ARCH_MISSING` | 8.19 设计链（M4.2） | 里程碑草案补 arch{"id","rev","hash"}，指向已注册且已签字的 ARCH | M4.2（A2） |
| `E_MS_ARCH_UNKNOWN` | 8.19 设计链（M4.2） | 先 arch register 该 (arch_id, revision)，或把 arch.rev 改成账本里已注册的版本 | M4.2（A2） |
| `E_MS_ARCH_HASH` | 8.19 设计链（M4.2） | arch.hash 必须等于该 revision 的 arch_hash：从 arch/REGISTRY.json 复制，不要手写 | M4.2（A2） |
| `E_MS_ARCH_STALE` | 8.19 设计链（M4.2） | 该 ARCH 已升版：把 arch.rev/hash 重钉到最新已注册 revision 并重新确认里程碑 | M4.2（A2） |
| `E_MS_ARCH_HOLD` | 8.19 设计链（M4.2） | 当前 (prd,arch) 对有未解除的影响面 hold：走四条通道之一（新对/回滚/再升版/独立任务授权）再确认 | M4.2（A2） |
| `E_MS_SCHEMA_NOT_REGISTERABLE` | 8.19 设计链（M4.2） | confirm 只接受 codist/milestones@2：补 arch 与 scale_hint 后再 confirm | M4.2（A2） |
| `E_MS_SCALE_MISSING` | 8.19 设计链（M4.2） | 补 scale_hint{mode,derived_count,rationale}：平均进度 X% 或目标个数，写清推导依据 | M4.2（A2） |
| `E_MS_SCALE_SHAPE` | 8.19 设计链（M4.2） | percent 模式要 percent(1..100)+base:"req_ac_count"；target_count 模式要 target；na 模式只写 rationale | M4.2（A2） |
| `E_MS_SCALE_MISMATCH` | 8.19 设计链（M4.2） | derived_count 必须由提示值推导得出，并等于实际里程碑个数 | M4.2（A2） |
| `E_IMPACT_SHAPE` | 8.19 设计链（M4.2） | 按 impact@1 补字段：schema/pair/level/affected/evidence/rationale/decided_by/at/revision，supervisor 判定还要 capability_ref | M4.2（A2） |
| `E_IMPACT_LEVEL` | 8.19 设计链（M4.2） | level 只能是 "none" / "minor" / "major" | M4.2（A2） |
| `E_IMPACT_DUP_REVISION` | 8.19 设计链（M4.2） | 同一 (prd_rev, arch_rev) 对里 revision 必须唯一：换一个更大的 revision | M4.2（A2） |
| `E_IMPACT_EVIDENCE` | 8.19 设计链（M4.2） | 用 codist.impact diff 重算并整条重写记录：diff_sha256 与记录里的 diff 必须由内容派生 | M4.2（A2） |
| `E_IMPACT_AFFECTED_NARROW` | 8.19 设计链（M4.2） | 加宽 affected（候选集里的组件/模块/图一项都不能少）；段落级变化必须点名受影响里程碑 | M4.2（A2） |
| `E_IMPACT_AFFECTED_UNSORTED` | 8.19 设计链（M4.2） | affected.* 排序去重：同一语义只允许一种字节 | M4.2（A2） |
| `E_IMPACT_MISSING` | 8.19 设计链（M4.2） | 补一条 arch/impacts/<prd>__<arch>.json 影响面记录；缺记录按 major 处理 | M4.2（A2） |
| `E_IMPACT_HOLD` | 8.19 设计链（M4.2） | 影响面 hold 挡住本阻塞点：走四条通道之一，或等该对判定为非 major | M4.2（A2） |
| `E_IMPACT_GRANT_SHAPE` | 8.19 设计链（M4.2） | 独立任务授权补 grant_id/task/scope{drawings,milestones}/owner/capability_ref/at/expires_at/reason | M4.2（A2） |
| `E_IMPACT_GRANT_EXPIRED` | 8.19 设计链（M4.2） | 授权已过期：重新授权（过期授权不算放行） | M4.2（A2） |
| `E_IMPACT_DEBT_MISSING` | 8.19 设计链（M4.2） | 在 arch/impacts/REVERIFY-DEBT.json 为受影响且已完工的图纸补一条 owner + 到期的复验债务 | M4.2（A2） |
| `E_PLACEHOLDER_MISSING` | 8.19 设计链（M4.2） | 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录 | M4.2（A2） |
| `E_PLACEHOLDER_SHAPE` | 8.19 设计链（M4.2） | 按 placeholder@1 重写占位：artifact{kind,id,rev,hash}、reason、target_milestone、固定模板 prompt、created_by、at | M4.2（A2） |
| `E_PLACEHOLDER_CREATOR` | 8.19 设计链（M4.2） | created_by 只能是 "operator" 或 "supervisor" | M4.2（A2） |
| `E_REVIEW_RECORD_STALE` | 8.19 设计链（M4.2） | 评审记录的 artifact{kind,id,rev,hash} 与本次注册不一致：补本版本的评审或占位 | M4.2（A2） |
| `E_REVIEW_RECORD_MISSING` | 评审报告 | 生效后不支持关闭收据门；移除 --no-placeholder，补齐本版文档评审收据后重试 | T04 |
| `E_REVIEW_DEBT_SHAPE` | 8.19 设计链（M4.2） | 按 codist/review-debt@1 修：items[] 每条带 artifact/status/owner/due/target_milestone/reason | M4.2（A2） |
| `E_REVIEW_DEBT_UNKNOWN` | 8.19 设计链（M4.2） | 债务条目指向的制品不存在：改成真实已注册的 (kind,id,rev) | M4.2（A2） |
| `E_REVIEW_DEBT_COVERAGE` | 8.19 设计链（M4.2） | 清账前不许删条目：每张已注册图、至少一条 PRD 与 ARCH 都要在债务清单里 | M4.2（A2） |

## 8.20 运行断言与存量债务（M4.3）

`#39`：只判 `expected[].kind == "machine"` 且绑定的 run `expect_exit == 0` 的证据。允许
`-m unittest` / `-m pytest`（断言在测试里）或 `-m codist.<module> <参数>`（断言在检查器输出里，
参数只要不是 `--help` / `-h` / `--version`）；裸模块、只打用法/版本、解析不了的 argv 一律拒。
`expect_exit != 0` 的负例不判。

存量例外只走 `drawings/RUN-DEBT.json` 的显式枚举：豁免必须 `(drawing, rev, task, run, cmd)`
逐字段全等（无通配符，图升版即失效），且在 `drawing check --stage list/full` 打一行
`advisory: RUN-DEBT ...`（stdout，非 finding，不改退出码；`--json` 时改走 stderr，
保证 stdout 仍是单个 JSON 数组）。`today > due` 后改报
`E_RUN_DEBT_EXPIRED`；债务文件自身坏形状报 `E_RUN_DEBT_MALFORMED`，坏条目不会放行。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_MACHINE_RUN_NOT_ASSERTING` | 8.20 运行断言与存量债务（M4.3） | 把该 run 换成能证明断言的命令：{python} -m unittest <测试> 或 {python} -m codist.<module> <子命令>；不要只跑 --help / -h / --version 或裸模块 | M4.3（A3） |
| `E_RUN_DEBT_EXPIRED` | 8.20 运行断言与存量债务（M4.3） | 债务已到期：把该 run 改成可断言的检查器命令；确需延期的由 owner 重新评估并更新 drawings/RUN-DEBT.json 的 due，不许靠改 cmd 漂移继续放行 | M4.3（A3） |
| `E_RUN_DEBT_MALFORMED` | 8.20 运行断言与存量债务（M4.3） | 按 codist/run-debt@1 修：schema/owner/due/items 齐全，每条带 drawing/rev/task/run/expected/cmd/reason/target_milestone，且 cmd 与图内实际 run 逐字一致 | M4.3（A3） |

## 8.21 M5B 静态规则（REQ-117…123，@7 起）

> [!NOTE]
> 六条图纸规则只对 `codist/drawing@7` 生效；`@1`–`@6` 只读兼容、不回扫。`W_ARCH_REQ_UNCOVERED` 是 warning 码（severity=warn）：只提示“钉住 PRD 里有 REQ 没有被任何组件承载”，不改变 `arch check` 的退出码；它与其他 ARCH 块码一样由 `drawing_codes.DRAWING_CODES` 登记，并逐行投影到本表与 `docs/capability-baseline.json`。
>
> **AST 口径（`E_CREATED_COVERAGE`）**：测试方法必须在文件里按 AST 真实存在；**已 `created` 声明但尚未创建的文件**留到实现阶段再验方法（与 `drawing_checks.py` 的既有实现一致），静态层不把“将来才创建”当成缺覆盖。

### 怎么让 run.cmd 走到点名的边（`E_STEP_INTENT`）

对 `intent: red` 的步骤，`expect` 负责点名一条边，`run.cmd` 负责真的走到它；对不上
就报 `E_STEP_INTENT`（`/tasks/<i>/steps/<j>/expect`）。green 步不判边匹配：它判
`expect_exit` 为 0 与 `expect` 里的可观察 token（见本表该行的 fix）。判定只看
**去掉 shell 注释后**的命令文本：

- **入口边**（`entrypoints[].id` / `entrypoint:EP-xx`）：命令必须与 `invoke` 或
  `e2e.cmd` **命令前缀一致**——取候选命令去掉 `{python}` 与开头旗标后、遇到下一个旗标或
  可选段 `[...]` 之前的前两个 token（`{python} -m codist.ledger verify --full` 的前缀是
  `codist.ledger verify`）。去注释后的命令里这两个 token 都要作为独立词出现；整条命令
  相同当然也算。
- **wiring 节点**（`module#symbol`）：去注释后的命令必须**同时出现模块名与符号名**；
  两个名字各按独立词匹配，`#` 不必写进命令。

反例（都不算走到它点名的边）：

- `{python} -m unittest tests.test_ledger_main` **不算**走到 `ledger#main`：命令里没有
  `ledger` 与 `main` 两个 token——`test_ledger_main` 被下划线粘成一个词。
- `{python} -c "…" # codist.demo run` **也不算**：`#` 之后是注释，不执行；去掉注释后
  命令里没有入口，也没有 `codist.demo` 这个节点。

两条可直接照抄的样板（red 还必须是测试命令，见 §8.22 的 `E_STEP_RED_NOT_TEST`）：

```json
{
  "n": 2,
  "do": "先写会红的入口负例测试",
  "intent": "red",
  "expect": "AssertionError: test_invalid_rejected 期待坏事件被拒，entrypoint:EP-01 的行为尚未满足",
  "run": {
    "id": "C-02-02",
    "cmd": "{python} -m unittest tests.test_contract_event_envelope",
    "expect_exit": 1
  }
}
```

这条入口边的 `e2e.cmd` 就是这条 unittest 命令，所以 `run.cmd` 与它逐字相同
（入口没有 unittest 形态的 `e2e.cmd` 时，改用带同样前缀的测试探针命令）。

```json
{
  "n": 2,
  "do": "先写会红的 ledger#main 探针",
  "intent": "red",
  "expect": "AssertionError: test_c1 期待坏参数被 ledger#main 拒绝，AC-02/c1",
  "run": {
    "id": "C-02-03",
    "cmd": "{python} -m unittest tests.ledger.main.probe",
    "expect_exit": 1
  }
}
```

`tests.ledger.main.probe` 的模块路径把 `ledger` 与 `main` 都带成了独立词
（本仓已注册图惯用 `tests/<module>/<symbol>/probe.py`）；`expect` 里点名的
`ledger#main` 必须是 wiring 里真实存在的 `from`/`to`，写一个长得像的名字不算。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_STEP_INTENT` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | 每一步补 do / intent=red 或 green / expect；red 的 run.expect_exit 必须非 0，expect 必须点名一条真实调用边（入口或 wiring 节点）；green 的 expect_exit 必须是 0，expect 必须落到可观察 token（路径/退出码/断言），反引号里不能只写 ok/maybe 这类词 | DRW-0017/T01 |
| `E_DELIVERABLE_INDEX` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | 给交付物补 produces（kind+ref 指向本图 modules / authority_of / 入口）或 infrastructure{owner,reason}；kind=test 的 ref 只认 tests/ 归宿（存在的测试文件、本图 created 覆盖的 tests/ 路径或 dotted 目标），src/ 不算；空名、无名、指向不存在符号都拒 | DRW-0017/T01 |
| `E_CREATED_COVERAGE` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | 给被引用的 src/、tests/ 路径补不晚于该任务的 declarations.created 覆盖，或在本图声明复用的既有文件/目录（仅在工作树中存在不算覆盖）；测试方法必须在文件里按 AST 真实存在（已 created 声明但尚未创建的文件留到实现阶段再验方法） | DRW-0017/T01 |
| `E_TECH_SUBSET` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录 | DRW-0017/T01 |
| `E_WIRING_UNREACHABLE` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | 每个声明节点都要能从某个入口经至少一条真实边到达，且每个入口至少一条出边；补上缺的 wiring 边或删掉没有入口的节点 | DRW-0017/T01 |
| `E_TRIGGER_UNKNOWN` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | touches 只写闭集词：errors/persistence/time/config/state/output/typing/contract/retire/concurrency；模块名不是触发器 | DRW-0017/T01 |
| `E_ARCH_REQ_UNREADABLE` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | 未注册 ARCH 必须能读到钉住版本的 PRD 正文、且账本可验证：补 prd/<id>.md 或 prd/<id>.rev<rev>.json 并让 prd_hash 与 ARCH.prd.hash 一致，或先修好 ledger | DRW-0017/T01 |
| `E_ARCH_PRD_MISMATCH` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | PRD 正文/快照的 prd_hash 必须等于 ARCH.prd.hash 与 prd/REGISTRY.json 的登记；先 prd register 钉住版本再 arch register/check | DRW-0017/T01 |
| `W_ARCH_REQ_UNCOVERED` | 8.21 M5B 静态规则（REQ-117…123，@7 起） | 钉住的 PRD 里有 REQ 没有被任何组件的 req_refs 认领：在承载它的组件 req_refs 里补上该 REQ，或在评审里说明为何无组件承载 | DRW-0017/T01 |

## 8.22 M6 判据增量（@7 起）

> [!NOTE]
> 三条增量只对 `codist/drawing@7` 生效；`@1`–`@6` 只读兼容、不回扫。它们把“刚好过门的最小图”堵住：red 必须是真测试、wiring 负例必须绑码表闭集里的拒绝码、每条 AC 的每个 case 必须被本任务某一步点名。**负例 `error_code` 的允许集合 = 全仓错误码（drawing / prd / ledger / closure 等既有码表的并集，另含 sources / milestones 的既有码表），不再只限图纸码**：账本码（`E_SEGMENT_TAMPERED` / `E_HEAD_MISMATCH` / `E_CAPABILITY`）、PRD 码、来源账本码与里程碑码同样可作负例绑定。`W_WIRING_NEGATIVE_REUSED` / `W_E2E_COVERS_DECLARED` 是 warning 码（severity=warn），不改变退出码。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_STEP_RED_NOT_TEST` | 8.22 M6 判据增量（@7 起） | 把 red 步改成真测试：run.cmd 用 {python} -m unittest <测试> 或 tests/ 探针，expect_exit 非 0，expect 点名 AssertionError / assert / self.assert / test_* 方法名之一；跑一次 CLI 看退出码不算红。本条只约束形式：命令里的目标是否存在由 E_CREATED_COVERAGE 与收口执行判 | M6（A+B） |
| `E_WIRING_NO_NEGATIVE_CODE` | 8.22 M6 判据增量（@7 起） | 给每条 wiring 的 negative 补 error_code：写这条负例真实返回、且在全仓错误码闭集（drawing / prd / ledger / closure）里的拒绝码；只判码在闭集里，不执行命令证明它真返回这个码 | M6（A+B） |
| `E_WIRING_NEGATIVE_CODE_UNKNOWN` | 8.22 M6 判据增量（@7 起） | 把 negative.error_code 改成全仓错误码闭集（drawing / prd / ledger / closure）里的码；闭集外的码不算绑定，先登记码或改回真实返回的码（只判码在闭集里，不执行命令证明它真返回这个码） | M6（A+B） |
| `W_WIRING_NEGATIVE_REUSED` | 8.22 M6 判据增量（@7 起） | 两条 to 不同的 wiring 不要复用同一条 negative.cmd：换一条能区分这两条边的输入；确实只能共用时在 negative_case 里写「同一条命令」或 shared-by-design 说明理由 | M6（A+B） |
| `E_AC_CASE_UNPROVEN` | 8.22 M6 判据增量（@7 起） | 在证明该 case 的步骤 expect 里点名 `AC-xx/cN`（/ 或空格分隔，大小写不敏感）；每个 cases 型 AC 的每个 case 都要有本任务某一步点名。本条只判 expect 是否点名，该步是否真的执行这条 case 由收口执行与 E_AC_NOT_EXECUTED 判 | M6（A+B） |
| `E_STEP_CASE_UNKNOWN` | 8.22 M6 判据增量（@7 起） | expect 里点名的 case 必须属于本任务 traces.ac_refs 认领的 AC 且真实存在；改成本任务认领的 case，或把该 AC 加进本任务 traces | M6（A+B） |

## 8.23 M7B 搭便车解耦（REQ-156/157）

> [!NOTE]
> 三张原本绑定 `arch_rev` 的 ARCH 侧例外表（`layers-allowlist`、`clock-allowlist`、`ratchet` 行内可选 `due`）统一改用双锚 `M<N>[A-Z]?@YYYY-MM-DD`，新增整数报 `E_DEBT_DUE_BINDS_REV`。老图 `amend` 升顶层 `@7` 时，未改动历史任务可带显式 `legacy_schema` 按父版校验，改动报 `E_LEGACY_TASK_MODIFIED`。施工期在建 `planned` 模块落盘仅在 `codist.arch check` CLI 给 `W_ARCH_PLANNED_MATERIALIZED`（warning，exit 0），注册与收口保持严格。

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_DEBT_DUE_BINDS_REV` | 8.23 M7B 搭便车解耦（REQ-156/157） | 三张 ARCH 侧例外表（layers-allowlist / clock-allowlist / ratchet 行内 due）不得再写整数 arch_rev：改用双锚 M<N>[A-Z]?@YYYY-MM-DD（如 M8@2026-12-31 或 M7B@2026-12-31） | DRW-0022/T01 |
| `E_LEGACY_TASK_MODIFIED` | 8.23 M7B 搭便车解耦（REQ-156/157） | 声明了 legacy_schema 的历史任务在去掉该字段后必须与父快照同名任务逐字节一致；已改动的任务请删掉 legacy_schema 并按 codist/drawing@7 补齐字段，或恢复原样 | DRW-0022/T01 |
| `W_ARCH_PLANNED_MATERIALIZED` | 8.23 M7B 搭便车解耦（REQ-156/157） | 已登记 planned 且在 target_state 的源码文件已在施工期落盘；仅 arch check CLI 告警放行，转正为 existing 前禁止 arch register 与收口 | DRW-0022/T01 |
| `W_ARCH_PRE_EFFECTIVE_FIXTURE` | 8.23 M7B 搭便车解耦（REQ-156/157） | 仅在生效前的离线夹具使用 --no-placeholder | DRW-0022/T01 |
| `E_IMPACT_CONE_MISMATCH` | 8.23 M7B 搭便车解耦（REQ-156/157） | 按 impact@2 的 cone.inputs[] 重算 cone.sha256；清单里每个 pin 必须有对应注册事件，篡改或漏钉都重写记录，不要手改哈希 | DRW-0022/T01 |
| `E_IMPACT_CONE_UNANSWERED` | 8.23 M7B 搭便车解耦（REQ-156/157） | 把 second_order 里每个契约破坏逐项写进 three_defenses.contract_break 并补可复核证据路径；答不全即拒 | DRW-0022/T01 |
| `E_ALIGNMENT_REQUIRED` | 8.23 M7B 搭便车解耦（REQ-156/157） | 先落对齐记录：kind:align 的修订/新图必须认领被改 REQ，并写 retires[] 与新增 AC 的验证 | DRW-0022/T01 |
| `E_ALIGN_RETIRE_REQUIRED` | 8.23 M7B 搭便车解耦（REQ-156/157） | additive_only 只许在既有 cases 末尾追加；改或删既有条款必须写 retires[] 的四谓词去向 | DRW-0022/T01 |

## 9.1 账本

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_LEDGER_SCHEMA` | 9.1 账本 | 按 11 字段封套与 type 闭集修正事件；坏段先归档再修 | T09 |
| `E_PAYLOAD_TOO_LARGE` | 9.1 账本 | 把 payload 压到 4 KiB 以内，或拆成多条事件 | T09 |

## 9.2 可移植性

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_PORT_PATH` | 9.2 可移植性 | 改成仓库相对 POSIX 路径 | T06 |
| `E_PORT_HOSTNAME` | 9.2 可移植性 | 主机名只放运行时配置，不进仓库 | T06 |
| `E_PORT_SECRET` | 9.2 可移植性 | 删掉明文凭据，改用 DSH_HOME 下的凭据文件 | T06 |
| `E_PORT_EXEMPTION_EXPIRED` | 9.2 可移植性 | 续期或删除该豁免；过期的条目不生效，被豁免的路径重新参与扫描 | T06 |
| `E_DOCTOR_MISSING` | 9.2 可移植性 | 按 doctor 摘要补缺失项（解释器/包/布局/凭据） | T06 |

## 9.3 PRD 侧

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_ANCHOR_MISSING` | 9.3 PRD 侧 | 恢复基线里的锚点，或按单调规则先改基线再重建 | T08 |
| `E_TERM_UNDEFINED` | 9.3 PRD 侧 | 在 PRD 术语表定义该术语，或改掉这个词 | T08 |
| `E_TERM_NO_SOURCE` | 9.3 PRD 侧 | 给术语定义补 source_refs 回指 reqdiscuss 锚点 | T08 |
| `E_AC_UNREACHABLE` | 9.3 PRD 侧 | 把验收命令指向已存在的模块或测试文件；测试还没交付就先交付它 | T08 |
| `E_REQ_REF_UNKNOWN` | 9.3 PRD 侧 | 把名字改成闭集里已有的，或先在闭集常量里登记 | T08 |

## 9.4 越界

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_SCOPE_DRIFT` | 9.4 越界 | 把改动限制在声明覆盖的路径与行区间；越界改动要先改声明 | T02 |
| `E_SCOPE_DECL_INVALID` | 9.4 越界 | 按声明的形状修正：路径用仓库相对 POSIX、目录条目以 / 结尾、目标不得在禁区 | T02 |

## 9.5 图纸索引重建（M4.5 A7）

`codist.drawing registry rebuild` 的终态码只由重建入口发出，不进 8.x 的校验器闭集；
它们同样各有一条可执行 fix（实现见 `drawing_registry.REBUILD_FIXES`）：

- `E_REGISTRY_ARTIFACT`：账本事件指向的 `drawings/<id>.rev<n>.json` 缺失或被改过
  （字节 `sha256`、`drawing_hash`、`prd.hash` 任一与事件不一致）。先恢复原字节或按
  该事件重新生成产物，再重建索引；重建不伪造产物。
- `E_REGISTRY_ORPHAN`：`REGISTRY.json` 里有账本没有的孤儿条目（崩溃窗口留下的半成品）。
  先查它是否对应一次未落账的写入；确认无事件后由 operator 授权的动作删除，重建不静默删。
- `E_REGISTRY_DRIFT`：条目与账本事件的值不一致（或账本有事件、索引缺条目）。
  值不同时以账本为准但**不静默覆盖**，先查差异原因；缺条目可由重建安全补齐。

## 9.6 历史收据

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_ARCH_RATCHET_OVERDUE` | 9.6 历史收据 | 旧收据记录规模例外到期。复核当前规模时以审批行数上限为准 | C4 |

## 9.7 冲击锥与 impact@2（M7B T3 / REQ-153）

`codist/impact@2` 与 `codist.impact_cone` 的冲击锥终态码由 `impact_cone` / `impact_points` 发出，
并透传到四个影响面阻塞点；T0 起已登记进 8.x `drawing_codes.DRAWING_CODES` 闭集：

- `E_IMPACT_CONE_MISMATCH`：`cone.sha256` 与按排序后的 `cone.inputs[]` 重算值不符，或清单中某项
  `(kind, id, rev, hash)` 在已验证账本中无对应注册事件/快照缺失篡改；请用 `python -m codist.impact_cone record`
  重算并重写 `codist/impact@2` 记录。
- `E_IMPACT_CONE_UNANSWERED`：`three_defenses.contract_break` 未逐项覆盖 `cone.second_order`（图纸/任务/模块/ADR），
  或 `scope_drift` / `silent_degrade` 为空，或引用的证据路径不存在/越界；补齐逐项结论与真实存在的仓库相对证据路径后复核。
- `E_ALIGNMENT_REQUIRED`：影响面记录缺失/校验不过/`status != "complete"` 冻结常规 `build`/`fix`，或目标与待对齐集合相交（锥内图新版本未走 `drawing amend --reason align`、记录后新图跨图 `ref`/`depends_on` 指向待对齐集合、既有图新版本改动锥覆盖条款、`align` 目标 AC 收口实跑未通过）；请先落合规 `impact@2`、走 `drawing amend --reason align` 并完成对齐任务后重试。
- `E_ALIGN_RETIRE_REQUIRED`：`kind:"align"` 任务的 `declarations.retires[]` 缺失/为空/超出四谓词（`absent_symbol`、`absent_literal(len>=3)`、`absent_file`、`additive_only`），或伪造 `additive_only`（修改/删除了既有条款），或收口时 `retires[]` 谓词在工作树上尚未成立；补齐真实谓词并删清旧符号/字面量/文件后复核。

## 9.8 评审报告（M8b T04）

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_REVIEW_BLAST_UNREPORTED` | 评审报告 | 在三透镜作答的 break 栏为每条未声明路径补一条 finding 并重出绑定报告 | T04 |
| `E_REVIEW_CODE_UNKNOWN` | 评审报告 | 按实际问题选用 CODE_REVIEW_FINDING_CODES 中的码，非代码报告维持原分类 | T04 |
| `E_REVIEW_DUP_FID` | 评审报告 | 给重复 finding 改用唯一 ID，并同步所有引用 | T04 |
| `E_REVIEW_FILE_MISSING` | 评审报告 | 传入已有的 codist/review@2 JSON 报告路径；不要传 review.md | T04 |
| `E_REVIEW_FINDING_OUTSIDE_PASS` | 评审报告 | 将 finding 归回产生它的 pass，再导出报告 | T04 |
| `E_REVIEW_FORBIDDEN_HIT` | 评审报告 | 撤回命中禁止写集的改动并重新生成受审束，再跑评审 | T04 |
| `E_REVIEW_JSONL_FORBIDDEN` | 评审报告 | 归档并移出 reviews/ 下的 review.jsonl；仅保留 @2 JSON 报告作为放行依据 | T04 |
| `E_REVIEW_LINE_NOT_JSON` | 评审报告 | 将报告保存为 UTF-8 JSON 对象，修正解析位置的引号、逗号或括号 | T04 |
| `E_REVIEW_LOCUS_INVALID` | 评审报告 | 将 finding 的 path 和行号指向受审制品中的实际位置 | T04 |
| `E_REVIEW_NO_END` | 评审报告 | 等评审完整结束再提交；没有结束收据就重跑 | T04 |
| `E_REVIEW_NO_START` | 评审报告 | 重跑评审，保留通道的开始收据 | T04 |
| `E_REVIEW_PACKAGE_MISMATCH` | 评审报告 | 按当前受审制品和派工收据重新生成绑定报告，不复用旧报告 | T04 |
| `E_REVIEW_PASS_FIELD_MISSING` | 评审报告 | 按评审题面补齐该 pass 的必填字段和证据 | T04 |
| `E_REVIEW_PASS_ORDER` | 评审报告 | 按题面给定的 pass 顺序重跑评审 | T04 |
| `E_REVIEW_PASS_UNCLOSED` | 评审报告 | 完成该 pass 并补齐其结束收据，再提交报告 | T04 |
| `E_REVIEW_SEQ_GAP` | 评审报告 | 从原始收据恢复缺失的序号；无法恢复就重跑评审 | T04 |
| `E_REVIEW_SEVERITY_INVALID` | 评审报告 | 按真实影响将 finding 的 severity 填为 P0、P1、P2 或 P3 | T04 |
| `E_REVIEW_VERDICT_MISMATCH` | 评审报告 | 用现有放行规则重算结论；未解决的阻断项不得判通过 | T04 |

## 9.9 机器督导（M9a T01）

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_SUPERVISOR_ALREADY_RUNNING` | 9.9 机器督导 | 确认已有 supervisor run 持有 run/supervisor/supervisor.lock；不要删锁文件，等旧实例退出或先优雅停机再重试 | T01 |
| `E_SUPERVISOR_QUEUE_INVALID` | 9.9 机器督导 | 按 codist/supervisor-queue@1 修正 run/supervisor/queue.json；损坏文件先备份再用 queue add/list 重建，不要手改账本 | T01 |
| `E_DEPENDS_CYCLE` | 9.9 机器督导 | 先注册图纸，再按跨图 depends_on 的拓扑顺序入队；有环时先修正依赖并重新注册 | T04 |
| `E_SUPERVISOR_QUEUE_CYCLE` | 9.9 机器督导 | 检查 queue.json 的 depends_on 与 pending 链，删掉回指边或调整入队顺序，保证 DAG 无环后重新 queue add | T01 |
| `E_SUPERVISOR_WAKE_INVALID` | 9.9 机器督导 | 按 wake_packet.json 契约补齐 trigger/reason/actions 与证据路径；异常分支先落合法唤醒包再继续 | T01 |
| `E_SUPERVISOR_BUDGET_ACTION` | 9.9 机器督导 | 人工 --action kill 立即回收进程树；--action extend 必须带正整数 --extra-seconds；只有无人响应时的自动回收才须同时满足失联宽限与 timeout_s | T01 |

## 9.10 配置入口

| 码 | 组 | fix | 归属任务 |
|---|---|---|---|
| `E_CONFIG` | 9.10 配置入口 | 按返回的 fix 修正 .codist/agents.json 中相关字段的结构、类型和取值，再重跑原命令；不要用默认值掩盖非法配置 | T04 |
| `E_TEST_ISOLATION` | 9.11 测试隔离 | 将测试对真实 ledger/ 或 drawings/ 的读写迁到隔离临时根，或改用允许的 Python 选项重跑 unittest；不要用 skip 绕过隔离门 | T02 |



