# 逐条重读记录（只列本次形状改动的条款）

本次共 51 条：48 条是 M3 部分回填只写了 `digest` 的条款（其中 2 条同时删了 `out_of_scope` 的非法 target），另有 3 条 heading 补 `body_digest`。字段 `digest` 是条款首行摘要；48 条的旧 `digest` 与当前首行逐字相同，说明首行未变，缺的是 text/kind/full_digest/section_digest。仍按锚点逐节重读当前正文，结论如下。

## codist/2026-11-07-coldstart-gaps#05

重读结论：D4 评审机器顺延 M6 的边界，是 REQ-17 的来源锚点；标题以 body_digest 绑定整节，保持 prd/REQ-17。

- `codist/2026-11-07-coldstart-gaps#05#c01` [heading_body_bind] 旧判定 prd/REQ-17；正文：D4 评审机器顺延 M6，实验发现不进基线
## codist/2026-11-07-coldstart-gaps#07

重读结论：新 M5 范围节；节内「范围八项」含 `claims init` 增量合并，标题以 body_digest 绑定整节，故认领 REQ-106。

- `codist/2026-11-07-coldstart-gaps#07#c01` [heading_body_bind] 旧判定 prd/REQ-106；正文：新 M5 的范围：从一个空目录走到第一张图纸
## codist/2026-11-07-coldstart-gaps#08

重读结论：「明确不做」清单，保持 out_of_scope。

- `codist/2026-11-07-coldstart-gaps#08#c01` [heading_body_bind] 旧判定 out_of_scope/-；正文：明确不做
## codist/2026-11-08-ac-contract#01

重读结论：第二轮评审 8 项的病因归并，是复盘/背景不是需求，保持 out_of_scope。

- `codist/2026-11-08-ac-contract#01#c01` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：**验收表达力**：`verify` 只能写一条命令、一个期望退出码，装不下「正例必须过、反例必须拒、重复执行字节不变」这类成对判据。我把反例挪进图纸的负例步骤，评审不认——它不在 PRD 的验收面上。
- `codist/2026-11-08-ac-contract#01#c02` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：**我引错了判定路径**（RV-12/RV-17）：`prd check` 不调用评审门，`milestones check` 按合同不读账本，于是那两条验收跑绿了也证明不了任何事。这不是表达力问题，是我把「哪条命令承载这条判据」写错了。
## codist/2026-11-08-ac-contract#02

重读结论：cases 契约：判据逐字点名、单条命令不承载两判据、manual 边界，保持 prd/REQ-115。

- `codist/2026-11-08-ac-contract#02#c01` [v1_shape_backfill] 旧判定 prd/REQ-115；正文：`criterion` 必须逐字点名该 AC 的每个 case id（缺一条即 `E_AC_CASE_UNBOUND`），case 的 `cmd` 与 `setup` 走与单条 command 完全相同的可移植性与可解析性检查。
- `codist/2026-11-08-ac-contract#02#c02` [v1_shape_backfill] 旧判定 prd/REQ-115；正文：一条 AC 不得再用「单条写命令的退出码」冒充「正例通过 + 反例被拒」两个判据。判据的粒度就是 case 的粒度：一条 case 只判一件事，失败时能直接说出是哪件事。
- `codist/2026-11-08-ac-contract#02#c03` [v1_shape_backfill] 旧判定 prd/REQ-115；正文：`manual` 仍然保留，但它只能用于「机器当下无法判、且写明谁在什么时候判」的条目，不得用来给可执行的东西兜底。
## codist/2026-11-08-ac-contract#03

重读结论：收口逐 case 执行、逐条留痕、顺序稳定，保持 prd/REQ-116。

- `codist/2026-11-08-ac-contract#03#c01` [v1_shape_backfill] 旧判定 prd/REQ-116；正文：只要有一条 case 未执行、结果缺失或与期望不符，这条 AC 就不通过；不得因为「多数 case 通过」而放行，也不得把没跑到的 case 记成通过。
- `codist/2026-11-08-ac-contract#03#c02` [v1_shape_backfill] 旧判定 prd/REQ-116；正文：同一 AC 的 case 顺序稳定、可重复执行：两次收口对同一份成品必须给出同一组结论，除了时间戳字段外收据逐字相同。
## codist/2026-11-08-ac-contract#04

重读结论：REQ-114 与 REQ-37 的冲突收口：c01 复盘旧写法、c02 给收口口径，同锚点保持 prd/REQ-114。

- `codist/2026-11-08-ac-contract#04#c01` [v1_shape_backfill] 旧判定 prd/REQ-114；正文：REQ-114 原来的写法把「下游消费点必须核已经注册的那一版」扩到了派工与收口，这与 REQ-37「历史图纸按自己钉住的注册版本取 hash」直接冲突：历史图纸钉的是 rev23，不可能跟当前 rev25 一致。
- `codist/2026-11-08-ac-contract#04#c02` [v1_shape_backfill] 旧判定 prd/REQ-114；正文：收口口径：下游认的是**它自己引用的那一版已注册登记**。图纸按自己钉住的版本取 hash（REQ-37 原文不动）；新派工与新收口按图纸钉住的那一版核。被禁止的只有一件事——把**未注册的工作稿**当作上游事实。PRD 新版本注册自身不核「已注册的同一版」，它核的是锚点单调基线：历史锚点不得消失、判定不得降级，判不…
## codist/2026-11-08-ac-contract#05

重读结论：评分/p0–p3/accepted 留 M6，保持 out_of_scope。

- `codist/2026-11-08-ac-contract#05#c01` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：本轮不做：评分、p0–p3 与 accepted 状态机
## codist/2026-11-08-ac-contract#06

重读结论：不引入 pytest 或第三方 runner，保持 out_of_scope。

- `codist/2026-11-08-ac-contract#06#c01` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：`RUNNER_WHITELIST` 只有 `unittest` 是刻意收窄：验收的可执行面必须离线、只用标准库。cases 契约沿用这条线，不因为要表达更多判据就放开第三方 runner；需要更多表达力就加 case，不是加框架。
## codist/2026-11-08-audit-gaps#01

重读结论：审查来源与判定过程，是背景不是需求，保持 out_of_scope。

- `codist/2026-11-08-audit-gaps#01#c01` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：审查来源与判定
## codist/2026-11-08-audit-gaps#02

重读结论：评审记录可核：conclusion/reviewer/at/scope、非 pass 不放行，保持 prd/REQ-108。

- `codist/2026-11-08-audit-gaps#02#c01` [v1_shape_backfill] 旧判定 prd/REQ-108；正文：要求：评审记录必须能独立复核"谁在什么时候对哪一版做了什么结论"——至少要有机器可核的
- `codist/2026-11-08-audit-gaps#02#c02` [v1_shape_backfill] 旧判定 prd/REQ-108；正文：**被评对象的范围摘要**。结论不是 `pass` 的记录**不得放行注册**（只能登记成债务）。
## codist/2026-11-08-audit-gaps#03

重读结论：签名身份绑定四角色与 confirmed_by，保持 prd/REQ-109。

- `codist/2026-11-08-audit-gaps#03#c01` [v1_shape_backfill] 旧判定 prd/REQ-109；正文：要求：签名的**身份必须与真实签署者一致**，默认不得冒称 `operator`；账本里的 `confirmed_by`
- `codist/2026-11-08-audit-gaps#03#c02` [v1_shape_backfill] 旧判定 prd/REQ-109；正文：必须与写入者身份可对上，对不上即拒。`operator` 只能由操作员本人签（人工步骤或令牌），
- `codist/2026-11-08-audit-gaps#03#c03` [v1_shape_backfill] 旧判定 prd/REQ-109；正文：工具不得代填。越权代签必须被拒并留痕。
## codist/2026-11-08-audit-gaps#04

重读结论：豁免/占位入账；标题以 body_digest 绑定整节，保持 prd/REQ-110。

- `codist/2026-11-08-audit-gaps#04#c01` [v1_shape_backfill] 旧判定 prd/REQ-110；正文：豁免与占位必须入账
## codist/2026-11-08-audit-gaps#05

重读结论：升版重签可用；c01 记现状、c02/c03 是要求，同锚点整体认领 REQ-111。

- `codist/2026-11-08-audit-gaps#05#c01` [v1_shape_backfill] 旧判定 prd/REQ-111；正文：现状：`prd confirm` 只能在**首次**签名时写 confirmation；一旦内容改过，已有摘要不符就
- `codist/2026-11-08-audit-gaps#05#c02` [v1_shape_backfill] 旧判定 prd/REQ-111；正文：要求：升版后的重签必须是一条可用命令：重算摘要、写入新签名、**保留旧签名历史**、
- `codist/2026-11-08-audit-gaps#05#c03` [v1_shape_backfill] 旧判定 prd/REQ-111；正文：同内容幂等；不得要求人手改机器块。
## codist/2026-11-08-audit-gaps#06

重读结论：AC 可解析门 fail-closed；标题以 body_digest 绑定整节，保持 prd/REQ-112。

- `codist/2026-11-08-audit-gaps#06#c01` [v1_shape_backfill] 旧判定 prd/REQ-112；正文：AC 可解析门不得因缺源码树关闭
## codist/2026-11-08-audit-gaps#07

重读结论：入口 CLI 模块必须有生产者（modules + created/authority 双向），保持 prd/REQ-113。

- `codist/2026-11-08-audit-gaps#07#c01` [v1_shape_backfill] 旧判定 prd/REQ-113；正文：要求：入口的 CLI 模块必须同时满足两件事：由本图 `modules` 声明，且被某个任务的
- `codist/2026-11-08-audit-gaps#07#c02` [v1_shape_backfill] 旧判定 prd/REQ-113；正文：`created`/`authority` 覆盖。新建文件不得绕过属主判定。
## codist/2026-11-08-audit-gaps#08

重读结论：下游只认已注册版本，保持 prd/REQ-114。

- `codist/2026-11-08-audit-gaps#08#c01` [v1_shape_backfill] 旧判定 prd/REQ-114；正文：要求：下游只认已注册的上游版本；确认与注册都必须核"账本里已注册的那一版"，
## codist/2026-11-08-audit-gaps#09

重读结论：本轮不做清单（评审细节留 M6、批 2/批 3 顺延），保持 out_of_scope。

- `codist/2026-11-08-audit-gaps#09#c01` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：评审的打分、p0–p3、accepted 状态机、争议三段——留 M6 重新设计。
- `codist/2026-11-08-audit-gaps#09#c02` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：计划快照入事件、`DRW-0003` 自举特例、`next` 状态机、ARCH 注册并发、declarations 派生、
- `codist/2026-11-08-audit-gaps#09#c03` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：统一入口补全、运行器白名单、退出码与文案——归批 3。
- `codist/2026-11-08-audit-gaps#09#c04` [v1_shape_backfill] 旧判定 out_of_scope/-；正文："只用标准库"这条约束：27 份讨论里本来就没有，且旧稿以 `{python} -m pytest` 举例；
- `codist/2026-11-08-audit-gaps#09#c05` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：要立硬约束必须另行补讨论，不在本轮。
## codist/2026-11-09-review-reqs#01

重读结论：来源与用法（文件自己写明不是需求），保持 out_of_scope。

- `codist/2026-11-09-review-reqs#01#c01` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：来源与用法（不是需求）
## codist/2026-11-09-review-reqs#02

重读结论：验收必须用 cases 表达成对判据，保持 prd/REQ-115。

- `codist/2026-11-09-review-reqs#02#c01` [v1_shape_backfill] 旧判定 prd/REQ-115；正文：一条验收不得用「单条写命令 + 一个退出码」承载两个判据。要表达「合法必须过、非法必须拒」时必须用
## codist/2026-11-09-review-reqs#03

重读结论：步骤必须有 do/intent/expect，保持 prd/REQ-117。

- `codist/2026-11-09-review-reqs#03#c01` [v1_shape_backfill] 旧判定 prd/REQ-117；正文：图纸任务的每个步骤必须同时有：`do`（这一步做什么）、`intent`（`red` 或 `green`）、`expect`（做完后能观察到什么）。
## codist/2026-11-09-review-reqs#04

重读结论：组件必须带 req_refs，保持 prd/REQ-118。

- `codist/2026-11-09-review-reqs#04#c01` [v1_shape_backfill] 旧判定 prd/REQ-118；正文：架构的每个组件必须带 `req_refs`（该组件承载的需求编号）；组件→需求的覆盖必须能被机器算出，
## codist/2026-11-09-review-reqs#05

重读结论：交付物生产索引（produces/infrastructure），保持 prd/REQ-119。

- `codist/2026-11-09-review-reqs#05#c01` [v1_shape_backfill] 旧判定 prd/REQ-119；正文：图纸的每个交付物必须能回答「这个文件/能力由谁生产、被谁消费」：`produces` 或 `infrastructure{owner, reason}`
- `codist/2026-11-09-review-reqs#05#c02` [v1_shape_backfill] 旧判定 prd/REQ-119；正文：二者必须有一个，且指向真实路径；只有文件覆盖、没有能力索引的图纸不算通过。
## codist/2026-11-09-review-reqs#06

重读结论：评审时序候选：PRD 没有对应的通用 REQ（文件声明这些候选暂不进 PRD），保持 out_of_scope。

- `codist/2026-11-09-review-reqs#06#c01` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：注册门接受的评审记录，其 `at` 必须早于该制品版本的注册时点；补写的评审不得回溯放行已经注册的版本。
- `codist/2026-11-09-review-reqs#06#c02` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：现状：run3 的评审是事后补的，rev1 已经注册，评审记录只能当期债务（RV-08）。我们已有 REQ-81 的同类判据，
- `codist/2026-11-09-review-reqs#06#c03` [v1_shape_backfill] 旧判定 out_of_scope/-；正文：判据草稿：c1 评审 `at` 早于注册 → 放行；c2 评审 `at` 晚于注册 → 拒且点名；c3 评审 `at` 无时区 → 拒；c4 无注册事件时不得用「未注册」当放行理由。
## codist/2026-11-09-review-reqs#07

重读结论：引用路径必须由不晚于该任务的 created 覆盖，保持 prd/REQ-120。

- `codist/2026-11-09-review-reqs#07#c01` [v1_shape_backfill] 旧判定 prd/REQ-120；正文：图纸里任何一步引用的模块、测试、夹具，必须由**不晚于该任务**的 `created` 覆盖；安装、脚手架、依赖落地
- `codist/2026-11-09-review-reqs#07#c02` [v1_shape_backfill] 旧判定 prd/REQ-120；正文：这类前置动作必须排在第一次 import 之前。判定不了的（引用不到任何任务）同样拒。
## codist/2026-11-09-review-reqs#08

重读结论：技术选型不得超出 ARCH 已登记范围，保持 prd/REQ-121。

- `codist/2026-11-09-review-reqs#08#c01` [v1_shape_backfill] 旧判定 prd/REQ-121；正文：图纸里出现的技术选型（第三方库、锁方案、UUID 策略等）必须是 ARCH `technology` / `build_buy` 的子集；
## codist/2026-11-09-review-reqs#09

重读结论：常量唯一权威候选：PRD 没有对应 REQ；原 target REQ-122 是 wiring 需求，属误指，删 target、保留 out_of_scope。

- `codist/2026-11-09-review-reqs#09#c01` [out_of_scope_target] 旧判定 out_of_scope/REQ-122；正文：图纸、架构、PRD 里出现的同一常量（上限、阈值、字段数、超时等）必须一致；不一致即拒，并且要指出
- `codist/2026-11-09-review-reqs#09#c02` [out_of_scope_target] 旧判定 out_of_scope/REQ-122；正文：哪两处不一致、各自取值。新增常量必须先登记到唯一权威处，再被引用。
## codist/2026-11-09-review-reqs#10

重读结论：被引用测试/夹具必须有生产者，保持 prd/REQ-120。

- `codist/2026-11-09-review-reqs#10#c01` [v1_shape_backfill] 旧判定 prd/REQ-120；正文：图纸里被引用的测试方法、夹具类、测试文件，必须被某个任务的 `created` 覆盖；只写「会在 Txx 补齐」
- `codist/2026-11-09-review-reqs#10#c02` [v1_shape_backfill] 旧判定 prd/REQ-120；正文：不算。判定与「入口必须有生产者」同一套：声明、覆盖、两向都查。
## codist/2026-11-09-review-reqs#11

重读结论：wiring 入口到端口路径，保持 prd/REQ-122。

- `codist/2026-11-09-review-reqs#11#c01` [v1_shape_backfill] 旧判定 prd/REQ-122；正文：图纸的 wiring 必须给出从每个入口到它实际使用的端口/适配器的**路径**；路径不存在即拒。
## codist/2026-11-09-review-reqs#12

重读结论：touches 闭集，保持 prd/REQ-123。

- `codist/2026-11-09-review-reqs#12#c01` [v1_shape_backfill] 旧判定 prd/REQ-123；正文：任务声明的 `touches` 必须反映它实际改动的文件类型与层（如 errors/persistence/time/output）；每个任务照抄同一组
