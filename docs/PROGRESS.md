# 施工进度

> 本文是**生成物，不要手改**。重新生成即可同步。
> 状态口径见 §9；未出图需求的里程碑归属是编辑判断（见 §9 第 3 条），需要操作员确认。

## 1. 一句话现状

M1 已出图并注册（DRW-0001 rev24），7 个任务全部未开工，当前任务是 **T01「跨段读取面、切段与 HEAD」**。75 条需求里 35 条已被 M1 图纸覆盖，18 条正在实施，其余 40 条只有 PRD、还没有图纸。

## 2. 里程碑总览

| 里程碑 | 交付范围 | 图纸 | 覆盖需求 | 覆盖验收 | 状态 |
|---|---|---|---|---|---|
| M1 | 地基与契约 | DRW-0001 rev24 | 32 / 75 | 41 / 94 | 当前实施 |
| M2 | 可执行性与收口 | DRW-0003 rev6 | 21 / 75 | 22 / 94 | 已注册 |
| M3 | 施工闭环 | 无 | 5 / 75 | 6 / 94 | 未出图 |
| M4 | 评审闭环（任务与制品） | 无 | 9 / 75 | 11 / 94 | 未出图 |
| M5 | 督导与裁决 | 无 | 3 / 75 | 6 / 94 | 未出图 |
| M6 | 接入与汇报 | 无 | 5 / 75 | 8 / 94 | 未出图 |

M2–M4 的交付范围取自 `docs/HANDOFF.md` §7；里程碑只定顺序，最终口径仍是 PRD 的 acceptance。

## 3. 需求全表

| 需求 | 内容 | 来源 | 里程碑 | 状态 | 交付它的任务 |
|---|---|---|---|---|---|
| REQ-01 | 真值只有 ledger/ 下的 append-only JSONL（带 prev_hash 链），同一时刻只有一个物理写者。status、current_task、progress、评审待办全部由 fold(events) 派生，不落盘；快照是可删缓存，与链不一致即丢弃重建。不引入持久数据库参与任何判据。 | 用户 | M1 | 当前任务 | T01 T02 T03 T09 |
| REQ-02 | 账本事件封套固定 11 字段，type 取自事件闭集（规模由代码的单一常量决定）；payload 内零时间戳（唯一例外是 prd.registered.payload.confirmed_at，它是签名事实）。hash 覆盖 v…prev_hash，不含自身；首条 prev_hash 为 64 个 0。 | 用户 | M1 | 图纸已注册 | T09 T10 |
| REQ-03 | 谁能发起哪类事件，由一份能力表在一处判定：事件类型 → 允许角色闭集，未登记的类型一律不得发起，不默认放行给任何人；表必须覆盖事件闭集里的每个类型。被拒的发起动作本身也留痕：写一条 capability.denied，actor 记发起角色，payload 带事件类型、角色与原因，任何人不得删改。正文不枚举角色与事件的对应关系。 | 用户 | M1 | 当前任务 | T01 T03 |
| REQ-04 | 切段用高水位，不用硬墙：段内用量达到上限的 90%（8 MiB 或 20000 条任一）时，下一次写入前必须先切段；写前未到 90%、写后超过 100% 也照常写完，不截断不回滚。触发点在追加路径，rotate --force 只是把同一动作手动化。段号与归档顺序由 seq 决定，不看时间；链跨段连续，运行期追加只读最新段；冷启动时 HEAD / snapshot 缺失按缓存重建，只有 HEAD 与链不符才追加 system.recovered。 | 用户 | M1 | 当前任务 | T01 T02 T04 T03 |
| REQ-05 | 同一 commit 加达标环境即可在任意机器继续，机器之间不传状态文件。内容哈希的输入不得出现绝对路径、盘符、主机名、用户名、时间戳或换行风格；路径一律仓库相对 POSIX；命令一律 {python} -m ...；解释器只在启动器一处解析。 | 用户 | M1 | 当前实施图纸 | T06 T10 |
| REQ-06 | 施工串联不并行：worker 派工 → completed → review 派工 → accepted；有 findings 则 repairing → completed → 再评审。依赖门槛是 accepted。worker 只认 current，不自己挑任务。六个非终态各有至少一条合法出口；accepted 与 skipped 两个终态的合法性由进入条件保证，不由出口保证。skipped 分 superseded 与 deferred 两种，见 REQ-40。 | 用户 | M3 | 当前任务 | T01 |
| REQ-07 | 失败分四档：重试换道、用声明默认值推进、降级加通知、阻塞。档 1–3 永不停，只有档 4 停。blocked 不是失败，是「向你提一个必须人答的问题」，且只允许 8 个码，码外即校验拒绝。 | 用户 | M3 | PRD 已注册 | — |
| REQ-08 | 重试与预算全部在 fold 里算，不新增可写字段：attempts 数本轮 dispatch.ended，next_retry_at 由退避表与最后一次 ended 的时间推。tick 至少每 2 s 跑一轮；退避与超时不得引入第二套重试机制；一个 tick 最多推进一个动作。 | 用户 | M5 | PRD 已注册 | — |
| REQ-09 | dispatch 是「一次 agent 启动」：requested 记录 kind、target、runner（通道/供应商/模型）、timeout_s 与提示词的 path+sha256；ended 记录 outcome、退出码、错误分类与截断摘录。耗时由两条事件的 at 派生，不落盘。一次重派就是一条新 dispatch。 | 用户 | M3 | PRD 已注册 | — |
| REQ-10 | note 用于 worker 报告矛盾、歧义、风险与改进，不是阻塞也不是申请。affects_current 为真时唤醒督导（目标 ≤5 s 接手），worker 不因此停轮；为假时不进本轮处理也不排队。督导按 mtime/size 轮询 inbox，零 token。 | 用户 | M3 | PRD 已注册 | — |
| REQ-11 | 督导由常驻当班 agent 会话加 Python 确定性循环构成。判断归 agent（判 findings 真假、插 repair、叫停、选通道、图纸代签、升级）；落账归代码，agent 只能申请动作。tick 调度、账本读写、校验、状态派生、能力清单判定不交给 agent。判断抽成可替换的 judge 接口，离线可用假实现。会话交接发 supervisor.handover（from / to / reason），循环不停；判断落账分三层：事件只写摘要，快照记当时的账本段位与序号、图纸 id 与 revision、任务 id 与状态，证据留在外部只记 path 与 sha256。 | 用户 | M5 | PRD 已注册 | — |
| REQ-12 | 评审是同一 worker 同一次派发内 biz → break → arch 三遍串行，每遍恰好一次 pass.start/end，顺序固定。三遍依据不同真相源：biz 看 req/ac 与 e2e 实际输出，break 看完整 diff 与相邻模块，arch 看本项目已确认的架构纪律。 | 用户 | M4 | PRD 已注册 | — |
| REQ-13 | 架构纪律由每个项目自己确认，工具不替项目决定。开工前 skill 要求 agent 向用户确认清单；用户不懂时以内置 22 条加 M1 元规矩作推荐基线。清单缺失或未确认则不开 pass 3，报 BLOCK_CONFIRM_REQUIRED。机器只校验 finding 引用的 rule 编号存在于已确认清单。 | 用户 | M4 | PRD 已注册 | — |
| REQ-14 | 评审真值是 reviews/<id>/review.jsonl，append-only，一行一条，seq 从 1 连续。人类可读的 review.md 由校验器派生，删了可再生，评审者不手写 md。 | 用户 | M4 | PRD 已注册 | — |
| REQ-15 | findings 按 p0–p3 分级，口径原文写进评审提示词：p0/p1 阻塞 accepted，p2 记收口债务，p3 是「改了更好但不改也对」。不确定时按跨门槛原则判高：p0/p1 取 p0，p1/p2 取 p1，p2/p3 取 p2。 | 用户 | M4 | PRD 已注册 | — |
| REQ-16 | 越界改动按可计算口径判定：changed 减去 declared（本任务 authority 模块与有 wiring 关系的模块的 path_prefix）得到 undeclared。undeclared 非空时 pass 2 必须至少一条 finding 覆盖它，否则校验器报 E_REVIEW_BLAST_UNREPORTED。 | 用户 | M4 | PRD 已注册 | — |
| REQ-17 | 评审校验器 {python} -m codist.review check 逐行校验 review.jsonl，输出确定性 json（按 fid 排序、无时间戳、LF、无 BOM），失败不写产物。码表 17 个全部 block，每个码带可执行 fix；finding code 闭集 12 个，闭集外一律拒绝。 | 用户 | M4 | PRD 已注册 | — |
| REQ-18 | p3 记录但不阻塞 accepted，归档可检索，可用 polish.requested 派工处理。p2 是收口债务清单，只能被修或被 operator.override 显式豁免，没有自动降级成 p3 的路径。 | 用户 | M4 | PRD 已注册 | — |
| REQ-19 | 三通道是回退链不是投票：按通道优先级与组内优先级串行尝试，总预算优先于组合数（评审 ≤6 次或 15 分钟，worker ≤3 次或 90 分钟）。findings 争议走机械筛 → 督导 agent 判（建议通道不同于 findings 来源）→ 争议方仍反驳则 BLOCK_VERDICT_CONFLICT 问人；督导可发回证据要求自查，那是一次重派。 | 用户 | M5 | PRD 已注册 | — |
| REQ-20 | PRD 注册后由 agent 出具建议里程碑划分，与用户沟通并拿到确认后才由校验器写 docs/plan.milestones.json（它是产物，手改无效）；确认落账为一条事件，文件存在不算证据。里程碑 id 为 M 加数字（M1、M2……，按数字排序），图纸的 milestone 只存这个 id。里程碑是图纸的输入：划分未确认不出图，图纸的 milestone 必须是已确认划分里的一个。PRD 只管要什么，排期归里程碑，改划分不重签 PRD。 | 用户 | M1 | 当前实施图纸 | T03 T05 |
| REQ-21 | 图纸说「怎么接」，PRD 说「要什么」。图纸不复制需求正文，只用 traces.req_refs / ac_refs 引用；任务有依赖边、steps、deliverables 与断言；任务只能引用本图 scope 内的需求，越界即 E_TRACE_OUT_OF_SCOPE。 | 用户 | M1 | 当前任务 | T01 |
| REQ-22 | 图级字段含 architecture（层与模块、依赖方向）、confirmation（operator 或 supervisor 代签）、scope（本图覆盖的 REQ 列表）与 milestone（已确认划分里的 id，只存 M1 / M2 形式的字符串）。覆盖只在 scope 内判定，整份 PRD 与按里程碑切图由此兼容。 | 用户 | M1 | 当前任务 | T01 |
| REQ-23 | 每个任务必须写清交付什么：deliverables 列产物，expected 是机器断言（command/file/manual），must_not 列禁止事项，且 machine 断言必须绑定本任务 run 并进入 done_when.evidence。写不出交付物的任务不算设计完。 | 用户 | M1 | 当前任务 | T01 |
| REQ-24 | 图纸校验器 {python} -m codist.drawing check 支持 --stage list（确认前只读自检）与正式校验；结构错短路，其余一次给全；确认前不写产物，失败不写产物。 | 用户 | M1 | 当前任务 | T01 |
| REQ-25 | 图纸校验器码表是一个闭集，规模由代码里的单一闭集常量决定，PRD 不写字面量；每个码都 block、带可执行 fix，覆盖结构、标识、图、追溯、架构、接线、步骤、其他、确认与一致性九组；新增码随需求一起进闭集，并同时给出 fix 与一条收据。 | 用户 | M1 | 当前任务 | T01 |
| REQ-26 | 注册产物 drawings/<id>.rev<n>.json 由校验器独占写，只追加；它是从 md 与账本可重建的派生物，不是第二真值。 | 用户 | M1 | 当前任务 | T01 |
| REQ-27 | 规模上限取 400 行文件、15 个模块、60 条任务（实测 p75–p90），走高水位：文件到 360 行或任务到 54 条时不得再往里加，新东西另起文件或另开图；一次写入把文件带过 400 行不硬截断，但下一次改动前必须先处理。越线必须在该图里写明例外（owner、到期日、capability_ref、为什么不能拆），没有例外的越线一律拒绝；存量已超限的文件视为已越线，不得再增。图纸由 supervisor 代确认时必须带 capability_ref 且授权范围覆盖该图；代签只代表一致与完整，不授权改需求。集成任务 0 或 1 个。 | 用户 | M1 | 当前任务 | T01 |
| REQ-28 | 需求讨论的每一节都必须有显式判定（进 PRD / 并入 / 不做 / 未决），锚点由脚本机械切出，agent 不能自造。PRD 的每条需求回指源锚点，两侧互相指认；账本没走通则拒绝注册 PRD（E_SRC_COVERAGE_OPEN）。未决集合与账本严格相等。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-29 | 督导、worker、reviewer 的约束性提示词是交付物：整块复制追加到用户项目规则文件的尾部，目标文件按项目实际在用的 agent 检测（AGENTS.md / CLAUDE.md / .cursorrules / copilot 四种），判断不了就问人而不默认；已有旧块时按标记精确替换，不留两份。规则块带版本与 digest，是否过期只在 doctor 一处判定（OK / STALE / DRIFT / MISSING）。未注入或未确认阻塞开工（BLOCK_CONFIRM_REQUIRED）；操作员可显式授权强行开工，但授权必须落账，并一直显示到补齐为止。 | 用户 | M6 | PRD 已注册 | — |
| REQ-30 | 交付形态是一个工具、五片 skill、一份注入规则。工具是 {python} -m codist.*，agent 只调不读；五片 skill 按时刻切（记需求 / 出 PRD / 出图 / 评审 / 督导），每片 ≤200 行，另有一片路由 ≤50 行；规则块常驻用户项目。每片只讲此刻该做什么，不复制契约；一次只加载一片，加载两片以上视为阶段判断错误。汇报与规则注入不单独成片。 | 用户 | M6 | PRD 已注册 | — |
| REQ-31 | skill 与工具不许漂移：skill 里出现的每条 {python} -m codist.X（含子命令与 flag），工具都必须真实支持；由 doctor 自检，不一致报 SKILL_DRIFT 并阻塞开工。理由是这种漂移不会自己报错——skill 指挥 agent 调一个不存在的命令，agent 绕过去继续往下走，可能一整条流程从来没被执行过。 | 用户 | M6 | PRD 已注册 | — |
| REQ-32 | 下一步由工具判，不由 agent 猜：codist.next 读账本，输出当前阶段、唯一建议动作、该加载哪片 skill、被什么挡住；不猜、不缓存、不取墙钟。agent 开工第一步就是跑它，它给出的阶段与 skill 的触发描述不一致时报 ROUTE_MISMATCH。进度报告是给人看的六档状态，不能替代这一步。 | 用户 | M6 | PRD 已注册 | — |
| REQ-33 | 进度报告是生成物：{python} -m codist.plan --write 生成 docs/PROGRESS.md，纯 markdown 表格不含代码块；--check 校验是否过期。六档状态按需求到达的最远阶段判定，任务到需求的映射直接读 traces，不另建表。生成器不取墙钟，同一输入逐字节相同。 | 用户 | M6 | PRD 已注册 | — |
| REQ-34 | 已受理的任务永久冻结：id、traces、断言、证据不可改，也不许从图里消失。图纸升 revision 时，上一版已派发或已受理的任务必须仍在，否则报 E_REVISION_DROPS_ACCEPTED。已派发未完成的任务可以被 skip，但要留痕（谁授权、为什么）；未派发的一切可动。 | 用户 | M2 | PRD 已注册 | — |
| REQ-35 | scope 可以增（新 REQ / AC 进本图）也可以减（未完工的范围挪去别的图或里程碑），前提是任何 revision 的 scope 覆盖本图所有已受理任务引用的条目。每次变更留一条范围记录（谁批、增删了什么、减掉的去了哪里），减掉的条目必须写进 removed_refs[]（ref、去向、批准人、at），缺任何一段即拒；已移出 scope 的条目不许再被旧任务认领。变更计入变更预算。新需求不许被门禁变成永久阻塞。 | 用户 | M2 | PRD 已注册 | — |
| REQ-36 | 同一里程碑可以有多张图：新需求默认长一张新图，旧图不动。任务依赖可以跨图，写成 DRW-0002/T01；指向不存在的图或任务报 E_DEPEND_UNKNOWN_DRAWING。改现行图只在「这次变动不改变这张图在验收什么」时允许，并且计入预算。 | 用户 | M2 | PRD 已注册 | — |
| REQ-37 | PRD 升版不追溯历史图纸：图纸钉住它校验时依据的那一版，历史版本的哈希从 registry 与账本里取，不要求磁盘上的 PRD 是同一版；只有新 revision 的图纸必须钉最新已注册版本。PRD 升版后逐图判断新需求是否落在该图 scope 内：落在内则该图失效、需要升 revision；不落在则不受影响。这个判断用 scope 与变更 REQ / AC 求交，可机器做。 | 用户 | M1 | 当前实施图纸 | T05 T10 |
| REQ-38 | repair 任务有机器入口：图纸 md 由督导改，改动经 codist.drawing amend --reason repair --of <rev> 比对新旧版本差集，过了才写 rev n+1、更新 REGISTRY、发 drawing.validated{reason:repair}；旧 revision 一律保留。默认允许督导在自己的能力范围内直接插，不必每次问人；代签只代表一致与完整。差集触及 scope、milestone 或已派发任务即拒绝（E_SCOPE_FROZEN）并转操作员。 | 用户 | M2 | PRD 已注册 | — |
| REQ-39 | 预算是一张表，不是散落的魔法数字：每张图任务数 ≤60、同一任务 repair 轮数 ≤K（默认 2）、已动工图的变更次数 ≤3。前两项从出图起生效，第三项从动工起计，且只有产出新 revision 的改动算一次。任何时刻操作员可以调高或调低，调整要签；降上限不回溯。到顶不自动放行，报 BLOCK_AMEND_BUDGET 并阻塞等人答：开新图还是改上限。 | 用户 | M2 | PRD 已注册 | — |
| REQ-40 | 跳过有两种，只有一种能回来。superseded（被取代）永久不可复活，必须带 superseded_by 指向接手任务，依赖它的边自动改指；deferred（暂缓）可用 task.resumed 回到 pending，id 不变，不做断点续做。复活的顺序一律由 depends_on 决定，不插队；要插队就改依赖、走图变更。任何 revision 都不许存在指向 skipped 任务的依赖，违反报 E_DEPEND_SKIPPED。 | 用户 | M3 | PRD 已注册 | — |
| REQ-41 | PRD 带 glossary：每个专有名词给出定义、谁写、何时写、字段与空态语义。需求文本里出现的术语必须在表内，否则报 E_TERM_UNDEFINED。术语定义本身也要有 source_refs。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-42 | 图纸的每个必填字段必须有至少一条 REQ 认领，否则报 E_FIELD_NO_REQUIREMENT。intent 取 red / green：red 的收据是失败且失败原因匹配，不是退出 0。prerequisite 只允许 prd_registered / task_accepted / milestone_confirmed 三种谓词，参数按对象 id 校验，谓词外一律拒绝。 | 用户 | M1 | 当前实施图纸 | T04 |
| REQ-43 | 图纸校验在字段之外再加一层关系检查：步骤用到的命令若匹配某入口的 invoke，该入口的 created_by 必须在本任务的依赖闭包里（E_STEP_USES_LATER_ENTRYPOINT）；每个入口只由一个任务创建（E_ENTRY_CREATED_TWICE）；每个模块至少被一条 wiring 触达（E_MODULE_UNREACHABLE）；authority 声明必须被接线覆盖。 | 用户 | M1 | 当前实施图纸 | T07 T12 |
| REQ-44 | 图纸签署前必须有一次干跑：把图交给没有出图上下文的 worker，只读不实现，回报任务边界、判据映射与缺口。干跑记录落在 dispatch/<图纸>/dry-run.md，必须在 confirmation.at 之前存在；图纸机器块不承载这条记录，避免签名被一个非合同字段绑死。回报的缺口未处置时不得签署。 | 用户 | M1 | 当前实施图纸 | T07 T12 |
| REQ-45 | 图纸可以有一个 kind: baseline 的任务：实现已经在仓库里，本任务只补齐断言与证据，交付物是断言与收据而不是新代码；它同样走 completed → reviewing → accepted，不是直接放行。must_not 必须写「不得改实现」，除非断言暴露出缺陷（那走 repair）。 | 用户 | M1 | 当前任务 | T01 |
| REQ-46 | 里程碑条目除覆盖的 REQ 外必须写起点状态与目标状态，并可以 after 指向另一个里程碑；图纸校验读它，保证一张图不会在它的前置里程碑之前开工。 | 用户 | M1 | 当前实施图纸 | T05 |
| REQ-47 | 账本对外只有一个读取面：按 seq 升序返回全部段（current 与 archive 拼接）的事件，段边界对调用方不可见；消费者不得自己打开段文件或归档目录。读取面不缓存、不校验哈希链，但必须检查段的连续性：seq 空洞、段重名或段缺失一律硬失败并报 E_SEGMENT_TAMPERED，不许跳过或吞掉。哈希链校验归校验面。 | 用户 | M1 | 当前任务 | T01 T04 T03 |
| REQ-48 | system.recovered 由工具自身（validator）在恢复路径写入，只有 validator 角色有该能力；写入前提是 HEAD 与链不符，幂等键是 (type, last_hash)，同一不一致状态只写一条。worker 与其他角色一律不得写该类事件，尝试写入必须被拒。 | 用户 | M1 | 当前实施图纸 | T02 |
| REQ-49 | 部署方式是可编辑安装：pip install -e . 之后 {python} -m codist.* 在任何目录都能跑，不要求设置 PYTHONPATH。prerequisite 谓词闭集增加 package_installed(<name>)，用 importlib.util.find_spec 判定。是否达标以“不设 PYTHONPATH 时命令能跑通”为准。 | 用户 | M1 | 当前实施图纸 | T04 |
| REQ-50 | rotate --force 遇到空 current 是幂等空操作：退出 0、不产生新段、不改 HEAD。只有账本目录或 current.jsonl 缺失才退出 2 并报 E_LEDGER_MISSING。空输入上不许制造空段，否则重复执行会切出无穷多个空段。 | 用户 | M1 | 当前任务 | T01 |
| REQ-51 | 任务的 declarations 增加 import_only：仓库相对路径数组，语义是本任务只改这些文件的 import 行。越界判定把这类改动算作已声明；实现侧必须能证明 diff 只有 import 行变化，超出一行即视为新能力，须回到 authority_of 声明。测试文件的属主是它测的那个模块的属主：tests/test_<模块>.py 与 tests/test_<模块>_*.py 都随该模块的 authority 一起算已声明，不必为测试文件单开一条 authority_of。 | 用户 | M1 | 当前任务 | T01 T05 |
| REQ-52 | PRD 里以闭集形式出现的名字必须存在：事件类型、prerequisite 谓词、错误码都要在代码的对应闭集常量里；闭集规模以代码常量为唯一事实，PRD 不重复声明数字。违反只报 warning（E_REQ_REF_UNKNOWN），不拒绝注册，但必须处置。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-53 | 每条 AC 的验收命令必须能解析：`-m codist.<模块>` 指向已存在的模块，`-m unittest tests.<模块>` 指向已存在的测试文件。解析不到只报 warning（E_AC_UNREACHABLE），不拒绝注册——需求先于实现是常态，但评审必须处置这条 warning。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-54 | 账本读取面遇到结构损坏（seq 空洞、段重名、段缺失）时抛出带码的拒绝；读账本的每条命令（prd、drawing、milestones、plan）必须把它转成自己的退出 2 与首行 {code}: {detail}，不许漏成 3「内部错误」或 traceback，也不许在读取路径重建。空账本夹具一律删整个 ledger/：只删一段按篡改处理。缓存缺失仍按 REQ-04 重建，两条不冲突。 | 用户 | M1 | 当前任务 | T01 T04 T06 T03 |
| REQ-55 | 工具能自己新建 DSH 会话并投递提示：用 DSH_HOME 下 .credentials.yaml 的 client-connection/browser-session 密钥本地签 dsh-auth-<authority> cookie，再 POST /api/session/{create,prompt}。密钥只在内存，不进日志、prompt、账本；cookie 绑 authority。失败分 E_DSH_AUTH、E_DSH_UNREACHABLE、E_DSH_CREATE_REJECTED、E_DSH_PROMPT_REJECTED 四类，不许重启或另起 DSH 服务。 | 用户 | M1 | 当前实施图纸 | T07 T03 |
| REQ-56 | 里程碑的「完成」只有一个权威：validator 追加一条里程碑收口事件（事件闭集扩一类，新增 milestone.closed），写入后该里程碑内的图纸冻结。判据分 L0 覆盖闭包、L1 执行闭包、L2 收口三层，全绿才允许收口；事件带可重算的 evidence_digest，同一证据只收口一次。三层判据与六组变异见 AC-72。 | 用户 | M2 | 当前任务 | T01 T02 T03 T04 T05 T06 T07 |
| REQ-57 | 图纸进入收口时，p1 与 p2 未关闭即不得收口；p3 要挂账必须转成有 owner 与到期条件的欠账记录。「记在 review.md 里」不算归宿：评审结论只有两种结局——关闭，或立一条可复核的欠账记录。 | 用户 | M4 | PRD 已注册 | — |
| REQ-58 | 一个入口的调用链不允许穿过别的任务 authority 的符号，除非图纸显式声明双属主（解析归 A、行为归 B）。按最小可判形态落地：禁穿越 + 双属主声明是图纸里一条可读字段。created_by 仍表示创建者；整条链的解析归属另用可选的 resolution_by 记录（纯增量，判据仍按符号判，缺省按 created_by 推）。 | 用户 | M2 | PRD 已注册 | — |
| REQ-59 | 凡对接外部宿主的模块，验收里必须有一条只读、对当前宿主的自检；可以跳过，但跳过要留痕，不许静默不跑。离线夹具仍然要有，但不能是唯一证据。codist.doctor 增加凭据可读探测：按记录键读，只报 set / unset / 形状不符 三态，不打印值、不联网。 | 用户 | M2 | PRD 已注册 | — |
| REQ-60 | 需求沟通记录是追加式账本：只许追加锚点、修订正文措辞；不许删除已存在的锚点，不许把已判定（prd / to_prd）降级为 undecided，不许整份替换文件。确需作废的锚点写进 retired[]（id、reason、by、at），判定改 retired，正文保留并标注。sources check 以一份提交进仓库的锚点基线为准：锚点消失或判定降级一律拒绝注册。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-61 | 图纸的声明语言必须完备且封闭：declarations 的键是闭集；路径属主按序派生、一次只判一个，没有模块属主的既有文件进仓库级 OWNERS 表；未被声明覆盖的缺口只能由督导裁决并落成五段记录；注册前按固定八问回答属主、错误码、顺序、幂等、锁、配置、确定性、证据。细则见 AC-77 至 AC-80。 | 用户 | M1 | 当前任务 | T01 T02 T03 T04 T10 |
| REQ-62 | 任务的交付物必须回指它兑现的 REQ/AC（deliverable 带 req_refs，或登记 infrastructure 并写 owner 与理由）。每条 command 型 AC 的 verify.cmd 必须由认领该 AC 的任务的某个步骤实际执行；比对按归一化后的测试模块集合与命令入口做，不按字面字符串。traces 只证明引用存在，不证明能力被生产：认领了某条 AC 却没有任何步骤跑它，一律拒绝。 | 用户 | M2 | PRD 已注册 | — |
| REQ-63 | 每个公开错误码、开关与子命令必须被某条 REQ/AC 认领，或在图纸里登记 infrastructure（owner、理由、回指）。存量按棘轮处理：冻结当前基线、只判新增，基线内条目逐条清退，不允许把存量一次性登记成 infrastructure；同一 owner 的 infrastructure 条目超过 10 条即拒。 | 用户 | M2 | PRD 已注册 | — |
| REQ-64 | 不可达 AC 的判定分两处：注册 PRD 时只报 warning（需求先于实现是常态），出图校验与里程碑收口检查是 block。--strict 必须有真实消费者：出图与收口默认带上它；没有消费者即视为该需求未实现。 | 用户 | M2 | PRD 已注册 | — |
| REQ-65 | 里程碑覆盖由计算得出，不靠声明。三向闭包同时成立才算 L0 绿：图的 scope 是该图 milestone 的 REQ 子集；该 milestone 的每条 REQ 至少被该里程碑内一张已注册图的 scope 覆盖；该 milestone 的每条 AC 被某张图的 traces.ac_refs 引用，且在同一张图里被某个任务认领。任一方向缺一条即拒收口，并给出缺的是哪条。 | 用户 | M2 | PRD 已注册 | — |
| REQ-66 | PRD 升版必须给出影响面，覆盖 statement、criterion、verify、acceptance 链接、source_refs、glossary、out_of_scope 七类变化；changed_refs 为空但上述任一类真的变了，即视为影响面漏报。受影响图按 scope 与变更 REQ/AC 求交标失效并进复验；不在 scope 内的图不受影响。 | 用户 | M2 | PRD 已注册 | — |
| REQ-67 | 图纸骨架由生成器从已注册 PRD 与已确认里程碑表产出，包含任务、依赖、交付物与 traces 草稿。门挂在注册口：骨架必须通过正式图纸校验（含 L0、L1、L2 与产物闭包）才允许落盘为候选；生成器自己不判绿，只输出缺口清单。生成器不生成 PRD 正文，也不改已注册产物。 | 用户 | M2 | PRD 已注册 | — |
| REQ-68 | 评估器对一份需求讨论跑完整链路，只读已存在的产物（PRD、图纸、里程碑表、显式基线），不读工作树、不调生成器、不取墙钟。输出确定性 JSON：机器通过率、逐条失败，以及 review.pending[]——机器判不了、必须留给评审的条目。它是差距度量工具，不是门禁，不写库、不改任何产物。 | 用户 | M2 | PRD 已注册 | — |
| REQ-69 | 图纸的声明必须与事实一致，六条各自独立判定：created_by 要么是该入口 authority 的属主、要么显式写 resolution_by；task_accepted(X) 的 X 在依赖闭包里且不是自己；prd_registered(PRD, N) 的 N 等于该图钉住的版本或 registry 里存在；每个步骤的命令解析到某入口的 invoke、已声明模块的 path_prefix 或显式 runner 白名单；每条 wiring 的 from 入口被创建者下游某任务的步骤走到；entrypoint 的 e2e.cmd 签名等于 invoke。任一不过即拒。 | 用户 | M2 | PRD 已注册 | — |
| REQ-70 | 锚点基线除 verdict 与 target 外还必须存正文摘要与行区间。正文改动而标题不变时判定作废，必须重判；只比对标题不算内容未变。摘要对不上即报漂移并拒绝注册 PRD。 | 用户 | M2 | PRD 已注册 | — |
| REQ-71 | 图纸 @3 起任务声明 produces[] 与 consumes[]：默认从 declarations、authority 与步骤命令派生，派生不出的才显式登记并回指 REQ。按图建 DAG 判六件事：消费在生产之后、消费在依赖闭包内、被消费的产物有人生产、生产有主（REQ/AC 或 infrastructure）、被认领的需求有产物兑现、声明的依赖与产物依赖不矛盾（不一致先只报 warning）。@2 图只读兼容，不判这一层。 | 用户 | M2 | PRD 已注册 | — |
| REQ-72 | PRD、里程碑与图纸在机器校验之后必须过一次 agent review，评审者能拿到机器校验结果。评审侧重按制品分开：PRD 判需求原子性（该合/该拆）、矛盾与已确认架构的冲突；里程碑判切分粒度与覆盖；图纸判任务边界与顺序。评审结论随注册入库，必须关掉或转成可复核的欠账，不许只写在聊天里。授权方式不变：PRD 每版由 operator 确认，里程碑与图纸可一次性委派督导签收；不设机器强制校验。 | 用户 | M4 | PRD 已注册 | — |
| REQ-73 | 一张图的最后一个任务是收口任务：它把本图全部任务推到终态、写本图的收口记录、并声明写权去向。图纸的写权不再由代码常量决定：每张图在注册产物里声明移交记录（模块 → 承接图/任务、生效 revision、capability_ref），校验器只读已注册产物，不读源码常量。没有移交记录的模块仍按“本图声明”派生。收口任务未完成前不得移交写权；收口后本图冻结，不得再被派工，除非走重开（REQ-74）。 | 用户 | M2 | 图纸已注册 | T11 |
| REQ-74 | 已收口的图纸可以被重开：operator 或获委派的督导写一条重开事件（reason、批准人、capability_ref、范围），本图重新取得写权，但只能加 repair 或 fix-only 任务，不得改已受理任务的 traces 与断言。修复后重新收口，重开与再收口都要留账；重开次数计入变更预算（REQ-39）。重开的图不能把已经交出去的模块再抢回来，要收回必须 operator 显式批准并写新的移交记录。 | 用户 | M2 | PRD 已注册 | — |
| REQ-75 | 命令型证据与 AC 的 verify 可以声明 expect_code：退出码与 stderr 首行码都相等才算通过；没声明的只判退出码，并在收口证据里记明“未声明码”，不许默认通过。凡以内置码拒绝的入口必须把 `{code}: {detail}` 写到 stderr 首行；把码打到 stdout 的入口不算满足本需求。 | 用户 | M2 | PRD 已注册 | — |

## 4. 图纸

| 图纸 | 里程碑 | 版本 | 注册状态 | 覆盖需求 | 任务 | 入口 |
|---|---|---|---|---|---|---|
| DRW-0001 | M1 | rev24 | 已注册（账本 seq 62） | REQ-01 … REQ-20 | 7 个，全部未开工 | T01 |
| DRW-0002 | M1 | rev18 | 已注册（账本 seq 71） | REQ-21 … REQ-73 | 12 个，全部未开工 | T01 |
| DRW-0003 | M2 | rev6 | 已注册（账本 seq 78） | REQ-56 | 7 个，全部未开工 | T01 |

## 5. 任务映射

| 任务 | 名称 | 依赖 | 覆盖需求 | 覆盖验收 | 交付物 | 验收项 | 状态 |
|---|---|---|---|---|---|---|---|
| T01 | 跨段读取面、切段与 HEAD | 无 | REQ-01 03 04 06 47 50 51 54 | AC-01 05 06 63 66 67 70 | 18 | 10 | 当前任务 |
| T02 | 冷启动恢复与 system.recovered 的唯一写者 | T01 | REQ-01 04 48 | AC-06 07 64 | 3 | 3 | 等 T01 |
| T04 | 派生视图迁移到跨段读取面 | T01 | REQ-04 47 54 | AC-06 63 70 | 5 | 5 | 等 T01 |
| T05 | 越界判定与 import_only | T01 | REQ-51 | AC-67 | 7 | 5 | 等 T01 |
| T06 | drawing 与 milestones 的结构损坏出口 | T01 T04 | REQ-54 | AC-70 | 3 | 2 | 等 T01 T04 |
| T07 | DSH 会话通道：本地签 cookie 与建会话 | T01 | REQ-55 | AC-71 | 6 | 4 | 等 T01 |
| T03 | 端到端自检：切段、校验、恢复、派生与三条命令的出口 | T01 T02 T04 T05 T06 T07 | REQ-01 03 04 20 47 54 55 | AC-01 05 06 07 29 63 70 71 | 4 | 13 | 等 T01 T02 T04 T05 T06 T07 |

## 6. 验收覆盖

| 需求 | 验收项 | 已认领 | 认领任务 | 缺口 |
|---|---|---|---|---|
| REQ-01 | AC-01 02 | 2 / 2 | T01 T03 T09 | — |
| REQ-02 | AC-03 04 | 2 / 2 | T09 T10 | — |
| REQ-03 | AC-05 | 1 / 1 | T01 T03 | — |
| REQ-04 | AC-06 07 | 2 / 2 | T01 T02 T04 T03 | — |
| REQ-05 | AC-08 09 | 2 / 2 | T06 | — |
| REQ-06 | AC-10 11 | 0 / 2 | — | AC-10 11 |
| REQ-07 | AC-12 | 0 / 1 | — | AC-12 |
| REQ-08 | AC-13 | 0 / 1 | — | AC-13 |
| REQ-09 | AC-14 | 0 / 1 | — | AC-14 |
| REQ-10 | AC-15 | 0 / 1 | — | AC-15 |
| REQ-11 | AC-16 17 45 | 0 / 3 | — | AC-16 17 45 |
| REQ-12 | AC-18 | 0 / 1 | — | AC-18 |
| REQ-13 | AC-19 | 0 / 1 | — | AC-19 |
| REQ-14 | AC-20 21 | 0 / 2 | — | AC-20 21 |
| REQ-15 | AC-22 | 0 / 1 | — | AC-22 |
| REQ-16 | AC-23 | 0 / 1 | — | AC-23 |
| REQ-17 | AC-24 25 | 0 / 2 | — | AC-24 25 |
| REQ-18 | AC-26 | 0 / 1 | — | AC-26 |
| REQ-19 | AC-27 28 | 0 / 2 | — | AC-27 28 |
| REQ-20 | AC-29 30 | 2 / 2 | T05 T03 | — |
| REQ-21 | AC-31 | 1 / 1 | T01 | — |
| REQ-22 | AC-32 | 1 / 1 | T01 | — |
| REQ-23 | AC-33 | 1 / 1 | T01 | — |
| REQ-24 | AC-34 | 1 / 1 | T01 | — |
| REQ-25 | AC-35 | 1 / 1 | T01 | — |
| REQ-26 | AC-36 | 1 / 1 | T01 | — |
| REQ-27 | AC-37 | 1 / 1 | T01 | — |
| REQ-28 | AC-38 39 | 2 / 2 | T08 | — |
| REQ-29 | AC-40 41 46 | 0 / 3 | — | AC-40 41 46 |
| REQ-30 | AC-47 | 0 / 1 | — | AC-47 |
| REQ-31 | AC-48 | 0 / 1 | — | AC-48 |
| REQ-32 | AC-49 | 0 / 1 | — | AC-49 |
| REQ-33 | AC-42 43 | 0 / 2 | — | AC-42 43 |
| REQ-34 | AC-44 | 0 / 1 | — | AC-44 |
| REQ-35 | AC-52 | 0 / 1 | — | AC-52 |
| REQ-36 | AC-53 | 0 / 1 | — | AC-53 |
| REQ-37 | AC-54 | 1 / 1 | T05 T10 | — |
| REQ-38 | AC-50 51 | 0 / 2 | — | AC-50 51 |
| REQ-39 | AC-55 | 0 / 1 | — | AC-55 |
| REQ-40 | AC-56 | 0 / 1 | — | AC-56 |
| REQ-41 | AC-57 | 1 / 1 | T08 | — |
| REQ-42 | AC-58 | 1 / 1 | T04 | — |
| REQ-43 | AC-59 | 1 / 1 | T07 T12 | — |
| REQ-44 | AC-60 | 1 / 1 | T07 T12 | — |
| REQ-45 | AC-61 | 1 / 1 | T01 | — |
| REQ-46 | AC-62 | 1 / 1 | T05 | — |
| REQ-47 | AC-63 | 1 / 1 | T01 T04 T03 | — |
| REQ-48 | AC-64 | 1 / 1 | T02 | — |
| REQ-49 | AC-65 | 1 / 1 | T04 | — |
| REQ-50 | AC-66 | 1 / 1 | T01 | — |
| REQ-51 | AC-67 | 1 / 1 | T01 T05 | — |
| REQ-52 | AC-68 | 1 / 1 | T08 | — |
| REQ-53 | AC-69 | 1 / 1 | T08 | — |
| REQ-54 | AC-70 | 1 / 1 | T01 T04 T06 T03 | — |
| REQ-55 | AC-71 | 1 / 1 | T07 T03 | — |
| REQ-56 | AC-72 | 1 / 1 | T01 T02 T04 T05 T06 T07 T03 | — |
| REQ-57 | AC-73 | 0 / 1 | — | AC-73 |
| REQ-58 | AC-74 | 0 / 1 | — | AC-74 |
| REQ-59 | AC-75 | 0 / 1 | — | AC-75 |
| REQ-60 | AC-76 | 1 / 1 | T08 | — |
| REQ-61 | AC-77 … 80 | 4 / 4 | T01 T02 T04 T03 T10 | — |
| REQ-62 | AC-81 | 0 / 1 | — | AC-81 |
| REQ-63 | AC-82 | 0 / 1 | — | AC-82 |
| REQ-64 | AC-83 | 0 / 1 | — | AC-83 |
| REQ-65 | AC-84 | 0 / 1 | — | AC-84 |
| REQ-66 | AC-85 | 0 / 1 | — | AC-85 |
| REQ-67 | AC-86 | 0 / 1 | — | AC-86 |
| REQ-68 | AC-87 | 0 / 1 | — | AC-87 |
| REQ-69 | AC-88 | 0 / 1 | — | AC-88 |
| REQ-70 | AC-89 | 0 / 1 | — | AC-89 |
| REQ-71 | AC-90 | 0 / 1 | — | AC-90 |
| REQ-72 | AC-91 | 0 / 1 | — | AC-91 |
| REQ-73 | AC-92 | 1 / 1 | T11 | — |
| REQ-74 | AC-93 | 0 / 1 | — | AC-93 |
| REQ-75 | AC-94 | 0 / 1 | — | AC-94 |

合计：94 条验收，43 条已由任务认领，51 条待出图。

## 7. 底层支撑与实现缺口

这些要么是你没明说但必须有（推断项），要么是已确认却还没实现的支撑面。它们不改变需求清单，但会决定里程碑能否真收口。

| 项 | 隶属需求 | 现状 | 卡住什么 |
|---|---|---|---|
（暂无）

## 8. 未决项

这些还没定，不要在图纸里假装已定。

| # | 项 | 来源 | 为什么没定 |
|---|---|---|---|
（暂无）

## 9. 口径与生成规则

**状态六档**

| 状态 | 判据 |
|---|---|
| 需求未决 | 只在草稿文档或待办里出现，PRD 没有对应条目 |
| 需求明确 | PRD 有该条目，但所属 revision 未落 `prd.registered` |
| PRD 已注册 | 账本存在覆盖它的 `prd.registered`，且没有图纸认领 |
| 图纸已注册 | 有已注册图纸的 `scope` 覆盖它，且该图纸尚无任务开工 |
| 当前实施图纸 | 覆盖它的图纸正在施工，但不是当前任务所在的那条需求 |
| 当前任务 | 覆盖它的任务就是当前开工任务 |

**各列来源**

| 列 | 来源 |
|---|---|
| 需求内容、来源、验收项 | `prd/PRD-0001.md` 机器块的 `requirements` 与 `acceptance` |
| 图纸、里程碑、覆盖范围、任务依赖 | `drawings/*.md` 机器块的 `milestone`、`scope`、`tasks` |
| 任务覆盖需求与验收 | 任务自己的 `traces.req_refs` 与 `traces.ac_refs`（已由校验器强制在 scope 内） |
| 注册状态 | `prd/REGISTRY.json`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` |
| 未出图需求的里程碑 | 编辑判断，权威在同目录 `plan.milestones.json` |
| 底层缺口与未决项 | 编辑判断，权威在同目录 `plan.gaps.json` |
