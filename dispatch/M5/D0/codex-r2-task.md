# 任务：PRD-0001 rev22 架构契合判定（REQ-01…REQ-54，只读）

**只读：不改任何文件、不写账本、不 git。**

第一步：读 `AGENTS.md` 的「架构纪律（M1 + R1–R22）」一节，记住 R1–R22 的编号与含义。
第二步：逐条判定下面列出的 REQ（statement 已逐字给出；如需上下文可读 `prd/PRD-0001.md`）。

对每条 REQ 输出：

- `rules`：至少一个规则编号（`R1`…`R22` 的字符串），选真正约束该条需求的规则；
- `conclusion`：`fit` 或 `rejected`；
- `reason`：一句话，说明这些规则为什么适用（或为什么冲突）。
- 若 `conclusion` 是 `rejected`，必须再给 `changed: true` **或** `debt: {"owner": "...", "due": "..."}`；否则不要写 rejected。

只判定下列 REQ，不多不少：

- REQ-01｜真值只有 ledger/ 下的 append-only JSONL（带 prev_hash 链），同一时刻只有一个物理写者。status、current_task、progress、评审待办全部由 fold(events) 派生，不落盘；快照是可删缓存，与链不一致即丢弃重建。不引入持久数据库参与任何判据。
- REQ-02｜账本事件封套固定 11 字段，type 取自事件闭集（规模由代码的单一常量决定）；payload 内零时间戳（唯一例外是 prd.registered.payload.confirmed_at，它是签名事实）。hash 覆盖 v…prev_hash，不含自身；首条 prev_hash 为 64 个 0。
- REQ-03｜谁能发起哪类事件，由一份能力表在一处判定：事件类型 → 允许角色闭集，未登记的类型一律不得发起，不默认放行给任何人；表必须覆盖事件闭集里的每个类型。被拒的发起动作本身也留痕：写一条 capability.denied，actor 记发起角色，payload 带事件类型、角色与原因，任何人不得删改。正文不枚举角色与事件的对应关系。
- REQ-04｜切段用高水位，不用硬墙：段内用量达到上限的 90%（8 MiB 或 20000 条任一）时，下一次写入前必须先切段；写前未到 90%、写后超过 100% 也照常写完，不截断不回滚。触发点在追加路径，rotate --force 只是把同一动作手动化。段号与归档顺序由 seq 决定，不看时间；链跨段连续，运行期追加只读最新段；冷启动时 HEAD / snapshot 缺失按缓存重建，只有 HEAD 与链不符才追加 system.recovered。
- REQ-05｜同一 commit 加达标环境即可在任意机器继续，机器之间不传状态文件。内容哈希的输入不得出现绝对路径、盘符、主机名、用户名、时间戳或换行风格；路径一律仓库相对 POSIX；命令一律 {python} -m ...；解释器只在启动器一处解析。
- REQ-06｜施工串联不并行：worker 派工 → completed → review 派工 → accepted；有 findings 则 repairing → completed → 再评审。依赖门槛是 accepted。worker 只认 current，不自己挑任务。六个非终态各有至少一条合法出口；accepted 与 skipped 两个终态的合法性由进入条件保证，不由出口保证。skipped 分 superseded 与 deferred 两种，见 REQ-40。
- REQ-07｜失败分四档：重试换道、用声明默认值推进、降级加通知、阻塞。档 1–3 永不停，只有档 4 停。blocked 不是失败，是「向你提一个必须人答的问题」，且只允许 8 个码，码外即校验拒绝。
- REQ-08｜重试与预算全部在 fold 里算，不新增可写字段：attempts 数本轮 dispatch.ended，next_retry_at 由退避表与最后一次 ended 的时间推。tick 至少每 2 s 跑一轮；退避与超时不得引入第二套重试机制；一个 tick 最多推进一个动作。
- REQ-09｜dispatch 是「一次 agent 启动」：requested 记录 kind、target、runner（通道/供应商/模型）、timeout_s 与提示词的 path+sha256；ended 记录 outcome、退出码、错误分类与截断摘录。耗时由两条事件的 at 派生，不落盘。一次重派就是一条新 dispatch。
- REQ-10｜note 用于 worker 报告矛盾、歧义、风险与改进，不是阻塞也不是申请。affects_current 为真时唤醒督导（目标 ≤5 s 接手），worker 不因此停轮；为假时不进本轮处理也不排队。督导按 mtime/size 轮询 inbox，零 token。
- REQ-11｜督导由常驻当班 agent 会话加 Python 确定性循环构成。判断归 agent（判 findings 真假、插 repair、叫停、选通道、图纸代签、升级）；落账归代码，agent 只能申请动作。tick 调度、账本读写、校验、状态派生、能力清单判定不交给 agent。判断抽成可替换的 judge 接口，离线可用假实现。会话交接发 supervisor.handover（from / to / reason），循环不停；判断落账分三层：事件只写摘要，快照记当时的账本段位与序号、图纸 id 与 revision、任务 id 与状态，证据留在外部只记 path 与 sha256。
- REQ-12｜评审是同一 worker 同一次派发内 biz → break → arch 三遍串行，每遍恰好一次 pass.start/end，顺序固定。三遍依据不同真相源：biz 看 req/ac 与 e2e 实际输出，break 看完整 diff 与相邻模块，arch 看本项目已确认的架构纪律。
- REQ-13｜架构纪律由每个项目自己确认，工具不替项目决定。开工前 skill 要求 agent 向用户确认清单；用户不懂时以内置 22 条加 M1 元规矩作推荐基线。清单缺失或未确认则不开 pass 3，报 BLOCK_CONFIRM_REQUIRED。机器只校验 finding 引用的 rule 编号存在于已确认清单。
- REQ-14｜评审真值是 reviews/<id>/review.jsonl，append-only，一行一条，seq 从 1 连续。人类可读的 review.md 由校验器派生，删了可再生，评审者不手写 md。
- REQ-15｜findings 按 p0–p3 分级，口径原文写进评审提示词：p0/p1 阻塞 accepted，p2 记收口债务，p3 是「改了更好但不改也对」。不确定时按跨门槛原则判高：p0/p1 取 p0，p1/p2 取 p1，p2/p3 取 p2。
- REQ-16｜越界改动按可计算口径判定：changed 减去 declared（本任务 authority 模块与有 wiring 关系的模块的 path_prefix）得到 undeclared。undeclared 非空时 pass 2 必须至少一条 finding 覆盖它，否则校验器报 E_REVIEW_BLAST_UNREPORTED。
- REQ-17｜评审校验器 {python} -m codist.review check 逐行校验 review.jsonl，输出确定性 json（按 fid 排序、无时间戳、LF、无 BOM），失败不写产物。码表 17 个全部 block，每个码带可执行 fix；finding code 闭集 12 个，闭集外一律拒绝。
- REQ-18｜p3 记录但不阻塞 accepted，归档可检索，可用 polish.requested 派工处理。p2 是收口债务清单，只能被修或被 operator.override 显式豁免，没有自动降级成 p3 的路径。
- REQ-19｜三通道是回退链不是投票：按通道优先级与组内优先级串行尝试，总预算优先于组合数（评审 ≤6 次或 15 分钟，worker ≤3 次或 90 分钟）。findings 争议走机械筛 → 督导 agent 判（建议通道不同于 findings 来源）→ 争议方仍反驳则 BLOCK_VERDICT_CONFLICT 问人；督导可发回证据要求自查，那是一次重派。
- REQ-20｜PRD 注册后由 agent 出具建议里程碑划分，与用户沟通并拿到确认后才由校验器写 docs/plan.milestones.json（它是产物，手改无效）；确认落账为一条事件，文件存在不算证据。里程碑 id 为 M 加数字（M1、M2……，按数字排序），图纸的 milestone 只存这个 id。里程碑是图纸的输入：划分未确认不出图，图纸的 milestone 必须是已确认划分里的一个。PRD 只管要什么，排期归里程碑，改划分不重签 PRD。
- REQ-21｜图纸说「怎么接」，PRD 说「要什么」。图纸不复制需求正文，只用 traces.req_refs / ac_refs 引用；任务有依赖边、steps、deliverables 与断言；任务只能引用本图 scope 内的需求，越界即 E_TRACE_OUT_OF_SCOPE。
- REQ-22｜图级字段含 architecture（层与模块、依赖方向）、confirmation（operator 或 supervisor 代签）、scope（本图覆盖的 REQ 列表）与 milestone（已确认划分里的 id，只存 M1 / M2 形式的字符串）。覆盖只在 scope 内判定，整份 PRD 与按里程碑切图由此兼容。
- REQ-23｜每个任务必须写清交付什么：deliverables 列产物，expected 是机器断言（command/file/manual），must_not 列禁止事项，且 machine 断言必须绑定本任务 run 并进入 done_when.evidence。写不出交付物的任务不算设计完。
- REQ-24｜图纸校验器 {python} -m codist.drawing check 支持 --stage list（确认前只读自检）与正式校验；结构错短路，其余一次给全；确认前不写产物，失败不写产物。
- REQ-25｜图纸校验器码表是一个闭集，规模由代码里的单一闭集常量决定，PRD 不写字面量；每个码都 block、带可执行 fix，覆盖结构、标识、图、追溯、架构、接线、步骤、其他、确认与一致性九组；新增码随需求一起进闭集，并同时给出 fix 与一条收据。
- REQ-26｜注册产物 drawings/<id>.rev<n>.json 由校验器独占写，只追加；它是从 md 与账本可重建的派生物，不是第二真值。
- REQ-27｜规模上限取 400 行文件、15 个模块、60 条任务（实测 p75–p90），走高水位：文件到 360 行或任务到 54 条时不得再往里加，新东西另起文件或另开图；一次写入把文件带过 400 行不硬截断，但下一次改动前必须先处理。越线必须在该图里写明例外（owner、到期日、capability_ref、为什么不能拆），没有例外的越线一律拒绝；存量已超限的文件视为已越线，不得再增。图纸由 supervisor 代确认时必须带 capability_ref 且授权范围覆盖该图；代签只代表一致与完整，不授权改需求。集成任务 0 或 1 个。
- REQ-28｜需求讨论的每一节都必须有显式判定（进 PRD / 并入 / 不做 / 未决），锚点由脚本机械切出，agent 不能自造。PRD 的每条需求回指源锚点，两侧互相指认；账本没走通则拒绝注册 PRD（E_SRC_COVERAGE_OPEN）。未决集合与账本严格相等。
- REQ-29｜督导、worker、reviewer 的约束性提示词是交付物：整块复制追加到用户项目规则文件的尾部，目标文件按项目实际在用的 agent 检测（AGENTS.md / CLAUDE.md / .cursorrules / copilot 四种），判断不了就问人而不默认；已有旧块时按标记精确替换，不留两份。规则块带版本与 digest，是否过期只在 doctor 一处判定（OK / STALE / DRIFT / MISSING）。未注入或未确认阻塞开工（BLOCK_CONFIRM_REQUIRED）；操作员可显式授权强行开工，但授权必须落账，并一直显示到补齐为止。
- REQ-30｜交付形态是一个工具、五片 skill、一份注入规则。工具是 {python} -m codist.*，agent 只调不读；五片 skill 按时刻切（记需求 / 出 PRD / 出图 / 评审 / 督导），每片 ≤200 行，另有一片路由 ≤50 行；规则块常驻用户项目。每片只讲此刻该做什么，不复制契约；一次只加载一片，加载两片以上视为阶段判断错误。汇报与规则注入不单独成片。
- REQ-31｜skill 与工具不许漂移：skill 里出现的每条 {python} -m codist.X（含子命令与 flag），工具都必须真实支持；由 doctor 自检，不一致报 SKILL_DRIFT 并阻塞开工。理由是这种漂移不会自己报错——skill 指挥 agent 调一个不存在的命令，agent 绕过去继续往下走，可能一整条流程从来没被执行过。
- REQ-32｜下一步由工具判，不由 agent 猜：codist.next 读账本，输出当前阶段、唯一建议动作、该加载哪片 skill、被什么挡住；不猜、不缓存、不取墙钟。agent 开工第一步就是跑它，它给出的阶段与 skill 的触发描述不一致时报 ROUTE_MISMATCH。进度报告是给人看的六档状态，不能替代这一步。
- REQ-33｜进度报告是生成物：{python} -m codist.plan --write 生成 docs/PROGRESS.md，纯 markdown 表格不含代码块；--check 校验是否过期。六档状态按需求到达的最远阶段判定，任务到需求的映射直接读 traces，不另建表。生成器不取墙钟，同一输入逐字节相同。
- REQ-34｜已受理的任务永久冻结：id、traces、断言、证据不可改，也不许从图里消失。图纸升 revision 时，上一版已派发或已受理的任务必须仍在，否则报 E_REVISION_DROPS_ACCEPTED。已派发未完成的任务可以被 skip，但要留痕（谁授权、为什么）；未派发的一切可动。
- REQ-35｜scope 可以增（新 REQ / AC 进本图）也可以减（未完工的范围挪去别的图或里程碑），前提是任何 revision 的 scope 覆盖本图所有已受理任务引用的条目。每次变更留一条范围记录（谁批、增删了什么、减掉的去了哪里），减掉的条目必须写进 removed_refs[]（ref、去向、批准人、at），缺任何一段即拒；已移出 scope 的条目不许再被旧任务认领。变更计入变更预算。新需求不许被门禁变成永久阻塞。
- REQ-36｜同一里程碑可以有多张图：新需求默认长一张新图，旧图不动。任务依赖可以跨图，写成 DRW-0002/T01；指向不存在的图或任务报 E_DEPEND_UNKNOWN_DRAWING。改现行图只在「这次变动不改变这张图在验收什么」时允许，并且计入预算。
- REQ-37｜PRD 升版不追溯历史图纸：图纸钉住它校验时依据的那一版，历史版本的哈希从 registry 与账本里取，不要求磁盘上的 PRD 是同一版；只有新 revision 的图纸必须钉最新已注册版本。PRD 升版后逐图判断新需求是否落在该图 scope 内：落在内则该图失效、需要升 revision；不落在则不受影响。这个判断用 scope 与变更 REQ / AC 求交，可机器做。
- REQ-38｜repair 任务有机器入口：图纸 md 由督导改，改动经 codist.drawing amend --reason repair --of <rev> 比对新旧版本差集，过了才写 rev n+1、更新 REGISTRY、发 drawing.validated{reason:repair}；旧 revision 一律保留。默认允许督导在自己的能力范围内直接插，不必每次问人；代签只代表一致与完整。差集触及 scope、milestone 或已派发任务即拒绝（E_SCOPE_FROZEN）并转操作员。
- REQ-39｜预算是一张表，不是散落的魔法数字：每张图任务数 ≤60、同一任务 repair 轮数 ≤K（默认 2）、已动工图的变更次数 ≤3。前两项从出图起生效，第三项从动工起计，且只有产出新 revision 的改动算一次。任何时刻操作员可以调高或调低，调整要签；降上限不回溯。到顶不自动放行，报 BLOCK_AMEND_BUDGET 并阻塞等人答：开新图还是改上限。
- REQ-40｜跳过有两种，只有一种能回来。superseded（被取代）永久不可复活，必须带 superseded_by 指向接手任务，依赖它的边自动改指；deferred（暂缓）可用 task.resumed 回到 pending，id 不变，不做断点续做。复活的顺序一律由 depends_on 决定，不插队；要插队就改依赖、走图变更。任何 revision 都不许存在指向 skipped 任务的依赖，违反报 E_DEPEND_SKIPPED。
- REQ-41｜PRD 带 glossary：每个专有名词给出定义、谁写、何时写、字段与空态语义。需求文本里出现的术语必须在表内，否则报 E_TERM_UNDEFINED。术语定义本身也要有 source_refs。
- REQ-42｜图纸的每个必填字段必须有至少一条 REQ 认领，否则报 E_FIELD_NO_REQUIREMENT。intent 取 red / green：red 的收据是失败且失败原因匹配，不是退出 0。prerequisite 只允许 prd_registered / task_accepted / milestone_confirmed 三种谓词，参数按对象 id 校验，谓词外一律拒绝。
- REQ-43｜图纸校验在字段之外再加一层关系检查：步骤用到的命令若匹配某入口的 invoke，该入口的 created_by 必须在本任务的依赖闭包里（E_STEP_USES_LATER_ENTRYPOINT）；每个入口只由一个任务创建（E_ENTRY_CREATED_TWICE）；每个模块至少被一条 wiring 触达（E_MODULE_UNREACHABLE）；authority 声明必须被接线覆盖。
- REQ-44｜图纸签署前必须有一次干跑：把图交给没有出图上下文的 worker，只读不实现，回报任务边界、判据映射与缺口。干跑记录落在 dispatch/<图纸>/dry-run.md，必须在 confirmation.at 之前存在；图纸机器块不承载这条记录，避免签名被一个非合同字段绑死。回报的缺口未处置时不得签署。
- REQ-45｜图纸可以有一个 kind: baseline 的任务：实现已经在仓库里，本任务只补齐断言与证据，交付物是断言与收据而不是新代码；它同样走 completed → reviewing → accepted，不是直接放行。must_not 必须写「不得改实现」，除非断言暴露出缺陷（那走 repair）。
- REQ-46｜里程碑条目除覆盖的 REQ 外必须写起点状态与目标状态，并可以 after 指向另一个里程碑；图纸校验读它，保证一张图不会在它的前置里程碑之前开工。
- REQ-47｜账本对外只有一个读取面：按 seq 升序返回全部段（current 与 archive 拼接）的事件，段边界对调用方不可见；消费者不得自己打开段文件或归档目录。读取面不缓存、不校验哈希链，但必须检查段的连续性：seq 空洞、段重名或段缺失一律硬失败并报 E_SEGMENT_TAMPERED，不许跳过或吞掉。哈希链校验归校验面。
- REQ-48｜system.recovered 由工具自身（validator）在恢复路径写入，只有 validator 角色有该能力；写入前提是 HEAD 与链不符，幂等键是 (type, last_hash)，同一不一致状态只写一条。worker 与其他角色一律不得写该类事件，尝试写入必须被拒。
- REQ-49｜部署方式是可编辑安装：pip install -e . 之后 {python} -m codist.* 在任何目录都能跑，不要求设置 PYTHONPATH。prerequisite 谓词闭集增加 package_installed(<name>)，用 importlib.util.find_spec 判定。是否达标以“不设 PYTHONPATH 时命令能跑通”为准。
- REQ-50｜rotate --force 遇到空 current 是幂等空操作：退出 0、不产生新段、不改 HEAD。只有账本目录或 current.jsonl 缺失才退出 2 并报 E_LEDGER_MISSING。空输入上不许制造空段，否则重复执行会切出无穷多个空段。
- REQ-51｜任务的 declarations 增加 import_only：仓库相对路径数组，语义是本任务只改这些文件的 import 行。越界判定把这类改动算作已声明；实现侧必须能证明 diff 只有 import 行变化，超出一行即视为新能力，须回到 authority_of 声明。测试文件的属主是它测的那个模块的属主：tests/test_<模块>.py 与 tests/test_<模块>_*.py 都随该模块的 authority 一起算已声明，不必为测试文件单开一条 authority_of。
- REQ-52｜PRD 里以闭集形式出现的名字必须存在：事件类型、prerequisite 谓词、错误码都要在代码的对应闭集常量里；闭集规模以代码常量为唯一事实，PRD 不重复声明数字。违反只报 warning（E_REQ_REF_UNKNOWN），不拒绝注册，但必须处置。
- REQ-53｜每条 AC 的验收命令必须能解析：`-m codist.<模块>` 指向已存在的模块，`-m unittest tests.<模块>` 指向已存在的测试文件。解析不到只报 warning（E_AC_UNREACHABLE），不拒绝注册——需求先于实现是常态，但评审必须处置这条 warning。
- REQ-54｜账本读取面遇到结构损坏（seq 空洞、段重名、段缺失）时抛出带码的拒绝；读账本的每条命令（prd、drawing、milestones、plan）必须把它转成自己的退出 2 与首行 {code}: {detail}，不许漏成 3「内部错误」或 traceback，也不许在读取路径重建。空账本夹具一律删整个 ledger/：只删一段按篡改处理。缓存缺失仍按 REQ-04 重建，两条不冲突。

## 输出

只输出一个 JSON 对象，不要围栏、不要解释：

```json
{"verdicts": [{"req_id": "REQ-01", "rules": ["R3", "R4"], "conclusion": "fit", "reason": "…"}]}
```
