# 两份样例架构的评审核对（2026-11-02）

> 评审：Claude Code 2.1.177，`opus`，`--effort xhigh`，只读（Read/Grep/Glob），两次独立评审。
> 原始输出：`arch/reviews/arch-0001.claude.json`、`arch/reviews/arch-0002-df.claude.json`。
> 下面的"属实"是我逐条对照代码/迁移/文档核过的结论，不是照单全收。
> 核对对象：`arch/ARCH-0001.md`（codist 工具）、`arch/ARCH-0002-df.md`（dynamic_factor 样例）。

## 0. 总判断

- **ARCH-0001**：**一半是现状目录，两处技术错误**。§3 的三条边界规则、§3.3 的 gate 契约、§8 的
  ADR 是真决策；组件表基本是按文件名给现有模块分组；自评防住了"走形式"，没防住"技术错"。
- **ARCH-0002-df**：**主要是计划摘要，而且现状过期**。它只读计划没读代码；derived output 与
  spine 已在代码里落地，task primitives 未拍板，`df_app` 是最可能错的决策。按它自己的证伪测试，
  不通过。
- **最重要的结论**：架构环节必须"代码接地"。只读文档写出的架构，会把错误现状带进施工图；
  评审必须先验事实，再评好坏。

## 1. ARCH-0001 逐条核对

| # | Claude 的批评 | 属实 | 我的证据 | 处置 |
|---|---|---|---|---|
| 1 | 组件表只映射 29/42，13 个未映射（含 checklist、两个 registry、decision、canonical、codes…） | 属实 | `src/codist` 42 个模块；§3 表确实漏了 checklist/registry 等 | 补 42/42 映射；每个模块恰好一个组件 |
| 2 | `domain+io` 标签违反自己定的层闭集 | 属实 | §3 给 ownership/closure/review/dispatch 标 `domain+io`，§10 闭集只有五个单层 | 加 `service` 层或拆成两个组件；层标签先合法 |
| 3 | "spec-* 不 import io" 被检查器契约否定 | 属实 | `drawing_relations.py:28-30` import drawing_registry/ledger_store；`drawing_prd.py:17` import `.prd`；`decision.py:257` 读 REGISTRY；`plan_model.py:14` import ledger_store；`prd_revision.py` import argparse/sys/ledger_store | 改契约：检查器收"上下文对象"（events/head、registry、上一版产物、prd block、today），不传 root |
| 4 | "gates 是唯一写事件/registry 的地方"不成立 | 属实 | `closure.py:513` append 事件；`ownership.py:1025` 写 OWNERS；`sources.py` 写 coverage/baseline；`plan` 写 PROGRESS；ledger HEAD 也是写 | 写者清单补全；gates 定义为"编排 + 唯一注册入口"，不是唯一写者 |
| 5 | "判据在锁外"与代码相反，且会引入竞态 | 部分属实 | `drawing.py:242-272` 锁内跑全量 validate/register/commit；`prd.py:219` 整段锁；`closure.py:493-515` digest 锁外算、锁内只查事件 | 不是"全搬锁外"：便宜检查在锁内，贵证据在锁外 + expected-head CAS |
| 6 | "锁残留按 pid 判 stale"描述不存在的机制 | 属实（错误） | `ledger_store.py:381-411` 用 msvcrt/flock，进程死锁即释放 | 删掉该句 |
| 7 | "锁持有时间与输入大小无关"不成立 | 属实（错误） | 锁内 `verified_events()` 全量读+验链 | 锁内只 append + head 校验；全量验链移出或增量 |
| 8 | 真值表把注册产物标成"可派生"是错的 | 属实 | 事件 payload 只存 hash（`drawing.py:276-287`）；md 原地改版；`decision.py` 产物缺失时静默跳过 | 声明 git 历史是签名正文的真值；注册产物"可重建但依赖 git"，不得清理；提交顺序改 artifact → event → index |
| 9 | closure 有 TOCTOU：digest 锁外算，锁内不复验 head | 属实 | `closure.py:493-515` | digest 绑定计算时的 head seq；锁内比对 head，不一致重验或拒绝 |
| 10 | 时钟不是输入，D2 不可测 | 属实 | `checklist.py:442/461`、`portability.py:107` 用 `date.today()` | 时钟注入；`today` 进上下文 |
| 11 | D4 用"文件数"作代理是错的 | 属实 | 加检查器要进某张图的 modules 并重签，成本不在文件数 | 改成"进图/重签/合同变更"成本 |
| 12 | 驱动之间没有优先级 | 属实 | D1 vs D8、D6 vs M3 dispatch 都没裁决 | 加冲突裁决规则 |
| 13 | ADR 缺 options/owner，部分推翻条件不可证伪 | 属实 | 项目自己的 `decision.py` 要求 gap/options/decision/owner/revisit 五段 | ADR 按五段重写 |
| 14 | 棘轮已逾期，ARCH 静默改期 | 属实 | `ownership.py` 登记 898 行、due rev16（DRW-0002），实际 1058 行、已到 rev18；ARCH 改 M3 无留痕 | 补逾期记录；改期要理由与 owner |
| 15 | `test_layers` 只覆盖 ledger 四件 | 属实 | `tests/test_layers.py` | 扩到组件级；存量违反列允许清单（owner+到期），新增违反红 |
| 16 | 真值表漏 manual.jsonl/HEAD/claims/baseline | 属实 | `dispatch/M1/manual.jsonl` 存在；HEAD、claims、baseline 都在写 | 补全 |
| 17 | 事件 payload schema 演进没写 | 属实 | 信封有 `v:1`，无 upcast/拒绝策略 | 补"旧事件在新校验器下怎么判" |
| 18 | 前端没覆盖 | 不适用 | ARCH-0001 范围是 CLI 工具 | 在范围里写明"无 Web" |
| 19 | D5 依赖 review（M4）无法在 M2 验 | 部分 | 当前有人工 `reviews/*.md`，但不是机器门 | 标为过程指标，不写成"100% 机器门" |

## 2. ARCH-0002-df 逐条核对

| # | Claude 的批评 | 属实 | 我的证据 | 处置 |
|---|---|---|---|---|
| 1 | 主要是计划摘要，不是新设计 | 属实 | §5 与 phase2 §21.2.3 同文；§6 读模型照搬 module5 §5.1；12 条 ADR 有 9 条注明出处 | 重写成"现状证据 → 目标 → 差距 → AR 工作包" |
| 2 | 现状过期：derived output 已落地 | 属实 | `migrations/078_m4_operator_derived_output_versions.sql`；`df_db/src/operator_recipe/derived_output_registration.rs` 存在 | 撤回 NEW；登记已有合同与下游只读入口 |
| 3 | 现状过期：spine 已落地 | 属实 | `df_db/src/unified_workflow.rs` 存在；077/080 的 dispatch 表存在 | 撤回 NEW；只写"下游只经统一入口消费"的新规则 |
| 4 | task primitives 未拍板 | 属实 | 模块 5 走 descriptor registry + action service；代码里无 task_primitives/TaskCoordinator | 承认现状，不造跨表 trait |
| 5 | `df_app` 最可能错 | 属实（同意） | `impl Database` 72 处、63 个文件，事务在 df_db；`df_mcp_server` 已依赖 `df_api_server`；operator 物化已有 port 模式 | 先做 `df_api_server` 内 app 模块；独立 crate 留作开放 ADR |
| 6 | `df_assets` 方向对，协议不是新的 | 部分 | `df_operator_materialization/src/artifact.rs` 已有 temp→sync→manifest→rename、legacy/target 双根 | 只把 store 抽成合同，一次迁一个写者 |
| 7 | 依赖规则一开就全红 | 属实 | `df_research`/`df_regime`/`df_agent_runtime` 依赖 `df_db`；`df_mcp_server` 依赖 `df_api_server`；`df_mcp_server/src/lib.rs:4158` 拼 `logs/operators` | 基线 + 棘轮；agents 按进程/DB 角色分 |
| 8 | agents 层分组错误（进程内 crate 与外部进程混在一起） | 属实 | Goal runner 用 PG checkpointer；MCP 用 `DatabaseProcessRole::Mcp`（`lib.rs:199`） | 按进程边界 + DB 角色重划 |
| 9 | 两库一致性缺 GC/intent/恢复/备份/根解析 | 属实 | 无 GC；`artifact.rs` 双根；078 只有 `registered` + 不可变触发器 | 补协议：隔离不删、宽限期、DB 恢复后冻结 GC、先备 DB 后备 Workspace、`(root_key, relative_path)` |
| 10 | 并发热路径缺失 | 属实 | `df_mcp_server/src/lib.rs:4162` 同步调 `materialize_workflow_v1`；`knowledge_ingestion.rs:51` 另有 `DOCLING_CONCURRENCY=1` | 补限流清单与长任务规则 |
| 11 | degraded 没有持久证据 | 属实 | 078 status 只允许 `registered` | degraded 落独立观测表 |
| 12 | 没有迁移切片/AR 映射，与 refactor 争授权 | 属实 | 未引用 AR-Sx.Wy | 每个组件挂 AR 工作包与退役日期 |
| 13 | Windows 上目录 rename 的语义没写 | 属实 | `artifact.rs` 处理 rename 冲突；架构按 POSIX 写 | 补 Windows rename 失败语义 |

## 3. 我不同意的点

1. **"锁内校验是对的"**：不对。代码现在是安全的，但锁内跑全量验链会把锁拖长；正确解是
   "便宜检查在锁内 + 贵证据在锁外 + expected-head CAS"，不是回到全锁内。
2. **"注册产物可派生"这条**：如果声明 git 历史是签名正文的真值，产物是可重建的；但现文档
   没声明，所以批评成立。处置是补声明，不是把产物删掉或改成"不可派生"。
3. **前端未覆盖**：不适用于 ARCH-0001 的范围（codist 是 CLI 工具）。
4. **D5 依赖 M4**：D5 是目标属性，当前靠人工评审记录；不应写成"机器门 100%"，但也不是不存在。

## 4. 改进方向（P0 / P1）

**P0（在 DRW-0004/0008 出图前定下来）**

1. **现状证据表**：ARCH 的每个组件、每条债、每个"已实现"都要带 `path:line` / migration / crate 依赖证据；
   机器可查引用存在。没有证据的"现状"不算。
2. **真值表与提交顺序**：git 历史 = 签名正文真值；注册产物 = 可重建但依赖 git、不得清理；
   提交顺序 = artifact（幂等）→ event（提交点）→ registry/OWNERS（可重建）；补 manual/HEAD/claims/baseline。
3. **并发不变量**：expected-head CAS；锁内只 append + head 比对；closure digest 绑 head seq；删 pid stale；
   写明 M3 只有督导 append，worker 只经 inbox 原子 rename。
4. **检查器契约**：`(block, findings, root)` → 上下文对象（events/head、registry、上一版产物、prd block、today）。
   这是代码形状变更，0004/0007/0008 都要按它出图。
5. **全量模块映射 + 层闭集修复**：42/42 模块；`domain+io` 拆成合法层。
6. **ADR 五段化**：gap/options/decision/owner/revisit；推翻条件必须可证伪。
7. **棘轮逾期记录**：898→1058、due rev16 vs rev18 不许静默改期。

**P1**

8. 时钟注入；9. 驱动优先级/冲突裁决；10. 事件 schema 演进（upcast/拒绝）；
11. `test_layers` 组件级 + 允许清单；12. M3 worker append 规则；13. 前端范围声明。

**DF 样例若要保留**

14. 按代码/迁移重建现状；撤回 derived/spine 的 NEW；`df_app` 降级为 `df_api_server` 内 app 模块；
15. task primitives 承认模块 5 现状；16. 依赖基线 + 棘轮；17. GC/备份/双根/Windows rename/degraded 协议。

## 5. 对架构环节本身的要求（最重要）

这次两份样例暴露的不是"文档写得不够细"，而是**架构的来源错了**：

- ARCH-0001 只读了自己的模块名，没读实现，所以真值表和锁机制写错。
- ARCH-0002 只读了计划，没读代码，所以把已落地的 derived/spine 当成 NEW，把未拍的 df_app 当成决策。

因此架构环节必须硬性要求：

1. **现状证据**：每个"现状"必须能指到代码/迁移/依赖图；机器校验引用存在（文件、行、migration 号）。
2. **差距与迁移**：目标态必须写"现状 → 目标 → 差距 → 迁移切片 → 退役日期"；没有差距分析就是摘要。
3. **评审先验事实**：评审第一问是"这是真的吗"，第二问才是"这好吗"；只读文档的架构直接驳回。
4. **反例优先**：每个组件边界至少举一个"会被它拒绝的坏图/坏改动"；举不出就是目录。
5. **代码接地成本**：架构阶段的时间主要花在读代码/迁移，不是写文档；这是这个环节的必要成本。

这五条要写进 REQ-82…88 的验收（非专家默认另见 REQ-89），否则"架构设计"会变成一份更长的摘要。

## 6. 下一步

- **rev2 已落（2026-11-02）**：P0 项已修（42/42 映射、层闭集、检查器 ctx、真值/提交顺序、
  expected-head CAS、ADR 五段、棘轮逾期、时钟、事件 schema）。仍未证事项见 `ARCH-0001` §12。
- 需求已落到 `docs/PRD-0001.rev16-architecture-requirements.md`（REQ-82…89），随 rev16 转成
  `reqdiscuss/codist/2026-11-02-architecture.md` 与 coverage 判定。
- `ARCH-0002-df` 只作失败样例归档；若还要第二份样例，按代码重写，不再以计划为唯一输入。
- 两份评审原文保留在 `arch/reviews/`（本机证据，含机器路径，不随仓库提交）；
  `response.md` 是清理后的记录。
