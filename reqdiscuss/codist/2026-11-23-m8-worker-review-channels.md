# M8：Worker 标准工具化、架构与代码评审收口、四层账本投影与统一通道适配（2026-11-23）

> **修订记录 rev2（2026-11-23）**：按操作员对 A1–A5 的裁决修订五处——① 里程碑双向置换写全（M8↔M9 对调 + M9 旧 scope 作废 + REQ 全量重映射）；② 老里程碑 REQ 一律不动，兼容增量全部立新 REQ（REQ-158 起），只对 REQ-06 / REQ-12 / REQ-14 / REQ-17 / REQ-142 / REQ-143 这 **6 条（四组）**做原地修订；③ 评审题面用 `rubric.lenses`（可选题面段）承载，不升 `@3`、不改 `coverage` 四面；④ code 的 `delta` 以「同一任务本次派发内上一份已落盘报告」为前序基准，不建代码注册表；⑤ `--type code --artifact <code-bundle.json>` 为唯一签名，`--task` 只是便捷定位。

来源：操作员 2026-11-23 需求讨论与三项拍板确认 + A1–A5 裁决 + `prd/PRD-0001.md` rev36 冲突对照审查 + M7/M7B 收口实录。

操作员本轮核心要求与三项拍板决策：
1. **里程碑排期调整（拍板 1）**：原计划 M8 的常驻自动 tick 督导运行时（`REQ-08`、`REQ-11` 等）顺延至 **M9**；**M8** 调整为「Worker 标准工具化 + 架构与代码评审最终完善 + 四层机器账本投影 + Worker/Reviewer 统一配置与薄通道适配器（含 `agy`）+ 低代价 Worker 进度监听与完工通知占位」，并顺手收掉 M7B 顺延的 `M8-NEXT-ALIGN`。
2. **写集红线调整**：**一律不加「允许写集（write allowlist）」，只保留「禁止写集（write denylist）」**。前序多轮实验证明一旦设置允许写集，Worker 在拆文件控行数、补测试夹具或修关联引用时会遭遇大量误伤阻塞；只保留越权对象的禁止写集即可兜住安全边界。
3. **代码轮内自审上限持久化（拍板 2）**：Worker 轮内调 `codist.review` 修 findings 的循环设硬上限，写入持久化配置（`max_self_review_rounds`），默认值为 `3`；达上限仍未清零 P0/P1 或发起 `argue` 则停手交回督导。
4. **全局统一配置路径（拍板 3）**：默认采用用户主目录 `~/.codist/agents.json`（支持 `CODIST_HOME` 环境变量覆盖，项目内 `.codist/agents.json` 可选局部覆盖），一次配置跨项目永久生效。
5. **新增低代价监听与通知需求**：加入低开销的 Worker 运行进度监听，以及运行结束后的标准完工通知（M9 督导自动消费部分在 M8 留好标准接缝占位）。

本文件为 PRD 升版（rev37）输入源：每个 `##` 小节对应一个锚点（`codist/2026-11-23-m8-worker-review-channels#NN`），正式 REQ 编号与修订在 PRD 升版时统一编排。

## 来源、里程碑重排与明确不做的部分（不是需求）

- **里程碑重排决定**：现行计划把督导自动循环排在代码评审之前，导致督导在缺代码标准评审闭环时无法独立验收代码任务；因此将原 M8 督导自动调度（`REQ-08`、`REQ-11`）顺延至 **M9**，M8 集中打透 Worker 标准入口、Arch/Code 评审完备化、四层账本机器视图、进度监听/完工通知占位与统一通道薄适配器（含 `agy`）。

- **M8 ↔ M9 双向置换（本次重排的完整形态，不只是「tick 挪走」）**：现行 `docs/plan.milestones.json` 里 **M9 就是「代码三遍评审」**（REQ-12/13/14/16/17 的归属），而本轮要废除三遍评审。因此这次是**对调**，两边都要重写：

  | REQ | 现行归属 | 新归属 | 处置 |
  |---|---|---|---|
  | `REQ-08`、`REQ-11`（tick、预算、裁决、repair、会话交接） | M8 | **M9** | 原样迁移；M9 的 `scope / from_state / to_state` 重写为「督导自动运行时」 |
  | `REQ-12`（评审流程） | M9 | **M8** | 原地改写为「本地预筛 + 单次三透镜 + `delta` 锁焦」（对应 `#03`） |
  | `REQ-13`（已确认架构规则清单） | M9 | **M8** | 语义完整保留，接入 `arch` 透镜 |
  | `REQ-14`、`REQ-17`（`review.jsonl` 真值与校验器） | M9 | **M8** | 原地改写为 `codist/review@2` 口径（对应 `#04`），不删号 |
  | `REQ-16`（`undeclared` 越界变化必审） | M9 | **M8** | 语义完整保留，接入 `break` 透镜 |
  | 本轮新增 `REQ-158`…`REQ-168`（**11 条**） | — | **M8** | 见 `#11` 的编号草案表 |

  迁移后 **M9 不再持有任何评审 REQ**，M8 不再持有任何 tick REQ；两侧的 `scope / from_state / to_state` 都必须重写，不能只删一侧。

- **明确不做：允许写集（write allowlist）门禁**：严禁在派工合同、沙箱参数或提交门禁中引入「允许写集」白名单预拦截或越出白名单即拒收；历史实验已反复证明允许写集会导致合法拆模块、补夹具与修测试时大规模阻塞。本仓只维护受保护路径的「禁止写集（write denylist）」。
- **明确不做：四份独立可写账本真值文件**：四层账本只做基于单一只追加事件流与受管债务表的只读机器投影，不新建允许人工或 Worker 直接手改的第二套状态文件，避免违背 `REQ-01` 单一权威来源。
- **明确不做：重型插件框架或常驻消息总线**：通道扩展只用两方法薄适配器与参数化 CLI 模板实现，不做动态第三方插件发现中心；Worker 进度监听与完工通知只走流式文件 `mtime/size` 与原子文件信箱加回调窄接口占位，不在 M8 引入后台守护进程或消息中间件。
- **暂缓至 M9**：督导常驻自动 tick 循环、自动读取完工信箱唤醒下一棒派工及自动预算跳闸恢复（M8 只交付标准通知单落盘与 `SupervisorNotifier` 占位接缝）。

## 架构评审护城河升级：面向薄弱基础用户的五条实质判据

面向编程与架构设计经验薄弱的目标用户，架构评审不能只检查字段是否填满，必须在**现行 `REQ-134` 的双线题面之上**固化五条防 AI 把架构搞乱的实质护城河判据。**承载方式**：五条判据写进评审题面段 `rubric`（`src/codist/review_schema.py:620` 的 `_validate_rubric` 已支持可选题面段容器，未知键不拒），由新 REQ 声明；**不改 `REQ-134` 正文**（M6 已收口，见 `#11`）。

- **零人工闭环与真可用（AI 交付即能跑）**：必须核查架构是否明确定义了「真实入口 → 核心业务逻辑 → 真实本地存储」的全自动端到端冒烟验证闭环，外部不稳定第三方依赖是否被窄 `adapter` 隔离从而使主干逻辑可离线全自动验证；凡核心验收依赖人工肉眼点检、或用内存假数据冒充主链路跑通的，按 P1 打回。
- **窄口平铺与反过度抽象**：严禁在没有明确近期变化源时预造插件注册中心、抽象工厂、动态规则引擎或多层包装（犯者按过度工程判 P1）；真正的「可扩展可插拔」只要求在确有多实现处（如多模型通道）定义单层窄接口并平铺薄实现；真正的「易变可配置」只要求把会变动的阈值、上限、开关与外部命令参数收敛进单一类型化配置并在启动时校验，禁止散落魔法常量。
- **主流简洁技术栈与禁重复造轮子**：标准库或主流成熟库二十行内能解决的通用问题（CLI 解析、结构校验、存储访问、迁移、重试退避等）自研造轮子的判 P1；同一职责并存两套重叠库的判 P1；优先选用概念最少、AI 语料最熟的主流简洁技术栈以提高后续代码一次交付可用率。
- **并发量级对位**：核对 `drivers` 声明的真实并发规模与共享写状态——单机低并发场景引入分布式锁、消息队列或拆微服务的判 P1（无谓复杂）；存在多请求或多任务并发写却缺少事务边界、唯一约束或锁/CAS 保护的判 P0 或 P1（数据损坏风险）。
- **AI 施工切片友好度**：核查纯计算（`domain`）与副作用读写（`io / adapter`）是否分离，是否存在职责过宽、施工中注定迅速突破单文件行数高水位的「上帝模块」。
- **判据草稿**：c1 新 REQ 把上述五条判据写进 `rubric.lenses.arch` 的题面（additive，不改 `REQ-134` 正文）；c2 架构草稿缺失自动冒烟闭环或无故预造抽象框架时，题面规则要求产出带模块/设计点证据的 P1 finding；c3 明确禁止评审者基于无证据假设要求增加额外抽象层。

## 代码评审高效化：零 Token 机器预筛、单次三透镜必答与增量锁焦复审

废除原 `REQ-12` 成本翻三倍且易挂死超时的「三次串行独立 LLM 评审调用（`biz → break → arch`）」，在丝毫不放松架构纪律遵循与影响面核查的前提下，改为三段高效流程：

- **本地零 Token 机器预筛（门禁红则不调 LLM）**：执行 `codist.review run --type code` 时，工具先在本地运行确定性检查产出 `code_facts`（含 `changed - declared = undeclared` 改动对比、`arch check` 文件行数棘轮/跨层 import/未登记模块/读钟扫描、以及任务测试收据退出码与摘要核对；**评审者会话本身严禁运行测试套件以防进程挂死**）。任一本地硬门禁未过直接失败返回供 Worker 先修，零 LLM 消耗。
- **首轮（`mode=baseline`）单次调用三透镜结构化必答**：同一次 LLM 调用内，报告 `rubric.lenses` 必须分设 `biz`、`break`、`arch` 三栏独立作答并附代码行号、REQ/AC 或架构规则证据，缺任一栏校验器拒收报告。**承载方式**：`lenses` 放进既有可选题面段 `rubric`（`review_schema.py:620` 已支持容器级校验，未知键不拒），**仅在 `type=code` 时强制三栏必填**；不升 `codist/review@3`、不改 `coverage` 的四面（`anchors/req_refs/ac_refs/tasks`）与 `coverage.lines`，现有 45 份 `@2` 报告零改动兼容：
  1. `biz` 透镜核对任务认领的 `REQ/AC` 与测试真实断言，识别假测试、漏条件与空壳接线；
  2. `break` 透镜核对完整 diff、并发/异常/资源边界与邻近调用方；当机器算出的 `undeclared` 非空时必须显式核查是否波及周边契约并给出结论或 finding（保留 `REQ-16` 越界审查能力，但绝不把 `declared` 当允许写集阻断写入）；
  3. `arch` 透镜对照已确认的项目架构纪律清单（保留 `REQ-13`，清单未确认则硬阻塞）及已注册 `ARCH` 的分层、选型、配置化约束逐条核查，finding 必填合法 `rule` 编号，且禁止为低概率假设要求加抽象层。
- **修后复审（`mode=delta`）锁焦收敛**：同一任务第 2 轮及之后的评审只聚焦「上一轮未关闭 findings + 本轮增量 diff + 最新 `code_facts`」；评审者只允许核销旧项或针对本轮新改动引入的缺陷提单，对未改动旧代码不得新增非 P0 阻塞项，防止多轮评审发散自锁。
- **`code` 的「上一版」定义（否则 `delta` 无法成立）**：**不建代码注册表**，以前序报告为基准——同一任务、本次派发内已落盘的上一份 `@2` 报告即前序：首轮 `rev=1, mode=baseline`；第 k≥2 轮 `rev=k, mode=delta`，并在 `input.materials` 中绑定 `prior_report` 与 `delta_diff` 两个材料的 sha256。相应地要改掉 `src/codist/review_schema.py:340` 现存的「代码 `mode` 恒为 `baseline`」表述与依托它的断言。
- **判据草稿**：c1 本地 `arch check` 或证据核对失败时，`review run --type code` 不发起任何通道调用并直接报错退出；c2 首轮报告缺 `rubric.lenses` 的 `biz/break/arch` 任一栏，或 `undeclared` 非空未作核查说明 → `review check` 拒收；c3 `delta` 模式对未改动旧行新增 P1 → 校验器拒收；c4 评审全程只读且不执行测试命令；c5 同一任务第 k 轮报告的 `rev=k`、`mode=delta`，且 `input.materials` 同时含 `prior_report` 与 `delta_diff` 的 sha256。

## 代码评审报告契约与结论门统一

消除现行 PRD 中旧 `REQ-14`、`REQ-17`（要求 `reviews/<id>/review.jsonl` 逐行事件格式）与 M6 已落地的 `REQ-127`、`REQ-130`、`REQ-131`（`codist/review@2` 单文件 JSON 报告与三道门）的内部冲突：

- **报告格式全面收敛至 `codist/review@2`**：废除未实现的 `review.jsonl` 契约（现行仓内 `reviews/` 下 `review.jsonl` 实际为 0 份，属纯文本层面的处置）；`type=code` 与前四阶段（`prd / arch / milestones / drawing`）共用同一份 `codist/review@2` JSON 结构、64 KB 体积上限、输入哈希绑定与 `stale` 失效判定（受审代码或任务证据改动后旧报告立即判 `stale`）。
- **`type=code` 的受审对象是确定性任务清单 `code-bundle.json`**：本地预筛生成 `dispatch/<图>/<任务>/code-bundle.json`，内含受审文件哈希集、diff 哈希与 `code_facts`；改一行代码即改变 bundle 字节 → 报告自动 `stale`。命令统一走既有签名 `codist.review run --type code --artifact <该文件路径>`（`--task <id>` 只是定位该文件的可选便捷参数，不是新签名）。
- **findings 分级与放行规则完全一致**：P0/P1 未清零一律阻塞任务提交验收；P2 不阻塞当前任务通过（结论可为 `pass-with-notes`），但必须按统一移交契约交由督导登记入收口债务表（带 owner 与到期里程碑），严禁静默丢弃或自行降级为 P3；争议申诉（`argue`）与督导豁免（`waive`）沿用同一套状态流转。
- **判据草稿**：c1 `type=code` 报告由统一 `review check` 校验，修改任一受审文件（bundle 哈希变化）后原报告判 `stale` 拒放行；c2 含未清 P0/P1 时拒绝验收；c3 仅含 P2 且完成移交登记时允许 `pass-with-notes` 收口任务。

## 代码 Worker 轮内标准自审闭环与可配置上限

修订现行 `REQ-06`、`REQ-142`、`REQ-143` 中「代码 Worker 提交时 `review=pending`、等督导事后调评审」的双轨特例，使五类任务闭环方式彻底统一（**这四组、共 6 条 REQ 是本轮唯一的原地修订，走 `kind:align` + `retires[]`**；`REQ-06` 的「施工串联不并行 / 依赖门槛是 `accepted`」主干保留不动）：

- **代码阶段轮内直接调标准评审工具**：代码 Worker 完成编码与本地测试验证后，在当前会话轮内直接以标准工具形式调用 `codist.review run --type code --artifact dispatch/<图>/<任务>/code-bundle.json`，等待评审报告落盘；若存在 P0/P1 findings，则在轮内修复并再次调用 `review run`（自动走 `delta` 锁焦复审），循环直至 P0/P1 清零后再执行 `submit` 提交收据。
- **轮内自审轮次上限持久化配置（默认 `3`）**：在统一配置文件 `agents.json` 中设立 `max_self_review_rounds`（正整数，默认值 `3`）。当单次派发内的自审次数达到该上限仍未清零 P0/P1，或 Worker 对某条 finding 发起 `argue`，或遇到图纸缺口发起 `propose(repair | fix-only | continue)` 时，工具与 Worker 必须立即停止继续轮内重审，封存当前代码、报告与收据并退出，交由督导裁决。
- **保留督导独立发评审的能力**：轮内自审是**代码的默认路径**，不是唯一路径；督导仍可对已完成任务独立发一次评审派工（`REQ-06` 的串联链不删），否则会失去事后审计点。
- **权限边界保持不变**：Worker 只允许调用评审的 `run / check / status / argue` 子命令，禁止调用 `waive`，禁止直接篡改评审报告、图纸或账本（归入禁止写集）。
- **判据草稿**：c1 代码 Worker 在轮内完成自审且 P0/P1=0 时可直接 `submit` 并获验收放行；c2 未附有效 `@2` 评审报告且无合法升级事由直接 `submit` → 拒收；c3 自审达 `max_self_review_rounds`（默认 3，修改配置后按新值生效）仍为 `fail` 时，第 `N+1` 次轮内 `review run` 被拒并生成超限转交状态。

## Worker 标准工具化与阶段最小上下文切片

将 Worker 补齐为督导在全部阶段均可一键调用的标准 CLI 工具（**新增 `src/codist/worker.py`，入口 `codist.worker`**；不叫 `worker_runtime`，避免两套入口），并收掉 M7B 顺延的 `codist.next` 待对齐路由缺口（`M8-NEXT-ALIGN`）。本轮能力**立新 REQ，不扩充 `REQ-140 / REQ-141 / REQ-147 / REQ-152`**（M6/M7 已收口，见 `#11`）：

- **统一标准入口与 `next` 三轴驱动**：督导调用 `codist.worker run` 时，工具直接调用 `codist.next` 获取当前权威三轴（`worker_type`、`artifact_kind`、`stage`）及目标任务（含上游修订触发的 `kind:align` 对齐任务），无需人工手写一次性派发脚本或手工拼装提示词。
- **按阶段自动裁剪最小权威依据包**：
  1. `requirements`（PRD 阶段）：只注入未判定/变更的 `reqdiscuss` 锚点、当前 PRD 摘要与覆盖缺口；
  2. `arch`（架构阶段）：只注入已注册 PRD 摘要、现行 ARCH 与仓库目录扫描事实；
  3. `management`（里程碑与图纸阶段）：里程碑注入已注册 PRD + ARCH 摘要；图纸只注入归属本里程碑的 PRD 切片、ARCH 模块表与图纸骨架；
  4. `code`（代码与对齐施工阶段）：只注入账本 L1/L2 紧凑视图、`current_task` 单任务切片及关联的 `REQ/AC` 与架构模块约束，绝不将数千行整张图纸塞入上下文。
- **只守禁止写集，不设允许写集**：派发前记录受保护禁区（`ledger/**`、`**/REGISTRY.json`、已注册制品确认块等禁止写集）快照，收尾核查禁区零越权修改；对工作区内新增或修改的业务代码、拆分模块与测试夹具不做任何白名单阻拦。
- **判据草稿**：c1 PRD、Arch、Milestone、Drawing、Code（含 `kind:align`）在假通道夹具下均可通过 `codist.worker run` 标准命令跑通；c2 `code` 输入包不含非当前任务的其他任务正文；c3 自由新建辅助模块与测试文件顺利放行，改动禁止写集文件被精确拦截并留痕。

## 低代价 Worker 进度监听与完工通知督导占位

在不引入守护进程、不增加额外 LLM Token 消耗的前提下，提供 Worker 运行期实时进度可见性与终态自动通知督导的标准接缝：

- **基于流式落盘与 `mtime/size` 的廉价进度监听**：通道适配器执行 Worker 时，实时将输出流追加落盘至运行目录日志，并在阶段切换（启动、执行中、第 k 轮自审、收尾结束）及流增量写入时原子更新极小状态文件 `status.json`（含 `run_id`、`task_id`、`worker_type`、`channel`、`model`、`phase`、`self_review_round`、`started_at`、`updated_at`、`stream_bytes`、`last_activity`）。提供 `codist.worker status`（单次查询）与 `codist.worker watch`（按 `mtime / size` 与文件尾部增量轮询等待），严禁整文件反复解析大 JSON。
- **标准完工通知信封与督导回调占位（M9 接缝）**：无论 Worker 以何种终态退出（`ready_to_accept`、`max_rounds_reached`、`argue_pending`、`propose_pending`、`channel_deferred`、`failed`、`timed_out`），收尾层必须原子写入标准完工通知单（如 `run/inbox/<run_id>.done.json`，包含终态分类、耗时、收据与评审报告路径、建议督导下一步动作），并调用窄接口 `SupervisorNotifier`；M8 提供默认文件信箱实现与可选配置的本地命令回调占位（缺省空操作），供 M9 督导自动循环直接消费。
- **可用 `agy --json-schema` 直接定终态**：`agy` 支持 `--json-schema`（实测 `agy --help`），让通道直接产出终态信封，比适配器猜终态可靠；`codex` / `dsh` 无法结构化输出时由适配器按退出码 + 收据文件推断。
- **判据草稿**：c1 Worker 执行期间调用 `codist.worker status` 仅靠 `status.json` 与流日志 `mtime/size` 返回实时阶段与当前自审轮次，零 Token 开销；c2 正常完工、达自审上限、超时异常三类终态均原子产出合法的 `.done.json` 通知信封；c3 配置本地回调命令占位时在终态准确触发一次，未配置时不报错无阻塞。

## 四层机器账本投影视图：极省上下文的按需读取面

账本读取面专为机器/AI 节省上下文 Token 设计（人类可读性不作要求），在严格保持 `REQ-01` 单一事件流权威真值的前提下，通过 `codist.ledger view --tier 1..4` 与按需查询提供四层紧凑机器投影。**本轮能力立新 REQ，不改 `REQ-40` / `REQ-47` 正文**（M1/M3 已收口，见 `#11`）：

- **第一层（L1 当前态速览，默认每次派发内联）**：极简紧凑 JSON（目标 ≤1 KB），只输出当前里程碑、阶段、上游有效 pin、`active_drawing`、`current_task`（目标摘要、禁止写集路径、已尝试次数、自审轮次上限与当前轮次）及活跃门禁阻塞码；普通任务下 Agent 只看 L1 即可直接开工。
- **第二层（L2 滚动特殊提示，活跃时自动附带、结案即滚出）**：动态滚动聚合「当前必须让 Agent 知晓的跨步特殊上下文」，包括：①当前生效中的人工授权/门禁绕过（`override / grant / waiver`）；②操作员指示先跳过、待某任务完成后再回头补做的暂缓任务（新 REQ 为 `deferred` 增可选 `resume_after` 任务依赖字段，依赖任务一验收即在 L1/L2 高亮提示恢复）；③未结案的 `note(affects_current=true)`（该字段 `src/codist/flow.py:135` 已存在，无需新增）与上轮失败原因摘要。一旦对应事项完成、恢复或过期失效，立即从 L2 滚出归入历史，平时无特殊项时占 0 Token。
- **第三层（L3 历史考古检索，默认不加载）**：平时不进任何提示词；仅在 Agent 研判需要追溯历史来由时主动调用 `codist.ledger query`（支持按 `--task`、`--object`、`--type`、`--since-seq` 过滤），返回紧凑事件摘要与外部归档收据路径，禁止直接整本读取 `.jsonl` 段文件。
- **第四层（L4 里程碑收口清债台账，仅 `stage=close` 加载）**：在里程碑准备收口关闭时只读汇总全部待决欠账（`P2` 评审债、带期 `P3`、ARCH 双锚三表到期项、`REVIEW-DEBT`、`RUN-DEBT`、教学债及尚未恢复的 `deferred` 任务），生成结构化清债清单供督导交操作员决定「立即清债 / 延期挂账 / 显式豁免」。
- **判据草稿**：c1 四层视图完全由账本事件与既有受管债务表确定性派生，删掉任何缓存重算结果逐字节一致；c2 带 `resume_after` 的跳过任务在目标任务完成前后正确切换 L2 提示状态，完成后从 L2 滚出；c3 L3 查询按过滤条件精确返回且不扫无关归档正文；c4 `stage=close` 时 L4 零遗漏汇总全部六类债务与未恢复跳过项。
- **待拍板（不阻塞本轮修订）**：L3/L4 的唯一消费者是 M9 的督导循环与收口轮；可考虑 L1/L2 留 M8、L3/L4 随 tick 一起进 M9，以免 M8 建完没有消费者。

## Worker 精巧教学引导：合法骨架预填、60 行作战卡与防误导安全阀

针对前序实验中 Worker 常因不清楚 JSON 契约与仓库规则而「先瞎猜硬干、撞校验器和评审后再返工」的痛点，采用精巧轻量的三件套引导，宁可覆盖不完美，绝不因复杂说教把 Agent 带入歧途造成阻塞。**本轮能力立新 REQ，不改 `REQ-152` 正文**（M7 已收口）：

- **派发前自动生成合法 `.skeleton` 骨架**：在派发需产出机器块草稿（PRD / ARCH / 里程碑 / 图纸）或收据的任务时，工具直接从权威 schema 生成预填好已知确定事实（最新 `schema` 版本号、上游 `id / rev / hash`、机器判定的 `mode / stage`、必填字段空槽）的骨架文件，Worker 只需专注填写业务内容，从源头消除猜字段名与抄错旧版本号。
- **紧凑型作战卡（升级 `worker/<type>.md`，硬限 ≤60 行）**：将四类 `worker/<type>.md`（现为 4 行占位）升级为 ≤60 行的精准作战速查卡，随教学门按实证踩坑「有进有出、淘汰过时项」，只保留三块核心内容：禁止写集红线、本阶段标准 4 步命令流、最高频不超过 5 条的实证必踩坑（如 UTF-8 无 BOM、单文件逼近高水位提前拆模块、调评审前先跑本地校验等）。**口径分离**：`doctor` 只对 `worker/*.md` 用 60 行限，`skills/*` 仍用既有 200 行（slice）/ 50 行（router）限。
- **顶部防带偏与防死磕安全阀**：每张作战卡首段固定写入最高优先级准则——「卡片示例仅作结构参考，凡与校验器实际输出不一致处 100% 以校验器报错的 `code` 与 `fix` 指引为准；禁止猜测未声明参数；同一门禁错误连续修 2 次未消解或触及越权边界时，必须立即停手输出 `propose` 转交督导，严禁硬猜硬绕」。
- **判据草稿**：c1 工具生成的 `.skeleton` 填入最小合法业务值即可通过对应校验器 schema 检查，与代码内 schema 定义零漂移；c2 任一 `worker/<type>.md` 超过 60 行或缺失顶部防带偏安全阀声明时，`doctor` / 教学检查报错；c3 全程不新增独立教学数据库或检索服务。

## 全局统一 Agent 配置、串行探针退避与可扩展薄适配器（含 agy）

升级现行分裂的 `reviewers.json`（`REQ-19`，M6 已收口）与 `worker/*.json`（`REQ-145`，M7 已收口），实现 Worker 与 Reviewer 一套配置全局永久生效、统一探针退避，并通过极小薄适配器原生接入 `agy` 与未来扩展通道。**老 REQ 一律不动**：新配置与新通道全部由新 REQ（`REQ-158` 起）声明，旧路径按 `#11` 的退役口径保留只读兼容。

- **全局一次配置永久生效与项目级覆盖**：默认配置文件位于 `~/.codist/agents.json`（设置 `CODIST_HOME` 时取 `$CODIST_HOME/agents.json`），永久对所有项目生效除非用户主动修改；当前项目若需特例可通过 `<root>/.codist/agents.json` 局部覆盖。提供 `codist config` 子命令完成读写校验与连通性探针测试。仓外配置文件不入 Git；每次派发与评审只把脱敏配置哈希 `config_digest` 及实际命中的 `{channel, provider, model, effort}` 记入账本与收据，严守 `REQ-05` 零明文密钥与零本机绝对路径入仓。
- **统一配置模型与默认继承**：Review（统一覆盖 `prd / arch / milestones / drawing / code` 五类）与四类 Worker 共用同一组字段 `{channel, provider, model, effort, project, timeout_s, priority}`（`project` 默认 `"current"`，运行时解析为当前项目根路径）及 `max_self_review_rounds`（默认 `3`）；支持顶层 `defaults`（1–5 组优先级列表），`review` 与 `worker.<type>` 缺省自动继承 `defaults`，也可单独指定覆盖。
- **统一串行探针、优先级锁定与退避重试**：Worker 与 Review 共用同一套调度逻辑——按 `priority` 顺序逐组执行快速真实探针，首个可用组即锁定用于本次任务；若配置组全部不可用，记入 `dispatch.deferred` / `review.failed` 并按 `15m → 1h → 3h` 阶梯退避等待重试，且不扣减任务的业务尝试轮次预算。
- **落入 `adapter` 层的两方法薄通道适配器（收口 `M8-CHANNEL-ADAPTER`）**：
  1. 定义极简统一协议 `probe(group) -> ProbeResult` 与 `execute(group, request) -> ExecResult`，在公共进程基座中一次性封装「stdin 写毕即关 EOF、stdout/stderr 流式落盘防大输出管道写满假死、超时强杀整棵子进程树、实时刷新 `status.json`」；
  2. **原生内置 `agy` 薄适配器**：探针走轻量模型查询或最小非交互校验；执行走 `agy --print --output-format stream-json --model <model> --effort <effort>`（按需附 `--project`；**只读评审用 `--mode plan`**，`--sandbox` 只是终端受限沙箱、不等于只读；施工模式限定工作区根目录且不加允许写集），需要结构化终态时用 `--json-schema`；
  3. **收编 `codex` 与 `dsh` 薄适配器**：将既有 `codex exec` 安全进程配方与 `dsh` 独立会话签名 + 显式 `selectModel` 钉模型逻辑统一收编至同一协议下；
  4. **内置 `custom-cli` 参数化模板适配器（面向未来的零改码扩展）**：允许用户在 `agents.json` 中声明 `argv` 模板（仅开放 `{provider}`、`{model}`、`{effort}`、`{project}`、`{prompt_file}`、`{output_file}` 白名单占位替换，强制 `shell=False` 防命令注入），后续接入任何新 CLI Agent 只需加一段配置即可自动获得探针、优先级切换、进度监听与退避能力；
  5. **保留离线 `fake` 适配器**：供全套单元测试与端到端夹具零网络确定性跑通。**真实通道（`agy`/`codex`/`dsh`）只做可选探针，不进默认套件**；默认套件用 `fake` + 录制回放夹具，避免网络与配额把确定性测试变成偶发红。
- **判据草稿**：c1 仅存在 `$CODIST_HOME/agents.json` 时 `review` 与 `worker` 全类型正确继承解析，存在项目 `.codist/agents.json` 时局部覆盖生效，且账本/收据无本机绝对路径与密钥；c2 首组探针失败自动顺延次组，全组不可用按 `15m/1h/3h` 退避且不扣轮次预算；c3 `agy`、`codex`、`dsh`、`custom-cli`、`fake` 五种通道均通过同一适配器契约测试（含大流输出防死锁、超时杀进程树、`custom-cli` 禁 `shell=True`），其中真实通道用录制回放夹具而非实调；c4 测试进程默认注入临时 `CODIST_HOME`，绝不读写真实用户主目录。

## 与现行 PRD（rev36）冲突修订与防重复映射说明（不是独立需求）

为防止 PRD 升版（rev37）时产生重复条款或遗留前后矛盾，上述小节与现行 `PRD-0001` rev36 的精确处置关系固定如下。**总原则：已收口里程碑的老 REQ 一律不动，兼容增量全部立新 REQ（`REQ-158` 起）；只有四组（共 6 条 REQ）真冲突原地修订，并显式走 `kind:align` + `retires[]`。**

- **原地修订（仅此四组、共 6 条 REQ，均走 `kind:align` + `retires[]`）**：
  1. **`REQ-06`（M3，已收口）**：只把「代码类 Worker 首提 `review=pending`、等督导调评审」的特例改为轮内自审；「施工串联不并行 / 依赖门槛是 `accepted`」主干一字不动（对应 `#05`）。
  2. **`REQ-12`（现行 M9）**：由「三遍串行 `biz → break → arch` 独立调用」改写为「本地机器预筛 + 单次调用三透镜必答 + 二轮 `delta` 锁焦复审」；连带 **AC-18（三遍顺序固定）**改写为「`rubric.lenses` 三栏齐全且顺序无关」，**AC-19（架构纪律未确认时不开 pass 3）**改写为「`arch` 栏在清单未确认时硬阻塞」（对应 `#03`）。
  3. **`REQ-14`、`REQ-17`（现行 M9）**：废除未落地的 `review.jsonl` 逐行事件要求，原地改写为 `codist/review@2` 口径；连带 **AC-20 / AC-21 / AC-24 / AC-25** 原地改写（`review.jsonl` 唯一真值 → `@2` 单文件报告为唯一真值；`review.md` 由 jsonl 派生 → 派生视图由 `@2` 报告生成）。这四份 AC 当前挂在**尚未出图的 M9**，原地改写比退役更干净，且不断旧锚点回指（对应 `#04`）。
  4. **`REQ-142`、`REQ-143`（M7，已收口）**：把「代码类不走提交门、reviewing 结束前必须有 code 报告」改为「轮内自审 + `max_self_review_rounds` 上限 + 达上限转交督导」；权限边界（worker 不得 `waive`、不得改报告）原文保留（对应 `#05`）。
- **明确不动（已收口里程碑，一字不改；兼容能力全部走新 REQ）**：`REQ-47`（M1 账本读取面）、`REQ-40`（M3 跳过任务）、`REQ-134`（M6 ARCH 评审双线）、`REQ-19`（M6 评审通道）、`REQ-145`（M7 worker 通道）、`REQ-140 / REQ-141 / REQ-147 / REQ-152`（M6/M7 Worker 类型、派工流、类型 md 注入、教学门）。它们的增量能力分别由 `#08`、`#02`、`#10`、`#06`、`#09` 的新 REQ 承载。
- **必须不退役**：**AC-17 不属于 `REQ-12`**，它是 `REQ-11` 的「督导会话交接只改 `session_id`，接班者能读到前任判断记录」，与三遍评审无关，**不得退役、不得改写**。同理 `AC-22`（提示词含 p0–p3 口径）与 `AC-23`（越界改动须有 finding）随 `REQ-16` 保留。
- **旧机制退役口径（不删号、不静默失效）**：`review-reuse.json`（`src/codist/review_channel.py:1156` 记录的「一份 reviewers.json 同时服务制品评审与 M8 代码评审」）由新配置 REQ 取代后，保留只读兼容并在 **M9 收口时**正式退役（`retires[]` 里带退役里程碑）；`reviewers.json` 与 `worker/*.json` 的旧布局同样保留只读兼容，新写路径只认 `agents.json`。
- **新 REQ 编号草案（PRD 升版时按此顺序编排，正式号以 PRD 为准）**：

  | 草案序号 | 承载小节 | 内容 |
  |---|---|---|
  | `REQ-158` | `#02` | 架构五条护城河判据进 `rubric.lenses.arch` |
  | `REQ-159` | `#04` | `type=code` 的 `code-bundle.json` 受审清单与 `stale` 绑定 |
  | `REQ-160` | `#06` | `codist.worker` 标准入口与阶段最小上下文切片 |
  | `REQ-161` | `#06` | 只守禁止写集（禁区内快照与收尾核查） |
  | `REQ-162` | `#07` | `status.json` 廉价进度监听与 `status/watch` |
  | `REQ-163` | `#07` | 完工通知信封与 `SupervisorNotifier` 占位 |
  | `REQ-164` | `#08` | 四层账本投影 `ledger view --tier`（REQ-47 的增量） |
  | `REQ-165` | `#08` | `deferred` 的 `resume_after` 依赖提示（REQ-40 的增量） |
  | `REQ-166` | `#09` | `.skeleton` 骨架预填与 60 行作战卡 + 防带偏安全阀 |
  | `REQ-167` | `#10` | `agents.json` 统一配置与 `custom-cli` 薄适配器 |
  | `REQ-168` | `#10` | `agy` / `codex` / `dsh` / `fake` 通道收编与统一探针退避 |

- **净新增能力与里程碑顺延**：
  1. 新增「低代价 Worker 进度监听（`status / watch`）与完工通知督导信箱及 `SupervisorNotifier` 占位」需求（对应 `#07`）；
  2. 原 M8 常驻自动 tick 督导调度（`REQ-08`、`REQ-11` 等）在里程碑计划中改挂 **M9**，M9 的旧 scope（代码三遍评审）并入 M8（对应 `#01`）。

## 补充：code-bundle 受审清单（承载 `REQ-159`）

- 本地预筛生成 `dispatch/<图>/<任务>/code-bundle.json`（受审文件哈希集、diff 哈希与 `code_facts`），`codist.review run --type code --artifact <它>` 是唯一签名；改任一受审字节即判旧报告 `stale`。

## 补充：只守禁止写集（承载 `REQ-161`）

- 派发前对禁止写集（`ledger/**`、`**/REGISTRY.json`、已注册制品确认块）取快照，收尾逐项核查并留痕；派工合同、沙箱参数与提交门都不得设置允许写集。

## 补充：完工通知与督导回调（承载 `REQ-163`）

- 任何终态都原子写 `run/inbox/<run_id>.done.json`（终态分类、耗时、收据与报告路径、建议督导动作），并经窄接口 `SupervisorNotifier` 通知；缺省文件信箱，可选本地命令回调，未配置不阻塞。

## 补充：跳过任务的恢复提示（承载 `REQ-165`）

- `deferred` 增可选 `resume_after`（依赖任务 id）；依赖任务一经验收即在 L1/L2 高亮待恢复，不提前触发、不当作自动恢复，也不另写状态真值。

## 补充：统一 Agent 配置入口（承载 `REQ-167`）

- 默认 `~/.codist/agents.json`（`CODIST_HOME` 覆盖）加项目级 `<root>/.codist/agents.json` 覆盖，`codist config` 负责读、写、校验与连通性探针；新写只认 `agents.json`，`reviewers.json` / `worker/*.json` / `review-reuse.json` 只读兼容，后者在 M9 收口时退役。

## 补充：L3/L4 账本检索与收口清债（承载 `REQ-169`）

- `ledger view --tier 3|4`、`ledger query` 与 `stage=close` 的 L4 清债清单；唯一消费者是 M9 督导自动循环，故随其归 M9。

## 补充：薄通道适配器与统一探针退避（承载 `REQ-168`）

- 两方法协议 `probe(group)->ProbeResult` / `execute(group,request)->ExecResult`，原生接 `agy`/`codex`/`dsh`，保留离线 `fake`；`custom-cli` 只许白名单占位且 `shell=False`；按 `priority` 串行探针锁定首组，全不可用按 15m/1h/3h 退避且不扣业务轮次。

## 补充：修复轮增量评审的前报口径（操作员 2026-11-27 裁定 A，承载 `REQ-142`）

- 现象：codist 里每个修复轮都是新派发（新 `dispatch_id`），而 rev40 的 `REQ-142` 把 delta 前报限定为「同派发同任务上份落盘报告」，于是修复轮永远落在第 1 轮 / baseline，整份任务 diff 反复全量重审。账本实证：代码评审 27 条全为 `mode=baseline / round=1`，delta 记录 0 条。
- 裁定（操作员 2026-11-27，A）：**修复轮沿用同任务的增量评审**，不再全量重审；口径改写为「delta 前报取同一任务最近一份已落盘报告」。
- 取代关系：本节**只取代** `#03#c07` 里「前报限于本次派发」的那条限制（该条款判在 `REQ-12` 名下，不是 `#05`）；`#05` 的轮内自审规则（首轮 baseline、可配置 N 轮上限、超限封存交督导）一字不动，本节不改它。同派发内连轮评审仍绑紧邻上一轮，作为默认形态保留。
- 权威归属：前报由**工具**按「同一任务的发布顺序」唯一确定，调用方不得自行改选更早一轮，跳轮一律拒绝；判定只用可复核事实（任务坐标、报告自身的轮次、该任务已发布报告的最近一份），不采信调用方给的轮次，也不用文件时间或摘要相等代替发布顺序。
- 不做的事：历史 27 条 baseline 记录不改写（它们合规于旧口径）；不为跨派发另造一套并行机制，避免两条真值。
