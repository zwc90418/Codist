# 17 条 E_REQ_NO_CLAIM 的认领对照

每条 REQ 从 PRD 机器块读 `source_refs`，在其锚点里选**真正陈述它**的 clause；下列 clause 正文与 REQ statement 均为原文，各自截到 200 字以内。

heading 条款的 `text` 按切分器定义只是标题；它的证据是标题 + `body_digest` 绑定的整节正文（`anchor_claims.split` 的 heading fallback）。因此下表对 heading 同时给出整节正文。

## REQ-106

- source_refs: `codist/2026-11-07-coldstart-gaps#07`
- 认领 clause: `codist/2026-11-07-coldstart-gaps#07#c01`（kind=heading）
- clause 正文：新 M5 的范围：从一个空目录走到第一张图纸
- 所在段落/整节正文：范围八项：`codist next`（含阶段预检，一次列全缺口）、`codist init`（空骨架、幂等、不写账本）、 统一入口命令（与 `python -m` 等价）、`prd confirm`（重算摘要、写签名、不改内容、幂等）、 `claims init` 增量合并、PRD 侧影响候选、可运行性分级、skill 与码表枚举同步、空账本判据统一。 原 M5 的评审机器不在本里程碑内。
- REQ statement：`claims init --write` 必须增量合并：只为新条款生成判定骨架，既有条款的 verdict 与摘要原样保留，不得覆盖或清空；同一输入重复执行幂等，只有显式 `--reset` 才能重建并要求操作员确认。
- 结论：prd + target=REQ-106。标题条款以 body_digest 绑定整节；节内「范围八项」第 5 项就是 `claims init` 增量合并。

## REQ-108

- source_refs: `codist/2026-11-08-audit-gaps#02`
- 认领 clause: `codist/2026-11-08-audit-gaps#02#c01`（kind=sentence）
- clause 正文：要求：评审记录必须能独立复核"谁在什么时候对哪一版做了什么结论"——至少要有机器可核的
- 所在段落/整节正文：要求：评审记录必须能独立复核"谁在什么时候对哪一版做了什么结论"——至少要有机器可核的 **结论**（`pass` / `pass-with-notes` / `fail`）、**评审者身份与独立性声明**、**评审时点**、 **被评对象的范围摘要**。结论不是 `pass` 的记录**不得放行注册**（只能登记成债务）。 本轮不做打分、不做 p0–p3、不做 accepted 状态机。
- REQ statement：评审记录必须可核：注册门接受含 conclusion（pass / pass-with-notes / fail）、reviewer（身份与独立性）、at（带时区）、scope（REQ/AC 范围摘要）四项的记录；pass-with-notes 可注册，其 P2 findings 转收口债；缺项或 fail 只能登记为债务。记录按 codist/review@2 带 type / mode / …
- 结论：prd + target=REQ-108。c01 与同段续行 c02 合起来列出 conclusion/reviewer/at/scope 与「非 pass 不放行」。

## REQ-109

- source_refs: `codist/2026-11-08-audit-gaps#03`
- 认领 clause: `codist/2026-11-08-audit-gaps#03#c01`（kind=sentence）
- clause 正文：要求：签名的**身份必须与真实签署者一致**，默认不得冒称 `operator`；账本里的 `confirmed_by`
- 所在段落/整节正文：要求：签名的**身份必须与真实签署者一致**，默认不得冒称 `operator`；账本里的 `confirmed_by` 必须与写入者身份可对上，对不上即拒。`operator` 只能由操作员本人签（人工步骤或令牌）， 工具不得代填。越权代签必须被拒并留痕。
- REQ statement：签名身份必须绑定，区分四种角色：实际签署者、经操作员授权的代签者、写账本的 validator（仍是 codist.<module>，只证明工具执行了写入）、只读校验者。confirmation.by 必须写实际签署者，默认 agent，不得冒称 operator；operator 只能由操作员本人或其显式授权产生。confirmed_by 记签署者、validator 记执行工具，两者在同一事…
- 结论：prd + target=REQ-109。c01 起点，c02/c03 续行补齐 confirmed_by、operator 授权与越权留痕。

## REQ-110

- source_refs: `codist/2026-11-08-audit-gaps#04`
- 认领 clause: `codist/2026-11-08-audit-gaps#04#c01`（kind=heading）
- clause 正文：豁免与占位必须入账
- 所在段落/整节正文：现状：占位文件与"本轮授权"都只是磁盘上的 JSON/Markdown，账本零事件。读账本无法区分 "评审过"与"占位放行"。 要求：占位（waiver）与授权（grant）各写一条可核事件，含对象、版本、理由、到期与授权来源； 账本据此能回答"这张图是评审过的还是被豁免的"。
- REQ statement：豁免与授权入账：占位（waiver）与授权（grant）各写一条可核事件，含对象、版本、理由、到期与授权来源；账本据此能区分「评审过」与「豁免放行」。
- 结论：prd + target=REQ-110。标题「豁免与占位必须入账」+ 整节正文（waiver/grant 事件、对象/版本/理由/到期/来源）。

## REQ-111

- source_refs: `codist/2026-11-08-audit-gaps#05`
- 认领 clause: `codist/2026-11-08-audit-gaps#05#c02`（kind=sentence）
- clause 正文：要求：升版后的重签必须是一条可用命令：重算摘要、写入新签名、**保留旧签名历史**、
- 所在段落/整节正文：要求：升版后的重签必须是一条可用命令：重算摘要、写入新签名、**保留旧签名历史**、 同内容幂等；不得要求人手改机器块。
- REQ statement：升版后的重签必须可用：prd confirm --resign 重算摘要、写入新签名、保留旧签名历史、同内容幂等；任何路径都不得要求人手改机器块。（拒绝文案的措辞要求不在本条：归批 3。）
- 结论：prd + target=REQ-111。c02 是「重签必须可用」的要求，c03 续行补「同内容幂等、不得人手改机器块」。

## REQ-112

- source_refs: `codist/2026-11-08-audit-gaps#06`
- 认领 clause: `codist/2026-11-08-audit-gaps#06#c01`（kind=heading）
- clause 正文：AC 可解析门不得因缺源码树关闭
- 所在段落/整节正文：现状：`drawing._unreachable_ac_findings` 在 `root/src` 不存在时直接返回空—— 而"冷启动项目还没有 src"正是第一次出图的常态，于是 REQ-64 的严格门在最需要它的场景整段失效。 要求：缺源码树不等于通过。按图里声明的模块与路径前缀判定可解析性，判不了就拒（fail-closed）。
- REQ statement：AC 可解析门 fail-closed：缺源码树不等于通过；按图纸声明的模块与 path_prefix 判定可解析性，判不了就拒（REQ-64 的严格门不得因目录不存在而整段关闭）。
- 结论：prd + target=REQ-112。标题「AC 可解析门不得因缺源码树关闭」+ 整节正文（fail-closed、按 modules/path_prefix 判）。

## REQ-113

- source_refs: `codist/2026-11-08-audit-gaps#07`
- 认领 clause: `codist/2026-11-08-audit-gaps#07#c01`（kind=sentence）
- clause 正文：要求：入口的 CLI 模块必须同时满足两件事：由本图 `modules` 声明，且被某个任务的
- 所在段落/整节正文：要求：入口的 CLI 模块必须同时满足两件事：由本图 `modules` 声明，且被某个任务的 `created`/`authority` 覆盖。新建文件不得绕过属主判定。
- REQ statement：入口必须有生产者：入口 invoke 的 -m 模块必须同时由本图 modules 声明、并被某个任务的 created 或 authority 覆盖；**两个反向都判**——声明了但没有任务覆盖、有任务覆盖但没在 modules 里声明，任一半满足形态都拒；新建文件不得绕过属主判定。
- 结论：prd + target=REQ-113。c01 要求入口 CLI 模块同时被 modules 声明与任务覆盖，c02 续行补「新建文件不得绕过属主」。

## REQ-114

- source_refs: `codist/2026-11-08-audit-gaps#08, codist/2026-11-08-ac-contract#04`
- 认领 clause: `codist/2026-11-08-ac-contract#04#c02`（kind=sentence）
- clause 正文：收口口径：下游认的是**它自己引用的那一版已注册登记**。图纸按自己钉住的版本取 hash（REQ-37 原文不动）；新派工与新收口按图纸钉住的那一版核。被禁止的只有一件事——把**未注册的工作稿**当作上游事实。PRD 新版本注册自身不核「已注册的同一版」，它核的是锚点单调基线：历史锚点不得消失、判定不得降级，判不了就拒。
- 所在段落/整节正文：收口口径：下游认的是**它自己引用的那一版已注册登记**。图纸按自己钉住的版本取 hash（REQ-37 原文不动）；新派工与新收口按图纸钉住的那一版核。被禁止的只有一件事——把**未注册的工作稿**当作上游事实。PRD 新版本注册自身不核「已注册的同一版」，它核的是锚点单调基线：历史锚点不得消失、判定不得降级，判不了就拒。
- REQ statement：上游事实只认已注册版本，但下游认的是**它自己引用的那一版注册登记**：图纸按自己钉住的注册版本取 hash（REQ-37 原样保留），新派工与新收口按图纸钉住的那一版核，历史图纸不因 PRD 升版而失效；被禁止的只有把未注册的工作稿当作上游事实——工作稿与它要引用的已注册版本不一致即拒。**里程碑确认也是消费点**：它必须从账本读 pin，不得只读计划工作稿；PRD、ARCH、计划三方 pin…
- 结论：prd + target=REQ-114。c02 是收口口径原文；c01 复盘旧写法与 REQ-37 的冲突，同锚点整体是 REQ-114 的来源。

## REQ-115

- source_refs: `codist/2026-11-08-ac-contract#02, codist/2026-11-09-review-reqs#02`
- 认领 clause: `codist/2026-11-08-ac-contract#02#c02`（kind=sentence）
- clause 正文：一条 AC 不得再用「单条写命令的退出码」冒充「正例通过 + 反例被拒」两个判据。判据的粒度就是 case 的粒度：一条 case 只判一件事，失败时能直接说出是哪件事。
- 所在段落/整节正文：一条 AC 不得再用「单条写命令的退出码」冒充「正例通过 + 反例被拒」两个判据。判据的粒度就是 case 的粒度：一条 case 只判一件事，失败时能直接说出是哪件事。
- REQ statement：验收契约必须能表达成对判据：验收增加 cases 形态——setup 写在验收级（可选，0 条以上可移植命令，先于全部 case 执行一次），若干 case 各有唯一编号（cN）、可移植 cmd 与整数 expect_exit；判据文字必须逐字点名每个编号，缺一条即拒；setup 退出码必须为 0，失败则不执行任何 case。一条验收不得用单条命令承载两个判据；command 只承载单条只读判据…
- 结论：prd + target=REQ-115。c02 给出「一条 AC 不得用单条命令冒充两个判据」；cases 形态在本节首段，c01/c03 约束编号点名与 manual。

## REQ-116

- source_refs: `codist/2026-11-08-ac-contract#03`
- 认领 clause: `codist/2026-11-08-ac-contract#03#c01`（kind=sentence）
- clause 正文：只要有一条 case 未执行、结果缺失或与期望不符，这条 AC 就不通过；不得因为「多数 case 通过」而放行，也不得把没跑到的 case 记成通过。
- 所在段落/整节正文：只要有一条 case 未执行、结果缺失或与期望不符，这条 AC 就不通过；不得因为「多数 case 通过」而放行，也不得把没跑到的 case 记成通过。
- REQ statement：**收口**按 case 逐条执行：setup 只跑一次且在所有 case 之前（结果入收据），case 按声明顺序逐条跑并比对退出码，失败点名是哪条。任何未被合法延期的 case 未执行或与期望不符即不通过，不得因多数通过而放行；合法 ac_deferred 优先（记 deferred、不计已验证）。**出图不执行 case**，只判声明完整与可解析。**任务认领 cases 验收时，每个 c…
- 结论：prd + target=REQ-116。c01 直接给出「任一 case 未执行/不符即不通过」的核心判据。

## REQ-117

- source_refs: `codist/2026-11-09-review-reqs#03`
- 认领 clause: `codist/2026-11-09-review-reqs#03#c01`（kind=sentence）
- clause 正文：图纸任务的每个步骤必须同时有：`do`（这一步做什么）、`intent`（`red` 或 `green`）、`expect`（做完后能观察到什么）。
- 所在段落/整节正文：图纸任务的每个步骤必须同时有：`do`（这一步做什么）、`intent`（`red` 或 `green`）、`expect`（做完后能观察到什么）。 只写「跑哪条门禁命令」的步骤不算施工步骤：它证明的是门禁通过，不是这一步把产品推进了。
- REQ statement：图纸的每个施工步骤必须同时写清 `do`（这一步做什么）、`intent`（`red` 或 `green`）与 `expect`（做完后能观察到什么）；只写 `run` 的步骤不算施工步骤。`intent=red` 的步骤必须给出一个负例，且 `expect` 必须点名它打到的那条真实调用边（入口或 wiring 节点）；`intent=green` 的步骤必须给出一个可观察的通过结果。判定不了…
- 结论：prd + target=REQ-117。c01 直接给出 do/intent/expect 三件套。

## REQ-118

- source_refs: `codist/2026-11-09-review-reqs#04`
- 认领 clause: `codist/2026-11-09-review-reqs#04#c01`（kind=sentence）
- clause 正文：架构的每个组件必须带 `req_refs`（该组件承载的需求编号）；组件→需求的覆盖必须能被机器算出，
- 所在段落/整节正文：架构的每个组件必须带 `req_refs`（该组件承载的需求编号）；组件→需求的覆盖必须能被机器算出， 不能只写在正文表格里靠人眼对。
- REQ statement：架构的每个组件必须带 `req_refs`（该组件承载的需求编号）；`req_refs` 指向不存在的 REQ 即拒；某个 REQ 不被任何组件承载时报 warning 并点名该 REQ。只写在正文表格里的映射不算数。
- 结论：prd + target=REQ-118。c01 给出 req_refs 与机器可算的覆盖；同段续行补「只写在正文表格不算数」。

## REQ-119

- source_refs: `codist/2026-11-09-review-reqs#05`
- 认领 clause: `codist/2026-11-09-review-reqs#05#c01`（kind=sentence）
- clause 正文：图纸的每个交付物必须能回答「这个文件/能力由谁生产、被谁消费」：`produces` 或 `infrastructure{owner, reason}`
- 所在段落/整节正文：图纸的每个交付物必须能回答「这个文件/能力由谁生产、被谁消费」：`produces` 或 `infrastructure{owner, reason}` 二者必须有一个，且指向真实路径；只有文件覆盖、没有能力索引的图纸不算通过。
- REQ statement：图纸的每个交付物必须有文件级生产索引：`produces` 或 `infrastructure{owner, reason}` 二者必居其一，且指向本图 `modules` 或 `authority_of` 里真实存在的符号或路径。`produces`/`consumes` 的图级 DAG 关系仍由 REQ-71 判，本条只判「每个交付物有没有归宿」。空名、无名、指向不存在的路径即拒。
- 结论：prd + target=REQ-119。c01 给出 produces 或 infrastructure 二选一，c02 续条款补「指向真实路径」。

## REQ-120

- source_refs: `codist/2026-11-09-review-reqs#07, codist/2026-11-09-review-reqs#10`
- 认领 clause: `codist/2026-11-09-review-reqs#07#c01`（kind=sentence）
- clause 正文：图纸里任何一步引用的模块、测试、夹具，必须由**不晚于该任务**的 `created` 覆盖；安装、脚手架、依赖落地
- 所在段落/整节正文：图纸里任何一步引用的模块、测试、夹具，必须由**不晚于该任务**的 `created` 覆盖；安装、脚手架、依赖落地 这类前置动作必须排在第一次 import 之前。判定不了的（引用不到任何任务）同样拒。
- REQ statement：图纸任一步骤引用的 `src/`、`tests/` 路径必须由不晚于该任务的 `created` 覆盖，或属于本图声明且工作树里已存在的既有文件；`authority_of` 只是行为归属，不算创建。引用测试方法时该方法必须在被引用文件里按 AST 真实存在，文件存在不能代替方法存在。安装、脚手架、依赖落地这类任务必须排在引用它们的任务之前；引用不到任务且文件不存在即拒；「后续任务补齐」不算覆盖…
- 结论：prd + target=REQ-120。c01 给出 created 覆盖与前置任务顺序，c02 续行补「引用不到任务即拒」。

## REQ-121

- source_refs: `codist/2026-11-09-review-reqs#08`
- 认领 clause: `codist/2026-11-09-review-reqs#08#c01`（kind=sentence）
- clause 正文：图纸里出现的技术选型（第三方库、锁方案、UUID 策略等）必须是 ARCH `technology` / `build_buy` 的子集；
- 所在段落/整节正文：图纸里出现的技术选型（第三方库、锁方案、UUID 策略等）必须是 ARCH `technology` / `build_buy` 的子集； 出现架构没定的库或方案即拒，除非先改架构登记并留下决定记录。
- REQ statement：图纸出现的技术选型（第三方库、锁方案、UUID 策略等）必须命中 ARCH `technology[].decision` 字符串，或 `build_buy[].chosen` 的 `id`（`chosen` 为字符串时取自身）；出现未登记的库或方案即拒；同一能力出现两种实现即拒，除非架构先改并留下决定记录。
- 结论：prd + target=REQ-121。c01 给出技术选型必须命中 ARCH 已登记项；同段续行补「未登记即拒、两种实现即拒」。

## REQ-122

- source_refs: `codist/2026-11-09-review-reqs#11`
- 认领 clause: `codist/2026-11-09-review-reqs#11#c01`（kind=sentence）
- clause 正文：图纸的 wiring 必须给出从每个入口到它实际使用的端口/适配器的**路径**；路径不存在即拒。
- 所在段落/整节正文：图纸的 wiring 必须给出从每个入口到它实际使用的端口/适配器的**路径**；路径不存在即拒。 只数边数、或让多个入口共用一条边使全图连通，都不算有路径。
- REQ statement：图纸的 wiring 必须让每个声明节点由某个入口经至少一条边到达（入口自身不计入可达），每个入口必须至少有一条出边；声明了不在 `entrypoints` 或 `modules` 里的节点即拒。多个入口共用一条边时按各自的 BFS 路径判，不能以全图连通代替。
- 结论：prd + target=REQ-122。c01 直接给出「每个入口到端口的路径必须存在」。

## REQ-123

- source_refs: `codist/2026-11-09-review-reqs#12`
- 认领 clause: `codist/2026-11-09-review-reqs#12#c01`（kind=sentence）
- clause 正文：任务声明的 `touches` 必须反映它实际改动的文件类型与层（如 errors/persistence/time/output）；每个任务照抄同一组
- 所在段落/整节正文：任务声明的 `touches` 必须反映它实际改动的文件类型与层（如 errors/persistence/time/output）；每个任务照抄同一组 机制、或把「模块名」当触发器写，都不算如实声明。判定不了就拒。
- REQ statement：任务声明的 `touches` 只能是闭集词（errors/persistence/time/config/state/output/typing/contract/retire/concurrency）；写了闭集外的词（含模块名）即拒；空 `touches` 允许（如纯文档任务）。「改动面是否匹配」与「是否照抄」的语义判断归评审，本条不判。
- 结论：prd + target=REQ-123。c01 给出 touches 必须反映实际改动面；同段续行补闭集与「照抄」的评审边界。
