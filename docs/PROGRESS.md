# 施工进度

> 本文是**生成物，不要手改**。重新生成即可同步。
> 状态口径见 §9；未出图需求的里程碑归属是编辑判断（见 §9 第 3 条），需要操作员确认。

## 1. 一句话现状

M10B 已出图并注册（DRW-0059 rev4），6 个任务，2 个已完成，当前任务是 **T02「暂停终态与裁决绑定的只读折叠恢复链路」**。214 条需求里 204 条已被 M10B 图纸覆盖，47 条正在实施，其余 10 条只有 PRD、还没有图纸。

## 2. 里程碑总览

| 里程碑 | 交付范围 | 图纸 | 覆盖需求 | 覆盖验收 | 状态 |
|---|---|---|---|---|---|
| M1 | 地基与契约 | DRW-0001 rev30 | 32 / 214 | 41 / 240 | 已收口 |
| M2 | 可执行性与收口 | DRW-0003 rev17 | 24 / 214 | 24 / 240 | 已收口 |
| M3 | 施工闭环 | DRW-0011 rev2 | 17 / 214 | 20 / 240 | 已收口 |
| M4 | 设计链闭环与评审占位 | DRW-0014 rev3 | 12 / 214 | 17 / 240 | 已收口 |
| M5 | 冷启动缺口修复 | DRW-0015 rev3 | 7 / 214 | 7 / 240 | 已收口 |
| M5B | 修复轮：图纸静态检查与契约格式 | DRW-0017 rev1 | 7 / 214 | 7 / 240 | 已收口 |
| M5C | 图纸契约提升：两条误报规则与 @7 生效点 | DRW-0018 rev4 | 3 / 214 | 3 / 240 | 已收口 |
| M6 | 四类制品评审：工具、契约、门禁与通道 | DRW-0016 rev5 | 30 / 214 | 35 / 240 | 已收口 |
| M7 | worker 运行时：四类 worker、三轴派发、提交门与收据 | DRW-0020 rev2 | 13 / 214 | 13 / 240 | 已收口 |
| M7B | 需求变更冲击锥与无自锁对齐流 | DRW-0022 rev2 | 5 / 214 | 5 / 240 | 已收口 |
| M8 | Worker 标准工具化与评审收口：worker 入口、薄通道适配器、统一 agent 配置、账本 L1/L2 投影、教学三件套与评审三段改造 | DRW-0023 rev10 | 16 / 214 | 18 / 240 | 已收口 |
| M9 | 机器督导常驻运行时：单实例守护、有序图纸队列、终态分流与双栈唤醒、软预算与熔断、交接班租约与临时任务 | DRW-0025 rev1 | 15 / 214 | 17 / 240 | 已收口 |
| M10A | 止血与解锁：发布卫生、到期债、运行期缺陷、重派路由、预检、棘轮额度、图纸终态与仪式命令化 | DRW-0048 rev12 | 12 / 214 | 12 / 240 | 已收口 |
| M10C | 收敛地基、通道与教学：单一可见账本、谱系止损、简易修订、设计派工、错误封套、教学遥测与决策收件箱 | DRW-0064 rev3 | 11 / 214 | 11 / 240 | 已注册 |
| M10B | 门禁说真话：受理版钉 basis、收口两栏、红绿配对、负例阻断、证据豁免、文档评审桥与裁决扩展 | DRW-0059 rev4 | 10 / 214 | 10 / 240 | 当前实施 |

M2–M4 的交付范围取自 `docs/HANDOFF.md` §7；里程碑只定顺序，最终口径仍是 PRD 的 acceptance。

## 3. 需求全表

| 需求 | 内容 | 来源 | 里程碑 | 状态 | 交付它的任务 |
|---|---|---|---|---|---|
| REQ-01 | 真值只有 ledger/ 下的 append-only JSONL（带 prev_hash 链），同一时刻只有一个物理写者。status、current_task、progress、评审待办全部由 fold(events) 派生，不落盘；快照是可删缓存，与链不一致即丢弃重建。不引入持久数据库参与任何判据。 | 用户 | M1 | 当前任务 | T01 T02 T04 T06 T03 T09 |
| REQ-02 | 账本事件封套固定 11 字段，type 取自事件闭集（规模由代码的单一常量决定）；事件发生时间只写封套 at，payload 不重复写发生时间；prd.registered.payload.confirmed_at 是签名事实，grant.recorded.payload.expires_at 是授权到期事实，均不是本事件的发生时间。hash 覆盖 v…prev_hash，不含自身；首条 prev_hash 为 64 个 0。 | 用户 | M1 | 图纸已注册 | T09 T10 |
| REQ-03 | 谁能发起哪类事件，由一份能力表在一处判定：事件类型 → 允许角色闭集，未登记的类型一律不得发起，不默认放行给任何人；表必须覆盖事件闭集里的每个类型。被拒的发起动作本身也留痕：写一条 capability.denied，actor 记发起角色，payload 带事件类型、角色与原因，任何人不得删改。正文不枚举角色与事件的对应关系。（rev32）能力表按 worker 类型细分 worker 可发的事件，见 REQ-149。 | 用户 | M1 | 当前实施图纸 | T01 T03 |
| REQ-04 | 切段用高水位，不用硬墙：段内用量达到上限的 90%（8 MiB 或 20000 条任一）时，下一次写入前必须先切段；写前未到 90%、写后超过 100% 也照常写完，不截断不回滚。触发点在追加路径，rotate --force 只是把同一动作手动化。段号与归档顺序由 seq 决定，不看时间；链跨段连续，运行期追加只读最新段；冷启动时 HEAD / snapshot 缺失按缓存重建，只有 HEAD 与链不符才追加 system.recovered。 | 用户 | M1 | 当前任务 | T01 T02 T04 T03 |
| REQ-05 | 同一 commit 加达标环境即可在任意机器继续，机器之间不传状态文件。内容哈希的输入不得出现绝对路径、盘符、主机名、用户名、时间戳或换行风格；路径一律仓库相对 POSIX；命令一律 {python} -m ...；解释器只在启动器一处解析。 | 用户 | M1 | 当前实施图纸 | T06 T10 |
| REQ-06 | 施工串联不并行：派工 → completed → 督导 review 派工 → accepted；有 findings 则 repairing → completed → 再评审。依赖门槛是 accepted。代码 worker 只认 current，不自己挑任务。六个非终态各有至少一条合法出口；四类派发与阶段见 REQ-141。代码类默认路径改为轮内自审：提交前在轮内调标准评审，P0/P1 清零且过提交门才 submit 并进 completed；完成后仅督导可选独立复核，不得先提交后补报告；串联与 accepted 门槛不因自审改变。 | 用户 | M3 | 当前实施图纸 | T01 T05 |
| REQ-07 | 失败分四档：重试换道、用声明默认值推进、降级加通知、阻塞。档 1–3 永不停，只有档 4 停。blocked 不是失败，是「向你提一个必须人答的问题」，且只允许 8 个码，码外即校验拒绝。 | 用户 | M3 | 当前任务 | T02 T05 |
| REQ-08 | 重试与预算全部在 fold 里算，不新增可写字段：attempts 数本轮 dispatch.ended，next_retry_at 由退避表与最后一次 ended 的时间推。tick 至少每 2 s 跑一轮；退避与超时不得引入第二套重试机制；一个 tick 最多推进一个动作。（rev32）deferred 与 ended 都参与退避：各自 at 为基准，成功（outcome=ok）重置 attempts，deferred 不计 attempts。退避档位按连续失败次数取 15 分钟 / 1 小时 / 3 小时；ended 非 ok 与 deferred 合并计数且都不重置，成功（ok）归零。 | 用户 | M9 | 当前实施图纸 | T01 |
| REQ-09 | dispatch 是「一次 agent 启动」：requested 记录 kind、target、runner（通道/供应商/模型）、timeout_s 与提示词的 path+sha256；ended 记录 outcome、退出码、错误分类与截断摘录。（rev32）新增 dispatch.started（探针通过、提示词投递），作为单轮预算起点；requested→started 的排队与探针不计入预算；历史两事件记录按 requested→ended 兼容，不追溯。 | 用户 | M3 | 当前实施图纸 | T03 T05 |
| REQ-10 | note 用于 worker 报告矛盾、歧义、风险与改进，不是阻塞也不是申请。affects_current 为真时唤醒督导（目标 ≤5 s 接手），worker 不因此停轮；为假时不进本轮处理也不排队。督导按 mtime/size 轮询 inbox，零 token。 | 用户 | M3 | 当前实施图纸 | T04 T05 |
| REQ-11 | 督导由常驻当班 agent 会话加 Python 确定性循环构成。判断归 agent（判 findings 真假、插 repair、叫停、选通道、图纸代签、升级）；落账归代码，agent 只能申请动作。tick 调度、账本读写、校验、状态派生、能力清单判定不交给 agent。判断抽成可替换的 judge 接口，离线可用假实现。会话交接发 supervisor.handover（from / to / reason），循环不停；判断落账分三层：事件只写摘要，快照记当时的账本段位与序号、图纸 id 与 revision、任务 id 与状态，证据留在外部只记 path 与 sha256。 | 用户 | M9 | 当前实施图纸 | T01 T03 |
| REQ-12 | 代码评审零 Token 本地产 code_facts（undeclared、arch check、测试收据退出码/摘要），门禁红不调 LLM。baseline 单次调用在 rubric.lenses 必答 biz（REQ/AC、真实断言）、break（全 diff、邻近调用方、非空 undeclared）、arch（确认清单、注册 ARCH，finding 带 rule）；附证据，缺栏拒；只读不跑测试。修后 delta 仅核旧未结 finding、增量 diff 与最新 code_facts，旧未改行不得新增非 P0 阻塞；不建代码注册表，保留 coverage 四面及 lines。 | 用户 | M8 | 当前任务 | T02 |
| REQ-13 | 架构纪律由每个项目自己确认，工具不替项目决定。开工前 skill 要求 agent 向用户确认清单；用户不懂时以内置 22 条加 M1 元规矩作推荐基线。清单缺失或未确认则不开 pass 3，报 BLOCK_CONFIRM_REQUIRED。机器只校验 finding 引用的 rule 编号存在于已确认清单。 | 用户 | M8 | 当前任务 | T02 |
| REQ-14 | 评审以 codist/review@2 单文件 JSON 报告为唯一真值，废止 reviews/<id>/review.jsonl；code 与 prd/arch/milestones/drawing 共用 64 KB 上限与输入哈希绑定，受审制品、任务证据或绑定材料的字节变化即判旧报告 stale，不得放行。人类可读 review.md 只由校验器按报告确定性派生，删除后可重生成且内容一致，评审者不手写，派生视图不得代替报告放行。新增透镜用既有可选 rubric 题面段承载，既有非代码 @2 报告不改写，不升 @3。签署只改 confirmation，不参与评审内容绑定。 | 用户 | M8 | 当前实施图纸 | T04 |
| REQ-15 | findings 分 P0–P3，口径原文写进评审提示词：P0/P1 阻塞继续派工；P2 不阻塞派工、记收口债，收口时必须清零；P3 改了更好但不改也对。不确定时按跨门槛取高：P0/P1 取 P0，P1/P2 取 P1，P2/P3 取 P2。 | 用户 | M6 | 当前实施图纸 | T01 |
| REQ-16 | 越界改动按可计算口径判定：changed 减去 declared（本任务 authority 模块与有 wiring 关系的模块的 path_prefix）得到 undeclared。undeclared 非空时 pass 2 必须至少一条 finding 覆盖它，否则校验器报 E_REVIEW_BLAST_UNREPORTED。 | 用户 | M8 | 当前实施图纸 | T04 |
| REQ-17 | 评审校验器 {python} -m codist.review check 校验 codist/review@2 单文件报告，type=code 与 prd/arch/milestones/drawing 同构，代码专属透镜与增量题面由校验器另行核查，不改变通用结构。原有 17 个拒收码保留 block，每个码带可执行 fix；finding code 保留 12 项闭集语义，闭集外一律拒收，该闭集只约束 type=code，非代码报告沿用原校验规则。输出确定性 JSON（按 fid 排序、无时间戳、LF、无 BOM），同输入重复校验逐字节一致，失败既不写报告也不写派生视图等产物。 | 用户 | M8 | 当前实施图纸 | T04 |
| REQ-18 | P3 记录但不阻塞任何门，归档可检索，可用 polish.requested 派工处理；P3 要挂账必须转成有 owner 与到期条件的欠账记录，否则收口拒绝（与 REQ-57 同一归宿）。P2 是收口债务清单：不阻塞继续派工，收口必须清零，只能被修或被 operator.override 显式豁免，没有自动降级成 P3 的路径。 | 用户 | M6 | 当前实施图纸 | T01 |
| REQ-19 | reviewer 通道是全局配置：1–5 组（通道 × 供应商 × 模型）按优先级串行探针，第一个成功即用；单次评审预算 ≤6 次或 15 分钟；worker 的重试预算为 3 次、累计 90 分钟（口径见 REQ-146）；全失败按 15 分钟 / 1 小时 / 3 小时退避，退避只产生 retry_after；全失败落 review.failed、不放行；报告记录实际组与提示词哈希。同一配置与探针也用于 worker（REQ-145），不新增第二套机制。 | 用户 | M6 | 当前任务 | T02 |
| REQ-20 | PRD 注册后由 agent 出具建议里程碑划分，与用户沟通并拿到确认后才由校验器写 docs/plan.milestones.json（它是产物，手改无效）；确认落账为一条事件，文件存在不算证据。里程碑 id 为 M<N>[A-Z]?（N 为数字，可带一个大写字母后缀，如 M10A；先按数字、再按后缀排序），图纸的 milestone 只存这个 id。里程碑是图纸的输入：划分未确认不出图，图纸的 milestone 必须是已确认划分里的一个。PRD 只管要什么，排期归里程碑，改划分不重签 PRD。 | 用户 | M1 | 当前实施图纸 | T03 T05 |
| REQ-21 | 图纸说「怎么接」，PRD 说「要什么」。图纸不复制需求正文，只用 traces.req_refs / ac_refs 引用；任务有依赖边、steps、deliverables 与断言；任务只能引用本图 scope 内的需求，越界即 E_TRACE_OUT_OF_SCOPE。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-22 | 图级字段含 architecture（层与模块、依赖方向）、confirmation（operator 或 supervisor 代签）、scope（本图覆盖的 REQ 列表）与 milestone（已确认划分里的 id，只存 M1 / M2 形式的字符串）。覆盖只在 scope 内判定，整份 PRD 与按里程碑切图由此兼容。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-23 | 每个任务必须写清交付什么：deliverables 列产物，expected 是机器断言（command/file/manual），must_not 列禁止事项，且 machine 断言必须绑定本任务 run 并进入 done_when.evidence。写不出交付物的任务不算设计完。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-24 | 图纸校验器 {python} -m codist.drawing check 支持 --stage list（确认前只读自检）与正式校验；结构错短路，其余一次给全；确认前不写产物，失败不写产物。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-25 | 图纸校验器码表是一个闭集，规模由代码里的单一闭集常量决定，PRD 不写字面量；每个码都 block、带可执行 fix，覆盖结构、标识、图、追溯、架构、接线、步骤、其他、确认与一致性九组；新增码随需求一起进闭集，并同时给出 fix 与一条收据。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-26 | 注册产物 drawings/<id>.rev<n>.json 由校验器独占写，只追加；它是从 md 与账本可重建的派生物，不是第二真值。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-27 | 规模上限取 400 行文件、15 个模块、60 条任务（实测 p75–p90），走高水位：文件到 360 行或任务到 54 条时不得再往里加，新东西另起文件或另开图；一次写入把文件带过 400 行不硬截断，但下一次改动前必须先处理。越线必须在该图里写明例外（owner、到期日、capability_ref、为什么不能拆），没有例外的越线一律拒绝；存量已超限的文件视为已越线，不得再增。图纸由 supervisor 代确认时必须带 capability_ref 且授权范围覆盖该图；代签只代表一致与完整，不授权改需求。集成任务 0 或 1 个。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-28 | 需求讨论的每一节都必须有显式判定（进 PRD / 并入 / 不做 / 未决），锚点由脚本机械切出，agent 不能自造。PRD 的每条需求回指源锚点，两侧互相指认；账本没走通则拒绝注册 PRD（E_SRC_COVERAGE_OPEN）。未决集合与账本严格相等。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-29 | 督导、worker、reviewer 的约束性提示词是交付物：整块复制追加到用户项目规则文件的尾部，目标文件按项目实际在用的 agent 检测（AGENTS.md / CLAUDE.md / .cursorrules / copilot 四种），判断不了就问人而不默认；已有旧块时按标记精确替换，不留两份。规则块带版本与 digest，是否过期只在 doctor 一处判定（OK / STALE / DRIFT / MISSING）。未注入或未确认阻塞开工（BLOCK_CONFIRM_REQUIRED）；操作员可显式授权强行开工，但授权必须落账，并一直显示到补齐为止。（见 REQ-147） | 用户 | M6 | 当前实施图纸 | T03 |
| REQ-30 | 交付形态是一个工具、五片 skill、一份注入规则。工具是 {python} -m codist.*，agent 只调不读；五片 skill 按时刻切（记需求 / 出 PRD / 出图 / 评审 / 督导），每片 ≤200 行，另有一片路由 ≤50 行；规则块常驻用户项目。每片只讲此刻该做什么，不复制契约；一次只加载一片，加载两片以上视为阶段判断错误。汇报与规则注入不单独成片。 | 用户 | M6 | 当前实施图纸 | T03 |
| REQ-31 | skill 与工具不许漂移：skill 里出现的每条 {python} -m codist.X（含子命令与 flag），工具都必须真实支持；由 doctor 自检，不一致报 SKILL_DRIFT 并阻塞开工。理由是这种漂移不会自己报错——skill 指挥 agent 调一个不存在的命令，agent 绕过去继续往下走，可能一整条流程从来没被执行过。 | 用户 | M6 | 当前实施图纸 | T03 |
| REQ-32 | 下一步由工具判，不由 agent 猜：codist.next 读账本，输出当前阶段、唯一建议动作、该加载哪片 skill、被什么挡住；不猜、不缓存、不取墙钟。agent 开工第一步就是跑它，它给出的阶段与 skill 的触发描述不一致时报 ROUTE_MISMATCH。进度报告是给人看的六档状态，不能替代这一步。（rev32）派发命令必须带 stage；worker 只校验，见 REQ-141。 | 用户 | M5 | 当前实施图纸 | T01 |
| REQ-33 | 进度报告是生成物：{python} -m codist.plan --write 生成 docs/PROGRESS.md，纯 markdown 表格不含代码块；--check 校验是否过期。六档状态按需求到达的最远阶段判定，任务到需求的映射直接读 traces，不另建表。生成器不取墙钟，同一输入逐字节相同。 | 用户 | M6 | 当前实施图纸 | T03 |
| REQ-34 | 已受理的任务永久冻结：id、traces、断言、证据不可改，也不许从图里消失。图纸升 revision 时，上一版已派发或已受理的任务必须仍在，否则报 E_REVISION_DROPS_ACCEPTED。已派发未完成的任务可以被 skip，但要留痕（谁授权、为什么）；未派发的一切可动。 | 用户 | M3 | 当前实施图纸 | T01 T06 |
| REQ-35 | scope 可以增（新 REQ / AC 进本图）也可以减（未完工的范围挪去别的图或里程碑），前提是任何 revision 的 scope 覆盖本图所有已受理任务引用的条目。每次变更留一条范围记录（谁批、增删了什么、减掉的去了哪里），减掉的条目必须写进 removed_refs[]（ref、去向、批准人、at），缺任何一段即拒；已移出 scope 的条目不许再被旧任务认领。变更计入变更预算。新需求不许被门禁变成永久阻塞。 | 用户 | M3 | 当前任务 | T02 T06 |
| REQ-36 | 同一里程碑可以有多张图：新需求默认长一张新图，旧图不动。任务依赖可以跨图，写成 DRW-0002/T01；指向不存在的图或任务报 E_DEPEND_UNKNOWN_DRAWING。改现行图只在「这次变动不改变这张图在验收什么」时允许，并且计入预算。 | 用户 | M3 | 当前实施图纸 | T03 T06 |
| REQ-37 | PRD 升版不追溯历史图纸：图纸钉住它校验时依据的那一版，历史版本的哈希从 registry 与账本里取，不要求磁盘上的 PRD 是同一版；只有新 revision 的图纸必须钉最新已注册版本。PRD 升版后逐图判断新需求是否落在该图 scope 内：落在内则该图失效、需要升 revision；不落在则不受影响。这个判断用 scope 与变更 REQ / AC 求交，可机器做。 | 用户 | M1 | 当前实施图纸 | T05 T10 |
| REQ-38 | repair 任务有机器入口：图纸 md 由督导改，改动经 codist.drawing amend --reason repair --of <rev> 比对新旧版本差集，过了才写 rev n+1、更新 REGISTRY、发 drawing.validated{reason:repair}；旧 revision 一律保留。默认允许督导在自己的能力范围内直接插，不必每次问人；代签只代表一致与完整。差集触及 scope、milestone 或已派发任务即拒绝（E_SCOPE_FROZEN）并转操作员。 | 用户 | M3 | 当前实施图纸 | T04 T06 |
| REQ-39 | 预算是一张表，不是散落的魔法数字：每张图任务数 ≤60、同一任务 repair 轮数 ≤K（默认 2）、已动工图的变更次数 ≤3。前两项从出图起生效，第三项从动工起计，且只有产出新 revision 的改动算一次。任何时刻操作员可以调高或调低，调整要签；降上限不回溯。到顶不自动放行，报 BLOCK_AMEND_BUDGET 并阻塞等人答：开新图还是改上限。 | 用户 | M2 | 当前实施图纸 | T03 T05 |
| REQ-40 | 跳过有两种，只有一种能回来。superseded（被取代）永久不可复活，必须带 superseded_by 指向接手任务，依赖它的边自动改指；deferred（暂缓）可用 task.resumed 回到 pending，id 不变，不做断点续做。复活的顺序一律由 depends_on 决定，不插队；要插队就改依赖、走图变更。任何 revision 都不许存在指向 skipped 任务的依赖，违反报 E_DEPEND_SKIPPED。 | 用户 | M3 | 当前实施图纸 | T05 T06 |
| REQ-41 | PRD 带 glossary：每个专有名词给出定义、谁写、何时写、字段与空态语义。需求文本里出现的术语必须在表内，否则报 E_TERM_UNDEFINED。术语定义本身也要有 source_refs。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-42 | 图纸的每个必填字段必须有至少一条 REQ 认领，否则报 E_FIELD_NO_REQUIREMENT。intent 取 red / green：red 的收据是失败且失败原因匹配，不是退出 0。prerequisite 只允许 prd_registered / task_accepted / milestone_confirmed 三种谓词，参数按对象 id 校验，谓词外一律拒绝。 | 用户 | M1 | 当前实施图纸 | T04 |
| REQ-43 | 图纸校验在字段之外再加一层关系检查：步骤用到的命令若匹配某入口的 invoke，该入口的 created_by 必须在本任务的依赖闭包里（E_STEP_USES_LATER_ENTRYPOINT）；每个入口只由一个任务创建（E_ENTRY_CREATED_TWICE）；每个模块至少被一条 wiring 触达（E_MODULE_UNREACHABLE）；authority 声明必须被接线覆盖。 | 用户 | M1 | 图纸已注册 | T07 T12 |
| REQ-44 | 图纸签署前必须有一次干跑：把图交给没有出图上下文的 worker，只读不实现，回报任务边界、判据映射与缺口。干跑记录落在 dispatch/<图纸>/dry-run.md，必须在 confirmation.at 之前存在；图纸机器块不承载这条记录，避免签名被一个非合同字段绑死。回报的缺口未处置时不得签署。（rev32）干跑由代码 worker 在只读 runner 执行，见 REQ-144。 | 用户 | M1 | 图纸已注册 | T07 T12 |
| REQ-45 | 图纸可以有一个 kind: baseline 的任务：实现已经在仓库里，本任务只补齐断言与证据，交付物是断言与收据而不是新代码；它同样走 completed → reviewing → accepted，不是直接放行。must_not 必须写「不得改实现」，除非断言暴露出缺陷（那走 repair）。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-46 | 里程碑条目除覆盖的 REQ 外必须写起点状态与目标状态，并可以 after 指向另一个里程碑；图纸校验读它，保证一张图不会在它的前置里程碑之前开工。 | 用户 | M1 | 当前实施图纸 | T05 |
| REQ-47 | 账本对外只有一个读取面：按 seq 升序返回全部段（current 与 archive 拼接）的事件，段边界对调用方不可见；消费者不得自己打开段文件或归档目录。读取面不缓存、不校验哈希链，但必须检查段的连续性：seq 空洞、段重名或段缺失一律硬失败并报 E_SEGMENT_TAMPERED，不许跳过或吞掉。哈希链校验归校验面。 | 用户 | M1 | 当前实施图纸 | T01 T04 T03 |
| REQ-48 | system.recovered 由工具自身（validator）在恢复路径写入，只有 validator 角色有该能力；写入前提是 HEAD 与链不符，幂等键是 (type, last_hash)，同一不一致状态只写一条。worker 与其他角色一律不得写该类事件，尝试写入必须被拒。 | 用户 | M1 | 当前任务 | T02 |
| REQ-49 | 部署方式是可编辑安装：pip install -e . 之后 {python} -m codist.* 在任何目录都能跑，不要求设置 PYTHONPATH。prerequisite 谓词闭集增加 package_installed(<name>)，用 importlib.util.find_spec 判定。是否达标以“不设 PYTHONPATH 时命令能跑通”为准。 | 用户 | M1 | 当前实施图纸 | T04 T10 |
| REQ-50 | rotate --force 遇到空 current 是幂等空操作：退出 0、不产生新段、不改 HEAD。只有账本目录或 current.jsonl 缺失才退出 2 并报 E_LEDGER_MISSING。空输入上不许制造空段，否则重复执行会切出无穷多个空段。 | 用户 | M1 | 当前实施图纸 | T01 |
| REQ-51 | 任务的 declarations 增加 import_only：仓库相对路径数组，语义是本任务只改这些文件的 import 行。越界判定把这类改动算作已声明；实现侧必须能证明 diff 只有 import 行变化，超出一行即视为新能力，须回到 authority_of 声明。测试文件的属主是它测的那个模块的属主：tests/test_<模块>.py 与 tests/test_<模块>_*.py 都随该模块的 authority 一起算已声明，不必为测试文件单开一条 authority_of。 | 用户 | M1 | 当前实施图纸 | T01 T05 T03 |
| REQ-52 | PRD 里以闭集形式出现的名字必须存在：事件类型、prerequisite 谓词、错误码都要在代码的对应闭集常量里；闭集规模以代码常量为唯一事实，PRD 不重复声明数字。违反只报 warning（E_REQ_REF_UNKNOWN），不拒绝注册，但必须处置。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-53 | 每条 AC 的验收命令必须能解析：`-m codist.<模块>` 指向已存在的模块，`-m unittest tests.<模块>` 指向已存在的测试文件。解析不到只报 warning（E_AC_UNREACHABLE），不拒绝注册——需求先于实现是常态，但评审必须处置这条 warning。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-54 | 账本读取面遇到结构损坏（seq 空洞、段重名、段缺失）时抛出带码的拒绝；读账本的每条命令（prd、drawing、milestones、plan）必须把它转成自己的退出 2 与首行 {code}: {detail}，不许漏成 3「内部错误」或 traceback，也不许在读取路径重建。空账本夹具一律删整个 ledger/：只删一段按篡改处理。缓存缺失仍按 REQ-04 重建，两条不冲突。 | 用户 | M1 | 当前实施图纸 | T01 T04 T06 T03 |
| REQ-55 | 工具能自己新建 DSH 会话并投递提示：用 DSH_HOME 下 .credentials.yaml 的 client-connection/browser-session 密钥本地签 dsh-auth-<authority> cookie，再 POST /api/session/{create,prompt}。密钥只在内存，不进日志、prompt、账本；cookie 绑 authority。失败分 E_DSH_AUTH、E_DSH_UNREACHABLE、E_DSH_CREATE_REJECTED、E_DSH_PROMPT_REJECTED 四类，不许重启或另起 DSH 服务。 | 用户 | M1 | 当前实施图纸 | T07 T03 |
| REQ-56 | 里程碑的「完成」只有一个权威：validator 追加一条里程碑收口事件（事件闭集扩一类，新增 milestone.closed），写入后该里程碑内的图纸冻结。判据分 L0 覆盖闭包、L1 执行闭包、L2 收口三层，全绿才允许收口；事件带可重算的 evidence_digest，同一证据只收口一次。三层判据与六组变异见 AC-72。 | 用户 | M2 | 当前任务 | T01 T02 T03 T04 T05 T06 T07 |
| REQ-57 | 任何制品进入收口时，P1 与 P2 未关闭即不得收口；P3 要挂账必须转成有 owner 与到期条件的欠账记录。评审结论只有两种结局：关闭，或立一条可复核的欠账记录。 | 用户 | M6 | 当前实施图纸 | T01 |
| REQ-58 | 一个入口的调用链不允许穿过别的任务 authority 的符号，除非图纸显式声明双属主（解析归 A、行为归 B）。按最小可判形态落地：禁穿越 + 双属主声明是图纸里一条可读字段。created_by 仍表示创建者；整条链的解析归属另用可选的 resolution_by 记录（纯增量，判据仍按符号判，缺省按 created_by 推）。 | 用户 | M2 | 当前实施图纸 | T04 T05 |
| REQ-59 | 凡对接外部宿主的模块，验收里必须有一条只读、对当前宿主的自检；可以跳过，但跳过要留痕，不许静默不跑。离线夹具仍然要有，但不能是唯一证据。codist.doctor 增加凭据可读探测：按记录键读，只报 set / unset / 形状不符 三态，不打印值、不联网。 | 用户 | M2 | 当前实施图纸 | T04 T05 |
| REQ-60 | 需求沟通记录是追加式账本：只许追加锚点、修订正文措辞；不许删除已存在的锚点，不许把已判定（prd / to_prd）降级为 undecided，不许整份替换文件。确需作废的锚点写进 retired[]（id、reason、by、at），判定改 retired，正文保留并标注。sources check 以一份提交进仓库的锚点基线为准：锚点消失或判定降级一律拒绝注册。 | 用户 | M1 | 图纸已注册 | T08 |
| REQ-61 | 图纸的声明语言必须完备且封闭：declarations 的键是闭集；路径属主按序派生、一次只判一个，没有模块属主的既有文件进仓库级 OWNERS 表；未被声明覆盖的缺口只能由督导裁决并落成五段记录；注册前按固定八问回答属主、错误码、顺序、幂等、锁、配置、确定性、证据。细则见 AC-77 至 AC-80。 | 用户 | M1 | 当前任务 | T01 T02 T03 T04 T10 T11 |
| REQ-62 | 任务的交付物必须回指它兑现的 REQ/AC（deliverable 带 req_refs，或登记 infrastructure 并写 owner 与理由）。每条 command 型 AC 的 verify.cmd 必须由认领该 AC 的任务的某个步骤实际执行；比对按归一化后的测试模块集合与命令入口做，不按字面字符串。traces 只证明引用存在，不证明能力被生产：认领了某条 AC 却没有任何步骤跑它，一律拒绝。 | 用户 | M2 | 当前任务 | T02 T05 |
| REQ-63 | 每个公开错误码、开关与子命令必须被某条 REQ/AC 认领，或在图纸里登记 infrastructure（owner、理由、回指）。存量按棘轮处理：冻结当前基线、只判新增，基线内条目逐条清退，不允许把存量一次性登记成 infrastructure；同一 owner 的 infrastructure 条目超过 10 条即拒。 | 用户 | M3 | 当前实施图纸 | T01 T07 |
| REQ-64 | 不可达 AC 的判定分两处：注册 PRD 时只报 warning（需求先于实现是常态），出图校验与里程碑收口检查是 block。--strict 必须有真实消费者：出图与收口默认带上它；没有消费者即视为该需求未实现。 | 用户 | M2 | 当前实施图纸 | T01 T05 |
| REQ-65 | 里程碑覆盖由计算得出，不靠声明。三向闭包同时成立才算 L0 绿：图的 scope 是该图 milestone 的 REQ 子集；该 milestone 的每条 REQ 至少被该里程碑内一张已注册图的 scope 覆盖；该 milestone 的每条 AC 被某张图的 traces.ac_refs 引用，且在同一张图里被某个任务认领。任一方向缺一条即拒收口，并给出缺的是哪条。 | 用户 | M2 | 当前实施图纸 | T01 T05 |
| REQ-66 | PRD 升版必须给出影响面，覆盖 statement、criterion、verify、acceptance 链接、source_refs、glossary、out_of_scope 七类变化；changed_refs 为空但上述任一类真的变了，即视为影响面漏报。受影响图按 scope 与变更 REQ/AC 求交标失效并进复验；不在 scope 内的图不受影响。（rev35）out_of_scope 与未被订阅 REQ 引用的 glossary 词条变化只影响自身条目，不得污染全量 REQ，切片判定见 REQ-154。 | 用户 | M3 | 当前任务 | T02 T07 |
| REQ-67 | 图纸骨架由生成器从已注册 PRD 与已确认里程碑表产出，包含任务、依赖、交付物与 traces 草稿。门挂在注册口：骨架必须通过正式图纸校验（含 L0、L1、L2 与产物闭包）才允许落盘为候选；生成器自己不判绿，只输出缺口清单。生成器不生成 PRD 正文，也不改已注册产物。 | 用户 | M2 | 当前实施图纸 | T01 |
| REQ-68 | 评估器对一份需求讨论跑完整链路，只读已存在的产物（PRD、图纸、里程碑表、显式基线），不读工作树、不调生成器、不取墙钟。输出确定性 JSON：机器通过率、逐条失败，以及 review.pending[]——机器判不了、必须留给评审的条目。它是差距度量工具，不是门禁，不写库、不改任何产物。 | 用户 | M3 | 当前实施图纸 | T03 T07 |
| REQ-69 | 图纸的声明必须与事实一致，六条各自独立判定：created_by 要么是该入口 authority 的属主、要么显式写 resolution_by；task_accepted(X) 的 X 在依赖闭包里且不是自己；prd_registered(PRD, N) 的 N 等于该图钉住的版本或 registry 里存在；每个步骤的命令解析到某入口的 invoke、已声明模块的 path_prefix 或显式 runner 白名单；每条 wiring 的 from 入口被创建者下游某任务的步骤走到；entrypoint 的 e2e.cmd 签名等于 invoke。任一不过即拒。 | 用户 | M2 | 当前任务 | T02 T05 |
| REQ-70 | 锚点基线除 verdict 与 target 外还必须存正文摘要与行区间。正文改动而标题不变时判定作废，必须重判；只比对标题不算内容未变。摘要对不上即报漂移并拒绝注册 PRD。 | 用户 | M2 | 当前实施图纸 | T03 T05 |
| REQ-71 | 图纸 @3 起任务声明 produces[] 与 consumes[]：默认从 declarations、authority 与步骤命令派生，派生不出的才显式登记并回指 REQ。按图建 DAG 判六件事：消费在生产之后、消费在依赖闭包内、被消费的产物有人生产、生产有主（REQ/AC 或 infrastructure）、被认领的需求有产物兑现、声明的依赖与产物依赖不矛盾（不一致先只报 warning）。@2 图只读兼容，不判这一层。 | 用户 | M2 | 当前任务 | T02 T05 |
| REQ-72 | PRD、里程碑与图纸在机器校验之后必须过一次 agent review，评审者能拿到机器校验结果。评审侧重按制品分开：PRD 判需求原子性（该合/该拆）、矛盾与已确认架构的冲突；里程碑判切分粒度与覆盖；图纸判任务边界与顺序。评审结论随注册入库，必须关掉或转成可复核的欠账，不许只写在聊天里。授权方式不变：PRD 每版由 operator 确认，里程碑与图纸可一次性委派督导签收；不设机器强制校验。 | 用户 | M4 | 当前实施图纸 | T06 |
| REQ-73 | 一张图的最后一个任务是收口任务：它把本图全部任务推到终态、写本图的收口记录、并声明写权去向。图纸的写权不再由代码常量决定：每张图在注册产物里声明移交记录（模块 → 承接图/任务、生效 revision、capability_ref），校验器只读已注册产物，不读源码常量。没有移交记录的模块仍按“本图声明”派生。收口任务未完成前不得移交写权；收口后本图冻结，不得再被派工，除非走重开（REQ-74）。 | 用户 | M2 | 当前实施图纸 | T01 T03 T05 |
| REQ-74 | 已收口的图纸可以被重开：operator 或获委派的督导写一条重开事件（reason、批准人、capability_ref、范围），本图重新取得写权，但只能加 repair 或 fix-only 任务，不得改已受理任务的 traces 与断言。修复后重新收口，重开与再收口都要留账；重开次数计入变更预算（REQ-39）。重开的图不能把已经交出去的模块再抢回来，要收回必须 operator 显式批准并写新的移交记录。 | 用户 | M2 | 当前实施图纸 | T03 T05 |
| REQ-75 | 命令型证据与 AC 的 verify 可以声明 expect_code：退出码与 stderr 首行码都相等才算通过；没声明的只判退出码，并在收口证据里记明“未声明码”，不许默认通过。凡以内置码拒绝的入口必须把 `{code}: {detail}` 写到 stderr 首行；把码打到 stdout 的入口不算满足本需求。 | 用户 | M2 | 当前实施图纸 | T04 T05 |
| REQ-76 | 需求讨论的判定不止到节标题：节内每个可判定的条款（列表项、表格数据行、含「必须/不得/一律/至少/最多/才算/禁止/不许/只能」的规范性句子）都要有稳定 id、正文摘要与判定（prd / 并入 / 不做 / 未决），回指到唯一一条 REQ。没有判定的条款不得注册；判为 prd 的条款必须被唯一一条 REQ 认领；每条 REQ 至少被一条已判定条款认领，或它的 source_refs 落在已登记的原子节上。存量按棘轮处理：条款密度高的节先回填，其余节登记为原子节并写 owner 与到期里程碑，不做一次性全量豁免；新增或正文改动的节必须逐条判定。条款 id 与摘要进基线，正文改动即作废并重判。 | 用户 | M2 | 当前任务 | T01 T02 T03 T05 T06 T07 |
| REQ-77 | 同一份 PRD 内不得有结构重复的需求：两条 REQ 的 statement 归一化后相等，或两条 REQ 的 source_refs 锚点集合相同、且都只指向同一个非空 AC 集合（该 AC 集合只被这两条 REQ 引用），即判重复并拒绝注册。近似重复（归一化文本相似度 ≥0.9 且共享至少一个源锚点）不拒绝，但必须写进评审的待处置清单，并在评审记录里给出「合并/保留」结论与依据；没有处置结论不得注册。归一化只做确定性变换（去空白、标点、代码围栏、统一大小写），不引入模型或向量判断。 | 用户 | M2 | 当前实施图纸 | T04 T05 T07 |
| REQ-78 | PRD 评审必须逐条判需求原子性：一条 REQ 含两个可独立验收的决定、或两条 REQ 必须一起改才算一致时，评审给出拆分或合并结论并落进评审记录；结论只能关闭，或转成有 owner 与到期条件的欠账。机器只把候选（一条 REQ 有 ≥2 个源锚点、≥3 条验收、含并列连词的长句，或与另一条 REQ 的锚点/验收重叠）写进待处置清单，不作门禁。 | 用户 | M3 | 当前实施图纸 | T04 T07 |
| REQ-79 | PRD 评审必须对照本项目已确认的架构清单判每条 REQ 能否被当前架构承载、是否破坏层间依赖或规模上限；本仓的清单是 AGENTS.md 的 R1–R22 与已注册图纸的层/模块表，其它项目按 REQ-13 确认自己的清单。结论与 rule 编号落进评审记录；驳回的 REQ 必须改或立欠账。机器只在 REQ 显式引用不存在的模块、层或错误码时给 warning，不作门禁。 | 用户 | M3 | 当前实施图纸 | T04 T07 |
| REQ-80 | PRD 评审必须列出实现本版需求所需的中间能力（缓存、事务边界、入口、适配层、配置项等），并给每条一个归宿：新增 REQ、并入现有 REQ、或登记为 infrastructure（owner 与理由）。图纸阶段由产物闭包（REQ-71）核对：评审列出的中间能力必须出现在某张图的 produces[] 或 infrastructure 里；评估器（REQ-68）把它们写进待评审清单。缺失即评审未完成，不得注册或收口。 | 用户 | M3 | 当前实施图纸 | T05 T07 |
| REQ-81 | 需求讨论的覆盖不能只靠同一批人看同一批文档：PRD 注册前必须有一次独立抽取复核——复核者不看 PRD 与首次抽取结果，只从讨论记录重新抽取需求，差异（漏抽、多抽、误读）逐条给出处置。机器只校验复核记录存在、早于注册、差异清单字段齐全，并声明复核者未读 PRD 与首次结果；判断本身归评审。复核记录与 PRD 同批入库，缺失或没有处置不得注册。 | 用户 | M3 | 当前实施图纸 | T05 T07 |
| REQ-82 | PRD 与里程碑之间必须有已注册的系统架构（ARCH）：ARCH 声明组件、层、依赖、数据所有权、扩展点、驱动与 ADR，版本化并钉 PRD revision；里程碑确认与图纸注册必须引用已注册 ARCH 的 revision，图纸的模块/层必须是 ARCH 的子集。小项目可走 minimal 模式（≤3 组件、无并发、单部署），但仍要注册一页 ARCH 并记录豁免理由；没有 ARCH 或 minimal 记录不得确认里程碑、不得出图。ARCH 变更走新 revision + 影响面，受影响图纸失效并复验。 | 用户 | M2 | 当前实施图纸 | T01 T03 |
| REQ-83 | ARCH 里的每个现状断言必须带可核对的证据：代码文件与行、migration 编号、crate 依赖或已注册产物；机器校验这些引用真实存在，评审核对语义。只依据计划/文档写出的现状不算；没有证据的组件、债或“已实现”一律拒绝注册。ARCH 必须同时写目标态、现状到目标的差距、迁移切片（先做哪一步、旧路径何时退役）与 owner；没有差距与退役日期的 ARCH 视为摘要，不得注册。 | 用户 | M2 | 当前任务 | T02 |
| REQ-84 | ARCH 必须把质量属性写成可测场景与预算（含并发、恢复、规模、确定性），并给驱动排优先级与冲突裁决规则；预算未校准时只能作告警，不得当门禁。时钟是检查输入：today 由上下文注入，检查器不得调用系统时钟；同一输入（含时钟）两次输出必须逐字节相同。 | 用户 | M2 | 当前实施图纸 | T04 |
| REQ-85 | ARCH 必须把每个现有模块映射到恰好一个组件与一个合法层（domain/service/io/cli/adapter/agent），并给出层间依赖规则与现状违反基线（owner + 到期）。检查器只能通过注入的上下文读取事件、registry、上一版产物与人工记录，不得自己读盘或拿 root；新增检查器违反即拒绝注册，存量违反按棘轮逐条偿还。每个组件边界至少有一个“会被它拒绝的坏图/坏改动”的反例。 | 用户 | M2 | 当前实施图纸 | T01 T05 |
| REQ-86 | 事件流水是唯一真值；PRD/图纸/ARCH 正文是签名事实，历史版本以 git 为准；注册产物是不可清理的内容快照，事件只存 hash，不能从事件派生。注册提交顺序固定为：内容快照（按 hash 幂等）→ 事件（提交点）→ registry/OWNERS（可重建索引）；崩溃在事件前只留可回收孤儿，事件后由索引重建。重建工具只能重建索引与投影，不得删除有事件引用的快照。 | 用户 | M2 | 当前实施图纸 | T01 T04 |
| REQ-87 | 并发写必须用 expected-head CAS：判据可在锁外基于 head 快照计算，提交时在锁内比对当前 head，不一致则锁内重验或拒绝；锁内只做 append、head 比对与索引写，不做全量验链或子进程。里程碑收口的 digest 必须绑定计算时的 head 序号；worker 不得直接 append 账本，只能把结果原子写入 inbox，由督导读入并 append；不存在 pid/stale 抢锁机制。 | 用户 | M2 | 当前任务 | T02 T04 |
| REQ-88 | 不可逆或高代价的架构决策必须写成五段 ADR（gap/options/decision/owner/revisit），revisit 必须可证伪；架构评审必须先核对现状证据再评好坏，每个边界至少提出一个反例或明确写“无反对意见 + 理由”。架构升版必须给影响面并让受影响图纸失效；规模债按棘轮偿还，登记行数是快照、增长即拒，逾期必须留逾期记录，不得静默改期。 | 用户 | M2 | 当前实施图纸 | T03 T04 |
| REQ-89 | 面向非专家用户，agent 不得问“你要什么架构”：只问不超过 5 个领域问题（规模、并发、集成、部署/运维、未来变化），给出一个推荐方案 + 至多一个备选 + 成本卡（容易什么、难什么、何时推翻），用户可说“全按推荐”。用户说不知道时用默认并记录假设与推翻条件；没有 driver 的 pattern 不得引入；上高档（服务化/CQRS/事件溯源）必须有 driver、成本与 ADR。minimal 模式的门槛与豁免必须可复核。 | 用户 | M3 | 当前实施图纸 | T06 T07 |
| REQ-90 | 入口调用链可以穿过两个以上任务的 authority，但入口必须显式声明有序解析链：resolution_by 是字符串数组，第 i 项是链上第 i 个外部属主（≠created_by），顺序必须与入口可达符号的首次触达顺序一致；每跳必须是本图真实任务、在链上拥有符号、不得重复；整条链（含引用跳）逐跳核属主，漏跳/多跳/换序/成环/超上限/未知任务一律拒绝。 | 用户 | M2 | 当前实施图纸 | T04 |
| REQ-91 | 里程碑确认必须引用已注册且已签字的 ARCH 版本 (arch_id, revision, hash)，并证明该版本在生效范围内；没有已注册 ARCH、pin 过期或存在未解除的影响面 hold 时一律拒绝确认。确认前至少机器核对：计划引用的 ARCH 已注册且生效、图纸声明的模块与层是 ARCH 子集、当前无 hold；切分粒度、组件边界与迁移切片是否便于工程管理由评审判断，不由机器判。 | 用户 | M4 | 当前实施图纸 | T03 |
| REQ-92 | ARCH 必须写技术选型与设计点：语言/运行时、框架与库、开源复用、前后端与 API 边界、数据存储、部署拓扑、可扩展/插件点、并发模型、安全边界、可观测性、配置方式。每一项要么给决定与理由，要么给 na 与理由；缺项即拒绝注册。机器只判项齐、字段合法、引用真实；选型是否适合 PRD 由评审判断。 | 用户 | M4 | 当前任务 | T02 |
| REQ-93 | ARCH 必须为每个「自己造 / 用现成」的决策登记一行：需求、候选、选择、许可证、维护活跃度、退出成本、被否方案与理由；缺任一必填字段即拒绝注册。原则是能复用的不自行开发；被否方案不得删除，进 ADR 的 options。 | 用户 | M4 | 当前任务 | T02 |
| REQ-94 | 层集合由项目在 ARCH 内声明：每层给定义与依赖规则，至少覆盖领域层与交付层，可声明扩展层；检查器按声明的层集合判，模块必须落在声明的层里，未声明的层与模块一律拒绝。新增层必须有定义与至少一条反例；codist 自身仍用六层，不借此扩层。REQ-85 写死的六层闭集由本条取代。 | 用户 | M4 | 当前任务 | T02 |
| REQ-95 | ARCH 机器块必须带 confirmation：operator 签字，或 supervisor 代签并写 capability_ref 与理由；未签字、签字人非法或代签无来源一律拒绝注册。签字不参与 arch_hash；改签字不改变已注册内容。 | 用户 | M4 | 当前实施图纸 | T01 |
| REQ-96 | ARCH 注册必须落不可清理的内容快照，能凭事件与快照离线重建任一已注册 revision 的正文；只存 hash 不算。回滚以新 revision + rollback_of 表达，不新增事件类型；回滚同样要签字、影响面与理由。stale 按最新已注册内容 hash 判定：内容相同不报 stale；回滚后受影响图纸按影响面处置。 | 用户 | M4 | 当前实施图纸 | T01 |
| REQ-97 | PRD 与 ARCH 变更必须留下影响面记录，绑定 (prd_rev, arch_rev) 这一对；最新一条生效，不叠加。等级闭集为 none / minor / major；缺记录按 major 处理。记录必须含 affected{components,modules,milestones,drawings}、确定性 diff 摘要、rationale、decided_by、capability_ref 与 at。机器先算候选集（模块增删、换层、组件/驱动/选型变化），人可以加宽、不能删；判定由人工或评审做出，机器只校验记录存在、形状合法、与 diff 对得上。 | 用户 | M4 | 当前实施图纸 | T04 |
| REQ-98 | 影响面处置按等级执行：none 不阻塞、不重钉；minor 只让受影响集合调整；major 除已完工图纸（drawing.closed 且未 reopen）外全部重钉重确认，并阻塞里程碑确认、图纸注册与升版、派工请求、里程碑收口。解除只有四条通道：新 PRD 与新 ARCH 均注册且判定非 major；PRD 回滚（新 revision + revert_of）；再升版后判定非 major；operator 授权的独立任务（记录 scope 与到期，只放行该任务，不清除 hold）。受影响的已完工图纸记复验债务；阻塞状态必须可查询；PRD 与 ARCH 自身的注册不受下游阻塞影响。 | 用户 | M4 | 当前实施图纸 | T05 |
| REQ-99 | 里程碑划分的输入是 PRD 与 ARCH；用户可给平均进度 X% 或目标个数作为规模提示，工具据此推导里程碑个数并记录推导依据，X% 不是每个里程碑的硬指标。百分比基数默认按 REQ/AC 数量；按工作量估算时必须写基数与来源。划分必须过架构门才能确认，切分理由（组件边界、交付顺序、工程管理）写进草案。 | 用户 | M4 | 当前实施图纸 | T03 |
| REQ-100 | PRD、ARCH、里程碑与图纸注册时若尚未评审，必须落可枚举的占位记录 reviews/<制品>.<rev>.placeholder.json（reason、target_milestone、prompt、created_by、at）；注册门只校验「占位或评审记录」二者之一，不判评审质量。占位必须能把固定提示词返回当前会话并唤醒督导；不新增 DSH 发送能力、不新开 DSH 会话。历史评审债务（M1–M3 已注册的图纸与 ARCH）必须登记为可枚举清单（owner 与到期），由后续里程碑补审。 | 用户 | M4 | 当前实施图纸 | T06 |
| REQ-101 | 新增契约一律版本化：arch@3（签字、技术选型、层自确认）、plan-milestones@2（ARCH 引用块、scale_hint）、impact@1、placeholder@1，事件形状与 payload 校验同步。每个新门必须给错误码、可执行 fix 与收据，并有至少一条变异测试（抽掉判据函数后该码消失）。影响面三档 × 四条通道 × 制品类型（PRD/ARCH/里程碑/图纸）必须有正反例矩阵。 | 用户 | M4 | 图纸已注册 | T07 T08 |
| REQ-102 | `codist next` 只读账本与注册事实，输出当前阶段、唯一建议动作、该加载的 skill 与被什么挡住；不猜阶段、不写账本、不取墙钟。阶段预检一次列全该阶段还缺的制品（评审记录、占位、干跑、上游 pin、影响面记录），不撞一个报一个。 | 用户 | M5 | 当前任务 | T02 T08 |
| REQ-103 | `codist init <项目>` 在空目录生成骨架：prd/、arch/、drawings/、docs/、reviews/、dispatch/、ledger/、reqdiscuss/<项目>/ 与 OWNERS.json；幂等、重复执行不改已有文件、不写账本事件、不生成需求或设计内容。 | 用户 | M5 | 当前实施图纸 | T03 |
| REQ-104 | 统一入口 `codist <子命令>` 与 `python -m codist.<module>` 等价：同一子命令的语义与退出码一致，`--help` 可发现各阶段命令，安装后不设 PYTHONPATH 也能在任意施工目录跑。 | 用户 | M5 | 当前实施图纸 | T04 |
| REQ-105 | `codist prd confirm` 重算当前需求与验收的内容摘要并写入 confirmation，不修改被确认内容；同一内容重复确认幂等；待确认内容与已有摘要不符即拒绝，不得签入与内容不一致的摘要。 | 用户 | M5 | 当前实施图纸 | T05 |
| REQ-106 | `claims init --write` 必须增量合并：只为新条款生成判定骨架，既有条款的 verdict 与摘要原样保留，不得覆盖或清空；同一输入重复执行幂等，只有显式 `--reset` 才能重建并要求操作员确认。 | 用户 | M5 | 当前实施图纸 | T06 |
| REQ-107 | PRD 侧影响候选：对两版 PRD 的 REQ/AC 增删改做确定性 diff，经已注册图纸 scope 映射到模块与组件生成候选集；影响记录的 affected 不得低于该候选集；无图纸可映射时必须显式写「无图纸可映射」，不得留空冒充无影响。 | 用户 | M5 | 图纸已注册 | T07 |
| REQ-108 | 评审记录必须可核：注册门接受含 conclusion（pass / pass-with-notes / fail）、reviewer（身份与独立性）、at（带时区）、scope（REQ/AC 范围摘要）四项的记录；pass-with-notes 可注册，其 P2 findings 转收口债；缺项或 fail 只能登记为债务。记录按 codist/review@2 带 type / mode / stage 与 P0–P3。 | 用户 | M6 | 当前任务 | T02 |
| REQ-109 | 签名身份必须绑定，区分四种角色：实际签署者、经操作员授权的代签者、写账本的 validator（仍是 codist.<module>，只证明工具执行了写入）、只读校验者。confirmation.by 必须写实际签署者，默认 agent，不得冒称 operator；operator 只能由操作员本人或其显式授权产生。confirmed_by 记签署者、validator 记执行工具，两者在同一事实里是两个字段，混用或缺失即拒；账本与实际签署者不一致即拒，越权代签必须留痕。 | 用户 | M6 | 当前任务 | T02 |
| REQ-110 | 豁免与授权入账：占位（waiver）与授权（grant）各写一条可核事件，含对象、版本、理由、到期与授权来源；账本据此能区分「评审过」与「豁免放行」。 | 用户 | M6 | 当前实施图纸 | T03 T06 |
| REQ-111 | 升版后的重签必须可用：prd confirm --resign 重算摘要、写入新签名、保留旧签名历史、同内容幂等；任何路径都不得要求人手改机器块。（拒绝文案的措辞要求不在本条：归批 3。） | 用户 | M6 | 当前实施图纸 | T03 |
| REQ-112 | AC 可解析门 fail-closed：缺源码树不等于通过；按图纸声明的模块与 path_prefix 判定可解析性，判不了就拒（REQ-64 的严格门不得因目录不存在而整段关闭）。 | 用户 | M6 | 当前实施图纸 | T04 |
| REQ-113 | 入口必须有生产者：入口 invoke 的 -m 模块必须同时由本图 modules 声明、并被某个任务的 created 或 authority 覆盖；**两个反向都判**——声明了但没有任务覆盖、有任务覆盖但没在 modules 里声明，任一半满足形态都拒；新建文件不得绕过属主判定。 | 用户 | M6 | 当前实施图纸 | T04 |
| REQ-114 | 上游事实只认已注册版本，但下游认的是**它自己引用的那一版注册登记**：图纸按自己钉住的注册版本取 hash（REQ-37 原样保留），新派工与新收口按图纸钉住的那一版核，历史图纸不因 PRD 升版而失效；被禁止的只有把未注册的工作稿当作上游事实——工作稿与它要引用的已注册版本不一致即拒。**里程碑确认也是消费点**：它必须从账本读 pin，不得只读计划工作稿；PRD、ARCH、计划三方 pin 各自都有登记但互不一致时拒（不是取其中之一了事）。**PRD 新版本注册**自身不核「已注册的同一版」——它核的是锚点单调基线：历史锚点不得消失、判定不得降级，判定不了就拒。 | 用户 | M6 | 当前实施图纸 | T05 |
| REQ-115 | 验收契约必须能表达成对判据：验收增加 cases 形态——setup 写在验收级（可选，0 条以上可移植命令，先于全部 case 执行一次），若干 case 各有唯一编号（cN）、可移植 cmd 与整数 expect_exit；判据文字必须逐字点名每个编号，缺一条即拒；setup 退出码必须为 0，失败则不执行任何 case。一条验收不得用单条命令承载两个判据；command 只承载单条只读判据；manual 只用于机器判不了且写明为什么判不了、谁判、何时判的条目；cases 验收必须由任务整条认领。 | 用户 | M6 | 当前实施图纸 | T01 |
| REQ-116 | **收口**按 case 逐条执行：setup 只跑一次且在所有 case 之前（结果入收据），case 按声明顺序逐条跑并比对退出码，失败点名是哪条。任何未被合法延期的 case 未执行或与期望不符即不通过，不得因多数通过而放行；合法 ac_deferred 优先（记 deferred、不计已验证）。**出图不执行 case**，只判声明完整与可解析。**任务认领 cases 验收时，每个 case 必须由某条步骤的执行入口覆盖，少一条即缺覆盖。** | 用户 | M6 | 当前实施图纸 | T01 |
| REQ-117 | 图纸的每个施工步骤必须同时写清 `do`（这一步做什么）、`intent`（`red` 或 `green`）与 `expect`（做完后能观察到什么）；只写 `run` 的步骤不算施工步骤。`intent=red` 的步骤必须给出一个负例，且 `expect` 必须点名它打到的那条真实调用边（入口或 wiring 节点）；`intent=green` 的步骤必须给出一个可观察的通过结果。判定不了就拒。 | 用户 | M5B | 当前实施图纸 | T01 |
| REQ-118 | 架构的每个组件必须带 `req_refs`（该组件承载的需求编号）；`req_refs` 指向不存在的 REQ 即拒；某个 REQ 不被任何组件承载时报 warning 并点名该 REQ。只写在正文表格里的映射不算数。 | 用户 | M5B | 当前实施图纸 | T01 |
| REQ-119 | 图纸的每个交付物必须有文件级生产索引：`produces` 或 `infrastructure{owner, reason}` 二者必居其一，且指向本图 `modules` 或 `authority_of` 里真实存在的符号或路径。`produces`/`consumes` 的图级 DAG 关系仍由 REQ-71 判，本条只判「每个交付物有没有归宿」。空名、无名、指向不存在的路径即拒。 | 用户 | M5B | 当前实施图纸 | T01 |
| REQ-120 | 图纸任一步骤引用的 `src/`、`tests/` 路径必须由不晚于该任务的 `created` 覆盖，或属于本图声明且工作树里已存在的既有文件；`authority_of` 只是行为归属，不算创建。引用测试方法时该方法必须在被引用文件里按 AST 真实存在，文件存在不能代替方法存在。安装、脚手架、依赖落地这类任务必须排在引用它们的任务之前；引用不到任务且文件不存在即拒；「后续任务补齐」不算覆盖。同一任务内的步骤先后不判。 | 用户 | M5B | 当前实施图纸 | T01 |
| REQ-121 | 图纸出现的技术选型（第三方库、锁方案、UUID 策略等）必须命中 ARCH `technology[].decision` 字符串，或 `build_buy[].chosen` 的 `id`（`chosen` 为字符串时取自身）；出现未登记的库或方案即拒；同一能力出现两种实现即拒，除非架构先改并留下决定记录。 | 用户 | M5B | 当前实施图纸 | T01 |
| REQ-122 | 图纸的 wiring 必须让每个声明节点由某个入口经至少一条边到达（入口自身不计入可达），每个入口必须至少有一条出边；声明了不在 `entrypoints` 或 `modules` 里的节点即拒。多个入口共用一条边时按各自的 BFS 路径判，不能以全图连通代替。 | 用户 | M5B | 当前实施图纸 | T01 |
| REQ-123 | 任务声明的 `touches` 只能是闭集词（errors/persistence/time/config/state/output/typing/contract/retire/concurrency）；写了闭集外的词（含模块名）即拒；空 `touches` 允许（如纯文档任务）。「改动面是否匹配」与「是否照抄」的语义判断归评审，本条不判。 | 用户 | M5B | 当前实施图纸 | T01 |
| REQ-124 | 图纸的技术选型只比对显式声明：图纸层或任务层的 tech 集合必须是已注册 ARCH technology[].decision 或 build_buy[].chosen 的子集。判据不得从 do / expect / criterion 等自然语言文本抽词；未声明 tech 的图纸不判此条。拒绝码沿用 E_TECH_SUBSET。 | 用户 | M5C | 当前实施图纸 | T01 |
| REQ-125 | 本条修正 REQ-120 的方法级判据，冲突时以本条为准：方法级 AST 只对已存在的测试文件生效；由本图 created 覆盖、尚未创建的文件只判路径归属与创建者不晚于引用者，方法级证据留给实现阶段。 | 用户 | M5C | 当前任务 | T02 |
| REQ-126 | 对任一未注册的 (drawing_id, revision)，首次注册必须是 codist/drawing@7，@6 及以下一律拒；已注册的旧版本只读、可审计、可收口，不重判；已注册的 (id, revision) 不得以 @6 重新注册。配套迁移测试夹具与 skill 教学，并附 RUN6 收据。（rev35）已注册老图 amend 升顶层 @7 时，未改动历史任务可带显式 legacy_schema 继承父版规则，rev1 新图禁用，见 REQ-157。 | 用户 | M5C | 当前实施图纸 | T03 |
| REQ-127 | 提供唯一评审入口 codist.review（run / check / status / request / tick / argue / waive），type 闭集 prd|arch|milestones|drawing|code，custom 只留字段位、运行时不支持；code 与制品共用同一入口与 @2 报告契约。评审者只读：不改制品或账本，只写报告；worker 不写账本，只能 propose 或经 argue 申请；事件由督导经入口按能力表（REQ-03）落账；命令面与 skill 一致，doctor 无漂移。 | 用户 | M6 | 图纸已注册 | T07 |
| REQ-128 | 评审报告必须带 type、mode（baseline / delta）、stage 三轴；mode 与 stage 由机器从注册事实与账本算出，与报告声明不符即拒。没有上一版时不得声明 delta。 | 用户 | M6 | 图纸已注册 | T08 |
| REQ-129 | 报告必须绑定输入的哈希（制品字节、上游 pin、rubric 版本、材料清单）并声明 coverage（覆盖的锚点 / REQ / AC / task）；制品改动后结论 stale、不得放行；coverage 缺 scope 里任一项即拒。（rev35）上游 pin 在双端已注册快照齐备且消费切片等价时不判 stale，订阅集来源按 REQ-154。 | 用户 | M6 | 图纸已注册 | T09 |
| REQ-130 | 报告契约为 codist/review@2：单份 ≤64 KB、findings ≤40 条、brief ≤600 字；排序稳定。确定性只约束报告本身：给定同一份输入快照（制品字节 + 上游 pin + rubric + 材料哈希）与同一份报告内容，校验与序列化结果逐字节可复现；不承诺重新评审或跨快照的字节相同。@1 只读，不得作为放行依据。 | 用户 | M6 | 图纸已注册 | T08 |
| REQ-131 | findings 分 P0–P3：P0/P1 阻塞继续派工；P2 不阻塞派工、转收口债，收口时必须清零；P3 不阻塞任何门。注册门接受评审记录或占位，pass-with-notes 可注册；P2 债必须有 owner 与到期，不得自动降级。（rev32）P2 由提交门显式移交督导债，worker 不得自挂，见 REQ-143。 | 用户 | M6 | 图纸已注册 | T12 |
| REQ-132 | PRD 无上一版可比时走 baseline 全量评审，覆盖六问：锚点误读、未澄清写入、隐含遗漏、该合该拆或重复、前后矛盾、不可验证；每问有固定码，证据必须指到锚点或 REQ。有上一版时按 REQ-128 走 delta，不得以「大重构」绕开机器对 mode 的判定。 | 用户 | M6 | 图纸已注册 | T10 |
| REQ-133 | PRD 升版评审 delta：只审 diff（锚点→REQ 的增删改）与影响面；机器先算档位（仅架构 / 里程碑已确认 / 已出图未开工 / 已开工 / 已完工）再给合法出口；删除或废除 REQ 必须回答图纸、已实现代码、ARCH 组件三处下游处置。 | 用户 | M6 | 图纸已注册 | T10 |
| REQ-134 | ARCH 评审分 macro / micro 双线独立判，coverage 必须两条都有；机器先给遗漏候选（REQ 无组件、组件无层、技术项缺决定、入口无生产者）；架构根本性不成立走 fail + fundamental，禁止降成 P2 债。 | 用户 | M6 | 图纸已注册 | T11 |
| REQ-135 | 里程碑评审：baseline 判四类反模式（不该一起实现、顺序反、无递进逻辑、导致返工）；delta 给结构化 drawing_advice[] 与最小改动建议；to_state 必须能被 closure check 证明；插入或重排要给理由、重写 after、下游重确认。 | 用户 | M6 | 图纸已注册 | T11 |
| REQ-136 | 图纸评审判四问：遵循 milestone 与 ARCH、任务能解决需求且接线可验证、逐 AC 可验证性（weak / unverifiable 必须给替代验证）、任务划分合理；无实现沙箱只判声明完整性与可解析性，不得要求 AST 或运行证据；存量 @6 记债不回溯判红。 | 用户 | M6 | 图纸已注册 | T11 |
| REQ-137 | worker 可不接受 finding 并发起 argue：写一条可核事件、附理由与证据引用，finding 状态转 argued；有 argue 必须转交督导会话。M6 只写事件与唤醒提示词、超期转债；裁决按 REQ-139，生效安排见已确认的里程碑计划。 | 用户 | M6 | 图纸已注册 | T12 |
| REQ-138 | 历史评审记录（@1 与 prd-review@1）只读可查、不得作为放行依据；存量占位与评审债必须有 owner 与到期；PRD 评审的 atomicity 拆分建议必须先裁决，再进 M6 收口。 | 用户 | M6 | 图纸已注册 | T12 |
| REQ-139 | findings 争议按三段处理：机械筛 → 督导判（通道不同于 findings 来源）→ 争议方仍反驳才 BLOCK_VERDICT_CONFLICT 问人；督导可发回证据自查并计一次重派；裁决前任务状态不得改变，裁决后按结论推进。裁决实现见已确认的里程碑计划。 | 用户 | M6 | 图纸已注册 | T12 |
| REQ-140 | worker 分四类闭集：需求、架构设计、工程管理、代码；类型到 {artifact_kind, 写权} 的映射表是唯一权威（需求：reqdiscuss 文档与 PRD 草稿；架构设计：ARCH 草稿；工程管理：MILESTONES 或图纸草稿，一次一个；代码：已激活图纸的 current 任务内代码），扩类必须走 PRD 升版；映射表、worker/ 配置目录与 skill 描述三者不一致即 doctor 报漂移。 | 用户 | M7 | 当前实施图纸 | T01 |
| REQ-141 | 派发的三根轴各自独立：worker_type（谁干）、artifact_kind（对什么干）、stage（什么阶段）；stage 一律由工具给（codist.next 或派发命令的必填参数），worker 只校验不判断，不符即 BLOCK_ROUTE_MISMATCH 且不写 dispatch.started；一次派发只产出一个制品，多制品拆多次派发。派发只能由督导发起；operator 直接发 CLI 被拒并留 capability.denied。 | 用户 | M7 | 当前任务 | T02 |
| REQ-142 | 越级拒：讨论→PRD，架构单段，管理 milestones/drawing 并列，代码认 current。制品交草稿/报告/findings/收据；讨论 not_applicable。代码轮内自审过才 submit；按配置 N 轮未过或 argue/propose 即封存代码/报告/收据交督导；N 轮有 P0/P1 则调通道前拒第 N+1 次 review run。首轮 rev=1/baseline，后续 rev=k/delta；delta 前报由工具取同派发上一轮（跨派发见 REQ-202），绑前报与 delta_diff 两个 sha256。提交→reviewing→accepted。 | 用户 | M7 | 当前任务 | T02 |
| REQ-143 | 制品与代码均过提交门：无有效哈希绑定的 @2 报告不得提交。P0/P1 归零；P2 完整列出并由督导落账；argue 未裁决视为未达成。pending 仅限旧收据只读回放，新代码提交须带完整评审收据。评审 type 与 worker_type 匹配（需求→prd、架构→arch、工程管理→milestones|drawing、代码→code）。worker 只可调 run/check/status/argue，不得 waive，不得改已注册报告/图纸/账本；图纸草稿写权按 REQ-140/149。签注/激活/确认归督导，授权确认归操作员。 | 用户 | M7 | 当前任务 | T02 |
| REQ-144 | 图纸签署前必须干跑：由代码 worker 在只读 runner 执行，干跑豁免「必须已激活」与 current 任务前置，回报任务边界、判据映射与缺口，记录落 dispatch/<图>/dry-run.md，必须早于该图注册时间；干跑不得写仓库。干跑走同一三轴（artifact_kind=drawing、stage=已出图未开工、runner 只读）；输出由督导或工具落盘到 dispatch/<图>/dry-run.md，绑定图纸内容哈希与 at。干跑不提交、不进提交门，review 记 not_applicable；未注册图纸从派发到只读执行再到回报被接收是完整成功路径。 | 用户 | M7 | 当前实施图纸 | T04 |
| REQ-145 | agent 通道按类型各自一份（可继承全局默认），每组 = 供应商 + 模型 + 思考强度 + 通道；派发前按优先级串行探针，第一个通过即用；全失败落 dispatch.deferred（不写 started/ended），退避由 fold 从 deferred.at 推算，不增加 attempts、不消耗预算；报告与收据记录实际组与提示词哈希，worker 不能改配置、不能选组。与 REQ-19 同一实现，不新增第二套机制。 | 用户 | M7 | 当前实施图纸 | T01 T06 |
| REQ-146 | 预算三层且互不抵扣：单轮 = dispatch.started → dispatch.ended 的墙钟（分钟、按类型配置），requested→started 的排队与探针不计入；重试预算见 REQ-08，REQ-19 的「3 次、累计 90 分钟」是重试预算上限（不替代单轮预算）；变更预算另算；没有 started 的 ended 一律拒，历史两事件记录按 requested→ended 兼容、不追溯。以已登记契约版本为界：rev32 起新派发必须三事件（缺 started 即拒），更早记录按两事件回放、不追溯。 | 用户 | M7 | 当前实施图纸 | T03 T06 |
| REQ-147 | 类型 md（worker/<type>.md）可选：有则整段内联进派发提示词，sha256 记入 dispatch.requested 并由收据回指，不依赖 worker 自觉阅读；优先级为硬约束 > 项目规则 > 类型 md > skill 教学；没有 md 时记录 none，不报错。 | 用户 | M7 | 当前实施图纸 | T01 |
| REQ-148 | 收据契约 codist/worker-receipt@1：schema、worker_type、artifact（kind/id/rev/hash）、stage、review（完整报告=哈希/结论/计数/移交；not_applicable=讨论；pending=代码首次提交，accepted 前补齐）、gates[]（命令/退出码/输出哈希）、propose[]、config（组/提示词/md 哈希）、budget（started/ended 的 at 与消耗）、at、by；时间只取事件 at；排序稳定、同输入逐字节可复现；缺字段或与 requested 配置摘要不一致即拒，没有收据不得提交。 | 用户 | M7 | 当前实施图纸 | T04 |
| REQ-149 | worker 只做三件事：按派发干活、propose(repair|fix-only|continue)、note；不自裁、不改已注册制品与图纸（草稿写权见 REQ-140）、不挑任务、不选通道、不改评审报告、不 waive；代码 worker 只认已激活图纸的 current 任务。需求 worker 的讨论提交必须含锚点候选判定；coverage 最终判定只归督导/人类。 | 用户 | M7 | 当前实施图纸 | T05 |
| REQ-150 | 图纸注册后由督导发 drawing.activated，激活绑定 (drawing id, revision) 并以该二元组为幂等键：同版本重复激活只留一条有效，旧版本激活不能放行新版本图纸，未激活图纸不得派代码 worker 施工（干跑除外）。触发器可换（手工命令或 tick），事件与门不变。 | 用户 | M7 | 当前实施图纸 | T03 T06 |
| REQ-151 | 自评审由 worker 触发，但通道、模型与 rubric 由配置决定（REQ-145），报告只读、与内容哈希绑定；worker 不得选组、不得改报告、不得 waive；豁免只有督导能发（REQ-143）。 | 用户 | M7 | 当前实施图纸 | T05 |
| REQ-152 | 里程碑收口必须附教学增量与冷启动复跑证据：本轮踩坑清单逐条对应到哪个 skill/文档的哪几行、改了哪几行、复跑（如 RUN10）的撞墙次数与上轮对比；缺一项收口拒绝。教学债与 P2 债同等处理：有 owner 与到期，收口时清零。适用范围自 M7 起每个里程碑；首个里程碑以本次冷启动复跑为基线；本轮零踩坑时写明「无新增踩坑」与复查过的文档行即可。 | 用户 | M7 | 当前实施图纸 | T05 |
| REQ-153 | 凡 (prd_rev, arch_rev) 新对修改或删除 REQ/AC，必须落盘 codist/impact@2 作为四点位强门；impact@1 只读。记录必含 cone{inputs[],sha256,status,first_order,second_order}，inputs[] 钉死上下对 PRD/ARCH 与已注册图纸最新版并按 (kind,id,rev,hash) 排序算哈希，每项须有对应注册事件；后续改源码或注册无关图不得改哈希。新增不进锥；改删取旧并新认领；二阶反向闭包，three_defenses 逐项覆盖带证据，否则退 2。 | 用户 | M7B | 当前实施图纸 | T03 T04 T06 |
| REQ-154 | PRD、ARCH 与图纸的上游 pin 等价判定必须经唯一入口 slice_digest.verify_upstream_pin。订阅集写死：图纸取 scope，ARCH 取 components[].req_refs 并集及关联 AC，PRD 取全集，里程碑按账本 (revision,plan_digest) 严格相等；只比已导出消费面，不导出字段变化不判 stale。out_of_scope 与未引用术语不污染全量 REQ；双端快照齐备且切片等价才免重钉，不可证即不等价；已注册 ARCH 等价给 warning，未注册仍钉最新。 | 用户 | M7B | 当前任务 | T02 T06 |
| REQ-155 | 四点位收敛至 impact_points 并 fail-closed：缺记录或 status 非 complete 冻结常规 build/fix；complete 只冻结与待对齐集合相交目标。hold 不阻塞补录 impact@2、align amend 与对齐收口，但仍受独立门约束。新 drawing_id 可认领被改 REQ，依赖待对齐图被拒；老图新版本改锥内条款须 amend --reason align。TASK_KINDS 加 align，retires 非空且只取四种可解析谓词（详见 AC-181）；注册豁免 align 目标 AC 可达。 | 用户 | M7B | 当前实施图纸 | T04 T05 T06 |
| REQ-156 | 绑 arch_rev 的三张 ARCH 侧例外表（layers-allowlist、clock-allowlist 与 ratchet 行内可选 due）必须改用双锚 M<N>[A-Z]?@YYYY-MM-DD，由 debt_due 统一解析判定；新增写整数版本号必拒，存量整数只读兼容。里程碑已收口或日期已过任一成立即逾期。四张硬日期债表口径不变。closure 须经 io 读三表由 debt_due 判定，锚在本里程碑或已逾期即拒收口，且 RUN-DEBT malformed 或 expired 亦须挡收口。 | 用户 | M7B | 当前实施图纸 | T01 T06 |
| REQ-157 | 顶层图纸注册保持 codist/drawing@7；已注册老图 amend 时未改动历史任务可带显式 legacy_schema（codist/drawing@<父版>），由 declarations 剥离后与注入父快照逐字节比对，一致按父版校验，改动报 E_LEGACY_TASK_MODIFIED；rev1 禁用。arch_model.check_completeness 默认严格，register 与收口显式严格；仅 arch check CLI 对已登记 planned 且在 target_state 的落盘文件报 W_ARCH_PLANNED_MATERIALIZED 警告并退 0。 | 用户 | M7B | 当前实施图纸 | T01 T06 |
| REQ-158 | 仅 type=arch 固化五条护城河：真实入口经核心业务到真实本地存储的零人工端到端冒烟闭环，外部依赖窄隔离可离线；窄口平铺，有实际变化才抽象，会变的阈值、上限、开关与外部命令参数收敛进单一类型化配置并在启动时校验；优先主流简洁栈，成熟库能做的不重造、不并存重叠库；按 drivers 的并发量级与共享写风险配事务或锁/CAS，拒无谓分布式组件；AI 施工按职责切片，纯计算与 IO 分离，拒上帝模块。P1 须带模块或设计点证据，禁止凭无证据假设要求加抽象层。代码评审按 REQ-12，不套五条；不改 REQ-134 正文。 | 用户 | M8 | 当前实施图纸 | T03 |
| REQ-159 | type=code 只以本地机器预筛确定性生成的 dispatch/<图>/<任务>/code-bundle.json 为受审对象，内容包括受审文件哈希集、diff 哈希与 code_facts。codist.review run --type code --artifact <此清单> 是唯一签名，--task 仅便捷定位同一清单，不形成另一签名或独立评审真值，报告不可脱离清单验收。报告输入哈希绑定清单字节及受审材料，受审代码或任务证据任一受审字节变化即判旧报告 stale，拒用旧报告提交验收；相同输入重建清单字节一致。 | 用户 | M8 | 当前实施图纸 | T01 |
| REQ-160 | codist.worker run/status/watch；run 依 codist.next 三轴 worker_type/artifact_kind/stage 与任务（含 kind:align）。最小权威依据：requirements 取未判/变更锚点、PRD 摘要与覆盖缺口；arch 取注册 PRD 摘要、现行 ARCH 与目录事实；management 里程碑取注册 PRD/ARCH 摘要，图纸取本里程碑 PRD 切片、模块表及骨架；code 仅账本 L1/L2 与 current_task 单任务切片（必含关联 REQ/AC 与所属 ARCH 模块约束），不含整图或其他任务正文。 | 用户 | M8 | 图纸已注册 | T07 |
| REQ-161 | 标准 worker 派发前仅对禁止写集取快照，至少覆盖 ledger/**、**/REGISTRY.json 与每份已注册制品的确认块；以该快照为基准，收尾逐项核查并留可复核痕迹。禁止写集内的对象新增、移除及内容变化同样纳入核查；对制品只比对确认块，不误拦正常草稿。发现越权改动须定位对象、留痕并拒绝通过，不得把受保护内容的变更混入正常提交；无越权才通过本门。派工合同、沙箱及提交门均不得设置允许写集：新增或修改业务代码、拆分模块、补测试夹具和修关联引用均不受路径白名单限制，declared 仅用于影响面评审，不作为允许写集拦截合法施工。 | 用户 | M8 | 图纸已注册 | T07 |
| REQ-162 | 通道执行 worker 时将输出流实时追加落盘；按阶段切换及流增量原子更新极小 status.json，字段 run_id/task_id/worker_type/channel/model/phase/self_review_round/started_at/updated_at/stream_bytes/last_activity。worker status 单次查询，worker watch 只靠 mtime/size 感知变更并增量读取文件尾部，未变化不读流，禁止反复整文件解析大 JSON；启动、执行、自审与收尾可见，不引入守护进程或额外 Token。 | 用户 | M8 | 当前实施图纸 | T03 |
| REQ-163 | 所有终态 ready_to_accept/max_rounds_reached/argue_pending/propose_pending/channel_deferred/failed/timed_out 均原子写 run/inbox/<run_id>.done.json，带终态分类、耗时、收据与报告路径、建议督导动作，再经窄接口 SupervisorNotifier 通知，传递同一信封。默认由文件信箱交付，可选本地命令回调；未配置回调为空操作且不阻塞。M8 只交付通知接缝，不自动唤醒督导 tick 或触发下一棒派工。 | 用户 | M8 | 当前实施图纸 | T04 |
| REQ-164 | ledger view --tier 1|2 只读投影由事件与受管债务表确定性派生，删缓存重算逐字节一致。L1 默认随派发内联（目标 ≤1KB）：里程碑、阶段、有效 pin、active_drawing、current_task 摘要、禁止写集、尝试轮次、自审上限与当前自审轮次、活跃阻塞码；L2 无活跃事项时在输入包完全缺席（0 Token），有则滚动聚合生效 override/grant/waiver、deferred 恢复提示、未结 note(affects_current=true) 与上轮失败摘要，结案、恢复或过期即滚出，不造第二真值。L3/L4 不在本条，见 REQ-169。 | 用户 | M8 | 当前实施图纸 | T05 |
| REQ-165 | 在不改 REQ-40 正文的前提下，跳过任务的 deferred 增可选 resume_after（依赖任务 id），表示暂缓直到指定任务验收。未验收时可以显示暂缓事实但不得提前发恢复提示；依赖一经 accepted，账本 L1/L2 立即高亮待恢复原任务，不把提示当作自动恢复或验收，也不另写状态真值。该暂缓任务恢复或过期后即从 L2 滚出，历史仍可检索；未填 resume_after 的既有跳过记录保持原行为。恢复提示由验收、暂缓与恢复或过期事实派生，不凭任务提交或评审通过提前触发，代码 worker 不借此自行领取任务。 | 用户 | M8 | 当前实施图纸 | T06 |
| REQ-166 | 派发前由权威 schema 生成合法 .skeleton 骨架，预填 schema 版本、上游 id/rev/hash、机器判定 mode/stage 与必填空槽，填最小业务值即可过对应校验。worker/<type>.md 改为 ≤60 行作战卡：禁止写集红线、本阶段标准 4 步命令流、≤5 条实证坑；首段固定防带偏安全阀：示例仅作结构参考，冲突以校验器 code/fix 为准，不猜参数，同一门禁错连续修 2 次仍未解或触及越权即停手并 propose 交督导。doctor 只对 worker/*.md 用 60 行限，skills 原限不变，不建教学库。 | 用户 | M8 | 当前实施图纸 | T05 |
| REQ-167 | ~/.codist/agents.json（CODIST_HOME 改目录），项目根 .codist/agents.json 覆写。评审/worker 共用 AC-193 字段，缺省继承顶层 defaults（1–5组）。max_self_review_rounds 正整数，默认3。codist config 读/写/校验/连通探针；project 缺省 current→项目根。只写 agents.json；reviewers.json、worker/*.json、review-reuse.json 只读兼容，末项 M9 收口由 retires[] 退役。账本/收据脱敏见 AC-193。 | 用户 | M8 | 当前任务 | T01 T02 |
| REQ-168 | 薄通道协议仅 probe(group)->ProbeResult / execute(group,request)->ExecResult，原生接 agy/codex/dsh，保留离线 fake。custom-cli 仅许 {provider}/{model}/{effort}/{project}/{prompt_file}/{output_file} 占位，shell=False。按 priority 串行探针锁定首个可用组；全不可用按 15m/1h/3h 退避，不扣业务轮次。真实通道探针只可选，默认套件用 fake 夹具；共用进程基座管 EOF、流式输出与超时进程树回收。 | 用户 | M8 | 当前任务 | T02 |
| REQ-169 | ledger view --tier 3|4 与 L1/L2 共用只读投影，四层均由事件和受管债务表派生，删缓存重算逐字节一致。L3 用 ledger query 按 --task/--object/--type/--since-seq 过滤历史，返回紧凑事件摘要与归档收据路径，不默认加载或整扫归档正文。L4 仅在 stage=close 加载，汇总 P2 评审债、带期 P3、ARCH 双锚到期、REVIEW-DEBT、RUN-DEBT、教学债与未恢复 deferred，成结构化清债清单供督导呈交操作员裁决。两层随唯一消费者（督导自动 tick/收口轮）归 M9，不进 M8 派发。 | 用户 | M9 | 当前任务 | T01 T02 T03 |
| REQ-170 | 生产 Worker 通道 agy 适配器按极性精确隔离：提示词经单个 --print=<prompt> 传入且不超 30000 字符；只读用 --mode plan --sandbox，写用 --mode accept-edits --dangerously-skip-permissions --add-dir <root>，--sandbox 只许在只读侧。退出 0 但工具权限被自动拒绝判通道失败，终态两种 result 形状都认，命令行超 65534 字节启动前拒绝。 | 用户 | M9 | 当前实施图纸 | T01 |
| REQ-171 | 图纸注册前隔离与无假阳性收敛：托管 worker 禁止写集覆盖 dispatch/**/dry-run.md 与 reviews/**/*.placeholder.json（命中即 BLOCK_WORKER_DENYLIST）；首次注册干跑须带完整 64 位 drawing_hash 与带时区 at 且不晚于注册时刻；ADR 两位三位等价、同版不报 E_ARCH_STALE；impact@2 回退 .revN.json 从 traces 恢复 refs 并集且异常或空集 fail-closed；首注册逐字节归档。 | 用户 | M9 | 当前任务 | T02 T03 |
| REQ-172 | run/supervisor/supervisor.lock排他E_SUPERVISOR_ALREADY_RUNNING；2s tick、≥5s心跳、空转零账；悬空dispatch.started：信封补dispatch.ended，无信封死补dispatch.reconciled{dispatch_id,reason:"supervisor_interrupted"}(M9加性闭集非ARCH禁区，不写前者不改DISPATCH_OUTCOMES，fold关在途免attempts退避，REQ-08不变)封差异，活不重派；ops.jsonl≤2MB轮转，logs:tail/since/level。 | 用户 | M9 | 当前任务 | T01 T02 T03 |
| REQ-173 | 图纸调度以账本drawing.activated/closed为权威：1激活+有序pending落run/supervisor/queue.json(codist/supervisor-queue@1，不入账本)，仅经supervisor queue add|drop|list原子写，入队验已注册且跨图depends_on不倒置；前图closed下tick弹队首；队列耗尽且覆全里程碑REQ才进stage=close交REQ-169产L4唤收口，未覆全仅停机待命；独立repair图压栈、closed弹回主图；有阶段委派自注册PRD推至施工，无委派停BLOCK_CONFIRM_REQUIRED。 | 用户 | M9 | 当前实施图纸 | T04 T01 |
| REQ-174 | 完工分流：inbox/*.done.json与note(affects_current=true)触发；全绿复用轮内@2报告，按REQ-08单tick一动作沿completed→reviewing→accepted推进再分tick派下任务（免新增评审，不免REQ-142状态链，0督导调用）；argue/propose/max_rounds/软预算/返工/风险note/stage=close写wake_packet.json暂停；双栈唤醒(Pull wait零Token，Push仅DSH失败退Pull记ops.jsonl)；stall_timeout_s(300s)静默回收切组。 | 用户 | M9 | 当前任务 | T05 T01 T02 T04 |
| REQ-175 | 开工前一次性预检：codist.supervisor preview --drawing <ID> 预派生整图任务提示词，督导通览后只以 task_guidance 增量补充、不改已注册契约字段与禁写集，其后常规首派 attempt=1 由机器零等待直发；重试 attempt≥2、修轮、插 repair、临时任务不设二次复核门，督导依权威切片与现场摘要直接编写提示词，机器校验三轴合法性与完整禁写集（非法三轴或削弱禁写集一律拒派），通过后将实际提示词路径与 sha256 记入 dispatch.requested。 | 用户 | M9 | 当前任务 | T01 T02 T04 T05 |
| REQ-176 | agents.json增持久化supervisor段（~/.codist/agents.json，CODIST_HOME与项目覆写，codist config校验，缺省兼容）：task_budget_s软水位按默认及worker_type轴（键requirements/arch/management/code，独立于REQ-141的stage轴）覆盖，达限禁kill，写介入包(status.json+stream.log尾)督导下kill/extend；失联仅超宽限且触timeout_s回收；max_duty_dispatches按on_breaker=pause|continue写报停或续。 | 用户 | M9 | 当前实施图纸 | T01 T06 |
| REQ-177 | 停机与阶段简报按日期归档：触发熔断、BLOCK_* 停机、图纸队列跑空、里程碑 stage=close 四类场景时写 dispatch/briefs/YYYY-MM-DD.md（同日多次触发按 YYYY-MM-DD-NN.md 递增、按日期有序、单次 ≤30 行），严格在在途轮收尾后写并纳入 worker 禁写集；正文只含当期完成图纸与任务统计、队列进度、代裁决与代签列表（附 seq 与一句理由）、运行状态、需人工拍板的唯一下一步或 A/B，不含凭据与本机绝对路径。 | 用户 | M9 | 当前实施图纸 | T03 T04 |
| REQ-178 | 督导具四禁区外最高代决权，动作经CLI按REQ-11落账记ops.jsonl，禁手改JSON/JSONL。四禁区：①PRD代签只核授权串(^operator@[^:\s]+:\S.*$)与账本一致（同REQ-72，范围/有效期归纪律与审计，不增机器强检）；②ARCH拦删/推翻ADR、删层或既有层间边、增删technology；③缩范围/免P2/调REQ-39上限归operator；④二次argue挂BLOCK_VERDICT_CONFLICT。禁写码/测试/制品正文（按REQ-38执笔已授权repair改图为唯一例外，受冻结字段、改图预算与capability_ref约束），禁冒充评审。 | 用户 | M9 | 当前任务 | T02 T03 T04 T05 |
| REQ-179 | 未收敛轮键dispatch_id(dispatch.requested/dispatch.started记并启动映射run_id):同键review.received(review_id)与终态信封(run_id)计1,异键+1;同任务累计达K(默认2,REQ-39)停禁原样重派;CLI:amend --reason repair/独立图/改图/里程碑/架构/记债/task.skipped(deferred,resume_after)/换组/升人类;仅accepted或介入(repair/改图/换组)归0(中间收敛不归),再达K/BLOCK_AMEND_BUDGET转task.blocked。 | 用户 | M9 | 当前实施图纸 | T04 T05 T01 |
| REQ-180 | $CODIST_HOME/runtime/<项目>/lease.json存{supervisor_pid,session_id,epoch,lease_key}：单会话限单项目；交接循环换session_id(AC-17，无loop.stopped/started)、租约epoch+1；Worker/Reviewer或旧epoch拒落capability.denied；写supervisor.handover{from_session,to_session,epoch,mode,reason}(REQ-11/AC-45的from/to/reason)；温缺项拒，冷--takeover须授权。 | 用户 | M9 | 当前任务 | T01 T02 T04 T05 |
| REQ-181 | 临时单独任务经 agents.json 探针选通道组并以 target="adhoc/<标识>" 记 dispatch.requested/started/ended，禁账外私派、禁督导亲自写；只读类可与主施工轮并发；写类须同时满足两前提：①先排空取工作区独占（pause --drain 或用户显式指令中断当前轮）；②具备 REQ-140/REQ-149 合法写权（非代码草稿按 worker_type 映射，排除无已激活图纸 current 任务身份的计划外代码写；独占不授权，已排空无写权仍拒派）。完成后须经用户或督导确认，确认前主队列不动，确认后仅恢复原图及下一合法任务一次。 | 用户 | M9 | 当前任务 | T03 T04 T02 T05 |
| REQ-182 | 评审执行：worker 触发、宿主执行。worker 写 dispatch/<TASK>/review-request-<N>.json（字段见 AC-208），宿主窗口内代跑既有 codist.review run，回执写同目录 review-result-<N>.json；报告仍落 reviews/<dispatch>.json（第 N 轮 -rN），只读并绑制品哈希；组/模型由 agents.json 定，rubric 沿用 review 的固定 rubric；worker 不得指定组/模型/rubric/报告路径或 waive；缺项或绑定不符一律拒且不起进程，超时即收尾并杀残留。 | 用户 | M10A | 当前实施图纸 | T01 T03 |
| REQ-183 | M10 简易修订仅接受操作员单对象、有到期、同里程碑内最多 3 条 REQ 的 fastlane@1 授权。授权前须在本包 reqdiscuss/codist/ 追加讨论小节，用新锚点或明确复用本包锚点，判定到本次 REQ 并写入其 source_refs；包外旧引用不算。督导组哈希绑定包及三透镜评审，不写 PRD/ARCH（REQ-178）；结构硬门通过后批量注册并激活。prd_schema 登记可选 status=retired；sources 只对带理由且保留 target 的 prd→retired 认定与 prd 同级，未关图引用时拒绝。 | 用户 | M10C | PRD 已注册 | — |
| REQ-184 | 历史棘轮基线继续按固定 400 行阈值校验，运行时配置不追溯。新分配加载并输出 .codist/agents.json 的 arch.line_limit（R13）；操作员常设 ratchet_headroom@1 允许督导按该单文件硬限分配至 +50% 并记 ratchet.allocated，默认硬限 400 行的 +50% 为 200 行，不按现有文件行数计算；超 50% 需单次授权，封顶 100%。REQ-27 的存量默认不得再增，仅有效分配额度内可增；新模块只能挂既有层并记 arch.module.provisional，禁止借临时映射新增层或换层；每次用额记拆分债，收口冻结新基线。 | 用户 | M10A | 当前任务 | T01 T02 T03 T04 |
| REQ-185 | 证据缺失须先由操作员授权性质评审，再由操作员独立授权豁免。宿主复跑现行绿门和 PRD AC，只有 discipline_only 且不命中硬清单才允许；ledger_core 登记 evidence.waived 及 supervisor 角色、ledger_shapes 登记形状，drawing 与 closure 消费哈希绑定的无到期豁免并单列报告，不冒充 verified 或替代 R1 棘轮例外。 | 用户 | M10A | 当前实施图纸 | T06 T09 T10 T11 T12 T13 |
| REQ-186 | 图纸关口支持三种依据，ledger_shapes 为 drawing.closed 增可选 basis，保留七个必填键并深验。drawing.close_drawing 在同一锁内分流；closure 消费依据，后两种只计 closed_with_waiver。历史销账限一次授权显式列出的 21 图；替代链与前账本关图是 REQ-73/AC-92 的窄例外，不开放普通移交、不补任务事件或 skipped。 | 用户 | M10A | 当前任务 | T02 |
| REQ-187 | 文档评审走 REQ-182 宿主桥。一般注册的新规则由 REQ-187 的实现任务在 M10B 落地并注册后生效。切点前（含当前）沿用 REQ-100，占位可登记但不放行首图；切点后取代 REQ-100 的占位优先判定，只接受同版同哈希独立记录，未关闭 P0/P1 拒绝、P2/P3 落债。旧 REQ/AC、旧快照及 46 条旧占位只读保留。无论切点，首个钉该 PRD 版本的图在注册前必须有绑定正文字节且覆盖当版全部 REQ/AC 的 review@2，增量报告与占位不算。 | 用户 | M10B | PRD 已注册 | — |
| REQ-188 | 裁决沿用账本 finding.adjudicated，gate 来源走独立 @2 形状，v1 评审裁决仍按原字段解释。只对绑定制品哈希生效，注册、关图、收口共用纯函数且单列而不删原 finding；不可裁决闭集、gate_wrong 待办与 review_wrong 校准按 AC-214。 | 用户 | M10A | 图纸已注册 | T07 T14 |
| REQ-189 | 督导在 prd/arch/milestones/drawing 按 route 走 REQ-181 的 adhoc 设计派工，同受软预算、熔断和在途对账约束。草稿落 dispatch/，不产生 DRW/T target 或改活动图 pin；经 REQ-187 清 P0/P1 后注册，PRD 必须有 operator 授权串，ARCH/里程碑/图纸需评审及常设授权才可代签。到达 dispatch 后按正常 code 路由，不借设计身份派 code。 | 用户 | M10C | PRD 已注册 | — |
| REQ-190 | 已收口里程碑中未受理任务只能由督导按 --dispatch-target <DRW>/<T> 显式重派，且与 --target 互斥。督导按 REQ-149 为确切已激活、未受理任务取得 current 写权，拒绝关图、写集变化或绕过 REQ-56 冻结。flow_model 必须定义码表版本常量，ledger_shapes 必须登记并校验记录的显式 block_code_table 版本字段；BLOCK_CODE_TABLE@1 恰为既有八码，只有 BLOCK_CODE_TABLE@2 收第九码 BLOCK_NO_ROUTE，不得从任务字段推断版本。 | 用户 | M10A | 当前实施图纸 | T03 T01 |
| REQ-191 | 每条 finding 与异常统一输出 {code,message,fix,cmd?,doc?,retryable}，CLI 文本和 JSON 都带可执行 fix。码数按注册表并集去重并使用别名表，先拆 E_SUPERVISOR_WAKE_INVALID 与 E_FIELD_OUT_OF_RANGE 的不同成因；docs/TROUBLESHOOT.md 由码表生成，不重构码表。 | 用户 | M10C | PRD 已注册 | — |
| REQ-192 | doctor --preflight worker|supervisor 检查解释器与 tzdata、仓外可写 TEMP、codex Git 工作树、评审模型、遗留唤醒包、图纸漂移与活动 pin、未来时间事件和写集余量。src/codist/worker.py 在选组和探通道前调用预检并使用生效 arch.line_limit；失败给逐项 fix、不起通道、不扣次数，成功只给子进程注入仓外 TEMP/TMP。 | 用户 | M10A | 当前任务 | T04 T05 T06 T02 |
| REQ-193 | 仪式命令化：amend --apply 搬正本并补两条激活；账本拒绝超过数秒容差的未来 --at；rebind --apply 只执行机械重算，需重跑仅列豁免待办、不落事件不改存量，判不了交操作员。E_LEDGER_BUSY 有界重试，agy 启动 EOF 归 channel_startup_transient 且仅重试 2–3 次；run 归档遗留唤醒包，wait 缺 timeout 明拒或用有界默认，drawing check 只读并同步改提示。 | 用户 | M10A | 当前实施图纸 | T01 T05 T08 |
| REQ-194 | 教学遥测统计本里程碑 Top 码，上一里程碑 Top-5 才是本轮教学门。各码要有作战卡或 fix 升级；wall_hits 不上升，持平必须写理由，基线及统计口径入 docs/teaching/<M>.json；worker_prompt 注入本阶段 Top 坑、棘轮余量和环境变量，督导规矩移入 skill 与预检。 | 用户 | M10C | PRD 已注册 | — |
| REQ-195 | 门禁一致性正解：A1 受理时把规则版本钉进 task.accepted.basis；A2 收口按 policy_id 选纯判定函数并输出历史与当前两栏；A3 红绿配对单位为同任务同断言的一次修前红加一次修后绿；A4 负例在编写期阻断；A6 删除 replay-basis 过渡件。REQ-185 只处理这四条落地后仍剩下的纪律性缺口。 | 用户 | M10B | 当前任务 | T01 T02 T04 |
| REQ-196 | 运行期缺陷清偿：收口摘要不含随机路径与输出哈希（同树两次逐字相等）；测试不得读 ledger 与 drawings 正本并加隔离门；stage=close 包给真实关图命令与真实缺口、不再硬编码 REQ-169；TLS 问题只由 doctor 诊断；其余 D1–D12 逐条修或记档；0.1.0 除记档顺延项外无已知 P1。 | 用户 | M10A | 当前任务 | T02 T05 T08 T09 T18 |
| REQ-197 | 收口逐条对账到期债，禁止批量顺延。AC-40/43/46/47 必须单列，操作员只可逐条写理由、绑定 M10 后准予顺延；M10 收口须真实清偿或依法作 REQ-185 性质豁免，普通裁决与获准顺延均不等于清偿。其他到期债按清偿、性质豁免或 REQ-188 裁决处置；REVIEW-DEBT 的 46 条占位按 REQ-187 不改不重跑。 | 用户 | M10A | 当前任务 | T03 T01 T02 T04 |
| REQ-198 | M10 首图注册前的 Q6 四批已由督导完成，不由施工 worker 补做：M9 收口 511a7d14、账本 11ced7f9、src+tests 87e85b7c、dispatch 证据 542d4bb3，以提交标题和实际路径为据，不以 M10 注册批次代替。发布卫生仍须补 LICENSE、CHANGELOG、README 快速上手，清仓根临时文件、产物落 run/，让 PROGRESS 识别已收口里程碑，修 GATE-CONSISTENCY/README.md 乱码并对账 TODO.md。 | 用户 | M10A | 当前实施图纸 | T04 T19 |
| REQ-199 | 人话决策收件箱：codist inbox 汇总所有待人工决定事项（fastlane 授权、棘轮升额、证据豁免、裁决、PRD 确认），每项给背景、选项与推荐、不决定的后果、一条可复制确认命令；简报末尾附摘要并适配手机；这些事项由 REQ-183/184/185/188/189 产生，故排在其后。 | 用户 | M10C | PRD 已注册 | — |
| REQ-200 | 需求访谈引导：提供多轮选择题式访谈 skill，产出合规讨论记录（每节一条需求、显式不做及理由、每条一个可观察验收句），结束后直接进 sources check，未判定锚点列成问题回问；缺验收句或缺不做理由会被回问。 | 用户 | M10C | PRD 已注册 | — |
| REQ-201 | 交付授权生命周期统一入口。现行 grant.recorded 仅四个必填键 object/reason/expires_at/authorization，object 精确为 kind/id/revision，拒未知键。ledger_shapes 增可选 scope{kind,...}（四类 kind 闭集），ledger_core 同步校验。grant_id 取被撤事件 seq 的十进制字符串，只撤该份；旧 authorization/cause_seq 仅只读兼容。写须带 operator@… capability_ref，由 supervisor 落账。 | 用户 | M10A | 当前实施图纸 | T01 |
| REQ-202 | M10B 交付跨派发取前报：新派发可用同一任务最近一份已落盘报告作 delta 前报；由工具判定最近报告，指定更早报告或跳过中间轮次必须拒绝。此能力不进入 M10A 或首图验收。 | 用户 | M10B | 当前实施图纸 | T03 |
| REQ-203 | code 评审的受审清单必须由宿主自己确定性生成：worker 请求自评审时，宿主在请求通过身份、轮次与重放检查之后、调用评审之前，从本轮基线与真实变更生成清单（受审文件哈希集、diff 哈希与代码事实），原子发布并回读校验；同一请求重放给出逐字节相同的清单；材料变更后旧清单与旧报告一律判 stale；清单内容只能来自真实变更，禁止用图纸声明的写集冒充，缺清单不得退回评审裸文件。 | 用户 | M10B | 当前实施图纸 | T01 T04 |
| REQ-204 | 评审未通过后 worker 落待裁决提案并让督导暂停是既有语义（REQ-174/AC-200），不得改为继续；缺的是暂停后的恢复链路：终态不带提案标识，督导重放旧的派工结束事件会再次停机，即使之后有合法裁决也接不上。要求持租约的督导把该终态、该次裁决与下一步允许的动作绑定（派工标识、运行标识、结束序号、图版与任务），形成可重放的只读折叠：无匹配裁决继续停、拒绝不派、获准才走下一合法动作；重复请求、冷启动、别任务的裁决都不得多派一轮；新一轮用新派工标识，不改写旧结束事件。 | 用户 | M10B | 当前任务 | T02 T05 T06 T01 |
| REQ-205 | 常驻督导必须真正消费已有的两个入口：显式重派（REQ-190 的目标参数）与预检注入的仓外临时目录（REQ-192）。当前督导启动派工时未传目标，重派只剩手工路径；受保护路径扫描只豁免仓库顶层 run/，仓内不可枚举的临时目录仍会拒派。要求给持租约的督导一个窄入口，把一次重派请求（绑图、任务、版本、现行能力）交给既有判定链，通过后才走原启动路径；不改图队列 schema、不新增任务状态或事件类型；锁内重验账本头、活动图版、现行任务、写集、在飞、冻结、预算与档四。预检侧：真实派工入口的子进程临时目录在仓外，受保护扫描不得因仓内不可枚举临时目录拒派，也不得放过真实受保护树。 | 用户 | M10B | 当前实施图纸 | T03 |
| REQ-206 | 操作员在实际场景验收发现已收口图纸的问题时，应能用一条命令提出「重开并修复」：只需指明图纸、缺陷事实与批准出处，系统自行写重开事件、绑定缺陷并列出下一步修复任务落点（含写入范围与需要补的激活），不需手写范围列表。验收缺陷触发的重开另立独立预算：按图纸计、上限 3 次、每写一次重开事件记一次账，超出拒绝；该预算独立于 REQ-39，不改其每任务 repair 与每图变更两个上限，验收缺陷重开不再计入变更次数（其余重开仍按 REQ-74 计入）。缺缺陷事实或与已受理结论冲突时拒绝。 | 用户 | M10B | PRD 已注册 | — |
| REQ-207 | 文档类评审必须由宿主真正发起并验答，不是只探针：对 PRD、ARCH、图纸、里程碑四类候选快照，宿主在登记候选身份之后、出结论之前，把正文（或其确定性分片）、适用上游材料与本地机器事实送进对应 rubric 的只读执行请求，并从同一次执行取回结构化答卷；候选身份与注册端共用一个解析器。通道可达、探针成功、退出 0、findings 为空都不构成已执行或通过；无合格答卷即失败且命令非零。每次真实尝试（序号、通道、模型、请求哈希、终态、退出码、答卷哈希）由宿主记录，未取得退出码记空值不补 0；真实退出记在版本化收据里由主报告绑定，不偷换顶层 exits 的业务出口语义。 | 用户 | M10B | 当前实施图纸 | T01 T03 |
| REQ-208 | 文档类评审的逐项覆盖必须由宿主本地判定，不信模型勾选：宿主按本次注册对象的独立 scope 生成待审行，模型只回答给定的项目键、判断、理由与材料内证据位置；宿主逐项核对快照、证据位置与适用 rubric，输出 covered 或 missing 及原因，顶层四个覆盖数组只投影 covered 项。未知键、重复键、漏答、伪造位置、任一应审项未覆盖均不得放行。delta 只有在项与相关输入未变且有可复核前版独立收据时才继承覆盖并保留来源，否则列缺口；逐项证据分片保存，主报告只放摘要与哈希并守 64 KB 上限，超容量须确定性分片并验证全部收据。 | 用户 | M10B | 当前任务 | T02 |
| REQ-209 | 文档类评审的失败与独立性必须 fail-closed，旧路径必须退役：生产者失败（启动失败、超时、非零退出、答卷不合格）写 fail 与非零结果，不得产出可放行结论、不得占用正式注册报告名，每次失败尝试各留可回读报告；独立性由宿主以新起外部会话、实际生效的只读策略、与制品作者身份的比较三项事实证明，并在消费端按受信生效点与对象复核——只读仅自报、作者不明、同 worker、生产 fake、仅探针、无答卷都不得声明独立；探针只作诊断、不得充当执行证据；新规则只对生效点之后的对象生效，历史报告不追溯改写，纯重钉特例不得替空覆盖开门；旧只探针路径须在实现任务落地后退役，回填与退役条件写在同一张图里。 | 用户 | M10B | 当前实施图纸 | T03 |
| REQ-210 | 本条补充 REQ-02/87：自 M10C 地基图纸 drawing.activated seq 生效，生产写者锁内只读一次时钟，得 effective_at=max(读数,上一条 at)，时间门与 append 均用 effective_at，拒绝任意显式 at；REQ-87 CAS 不变。AC-219/c2 的容差放行仅生效前有效，之后退役为历史口径，旧事件不改。历史按 seq 前缀最大 at 折叠；可见账本由唯一纯模块返回前缀，九类消费者统一调用，模块外禁比 at 与时钟，doctor 保留历史/未来告警。冷启/常驻/裁决同前缀，全账本关键折叠逐字节不变。 | 用户 | M10C | 当前实施图纸 | T01 |
| REQ-211 | 自 M10C 地基图 drawing.activated seq 生效，取代 REQ-179 及 AC-205/c3、c5 归零：谱系按 superseded_by、repair、显式承接连接并累计，仅本谱系 accepted 清零。正式评审失败6次或修复3轮先到，写 task.blocked(BLOCK_LINEAGE_NONCONVERGENT, BLOCK_CODE_TABLE@3)+收件箱；@1/@2 不变。停机仅 A 结构复盘、B 缩范围/拆任务、C 已证 P1 不可达且 operator.override 带债受理；第二次起复盘须指出致复发层与设计。其余 REQ-179 语义不变。 | 用户 | M10C | 当前任务 | T02 |
| REQ-212 | claims_check.py（spec-sources/service）普通 prd/to_prd 统一 target 归一化：字符串 strip 后为空即非法，单元素列表展平；非法形态报 E_CLAIM_SHAPE 并退出 2，fix 点明 target 形状且可执行，合法未知 REQ 仍报 E_CLAIM_TARGET_UNKNOWN。claims CLI 将内置拒绝码与 fix 写入 stderr 首行，满足 REQ-75；strict/merged 仅回归不改；首图只修普通路径及其 CLI 输出。 | 用户 | M10C | 当前实施图纸 | T01 |
| REQ-213 | repair 零在途复核与激活须在同一账本写锁/CAS 或共享串行化锁内完成，队列锁不替代写锁；hold 已解、pin/hash 合法且授权绑定图版本/任务/修复轮次，guidance 不能当授权。建设图仅正常队列，禁 activation.activate 插队；close 前 pause --drain 使 adhoc_state.status=drained、before_tick=frozen 且零在途，重启拒正常派发。弹回沿用 REQ-173/AC-199 c3；恢复须新 operator 授权并由持租约督导只恢复一次，不得等待未来 REQ-213；验无越权派发并保留弹回。 | 用户 | M10C | PRD 已注册 | — |
| REQ-214 | worker-runtime/service 的计划 arch_compass 仅对 code worker 的 code 当前任务（tracing 含 REQ-214），消费 ARCH、有界依赖锥与既有接口：io 层 impact_cone_inputs 读源码字节，domain 层 arch_layers 以纯 AST 解析公开符号；派生层序、坐标、复用入口/公开函数、下游生产调用方，动态项标 indeterminate/warn。局部取代 REQ-160/AC-186 c2/c3，拒整图/他任务正文，preview 与派工一致；非 code 旧切片，service 不直读盘。 | 用户 | M10C | PRD 已注册 | — |

## 4. 图纸

| 图纸 | 里程碑 | 版本 | 注册状态 | 覆盖需求 | 任务 | 入口 |
|---|---|---|---|---|---|---|
| DRW-0001 | M1 | rev30 | 已注册（账本 seq 263） | REQ-01 … REQ-20 | 7 个，全部未开工 | T01 |
| DRW-0002 | M1 | rev26 | 已注册（账本 seq 264） | REQ-21 … REQ-02 | 12 个，全部未开工 | T01 |
| DRW-0003 | M2 | rev17 | 已注册（账本 seq 261） | REQ-56 | 7 个，全部未开工 | T01 |
| DRW-0004 | M2 | rev6 | 已注册（账本 seq 266） | REQ-73 … REQ-75 | 4 个，全部未开工 | T01 |
| DRW-0005 | M2 | rev5 | 已注册（账本 seq 116） | REQ-64 … REQ-59 | 5 个，全部未开工 | T01 |
| DRW-0007 | M2 | rev3 | 已注册（账本 seq 127） | REQ-76 REQ-77 | 7 个，全部未开工 | T01 |
| DRW-0008 | M2 | rev5 | 已注册（账本 seq 284） | REQ-82 … REQ-84 | 5 个，全部未开工 | T01 |
| DRW-0009 | M2 | rev3 | 已注册（账本 seq 280） | REQ-67 | 1 个，全部未开工 | T01 |
| DRW-0010 | M2 | rev3 | 已注册（账本 seq 123） | REQ-86 … REQ-90 | 4 个，全部未开工 | T01 |
| DRW-0011 | M3 | rev2 | 已注册（账本 seq 268） | REQ-06 … REQ-10 | 5 个，全部未开工 | T01 |
| DRW-0012 | M3 | rev2 | 已注册（账本 seq 270） | REQ-34 … REQ-40 | 6 个，全部未开工 | T01 |
| DRW-0013 | M3 | rev2 | 已注册（账本 seq 272） | REQ-63 … REQ-89 | 7 个，全部未开工 | T01 |
| DRW-0014 | M4 | rev3 | 已注册（账本 seq 278） | REQ-95 … REQ-101 | 8 个，全部未开工 | T01 |
| DRW-0015 | M5 | rev3 | 已注册（账本 seq 276） | REQ-32 … REQ-107 | 8 个，全部未开工 | T01 |
| DRW-0016 | M6 | rev5 | 已注册（账本 seq 256） | REQ-115 … REQ-139 | 12 个，全部未开工 | T01 |
| DRW-0017 | M5B | rev1 | 已注册（账本 seq 217） | REQ-117 … REQ-123 | 1 个，全部未开工 | T01 |
| DRW-0018 | M5C | rev4 | 已注册（账本 seq 252） | REQ-124 REQ-125 REQ-126 | 3 个，全部未开工 | T01 |
| DRW-0019 | M6 | rev5 | 已注册（账本 seq 254） | REQ-15 … REQ-33 | 3 个，全部未开工 | T01 |
| DRW-0020 | M7 | rev2 | 已注册（账本 seq 250） | REQ-140 … REQ-151 | 6 个，全部未开工 | T01 |
| DRW-0021 | M7 | rev2 | 已注册（账本 seq 251） | REQ-145 … REQ-152 | 6 个，全部未开工 | T01 |
| DRW-0022 | M7B | rev2 | 已注册（账本 seq 309） | REQ-156 … REQ-155 | 6 个，全部未开工 | T01 |
| DRW-0023 | M8 | rev10 | 已注册（账本 seq 363） | REQ-167 … REQ-161 | 7 个，全部已完成 | T01 |
| DRW-0024 | M8 | rev2 | 已注册（账本 seq 406） | REQ-159 … REQ-166 | 5 个，全部已完成 | T01 |
| DRW-0025 | M9 | rev1 | 已注册（账本 seq 425） | REQ-176 … REQ-174 | 6 个，全部已完成 | T01 |
| DRW-0026 | M9 | rev2 | 已注册（账本 seq 456） | REQ-169 | 3 个，全部已完成 | T01 |
| DRW-0027 | M9 | rev1 | 已注册（账本 seq 448） | REQ-170 REQ-171 | 3 个，全部已完成 | T01 |
| DRW-0028 | M9 | rev7 | 已注册（账本 seq 637） | REQ-175 REQ-177 | 4 个，全部已完成 | T01 |
| DRW-0029 | M9 | rev1 | 已注册（账本 seq 450） | REQ-08 … REQ-179 | 5 个，全部已完成 | T01 |
| DRW-0030 | M9 | rev2 | 已注册（账本 seq 453） | REQ-180 REQ-181 | 4 个，全部已完成 | T01 |
| DRW-0031 | M9 | rev3 | 已注册（账本 seq 726） | REQ-174 | 1 个，全部已完成 | T01 |
| DRW-0032 | M9 | rev1 | 已注册（账本 seq 736） | REQ-169 | 1 个，全部已完成 | T01 |
| DRW-0033 | M9 | rev1 | 已注册（账本 seq 750） | REQ-169 | 1 个，全部已完成 | T01 |
| DRW-0034 | M9 | rev1 | 已注册（账本 seq 760） | REQ-174 | 1 个，全部已完成 | T01 |
| DRW-0035 | M9 | rev1 | 已注册（账本 seq 802） | REQ-169 | 1 个，全部已完成 | T01 |
| DRW-0036 | M9 | rev1 | 已注册（账本 seq 832） | REQ-174 | 1 个，全部已完成 | T01 |
| DRW-0037 | M9 | rev1 | 已注册（账本 seq 886） | REQ-173 REQ-174 | 1 个，全部已完成 | T01 |
| DRW-0038 | M9 | rev1 | 已注册（账本 seq 869） | REQ-170 | 1 个，全部已完成 | T01 |
| DRW-0039 | M9 | rev1 | 已注册（账本 seq 919） | REQ-173 | 1 个，全部已完成 | T01 |
| DRW-0040 | M9 | rev1 | 已注册（账本 seq 945） | REQ-173 | 1 个，全部已完成 | T01 |
| DRW-0041 | M9 | rev2 | 已注册（账本 seq 1076） | REQ-179 | 1 个，全部已完成 | T01 |
| DRW-0042 | M9 | rev1 | 已注册（账本 seq 1096） | REQ-179 | 1 个，全部已完成 | T01 |
| DRW-0043 | M9 | rev1 | 已注册（账本 seq 1111） | REQ-169 REQ-174 REQ-175 | 2 个，1 个已完成 | T01 |
| DRW-0044 | M9 | rev1 | 已注册（账本 seq 1117） | REQ-169 REQ-174 | 1 个，全部未开工 | T01 |
| DRW-0045 | M9 | rev1 | 已注册（账本 seq 1139） | REQ-182 | 1 个，全部已完成 | T01 |
| DRW-0046 | M9 | rev2 | 已注册（账本 seq 1179） | REQ-169 REQ-174 | 1 个，全部已完成 | T01 |
| DRW-0047 | M9 | rev6 | 已注册（账本 seq 1274） | REQ-182 … REQ-181 | 5 个，4 个已完成 | T03 |
| DRW-0048 | M10A | rev12 | 已注册（账本 seq 1386） | REQ-201 … REQ-192 | 6 个，全部已完成 | T01 |
| DRW-0049 | M10A | rev20 | 已注册（账本 seq 1493） | REQ-184 | 4 个，全部已完成 | T01 |
| DRW-0054 | M10A | rev1 | 已注册（账本 seq 1496） | REQ-190 REQ-192 | 2 个，全部已完成 | T01 |
| DRW-0055 | M8 | rev1 | 已注册（账本 seq 1509） | REQ-167 | 1 个，全部已完成 | T01 |
| DRW-0055 | M8 | rev2 | 未注册 | REQ-167 | 2 个，1 个已完成 | T01 |
| DRW-0055 | M8 | rev1 | 已注册（账本 seq 1509） | REQ-167 | 1 个，全部已完成 | T01 |
| DRW-0056 | M10B | rev7 | 已注册（账本 seq 1699） | REQ-207 REQ-208 REQ-209 | 3 个，全部已完成 | T01 |
| DRW-0057 | M10A | rev12 | 已注册（账本 seq 1604） | REQ-193 … REQ-188 | 16 个，10 个已完成 | T01 |
| DRW-0058 | M10B | rev2 | 已注册（账本 seq 1654） | REQ-195 REQ-202 | 4 个，全部已完成 | T01 |
| DRW-0059 | M10B | rev4 | 已注册（账本 seq 1835） | REQ-203 REQ-204 REQ-205 | 6 个，2 个已完成 | T01 |
| DRW-0060 | M10A | rev1 | 已注册（账本 seq 1631） | REQ-197 | 4 个，全部未开工 | T01 |
| DRW-0061 | M10B | rev1 | 已注册（账本 seq 1853） | REQ-204 | 1 个，全部未开工 | T01 |
| DRW-0062 | M10B | rev1 | 已注册（账本 seq 1866） | REQ-204 | 1 个，全部未开工 | T01 |
| DRW-0063 | M10B | rev1 | 已注册（账本 seq 1879） | REQ-204 | 1 个，全部未开工 | T01 |
| DRW-0064 | M10C | rev3 | 已注册（账本 seq 1923） | REQ-210 REQ-211 | 2 个，全部未开工 | T01 |
| DRW-0065 | M10C | rev1 | 已注册（账本 seq 2026） | REQ-212 | 1 个，全部未开工 | T01 |

## 5. 任务映射

| 任务 | 名称 | 依赖 | 覆盖需求 | 覆盖验收 | 交付物 | 验收项 | 状态 |
|---|---|---|---|---|---|---|---|
| T01 | 宿主确定性生成与回读校验受审清单 | 无 | REQ-203 | AC-229 | 3 | 3 | 已完成 |
| T02 | 暂停终态与裁决绑定的只读折叠恢复链路 | T01 | REQ-204 | AC-230 | 3 | 3 | 当前任务 |
| T03 | 常驻督导持租约定向重派窄入口与预检仓外目录接线 | T02 | REQ-205 | AC-231 | 4 | 5 | 进行中 |
| T04 | 宿主准入凭证与生产桥单次调用接缝（repair） | T03 | REQ-203 | AC-229 | 4 | 6 | 已完成 |
| T05 | 暂停恢复链最终修复与五文件范围补齐（repair） | T02 | REQ-204 | AC-230 | 5 | 4 | 进行中 |
| T06 | 暂停恢复链时间投影与自定义收件箱对账修复（repair） | T01 | REQ-204 | AC-230 | 4 | 4 | 进行中 |

## 6. 验收覆盖

| 需求 | 验收项 | 已认领 | 认领任务 | 缺口 |
|---|---|---|---|---|
| REQ-01 | AC-01 02 | 2 / 2 | T01 T03 T09 | — |
| REQ-02 | AC-03 04 | 2 / 2 | T09 T10 | — |
| REQ-03 | AC-05 | 1 / 1 | T01 T03 | — |
| REQ-04 | AC-06 07 | 2 / 2 | T01 T02 T03 T04 | — |
| REQ-05 | AC-08 09 | 2 / 2 | T06 | — |
| REQ-06 | AC-10 11 | 2 / 2 | T01 T05 | — |
| REQ-07 | AC-12 | 1 / 1 | T02 T05 | — |
| REQ-08 | AC-13 | 1 / 1 | T01 | — |
| REQ-09 | AC-14 178 | 1 / 2 | T03 T05 | AC-178 |
| REQ-10 | AC-15 | 1 / 1 | T04 T05 | — |
| REQ-11 | AC-16 17 45 | 3 / 3 | T01 T02 | — |
| REQ-12 | AC-18 | 1 / 1 | T02 | — |
| REQ-13 | AC-19 | 1 / 1 | T02 | — |
| REQ-14 | AC-20 21 | 2 / 2 | T04 | — |
| REQ-15 | AC-22 | 1 / 1 | T01 | — |
| REQ-16 | AC-23 | 1 / 1 | T04 | — |
| REQ-17 | AC-24 25 | 2 / 2 | T04 | — |
| REQ-18 | AC-26 | 1 / 1 | T01 | — |
| REQ-19 | AC-27 28 | 2 / 2 | T02 | — |
| REQ-20 | AC-29 30 | 2 / 2 | T03 T05 | — |
| REQ-21 | AC-31 | 1 / 1 | T01 | — |
| REQ-22 | AC-32 | 1 / 1 | T01 | — |
| REQ-23 | AC-33 | 1 / 1 | T01 | — |
| REQ-24 | AC-34 | 1 / 1 | T01 | — |
| REQ-25 | AC-35 | 1 / 1 | T01 | — |
| REQ-26 | AC-36 | 1 / 1 | T01 | — |
| REQ-27 | AC-37 | 1 / 1 | T01 | — |
| REQ-28 | AC-38 39 | 2 / 2 | T08 | — |
| REQ-29 | AC-40 41 46 | 3 / 3 | T03 | — |
| REQ-30 | AC-47 | 1 / 1 | T03 | — |
| REQ-31 | AC-48 | 1 / 1 | T03 | — |
| REQ-32 | AC-49 | 1 / 1 | T01 | — |
| REQ-33 | AC-42 43 | 2 / 2 | T03 | — |
| REQ-34 | AC-44 | 1 / 1 | T01 T06 | — |
| REQ-35 | AC-52 | 1 / 1 | T02 T06 | — |
| REQ-36 | AC-53 | 1 / 1 | T01 T03 T06 | — |
| REQ-37 | AC-54 | 1 / 1 | T05 T10 | — |
| REQ-38 | AC-50 51 | 2 / 2 | T04 T06 | — |
| REQ-39 | AC-55 | 1 / 1 | T03 T05 | — |
| REQ-40 | AC-56 | 1 / 1 | T01 T05 T06 | — |
| REQ-41 | AC-57 | 1 / 1 | T08 | — |
| REQ-42 | AC-58 | 1 / 1 | T04 | — |
| REQ-43 | AC-59 | 1 / 1 | T07 T12 | — |
| REQ-44 | AC-60 | 1 / 1 | T07 T12 | — |
| REQ-45 | AC-61 | 1 / 1 | T01 | — |
| REQ-46 | AC-62 | 1 / 1 | T05 | — |
| REQ-47 | AC-63 | 1 / 1 | T01 T03 T04 | — |
| REQ-48 | AC-64 | 1 / 1 | T02 | — |
| REQ-49 | AC-65 | 1 / 1 | T04 T10 | — |
| REQ-50 | AC-66 | 1 / 1 | T01 | — |
| REQ-51 | AC-67 | 1 / 1 | T01 T05 | — |
| REQ-52 | AC-68 | 1 / 1 | T08 | — |
| REQ-53 | AC-69 | 1 / 1 | T08 | — |
| REQ-54 | AC-70 | 1 / 1 | T01 T03 T04 T06 | — |
| REQ-55 | AC-71 | 1 / 1 | T03 T07 | — |
| REQ-56 | AC-72 | 1 / 1 | T01 T02 T03 T04 T05 T06 T07 | — |
| REQ-57 | AC-73 | 1 / 1 | T01 | — |
| REQ-58 | AC-74 | 1 / 1 | T04 T05 | — |
| REQ-59 | AC-75 | 1 / 1 | T04 T05 | — |
| REQ-60 | AC-76 | 1 / 1 | T08 | — |
| REQ-61 | AC-77 … 80 | 4 / 4 | T01 T02 T03 T04 T10 T11 | — |
| REQ-62 | AC-81 | 1 / 1 | T02 T05 | — |
| REQ-63 | AC-82 | 1 / 1 | T01 T07 | — |
| REQ-64 | AC-83 | 1 / 1 | T01 T05 | — |
| REQ-65 | AC-84 | 1 / 1 | T01 T05 | — |
| REQ-66 | AC-85 | 1 / 1 | T02 T07 | — |
| REQ-67 | AC-86 | 1 / 1 | T01 | — |
| REQ-68 | AC-87 | 1 / 1 | T03 T07 | — |
| REQ-69 | AC-88 | 1 / 1 | T02 T05 | — |
| REQ-70 | AC-89 | 1 / 1 | T03 T05 | — |
| REQ-71 | AC-90 | 1 / 1 | T02 T05 | — |
| REQ-72 | AC-91 | 1 / 1 | T06 | — |
| REQ-73 | AC-92 | 1 / 1 | T01 T03 T05 | — |
| REQ-74 | AC-93 | 1 / 1 | T03 T05 | — |
| REQ-75 | AC-94 | 1 / 1 | T04 T05 | — |
| REQ-76 | AC-95 | 1 / 1 | T01 T02 T03 T05 T06 T07 | — |
| REQ-77 | AC-96 | 1 / 1 | T04 T05 T07 | — |
| REQ-78 | AC-97 | 1 / 1 | T04 T07 | — |
| REQ-79 | AC-98 | 1 / 1 | T04 T07 | — |
| REQ-80 | AC-99 | 1 / 1 | T05 T07 | — |
| REQ-81 | AC-100 | 1 / 1 | T05 T07 | — |
| REQ-82 | AC-101 | 1 / 1 | T01 T03 | — |
| REQ-83 | AC-102 | 1 / 1 | T02 | — |
| REQ-84 | AC-103 | 1 / 1 | T04 | — |
| REQ-85 | AC-104 | 1 / 1 | T01 T05 | — |
| REQ-86 | AC-105 | 1 / 1 | T01 T04 | — |
| REQ-87 | AC-106 | 1 / 1 | T02 T04 | — |
| REQ-88 | AC-107 | 1 / 1 | T03 T04 | — |
| REQ-89 | AC-108 | 1 / 1 | T06 T07 | — |
| REQ-90 | AC-109 | 1 / 1 | T04 | — |
| REQ-91 | AC-110 | 1 / 1 | T03 | — |
| REQ-92 | AC-111 | 1 / 1 | T02 | — |
| REQ-93 | AC-112 | 1 / 1 | T02 | — |
| REQ-94 | AC-113 | 1 / 1 | T02 | — |
| REQ-95 | AC-114 | 1 / 1 | T01 | — |
| REQ-96 | AC-115 116 | 2 / 2 | T01 | — |
| REQ-97 | AC-117 118 | 2 / 2 | T04 | — |
| REQ-98 | AC-119 120 | 2 / 2 | T05 | — |
| REQ-99 | AC-121 | 1 / 1 | T03 | — |
| REQ-100 | AC-122 123 | 2 / 2 | T06 | — |
| REQ-101 | AC-124 125 | 2 / 2 | T07 T08 | — |
| REQ-102 | AC-126 | 1 / 1 | T02 T08 | — |
| REQ-103 | AC-127 | 1 / 1 | T03 | — |
| REQ-104 | AC-128 | 1 / 1 | T04 | — |
| REQ-105 | AC-129 | 1 / 1 | T05 | — |
| REQ-106 | AC-130 | 1 / 1 | T06 | — |
| REQ-107 | AC-131 | 1 / 1 | T07 | — |
| REQ-108 | AC-132 | 1 / 1 | T02 | — |
| REQ-109 | AC-133 | 1 / 1 | T02 | — |
| REQ-110 | AC-134 | 1 / 1 | T03 T06 | — |
| REQ-111 | AC-135 | 1 / 1 | T03 | — |
| REQ-112 | AC-136 | 1 / 1 | T04 | — |
| REQ-113 | AC-137 | 1 / 1 | T04 | — |
| REQ-114 | AC-138 | 1 / 1 | T05 | — |
| REQ-115 | AC-139 141 | 2 / 2 | T01 | — |
| REQ-116 | AC-140 | 1 / 1 | T01 | — |
| REQ-117 | AC-142 | 1 / 1 | T01 | — |
| REQ-118 | AC-143 | 1 / 1 | T01 | — |
| REQ-119 | AC-144 | 1 / 1 | T01 | — |
| REQ-120 | AC-145 | 1 / 1 | T01 | — |
| REQ-121 | AC-146 | 1 / 1 | T01 | — |
| REQ-122 | AC-147 | 1 / 1 | T01 | — |
| REQ-123 | AC-148 | 1 / 1 | T01 | — |
| REQ-124 | AC-149 | 1 / 1 | T01 | — |
| REQ-125 | AC-150 | 1 / 1 | T02 | — |
| REQ-126 | AC-151 | 1 / 1 | T03 | — |
| REQ-127 | AC-152 | 1 / 1 | T07 | — |
| REQ-128 | AC-153 | 1 / 1 | T08 | — |
| REQ-129 | AC-154 | 1 / 1 | T09 | — |
| REQ-130 | AC-155 | 1 / 1 | T08 | — |
| REQ-131 | AC-156 | 1 / 1 | T12 | — |
| REQ-132 | AC-157 | 1 / 1 | T10 | — |
| REQ-133 | AC-158 | 1 / 1 | T10 | — |
| REQ-134 | AC-159 | 1 / 1 | T11 | — |
| REQ-135 | AC-160 | 1 / 1 | T11 | — |
| REQ-136 | AC-161 | 1 / 1 | T11 | — |
| REQ-137 | AC-162 | 1 / 1 | T12 | — |
| REQ-138 | AC-163 | 1 / 1 | T12 | — |
| REQ-139 | AC-164 | 1 / 1 | T12 | — |
| REQ-140 | AC-165 | 1 / 1 | T01 | — |
| REQ-141 | AC-166 | 1 / 1 | T02 | — |
| REQ-142 | AC-167 | 1 / 1 | T02 | — |
| REQ-143 | AC-168 | 1 / 1 | T02 | — |
| REQ-144 | AC-169 | 1 / 1 | T04 | — |
| REQ-145 | AC-170 | 1 / 1 | T01 T06 | — |
| REQ-146 | AC-171 | 1 / 1 | T03 T06 | — |
| REQ-147 | AC-172 | 1 / 1 | T01 | — |
| REQ-148 | AC-173 | 1 / 1 | T04 | — |
| REQ-149 | AC-174 | 1 / 1 | T05 | — |
| REQ-150 | AC-175 | 1 / 1 | T03 T06 | — |
| REQ-151 | AC-176 | 1 / 1 | T05 | — |
| REQ-152 | AC-177 | 1 / 1 | T05 | — |
| REQ-153 | AC-179 | 1 / 1 | T03 T04 T06 | — |
| REQ-154 | AC-180 | 1 / 1 | T02 T06 | — |
| REQ-155 | AC-181 | 1 / 1 | T05 T06 | — |
| REQ-156 | AC-182 | 1 / 1 | T01 T06 | — |
| REQ-157 | AC-183 | 1 / 1 | T01 T06 | — |
| REQ-158 | AC-184 | 1 / 1 | T03 | — |
| REQ-159 | AC-185 | 1 / 1 | T01 | — |
| REQ-160 | AC-186 | 1 / 1 | T07 | — |
| REQ-161 | AC-187 | 1 / 1 | T07 | — |
| REQ-162 | AC-188 | 1 / 1 | T03 | — |
| REQ-163 | AC-189 | 1 / 1 | T04 | — |
| REQ-164 | AC-190 | 1 / 1 | T05 | — |
| REQ-165 | AC-191 | 1 / 1 | T06 | — |
| REQ-166 | AC-192 | 1 / 1 | T05 | — |
| REQ-167 | AC-193 | 1 / 1 | T01 T02 | — |
| REQ-168 | AC-194 | 1 / 1 | T02 | — |
| REQ-169 | AC-195 | 1 / 1 | T01 T02 T03 | — |
| REQ-170 | AC-196 | 1 / 1 | T01 | — |
| REQ-171 | AC-197 | 1 / 1 | T02 T03 | — |
| REQ-172 | AC-198 | 1 / 1 | T02 T03 | — |
| REQ-173 | AC-199 | 1 / 1 | T01 T04 | — |
| REQ-174 | AC-200 | 1 / 1 | T01 T02 T04 T05 | — |
| REQ-175 | AC-201 | 1 / 1 | T01 T02 T04 | — |
| REQ-176 | AC-202 | 1 / 1 | T01 T06 | — |
| REQ-177 | AC-203 | 1 / 1 | T03 T04 | — |
| REQ-178 | AC-204 | 1 / 1 | T02 T03 T04 | — |
| REQ-179 | AC-205 | 1 / 1 | T01 T04 T05 | — |
| REQ-180 | AC-206 | 1 / 1 | T01 T02 T04 T05 | — |
| REQ-181 | AC-207 | 1 / 1 | T02 T03 T04 | — |
| REQ-182 | AC-208 | 1 / 1 | T01 T03 | — |
| REQ-183 | AC-209 | 0 / 1 | — | AC-209 |
| REQ-184 | AC-210 | 1 / 1 | T01 T02 T03 T04 | — |
| REQ-185 | AC-211 | 1 / 1 | T06 T09 T10 T11 T12 T13 | — |
| REQ-186 | AC-212 | 1 / 1 | T02 | — |
| REQ-187 | AC-213 | 0 / 1 | — | AC-213 |
| REQ-188 | AC-214 | 1 / 1 | T07 T14 | — |
| REQ-189 | AC-215 | 0 / 1 | — | AC-215 |
| REQ-190 | AC-216 | 1 / 1 | T01 T03 | — |
| REQ-191 | AC-217 | 0 / 1 | — | AC-217 |
| REQ-192 | AC-218 | 1 / 1 | T02 T04 T05 T06 | — |
| REQ-193 | AC-219 | 1 / 1 | T01 T05 T08 | — |
| REQ-194 | AC-220 | 0 / 1 | — | AC-220 |
| REQ-195 | AC-221 | 1 / 1 | T01 T02 T04 | — |
| REQ-196 | AC-222 | 1 / 1 | T02 T18 | — |
| REQ-197 | AC-223 | 1 / 1 | T01 T02 T03 T04 | — |
| REQ-198 | AC-224 | 1 / 1 | T04 T19 | — |
| REQ-199 | AC-225 | 0 / 1 | — | AC-225 |
| REQ-200 | AC-226 | 0 / 1 | — | AC-226 |
| REQ-201 | AC-227 | 1 / 1 | T01 | — |
| REQ-202 | AC-228 | 1 / 1 | T03 | — |
| REQ-203 | AC-229 | 1 / 1 | T01 T04 | — |
| REQ-204 | AC-230 | 1 / 1 | T01 T02 T05 T06 | — |
| REQ-205 | AC-231 | 1 / 1 | T03 | — |
| REQ-206 | AC-232 | 0 / 1 | — | AC-232 |
| REQ-207 | AC-233 | 1 / 1 | T01 T03 | — |
| REQ-208 | AC-234 | 1 / 1 | T02 | — |
| REQ-209 | AC-235 | 1 / 1 | T03 | — |
| REQ-210 | AC-236 | 1 / 1 | T01 | — |
| REQ-211 | AC-237 | 1 / 1 | T02 | — |
| REQ-212 | AC-238 | 1 / 1 | T01 | — |
| REQ-213 | AC-239 | 0 / 1 | — | AC-239 |
| REQ-214 | AC-240 | 0 / 1 | — | AC-240 |

合计：240 条验收，229 条已由任务认领，11 条待出图。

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
