# ARCH-0002-df：dynamic_factor 的系统架构（样例）

> 状态：**样例，未注册**。2026-11-02。用途：拿一个真实的棕地项目检验「架构设计」这一环节，
> 并给 `ARCH-0001` 做对照。依据：`<DF仓库根>\doc\Plan` 的五份计划（phase1/phase2/
> architecture_refactoring/module4/module5）与 `harness/crates` 的 crate 清单。
> **评审状态（2026-11-02）**：Claude（opus/xhigh）评审 + 我的核对见 `arch/reviews/response.md`。
> 结论：**主要是计划摘要，且现状过期**——derived output 与 spine 已在代码里落地，task primitives
> 未拍板，`df_app` 是最可能错的决策。**本稿只作失败样例，不得作为 DF 施工输入**；重写必须先按
> 代码/迁移重建现状。
> 范围：dynamic_factor 平台本身；不展开到施工图。
> 说明：DF 的文档已经写了很多"应当怎样"；这份样例只在文档**没有拍板**的接缝上做决定，
> 其余部分只做收敛。**如果它只是复述文档，它就是失败的**——§11 自评里给出检验方式。

## 1. 这份架构要回答什么

1. 平台由哪些组件组成，哪些是合同、哪些是应用服务、哪些是适配器。
2. 数据库（事实索引）与 Workspace（大资产）的边界和一致性协议。
3. Agent、后台 worker、HTTP/MCP、Web 之间怎么并发与隔离。
4. 质量属性用什么场景与预算衡量（PIT 正确、可复现、可审计、worker 健康、迁移安全）。
5. 哪些是文档已定的决策（ADR），哪些是本文新拍的接缝（标注 NEW）。
6. 存量债怎么按棘轮还，谁负责、何时到期。

## 2. 驱动与质量属性

| # | 驱动 | 场景 | 预算 | 验证 |
|---|---|---|---|---|
| D1 | PIT 正确 | 任何研究/因子/回测只能看到当时可见的数据 | 0 条未来数据进入正式物化 | 因果反例 + typed time + gate |
| D2 | 可复现 | 同一 Dataset Version + recipe/protocol → 同一内容哈希 | 重跑哈希一致或等价摘要 | 重跑收据 |
| D3 | Agent 边界 | agent 只能通过 MCP/HTTP 提交意图，不能改 Rust/SQL/文件 | 0 条绕过路径 | DB 角色权限 + MCP 白名单 + 收据 |
| D4 | Worker 健康 | worker 退出/卡死/超时可见、可停、可恢复 | 任务不丢；停不下来可诊断 | 心跳/租约/watchdog/health |
| D5 | 迁移安全 | schema 变更可 preflight、可回滚、不在写入中途 | 0 次未演练的变更 | migration gate + rehearsal |
| D6 | 规模 | 10,000 条任务的首屏列表 | p95 < 500ms | 压测（文档已给） |
| D7 | 可审计 | 每个资产/状态/动作可追到事实与 hash | 0 个无来源状态 | 事实表 + manifest + 审计 |
| D8 | 可修改 | 加一个数据连接器/算子 primitive/MCP tool 的改动面 | ≤ 3 个 crate + 1 个合同 | 变更影响面统计 |
| D9 | 本地单机 | 单用户、本地 PostgreSQL、无云依赖 | 一条命令启动；无常驻云服务 | 安装/运行收据 |
| D10 | 多品种/多源 | 所有业务带 data_source_id/symbol/market_type | 0 条缺上下文 | schema + 查询门 |

**假设**：D6 是文档给的；其余预算待基准校准，校准前只作告警。

## 3. 组件（目标视图）

| 组件 | 层 | 职责 | 当前 crates |
|---|---|---|---|
| `contracts` | domain | 稳定 ID、DTO、错误分类、PIT 时间、Dataset/Operator/Factor 合同 | `df_core`、`df_data_contract`、`df_events`、`df_operator_domain` |
| `app` | application | 用例编排：ingest/publish/materialize/evaluate/factor/backtest/regime/query；事务、幂等、权限 | **NEW `df_app`**；现在散在 `df_api_server` handlers 与 `df_db` DAO |
| `db` | infra | PostgreSQL 仓储（按聚合拆）、migration、task claim、读模型 | `df_db`（拆分） |
| `assets` | infra | Workspace 路径、内容哈希、manifest、原子发布、GC | **NEW `df_assets`**；现在散在 `df_db`/`df_operator_materialization` |
| `ingest` | domain+infra | discover、raw snapshot、canonicalize、QA、release | `df_data_contract` 扩展 + `df_db` |
| `knowledge` | domain | 文档/chunk/检索/引用 | `df_knowledge`、`df_websearch` |
| `operators` | domain+infra | DSL、Primitive、Recipe、Materialization、G0–G7 门 | `df_formula_engine`、`df_operator_*` |
| `research` | domain | 研究证据链与引用 | `df_research` |
| `evaluation/factor/backtest/regime/model` | domain | 协议、因子门、回测、regime、模型 | `df_factor_gate`、`df_regime`、新增 |
| `tasks` | infra+domain | 领取/租约/心跳/取消/进度/协调器 | `df_workers`、`df_events`、**NEW task_primitives** |
| `agents` | adapter | OpenCode runtime、tools、prompt、context、Goal runner | `df_agent_runtime`、`df_agent_tools`、`df_prompts`、`df_context`、`df_chat_runtime` |
| `api` | adapter | Axum HTTP；薄 | `df_api_server` |
| `mcp` | adapter | rmcp tools；同一 DTO；薄 | `df_mcp_server`、`df_mcp_skill` |
| `config/llm/secrets` | infra | 配置三层、模型能力绑定、密钥 | `df_config`、`df_llm`、`df_secrets` |
| `web` | UI | Manager React；只消费 API | `opencode-manager-main`、`frontend` |
| `cli/tui` | adapter | 本地运维入口 | `df_cli`、`df_tui` |

**目标边界的三个含义**：

- `api`/`mcp` 只做协议适配与错误映射；**同一用例只写一次**，在 `app`。今天 HTTP 与 MCP 各自拼 DAO 的地方要收敛。
- `db` 只按聚合提供仓储；`Database` 大对象逐步退化为"连接 + 仓储入口"，不再是 72 个 impl 的杂货铺。
- `assets` 是唯一写 Workspace 的组件；业务模块只拿 `artifact_ref`，不自己拼路径。

## 4. 依赖规则

**允许**：`api/mcp/workers/agents → app → contracts / db / assets / domain`；`domain → contracts`；`infra → contracts`；`web → api`；`agents` 只经 MCP/HTTP，不直接依赖 `db`/`assets`。

**禁止**：
1. `contracts` 依赖 `db`、`axum`、`rmcp`、`polars`。
2. `api`/`mcp` 直接写 SQL 或拼 Workspace 路径。
3. `db` 依赖 `api`/`mcp`/`agent_runtime`。
4. `domain` 直接读文件系统或发网络请求（连接器/LLM 由 `infra`/adapter 注入）。
5. 业务模块自己实现第二套状态机或第二套任务表。
6. agent 进程持有 DB 凭据或 Workspace 写权限。

**判据**：这些规则用 crate 依赖图 + lint 检查证明，不靠文档。

## 5. 真值与两库一致性（本文拍板的接缝）

- **DB 是事实索引**：实体元数据、版本、血缘、状态、QA 摘要、任务、Goal、审计。
- **Workspace 是大资产**：raw snapshot、canonical Parquet、物化序列、回测中间产物、模型矩阵、报告附件。DB 只存 `relative_path + content_hash + schema_version + producer_task`。
- **发布协议（NEW）**：写临时目录 → fsync → 写 manifest（逐文件 hash）→ 原子 rename → DB 事务登记 artifact（含 hash）→ 提交。DB 提交失败 → 资产成为孤儿，由 GC 回收；DB 有记录但文件缺失 → 读面 fail-closed 并标 `degraded`，不得静默跳过。
- **没有分布式事务**：一致性靠内容哈希 + manifest + 对账任务；允许短暂"资产在、索引未在"，不允许"索引在、资产不在"被当成正常。
- **Raw 不可变，derived 版本化**：每次正式入库产生不可变 Dataset Version；源文件变化建新版本，不覆盖。
- **Derived output 身份（NEW）**：物化提交时原子登记 derived output version（输入 version ref 与输出 ref 分权），下游只按 output version 消费；不得把输入列改称输出，也不得让模块 5 另造平行查询层。

## 6. 并发与失败模型

- **任务领取**：单条 SQL `FOR UPDATE SKIP LOCKED` + owner/epoch fencing；心跳续租；租约过期可被回收；watchdog 检测卡死；重试有上限；毒丸进终态。
- **全局并发**：`TaskCoordinator` 强制全局上限（文档给的是 2）；按任务类型再分小上限；拒绝无上限的 `spawn`。
- **事务边界**：DB 事务只包 DB 写；LLM/网络/子进程/Polars 大计算**不在事务内**；长任务用任务状态 + 检查点，不用长事务。
- **资产写**：单写者（任务持有 artifact 路径）；临时目录 + 原子 rename；manifest 最后写；取消时清理临时目录，已发布资产不回滚（由新版本覆盖）。
- **读模型**：实时有界 SQL 聚合优先；列表 ≤100、事件 ≤200；keyset cursor；快照/水位/新鲜度/降级字段；**只有压测证明 p95 不达标才物化投影**，且投影必须可全量重建。
- **迁移**：app 与 migrator 分权；preflight/rehearsal/fenced apply；迁移期间禁止业务写；回滚脚本与演练收据。
- **失败**：DB 不可用 → 503 + 明确 Problem；资产缺失 → 该 run 失败并标 degraded，不返回空列表；worker 崩 → 任务回收；Goal runner 崩 → checkpoint 恢复，不重跑已完成步骤。

## 7. 扩展点

| 扩展点 | 契约 | 加一个的代价 | 当前消费者 |
|---|---|---|---|
| 数据连接器 | `Connector` trait：discover/read/stat | 1 crate + 1 合同 | 本地 CSV/Parquet |
| Canonical 数据类型 | `DataContract` 版本化 | 1 合同 + QA 规则 | Bar/Tick/L1/sidecar |
| Operator Primitive | `Primitive` 注册 + 纯函数 | 1 crate + gate | `df_formula_engine` |
| Recipe/Family | `RecipeTemplate` 版本化 | 1 合同 + 样例 | `df_operator_*` |
| QA 规则 | 版本化规则 + fail/warn/info | 1 规则 + fixture | ingest |
| MCP tool | 稳定 JSON schema + 错误分类 | 1 tool + 1 e2e | `df_mcp_server` |
| API route | Problem envelope + Zod/TS | 1 handler + 1 contract test | `df_api_server` |
| 模型能力 | provider/model/capability 绑定 | 配置 + 1 适配 | `df_llm` |
| 通知源 | 统一 notification 合同 | 1 分支 + 1 测试 | 5 路已接，模块 4 待接 |
| 任务类型 | `TaskType` + 状态映射 + 动作 | 1 adapter | `df_workers` |

**规则**：每个扩展点至少一条 producer/consumer 严格解析测试；没有消费者的扩展点不加。

## 8. ADR

| ADR | 决策 | 来源 | 推翻条件 |
|---|---|---|---|
| ADR-001 | DB 存事实索引，Workspace 存大资产，不把大资产写 BLOB | phase2 §3.2 | 资产规模/事务需求证明必须入库 |
| ADR-002 | Agent 负责意图，确定性后端负责事实；agent 不直接改 DB/文件 | phase2 §3.3 | 不推翻；只允许受控工具扩权 |
| ADR-003 | Raw 不可变，derived 版本化；一切结果绑定 Dataset Version + 协议版本 | phase2 §3.4 | 不推翻 |
| ADR-004 | 因果边界 fail-closed；PIT 用 typed time，不用字符串比较 | phase2 §3.5 + refactor A-08 | 不推翻 |
| ADR-005 | 脊柱统一、实现分离：通知/状态投影/查询层统一，存储不统一 | phase2 §21 | 业务语义收敛到可共享时才统一存储 |
| ADR-006 | **NEW**：新增 `df_app` 应用服务层；API/MCP 只做适配 | 本文 | 若用例天然只有一种入口，可合并 |
| ADR-007 | **NEW**：新增 `df_assets`；Workspace 写入只经它，原子发布 + manifest | 本文 | 若平台改为对象存储，换实现不换合同 |
| ADR-008 | **NEW**：物化提交原子登记 derived output version；输入/输出 ref 分权 | phase2 §21.2.3 的未决项 | 模块 5 有更强身份模型时替换 |
| ADR-009 | 任务原语统一（heartbeat/cancel/progress）+ 全局 coordinator；不建第二套队列 | phase2 §21.3 | 规模证明单队列不足 |
| ADR-010 | 读模型先用有界 SQL；只有 p95 证据才物化投影 | module5 §5.1 | 压测不达标 |
| ADR-011 | OpenCode 只做薄插件；长 Goal 由外置 runner + checkpoint 编排；不接管业务状态 | phase2 §4.2 | 不推翻 |
| ADR-012 | migration 独立门禁；app/migrator 分权；迁移期间禁写 | refactor §1.3 | 不推翻 |

## 9. 债与棘轮

| 债 | 现状 | 目标 | owner | 到期 |
|---|---|---|---|---|
| `df_db` 上帝对象 | `Database` 72 个 impl | 按聚合拆仓储，`Database` 只留连接/入口 | 待定 | 分阶段 |
| 5 套状态机 | workflow/knowledge/research/operator/wiki | 统一只读投影 `unified_workflow_status`；存储不动 | 待定 | 立即 |
| DTO/record 混用 | 状态/错误由文案推导 | contract crate + 严格解析 | 待定 | Stage 1/3 |
| 20 条 PG 测试红灯 | 门禁不可信 | 逐项分类、隔离 job、最近成功证据 | 待定 | Stage 0 |
| async 中 blocking IO | worker/工具路径 | spawn_blocking 边界 + 取消 | 待定 | Stage 4 |
| PIT 字符串时间 | 比较字符串 | typed time + 显式 T | 待定 | Stage 4 |
| worker 监督 | 退出/health 闭环不足 | JoinHandle/watchdog/degraded | 待定 | Stage 0/4 |
| 46 个生成 schema 漂移 | 手写与生成链不一致 | owner + golden + 版本策略 | 待定 | Stage 1 |
| 任务原语重复 | 各模块各自 heartbeat/cancel | trait + coordinator | 待定 | 模块 5 前 |
| 通知脊柱缺模块 4 | Goal 完成无法通知 runner | 第 6 分支 + 测试 | 待定 | 模块 4 收口后 |
| 输出 Dataset 身份缺失 | 只有输入 ref | derived output version | 待定 | 模块 5 前 |

## 10. 与图纸/施工的关系

- 每张施工图钉本架构的 revision；新增 crate/模块必须先在架构里登记。
- 图的 `write_set`/`forbidden_set` 必须落在架构的组件边界内；跨边界改动要说明。
- 架构变更走 ADR + 影响面：受影响的图标记失效并复验。
- 棕地不回改已完成事实；架构描述"现状 + 目标 + 迁移棘轮"。

## 11. 自评：这份样例可能假在哪里

1. **复述风险**：DF 文档已经写了很多原则；如果这份样例只是把它们抄成组件表，它没有价值。
   检验：它是否在文档未拍板的五处做了决定——`df_app`、`df_assets`、输出 Dataset 身份、
   任务原语归属、脊柱的实现边界。如果这五处都是"按文档"，它就是摘要。
2. **目标 crate 图可能过重**：新增 `df_app`/`df_assets`、拆 `df_db` 是大改；必须走 R1 棘轮，
   不能 big-bang。样例没有给出分期迁移的每一步，这是下一层施工图的事。
3. **两库一致性是最终一致**：没有分布式事务；"资产在、索引未在"的窗口靠 GC/对账；
   "索引在、资产不在"必须 fail-closed，但检测依赖 manifest 校验，读路径成本会上升。
4. **预算只信了一条**：p95 500ms/10k 来自文档；其余是拍的。
5. **并发模型对 agent/goal 仍偏弱**：worker 的租约/epoch 清楚，但 agent session、Goal runner、
   API 写、后台任务四者之间的取消/检查点/幂等没有完全展开。
6. **脊柱可能变成新上帝**：统一通知/状态/查询很容易长出 `WHEN source_type=...` 分支；
   必须只读、有界、版本化，且允许各模块保留自己的写模型。
7. **前端没覆盖**：Web 只当消费者；Zod/查询状态/错误呈现没有设计。
8. **棕地迁移未证明**：样例没有证明"先做哪一步、旧路径怎么退役"；没有退役日期就是双路径。

**证伪测试**：

- 拿它去评审，能否指出至少 3 处"这只是文档复述"？能 → 需要把五处接缝写得更硬。
- 新增一个数据连接器，是否只动 1 个 crate + 1 个合同？不能 → 扩展点坏。
- 物化提交崩溃（文件在、DB 未提交；DB 已提交、文件缺失）是否都能被判成明确状态？
- 输出 Dataset 身份能否让模块 5 只查一个入口、不另造查询层？
- 10k 任务首屏 p95 是否能在不物化的情况下达标？不能 → 读模型决策要改。

## 12. 开放问题

1. `df_app` 是独立 crate，还是先做 `df_api_server::app` 模块再抽？
2. `df_assets` 与 `df_db` 的边界：artifact 元数据归谁？路径合同归谁？
3. 输出 Dataset 身份：`dataset_versions` 加 role 列，还是单独的 derived 表？
4. 任务原语 trait 放 `df_db` 还是 `df_workers`？谁持有 coordinator？
5. 通知脊柱：只读 view、物化表，还是 service？模块 4 的第 6 分支怎么接？
6. Agent 不能直连 DB：靠 DB 角色权限、进程隔离，还是两者都要？
7. 迁移门禁的 owner 与演练环境：本地单机怎么 rehearsal？
