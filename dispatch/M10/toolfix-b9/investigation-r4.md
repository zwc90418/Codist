# toolfix-b9 第四轮独立调查

## §1　入口普查表

**当前工作树仍允许写出未经本次候选收据核验的新注册事件。** 对正常 CLI，最直接的漏放在计划确认与图纸裁决；对内部写 API，ARCH 的空路径和 PRD、图纸的低层提交函数都没有建立必要前提。另有相反方向的故障：图纸 repair apply 会拒绝真正受评的新版。

证据口径：本轮用 AST 遍历 `src/codist`，按 `append` 的事件类型字面量得到 **5 个业务写点**，再反查 CLI、委托调用、动态事件名的账本接口与恢复分支。以下未带目录的生产文件均相对于 `src/codist/`。关于现状的判断来自当前源码、纯内存检查；没有调用真实注册命令、写临时账本或执行变异。§5 的用例设计与已有断言分别注明。操作员已对照 HEAD 的 B18 红不计入本轮。

|入口|取时点|判门|append 或恢复位置|结论与旁路|
|---|---|---|---|---|
|ARCH CLI `arch register`|锁前读原文，锁内取时，arch_register.py:389、arch_register.py:402|arch_register.py:407、arch_register.py:278|arch_register.py:465|arch.py:162 传真实路径；正常路径下 r1 的“有 at 即放行”已消失。CLI 路由正确不能证明其共用提交入口正确。|
|ARCH CLI `--no-placeholder` / Python `require_review_record=False`|同一锁内 moment|arch.py:129、arch.py:163 → arch_register.py:77 → review_record_gate.py:318|成功仍到 arch_register.py:465|有效路径下，切点前返回带理由的 warning，切点起拒绝此开关；path 缺失时连这个分支也不会执行。|
|督导 ARCH 代签|supervisor.py:143 初选，arch_register.py:402 锁内定时|supervisor.py:146、supervisor.py:151 读锁内草稿；supervisor_queue.py:147 按锁内事件重新选择并比较原 grant；arch_register.py:405、arch_register.py:407 签字与核原稿|arch_register.py:449、arch_register.py:465|r1 的 review_at 缺失误拒已修；签字取注册时点并保留受评草稿。和图纸代签不同。|
|ARCH 内部 `_commit_registration`|arch_register.py:398、arch_register.py:402，不再收 at|arch_register.py:72 把语义与收据两门同时置于可选 path 之下；arch_register.py:410 只看已返回的 findings|arch_register.py:449 先写快照，arch_register.py:465 后写事件|形参类型提示没有运行时约束。路径缺失时两门均不运行；若结构、版本、棘轮等独立检查通过，仍能写入。这是内部写面缺陷，当前两位生产调用者都传路径。|
|ARCH 只读 `load_text` 被写入口复用|arch_register.py:45 的 review_at 默认 None|supervisor_bundle.py:221 合法使用无路径解析，再在 supervisor_bundle.py:222 自行做语义检查；arch_register.py:242 的 check_report 可检查未签稿|只读入口自身无 append；写入口经 arch_register.py:407 复用后可到 :465|不能把“成功解析/返回空 findings”作为“已核注册条件”的证明。保留只读消费者的语义。|
|ARCH rollback|新 revision 走 arch_register.py:402|通常的注册门之后，arch_register.py:446 再查回退记录；arch_impact.py:584 可在 /rollback_of 拒绝|arch_register.py:463 将回退关系写进同一 :465 事件|回退到旧内容仍是新注册；旧版的收据或注册 at 不能代替新版。没有另一种 rollback 写账事件。|
|PRD CLI `prd register` / `register_file`|prd.py:668 接受兼容参数，prd.py:756 不传；prd.py:434 锁内取时、读原文|prd.py:474 区分精确重放；新版先过覆盖和单调基线，再在 prd.py:490 把同次读取的字节和 moment 交门；prd.py:406 独立于 arch@3 判文档策略|prd.py:498 → prd.py:329|正常注册已封住回填 --now；prd_registry.py:27 以 bytes 读取再解码，避免 Windows 文本读破坏字节。PRD 的操作员确认与此写入口不同，重签写的是 prd.resigned（prd.py:561）。|
|PRD 内部 `_commit_registration`|prd.py:359 接收 at|prd.py:361 直接调 _ensure_event，没有 raw、路径或门结果|prd.py:329；prd.py:364 随后写派生物|现有上游做过的检查无法由提交函数证实。|
|PRD 内部 `_ensure_event`|prd.py:318 接收 locked 与可选 at|prd.py:321 只按 id/rev/hash 查已有事件|prd.py:329；无 at 时 ledger_store.py:268 取墙钟|既能返回已存在事件，也能独立产生新事件；“ensure”不能作为恢复专用能力。|
|图纸 CLI `drawing register --stage full`|drawing.py:356、drawing.py:358 在写锁内覆盖 --now；候选早在 drawing.py:322 读取|drawing.py:372 → drawing_checks.py:169 → drawing_arch_pin.py:496、drawing_arch_pin.py:500；drawing.py:404 再验注册条件|drawing.py:413 → drawing.py:483，:415 归档初读字节|r1 的双时钟已关闭。普通路径仍从 drawing_arch_pin.py:580 的固定正本独立取收据对象；实际输入若在另一位置，即使机器块相同，Markdown 正文可不同。drawing.py:407 仅在 waiver/裁决时检查输入漂移。|
|Python `drawing.check_file` 的 full 默认分支|drawing.py:317 默认 register=True，:358 取锁内时点|与上一行相同；CLI check 在 drawing.py:1628 显式传 False、:400 返回；list 在 :326 先返回|默认 full 可到 drawing.py:483|函数名不代表只读。历史调用如 dispatch/A1-DRW-0004/tools/ac92_probe.py:121 没传 register。迁移必须覆盖这个现有写入口。|
|图纸注册通用裁决|drawing.py:402、drawing.py:405 都传 check_at=now|review_checks.py:990 产生缺文档执行收据的 STALE；drawing_arch_pin.py:555 把它加入普通 findings；gate_adjudication.py:240、gate_adjudication.py:256 可把匹配项改成 adjudicated|drawing.py:406 只挡 block，随后 :413 → :483|实际缺项的 code/path/message 经纯内存 unadjudicable_category 检查返回 None。若有同哈希同码、有效且唯一的授权及 reviewer 的 gate_wrong 裁决，:251 的默认 require_registered=False 允许处理新图。此处放行不等于存在收据。证据豁免另有闭集 evidence_waiver.py:18、:101，不能把两种机制混作同一漏洞。|
|图纸普通 `amend --reason repair`|drawing.py:810 读候选，:815 取锁，:816 定时|drawing.py:766 查差异，:783 完整校验，:822 阻断|drawing.py:825 → drawing.py:860|历史 --now 不再支配门；仍有固定收据路径问题，Python 调用者的 today 还能进入 :820。|
|图纸普通 `amend --reason scope`|drawing.py:816|drawing.py:773 查受理冻结、:774 查范围变化，:783 做 full|drawing.py:825 → drawing.py:860|共用 repair 的候选/日期缺口。scope 记录不可因提取事务而丢失。|
|图纸普通 `amend --reason align`|drawing.py:816|drawing.py:690 枚举含 align，:774 与 :783 判门|drawing.py:824 决定记 scope 或不记 reason，再到 :860|与另外两种理由共用全部提交风险，但事件 reason 映射不同。|
|图纸 `amend --apply --reason repair`|drawing_rituals.py:167 锁前初检；:172 锁内定时，:181 沿用|:94 核 repair grant，:173 重做 prepare，:176 比较前后候选；drawing.py:803 的 validate 只接 block/events/at，丢失 path/raw|drawing_rituals.py:182 → drawing.py:807 → drawing.py:860；再归档、替换和激活|drawing_rituals.py:78、:114 要求首次 apply 的候选与旧正本分离；drawing_arch_pin.py:580 却读正本，:634 对新版必然版本不符（已走到 @2 字节检查时）。锁前预检也调用同一错误的门，可能尚未拿锁就误拒。|
|督导图纸代签|supervisor.py:143 按 tick 选 grant；supervisor_queue.py:187 按 tick 签；drawing.py:358 才取注册时点|supervisor.py:161 → supervisor_queue.py:188 调默认注册；drawing_schema.py:743 查非空引用，:747 查机器块 hash|drawing.py:483，drawing.py:415 归档的是临时签稿|锁前授权可在写前失效；:163 的 facts 刷新发生在注册之后。签稿、被评工作稿与归档必须有可验证的派生关系。默认文本写还会二次翻译 CRLF。|
|图纸内部 `_commit`|drawing.py:467 自带 at 参数|drawing.py:478 由 block 造 payload，:482 信任传入 events 查重|drawing.py:483|没有收据、授权或候选字节输入。只要当前调用者遵约就能写，不是独立提交门。|
|图纸内部 `_amend_commit`|drawing.py:840 收 at，:853 已有事件沿用原 at|drawing.py:852 查匹配；:857、:858 已开始暂存派生物|drawing.py:860|与 _commit 相同，调用方可选事件视图；暂存、append、replace 的现有恢复顺序须保留。|
|里程碑 CLI `milestones confirm`|milestones.py:726 接 --now；:754 锁前捕获 raw；:788 取锁，未固定 moment|:793、:797 查结构和 pin；:802 与 :807 向 hold 门和收据门传 args.now 或 None；:590 将真实草案快照传共享门|milestones.py:837 无 at → ledger_store.py:268 另取墙钟；:846 才写计划|历史时点可以选中切点前的合法 legacy 占位，再于生效后产生确认；同一时差也影响 :423 的 hold 授权。单纯缺所有 legacy 证据仍会拒。不给 --now 也没有建立同一时点，严格绑定可能因 object_at 缺失而不可解。@1 由 :226 明确拒绝确认，不是 schema 旁路。|
|督导里程碑代签|supervisor.py:141 预测下一版本，:143 按 tick 初选|supervisor.py:158 调 confirm，仅传 tick 和 root，没有传所选 grant、预期 rev；milestones.py:790 读取锁内事件，:807 按锁内 next_rev 判收据|milestones.py:837、:840|同时继承双时钟和授权竞态；即使收据有效，也没有证明此 grant 授权锁内的 PLAN 版本。|
|通用 `Ledger.append`、内部或夹具直接造史|ledger_store.py:247 接收 at/locked；:267 接受调用方持锁声明，:268 缺省取时|:255 类型、:261 角色、:266 payload；:290 的 ARCH 特检是注册历史一致性|ledger_store.py:293–297 封套 hash、写段、fsync|同一接口可写四种事件，不要求持锁注册凭据。例见 tests/test_m10_adjudication.py:184（ARCH）、dispatch/DRW-0016/T05/make_fixtures.py:119、:136（PRD/ARCH）、dispatch/A1-DRW-0004/tools/ac92_probe.py:51、:429（图纸）。它们是同一低层入口的调用者；ledger.py:82–104 没有任意事件 append 子命令。|

**恢复、重建和不写事件的边界。** ARCH 同版同 hash 命中后核原快照、返回旧 seq/at（arch_register.py:438–445）；不过这一步在 :407 当前收据检查之后，因而老版跨切点重放仍有被误拒的可能。PRD 命中后可补派生物（prd.py:327、:364）；图纸命中后可重建 JSON/索引（drawing.py:483、:490、:852–874），`--apply` 还可补未完成的激活（drawing_rituals.py:179–192）。这些恢复必须以锁内已验证的同一事件为依据。ARCH rebuild（arch_register.py:477）、图纸 registry rebuild（drawing.py:1323）、ledger recover（_ledger_recover.py:46、:92）不新造这四类事实；督导恢复现场在 supervisor_adhoc.py:380 写 drawing.activated。里程碑是例外，milestones.py:663、:840 每次 confirm 取下一版，不能把重跑 confirm 当成旧版恢复。

**两轮外审的范围。** carbon-r1.md:7 的显式 at 漏放、:11 的图纸双时钟、:12 的 ARCH 代签漏 review_at，在当前生产路由已有对应修复。carbon-r2.md:7、:11–13、:17 指出的空路径、apply 错对象、锁前授权、日期与 CRLF 均能在上表及下文定位。r1 漏列测试文件属于交付清单问题；report-r2.md:55 已列入该文件，本调查不将它算为写入旁路。

## §2　根因

**系统允许用“已解析的块、一个时刻和一份合法 payload”追加注册，却没有要求追加者证明在该锁内时刻已经核过这份候选的收据及所需授权。**

以 ARCH 为例，arch_register.py:402 取同一个 moment，:407 把 at 传给 load_text，:470 把同一 at 交给账本；三者已经一致。可是 :72 的外层条件决定 :73 的语义检查和 :75 的收据检查是否存在。传入空路径时，:80 返回的是结构检查结果，:410 仍将它当作综合注册结论；:435 的棘轮检查与 :446 的回退检查均不补核收据。最终 :449 的快照和 :465 的事件都位于这个空缺之后。把 :402 的钟再换一次不会改变这条控制流。

图纸给出两个互补证据：即使确实调用了门，drawing_arch_pin.py:588 也可能把别的文件交给它；即使门正确报缺收据，drawing.py:402 和 gate_adjudication.py:256 仍可能消除阻断。存储端 ledger_store.py:281 建封套时没有本次受评原文、收据或授权决定。修复因而要约束的是“谁能追加什么事实”，并把候选身份一直传到最终判定。

## §3　最小根治形态

建议采用**一个持锁注册事务，加到账本最终写点的受限事件检查**。事务独占四类事件的新增权。只将四处 CLI 改为共用 helper 的备选方案，改动小，但 prd.py:329、drawing.py:860 和 ledger_store.py:245 的直接调用仍可独立写；单纯在 append 时再读正本也不成立，首次 apply 的正本仍是基版（drawing_rituals.py:114）。两端都需要改，收据规则本身仍只在 review_record_gate.py:195 和 review_inputs.py:107 判。

|边界|建议接口与不变量|
|---|---|
|调用面|公开操作形如 `register(root, candidate_path, operation, expected_revision, authority_ref=None)`。operation 是现有 register、repair/scope/align、apply、委托签署等明确意图。ARCH 的历史开关是受限的夹具意图。没有 at、events、locked、skip_gate、预计算 payload 或自由 sign/validate/commit 回调。只读 check/preview 另走原判定器；普通调用者不能提交它的返回值。|
|锁与候选|事务取得实际 writer lock 后取一次宿主 moment，读取 verified events，解析项目内受评路径与不可变 raw，派生 id/rev、原文 SHA-256/长度、机器块摘要、pins、scope。对 apply 保留锁前预检，但锁内重新读候选、验证与预检字节一致。检查预期 base/rev 和上游，按锁内可见事件核指定授权的 scope、有效期和撤销。只有生产时钟提供者可以取时；测试注入宿主时钟，不给 CLI 回填开口。|
|幂等分支|先查历史身份与该类既有幂等键，检查冲突和已有快照。真正的重放只返回旧事件或修复由它确定的投影，不获新增许可。基于已登记事件的恢复不依赖今天的 grant 或新策略。涉及新的激活等动作仍执行其自己的授权门。ARCH 的 :438 分支须提到新注册的收据门之前，仍保留 :426 拒绝改写及 :440 核原快照。|
|收据与签名|对新版按同一 moment 选策略，复用 gate；被评对象是实际草稿相对路径及捕获字节。保留 review_checks.py:1184 的独立磁盘复读并与捕获值核对。代签由事务内受控签署器从该草稿产生签后归档，只准变 confirmation 和机器块必要的序列化，验证块外字节相同；不可把随机临时签稿路径当作报告绑定路径。apply 的受评对象是真实 rev2 候选路径，正本仅用于核对 rev1 和后续替换。|
|裁决边界|把注册许可的收据/授权结果和可裁决的业务 findings 分开，在普通规则通过或有合法裁决后，必须取得独立的注册许可。每次锁内决定只做一次权威收据校验，门返回阻断就结束。锁前 apply 预检可只做快速结构/基版检查；不得把预检结论缓存成许可。无须扩大 gate_wrong 的全局禁码表，避免影响正常纪律裁决。|
|追加能力|事务内部创建一次性许可，绑定实际 ledger 实例和活动锁、已验证 head、事件类型/object、规范 payload 摘要、受评路径/原文 hash、签后 hash、授权 seq 与 moment。最终账本 writer 对四类型逐一验证许可身份、绑定字段与未消费状态，成功后消费，退出锁即失效。由 writer 自填 at。公开 Ledger.append 对这四类无许可的新写一律业务拒绝，包括 locked=True；所有能到 ledger_store.py:294 的生产路径共享这一检查。不能只用可自己实例化的 dataclass 或一个布尔值表示许可。约束覆盖受支持的进程内 API；直接改源码或段文件并非这种 API 能隔离的权限。|
|生效前标记|保留 `W_ARCH_PRE_EFFECTIVE_FIXTURE /review` 和“生效前夹具通道”；另为实际走兼容规则的新写记录 kind/id/rev、策略分支（未采用、legacy 占位、显式夹具）、cutover 依据或尚无生效事件、at、前序 head、候选 hash。以事务准备的不可变审计记录关联回事件，不能只依赖终端 warning。可先持锁持久化该记录，再以事件的既有身份、at、payload 摘要匹配确认为已提交；崩溃留下的未匹配记录不代表已注册，重试不伪造标记。拒绝和纯重放均不补造注册标记。无需改旧事件闭集或手回填历史。|
|恢复与夹具|gate 失败先于快照/派生物发布；成功路径保留各类已有落盘先后。ARCH 事件依赖已可验证的快照，故在通过门后准备快照，追加冲突时不覆盖已登记版本。图纸/PRD 的事件后投影按原事件恢复。测试若需构造历史，使用不可晋级为生产 writer 的内存事件流或在临时根装载固定历史段，再从正常入口测试新写；不可按目录名、环境变量或 validator 角色开后门。|

**模块与行数预算。** 下表当前行数已对工作树按物理行重数。净变化是实现估算，含移出旧编排；不能视为已通过规模门。优先搬职责，不压行。保持现有 REQ、AC、图纸、事件类型和已发布投影格式。

|模块|当前/上限|预计净变动 → 结果|落点|
|---|---:|---:|---|
|drawing.py|1651/1676|−28 → 1623|提取 :356 与 :815 两套写编排；:483、:860 改为消费事务结果，保留差集/投影/恢复。|
|arch_register.py|483/489|−9 → 474|:398 收窄为事务适配器；去掉从可选 path 推断是否执行写门的职责。|
|prd.py|804/816|−12 → 792|:312 与 :352 拆开“找旧事件、生成投影”和“新增注册”；复用 :478 的覆盖检查。|
|supervisor.py|400/400|−4 → 396|:145–161 三个阶段改传目标和 grant 引用，不内联签稿或拼 confirm CLI。|
|supervisor_queue.py|388/400|−6 → 382|:176 去除临时文本文件的编排，保留 :209 的 grant 选择及窄签字转换。|
|review_record_gate.py|395/400|+2 → 397|保持 :195 为内容门；沿用已有 path/snapshot，结果的事务绑定放新模块。|
|review_inputs.py|382/400|0 → 382|不复制切点、宿主绑定或前版收据选择；复用 :107、:133、:153。|

新建 `registration_transaction.py` 约 150–200 行，放锁内生命周期、候选/审计记录、受限事件分发；与 CLI 单向依赖，存储层只认识受保护类型和活动许可，不导入四个命令模块。ledger_store.py 当前 422 行，预计以提取 :245 的既有封套/落盘逻辑抵消许可检查，净 −4 至 0；milestones.py 当前 874 行，将 :784–846 写编排移入适配器，预计 −12 至 −25；drawing_rituals.py 当前 229 行，:164 接入候选与事务，预计净 −4 至 +4。drawing_arch_pin.py:580 移除固定路径读取，预计净减 8–16 行；独立离线事务测试及复用已有夹具约增加 150–220 行。实施时按实际模块检查棘轮和导入环，已有正常 fixture 直接 append 的迁移量须另计，不以放开生产入口来节省测试改动。

## §4　撤与留

1. **ARCH 的 path：保留来源身份，撤回可空路径控制写门。** arch_register.py:398 的注解不会阻止 None；:72 同时包住 :73 的语义门及 :75 的收据门。写入口应先要求合法路径、捕获原文，缺失返回 `E_FIELD_MISSING /artifact/path`，早于任何快照操作；再按事务策略显式核门。保留 supervisor_bundle.py:221 的无路径只读解析。不要通过把默认路径猜成正本来修复缺失身份。
2. **apply：保留锁内 moment 与两次候选比较，替换收据输入。** drawing_rituals.py:164、:172、:176、:182 已正确处理等待锁时的漂移及提交时钟。问题在 drawing.py:803 的 validate 遗漏 path/raw，导致 drawing_arch_pin.py:588 用 rev1 正本验 rev2 报告。不应在核收据前先覆盖正本。预检和锁内最终检查都使用相应次读取的同一实际候选；归档与 replace 使用最终核过的字节。只改 snapshot 而保留正本 path 也不够，review_checks.py:1184 还会按 path 复读。
3. **图纸、计划代签：撤回把锁前选择作为最终授权的做法。** tick 上初选保留作调度提示。图纸在 supervisor_queue.py:187 已签好，drawing_schema.py:743 只判引用非空，:747 的 hash 也不含签名本身（declarations.py:110）。应在锁内精确比较目标、grant seq/ref、有效期与撤销，再以同一 moment 签字。计划同样传预期 PLAN rev 和原 grant，不能只传 supervisor.py:158 的 tick。ARCH 已有 supervisor_queue.py:147 的锁内原 grant 比对，应保留。正式注册入口对声称 supervisor 代签的候选也须核实际授权，避免只改队列后 CLI 仍采信非空字符串；操作员确认沿用本类既有规则。
4. **日期：撤回以显式 today 短路一致性检查。** drawing.py:189、drawing.py:782、drawing_checks.py:127 都有相同模式，只改第一处仍可由其他公共函数进入。只读调用按 arch_impact.py:105 的规则处理历史 now/today；两个值都有时须代表同一当地日。写路径用锁内 moment 的当地日，禁止单给一个历史 today 改写债务判定。CLI 历史 --now 的兼容参数不能迫使写事务按历史日期运行。B18 的基线红与该行为风险分别记录。
5. **Windows 临时签稿：撤回默认文本模式，保留原始字节。** supervisor_queue.py:181 解码时保留已有 CRLF，:160 的 keepends=True 保留块外行尾；:187 的 write_text 默认换行翻译。本机用 BytesIO 与默认 TextIOWrapper 写入 `p\r\n`，实际得到十六进制 `70 0d 0d 0a`。drawing.py:415 和 drawing_archive.py:12 会原样归档。优先内存签署并直接写 bytes，保留块外字节；若仍需暂存，也用 write_bytes。只把所有行统一为 LF 会改变被评原文，不是字节级修复。

## §5　反例矩阵与变异判据

每行是独立的离线回归设计。除注明纯函数的行外，使用临时项目根和临时账本，从正常入口进入。先准备除目标条件外都能通过的对照，再只改变一个条件。拒绝时比较注册事件数、旧 HEAD、快照、归档、REGISTRY、计划正本及 apply 激活事件；若契约另需留越权审计，单独断言该审计，不能把它算作注册成功。以下“变异点”均是**拟在隔离源码副本中验证的生产位置**，没有在本轮工作树中实行。标“拟”的 code/path 是给新增边界的验收约定，非现有报错。当前普通缺收据走 `E_REVIEW_RECORD_STALE /input/doc_receipt`（review_checks.py:988），显式 ARCH 夹具开关另有专码（review_record_gate.py:322）。

|旁路或误拒|夹具、唯一变化|应断言的结果（码与 path）|会使断言变红的生产变异点|
|---|---|---|---|
|四类事件直接走通用 writer|四个子例，各用合法 validator/合法 payload、临时空账本或合法前序，调用未取得注册许可的 writer；再试另一 ledger/锁、旧 head 或已消费的许可|无许可拟 `E_CAPABILITY /registration`，head 冲突拟 `E_HEAD_MISMATCH /ledger`；四事件均不新增。裸 locked=True 不改变结果|ledger_store.py:267、:294 的最终写检查去掉某一类型或仅检查 locked|
|ARCH 内部空路径|沿用 tests/test_document_registration_cutover.py:191 的有效 ARCH，持临时 writer 锁，唯一改变是缺候选路径；普通模式与历史夹具模式各一例|拟 `E_FIELD_MISSING /artifact/path`；快照写入和事件写入次数均为零|arch_register.py:407 恢复复用 :72 的可选路径返回值作为最终许可|
|ARCH 显式时点（r1 已封）|同一现有锁内用例调用旧签名；另从正常 API 在切点以无收据新版注册|旧签名 TypeError（参数 at，无 finding path）；正常路径 `E_REVIEW_RECORD_STALE /input/doc_receipt`|arch_register.py:398 再接受可决定门策略的 at|
|ARCH 夹具开关越过切点|完整未注册版，其他语义门全过；在切点瞬间及之后请求 --no-placeholder；与切点前对照|均 `E_REVIEW_RECORD_MISSING /review`，无快照；切点前必须注册且见 warning|arch_register.py:77 或 review_record_gate.py:320 取消生效分支；删 warning 则正例红|
|ARCH rollback 借旧版身份|临时根已有完整原版快照和回退对照，令新 revision 缺自己的收据；另保留收据、单独移除必需回退材料|前者 `E_REVIEW_RECORD_STALE /input/doc_receipt`，后者 `E_IMPACT_HOLD /rollback_of`；原版事件不动|arch_register.py:407 将 rollback 当精确重放，或 :446 跳过回退材料|
|CLI 消费已代签文件，仅有引用文字|图纸/ARCH 各放一份结构正确、by=supervisor、引用非空的新版，提供有效收据，但锁内无匹配的目标授权；操作员样本单独作对照|拟 `E_CAPABILITY /confirmation/capability_ref`；不得凭签名字段授予新写许可|drawing_schema.py:743、arch_schema.py:261 所在检查被用作唯一授权证据|
|PRD 历史 --now 或无 arch@3|tests/test_document_registration_cutover.py:71、:90 的临时根：有文档策略，无有效执行收据；分别改变 ARCH 采用状态和 CLI 时间|都应 `E_REVIEW_RECORD_STALE /input/doc_receipt`，没有 prd.registered|prd.py:406 再以 ARCH 采用为唯一开关，或 :493 使用调用者 now|
|PRD 内部 _commit_registration|临时根用合法块和摘要，不给本次候选的核验决定，直接走拟保留的投影/提交接缝|拟 `E_CAPABILITY /registration`，无事件与新 JSON；若删除该写接口，断言投影接口不能产生事件|prd.py:361 恢复未授权时自动 ensure 新事件|
|PRD 内部 _ensure_event|临时账本无匹配项，对缺许可和已有同版两个分支分别断言|新增拟 `E_CAPABILITY /registration`；已有项只读返回原 seq/at|prd.py:327、:329 将“没找到”直接解释为准许追加|
|图纸 register 历史时钟|有效候选 + 无收据，CLI 传切点前 now，锁内时钟在切点后；另测 Python 默认 full，省略 register|均 `E_REVIEW_RECORD_STALE /input/doc_receipt`，无 validated|drawing.py:358 去掉新写时点的锁内固定；:317 默认写分支绕开事务|
|图纸普通 repair 历史时钟|已注册基版、合法 repair 差集（tests/test_document_registration_cutover.py:185），锁前历史 now，锁后缺收据|同上，且无候选 rev2 JSON|drawing.py:819 使用调用时点|
|图纸普通 scope 历史时钟|采用 :188 的真实增删范围，保留范围记录，只改变切点与收据|同上，scope_change 不落账|drawing.py:825 的 scope 分支用外来时点提交|
|图纸 align 历史时钟|以已通过 align 差集的图纸为对照，保留同一基版与记录，唯一去除生效后收据|同上；不应因 reason 被映射为 None 或 scope 而绕过|drawing.py:824 把“无追加 reason”解释成“无需注册门”|
|图纸内部 _commit|纯内存 writer spy 或临时根；合法 block 与 events，但没有本次事务的许可|拟 `E_CAPABILITY /registration`；无新版本产物|drawing.py:483 恢复无许可 append|
|图纸内部 _amend_commit|同上，另断言 artifact/registry 暂存和正式文件不被发布|拟 `E_CAPABILITY /registration`；无新 validated|drawing.py:857、:860 在确认许可前进入写分支|
|相同机器块、不同 Markdown|临时根内两个路径，机器块相同、块外正文不同，只给 A 做正式评审并绑定，提交 B；另在锁前后替换候选字节|受评路径/身份不一致为 `E_REVIEW_RECORD_STALE /input/artifact` 或实际 hash 差异 `/input/artifact/sha256`（review_checks.py:1149、:1190）；apply 前后捕获不同另有 `E_SCOPE_FROZEN /apply`|drawing_arch_pin.py:580 恢复按 id 拼正本，或 drawing_rituals.py:176 不比较两次捕获|
|通用 gate_wrong 抹去缺文档收据|复用 tests/test_m10_adjudication.py:96、:108 的授权/裁决夹具，对真实的缺收据 finding 加入同版同 hash 同 code 的有效裁决；保留可裁决 RUN-DEBT 对照|仍为 block，`E_REVIEW_RECORD_STALE /input/doc_receipt`；不得只断言找到同码，severity=adjudicated 且已注册也会含此码|drawing.py:402、:406 将可折叠 findings 作为唯一注册许可；有效纪律裁决对照会抓到“一律禁止裁决”的过修|
|apply 跨切点|tests/test_document_registration_cutover.py:205 的 rev1 正本、合法 repair grant、独立 rev2 候选；锁前 BEFORE、锁内 AFTER，无新版收据|拒 `E_REVIEW_RECORD_STALE /input/doc_receipt`，原正本/活动图/任务不变|drawing_rituals.py:172、:173 复用锁前结果|
|apply 误读旧正本|上述夹具改为在**实际候选路径**出有效 rev2 收据并绑定；配对负例只改候选正文，保持机器块与授权|原件必须成功；篡改拒 `E_REVIEW_RECORD_STALE /input/artifact/sha256`。当前对未篡改件也可误报 `E_REVIEW_RECORD_STALE /artifact/path`（drawing_arch_pin.py:608、:634）|drawing.py:803 丢失 path/raw，或 drawing_arch_pin.py:588 重新核 rev1；应使成功对照变红|
|督导图纸授权到期或撤销|tick 时合法；注入锁内时刻恰等 expires_at，另一次在 tick 与持锁之间新增撤销事件。收据与草稿均有效|督导 `BLOCK_CONFIRM_REQUIRED`，内层拟 `E_CAPABILITY /confirmation/capability_ref`，不写 validated、不激活|supervisor_queue.py:187 复用 tick 签署，只保留 drawing_schema.py:743 的形状检查|
|督导 ARCH 对有效绑定误拒（r1 已封）|tests/test_document_registration_cutover.py:316 以真实离线报告产收据，并写受信 exec 和作者绑定；另删除收据|有效组成功且 gate.now=event.at；缺失组 `BLOCK_CONFIRM_REQUIRED` + `E_REVIEW_RECORD_STALE /input/doc_receipt`|supervisor.py:151 再先做不带 review_at 的校验；review_inputs.py:125 对 None 无从解析宿主绑定|
|计划 CLI 跨切点|合法 @2 计划、有可用 legacy 占位、无正式收据；--now 为 BEFORE，宿主时钟在切点；另用有效收据并省略 --now|首例 `E_REVIEW_RECORD_STALE /input/doc_receipt`；次例成功且门和事件同刻。拒绝后旧 plan JSON 按字节相等|milestones.py:807 恢复 args.now；:837 去掉显式事务时点。成功组使用递增宿主钟可发现二次取时|
|计划 hold 授权到期|同一计划有有效收据，hold 仅靠一笔授权放行，授权在 tick 后、获得写锁前过期|按当前映射 `E_MS_ARCH_HOLD /arch`（milestones.py:423–425），不确认计划|milestones.py:802 对 hold 单独传旧时点|
|督导 PLAN grant 撤销、错版|tick 选中 PLAN rev N 的 grant；锁内分别出现撤销、另一笔已确认 N 导致候选变 N+1。测试时给实际候选配有效收据以隔离授权判据|撤销拟 `E_CAPABILITY /confirmation/capability_ref`，版本竞争拟 `E_HEAD_MISMATCH /revision`；督导均返回 `BLOCK_CONFIRM_REQUIRED`|supervisor.py:158 仅把 tick 转成 --now，或 milestones.py:840 不核预期 rev|
|RUN-DEBT 日期冲突|纯函数输入同一 instant 和不一致的本地 today；写路径配真实到期项目，宿主日已过到期日|公共只读 API 为 ValueError（参数 today，无 finding path）；过期写为 `E_RUN_DEBT_EXPIRED drawings/RUN-DEBT.json#/items/0`，见 drawing_task.py:128|drawing.py:189、:782 或 drawing_checks.py:127 单处恢复 today 短路，分别从其公开入口测|
|签稿 CRLF 变形|临时根用 CRLF 原文及有效代签收据；比较签后 fenced block 外所有字节和归档，含末行无换行样本|应成功，无拒绝码；若输入真实漂移，拟 `E_REVIEW_RECORD_STALE /artifact/path`。精确 bytes 断言负责发现静默损坏|supervisor_queue.py:187 恢复 Windows 默认文本写；只做 read_text 等值比较会漏掉|

**不可误杀的正例。** `tests/test_document_registration_cutover.py` 共 16 个 test 方法，按断言的主行为逐一核对如下。括号中的行号均属该文件。

- 3 个以成功注册为主断言：`test_arch_audits_fixture_bypass_before_cutover`（:59，合法开关、warning、旧时点）；`test_prd_checks_and_commits_at_one_instant_before_cutover`（:103，旧占位在适用期可过，且门与事件同刻）；`test_supervisor_arch_accepts_bound_receipt`（:346，实际收据、宿主绑定和授权齐备，见 :328–339 的一次门调用、唯一事件及签名断言）。
- 1 个诊断正例：`test_doctor_warns_for_commands_only_when_policy_is_effective`（:117）；切点前后 preflight 均应完成，只有匹配的命令在生效后得到提示，非注册成功用例。
- 3 个主断言是拒绝、内部另含成功对照：`test_drawing_register_cannot_backdate_gate`（:182）、`test_drawing_repair_cannot_backdate_gate`（:185）、`test_drawing_scope_cannot_backdate_gate`（:188）。共享流程 :150–179 在副本中完成合法切点前写，再于切点后重放并比原事件、注册表；不能只保留拒绝的那半边。
- 另 9 个主断言均为拒绝：`test_arch_rejects_bypass_at_cutover`（:53）、`test_arch_default_still_requires_receipt_after_cutover`（:65）、`test_prd_requires_receipt_without_arch3`（:71）、`test_drawing_requires_receipt_without_arch3`（:80）、`test_prd_cli_ignores_historical_now_after_cutover`（:90）、`test_locked_arch_cannot_bypass_receipt`（:191）、`test_drawing_apply_rechecks_cutover_after_lock`（:205）、`test_drawing_delegation_checks_receipts_once_at_registration`（:247，:273 明确断言 STALE）、`test_supervisor_arch_rejects_missing_receipt`（:349）。特别是 :205 和 :247 都不能证明有效图纸收据会通过。
- **拟新增** `test_amend_apply_accepts_bound_candidate_after_cutover`：在 tests/test_m10_rituals.py:47 的真实 apply 流程补正式收据和宿主绑定，确认恰一条 rev2 注册、归档/正本等于候选 bytes、激活指向新版；重复调用不增加事件。
- **拟新增** `test_supervisor_drawing_accepts_bound_draft_after_cutover` 和 `test_supervisor_plan_accepts_bound_receipt_after_cutover`：延用 ARCH 正例的离线执行收据生成方法，分别核被评未签草稿与签后归档的关系、PLAN 本次 rev 与锁内授权匹配；普通操作员确认同样能走通。不得用 mock gate 返回空列表代替任一有效收据正例。
- 保留 `test_adjudication_unblocks_same_hash`（tests/test_m10_adjudication.py:224），证明合法纪律问题仍可裁决；保留 `test_rollback_registers_as_a_new_revision`（tests/test_arch_rollback.py:138），证明合法回退仍作为新版本登记。前者检验不扩大不可裁决集合，后者检验不把回退误判成旧事件重放。

## §6　影响面与风险

|影响面|必须保留的行为及验证方法|
|---|---|
|只读重放、历史 --now|drawing.py:1588、:1628 保留 CLI check 的历史时点和 register=False；list 在 :326 返回，full 在 :400 返回。PRD check 用 prd.py:723 的本地日；前版收据由 review_inputs.py:138、:157 按前版真实注册 at 判策略。测试在同一快照上分别查切点前、等于切点、切点后；锁 spy 应为零，事件、文件字节均不变。ARCH 无路径预览 supervisor_bundle.py:221 保持可用。|
|新写、幂等与故障恢复|区分“同一已登记版本”“同 rev 不同 hash”“内容相同但请求新 rev”。首种返回原 seq/at，第二种拒绝，第三种按新时点重验。PRD 存索引用 prd.py:372；图纸 _commit 用 drawing.py:491，amend 使用 :853；ARCH 已有快照用 arch_register.py:440。跨切点重复两次并比较整个事件和投影。模拟事件成功、派生物 replace 失败，沿用 tests/test_drawing_amend.py:409、:435 的恢复断言；只从原事件/可验证原文恢复，不能拿另一份同机器块正文补档。计划下次确认会取下一 rev（milestones.py:663），如要修复中断的 :846，只允许在可证明原 intent、rev、plan_digest 匹配时补原投影。正常的新确认仍可产生下一版。|
|--no-placeholder 与历史夹具|review_record_gate.py:318 的切点前 warning 和切点起硬拒已用纯内存核对。临时根分别在 BEFORE、CUTOVER、AFTER 跑 CLI；除码、path、退出状态外，核对生效前审计记录能定位实际提交，生效后无快照/无事件。保留 doctor 对脚本与文档示例的区分（tests/test_document_registration_cutover.py:119–136）。历史测试 seed 若继续传自定 at，应通过离线 fixture loader 装入历史；正常写路径不开放该参数。|
|Windows 行尾与实际候选|在 Windows 与 LF 环境分别用相同逻辑生成 CRLF/LF、中文、不同末行结尾的草稿。比较评审报告绑定的路径/SHA-256/长度、块外前后字节与归档 bytes；签名块变化以外的字节须精确一致。declarations.py:110 的机器摘要排除 confirmation 且不覆盖块外正文，不能代替此断言。apply 还要验证 rev1 正本只在新版注册通过后按 drawing_rituals.py:184 替换。|
|RUN-DEBT 的历史判定|arch_impact.py:105–117 采用带时区 instant 转换出的当地日，不应截取 UTC 日期字符串。只读入口在 I/O 前处理互相冲突的日期（drawing.py:322 现先读文件，tests/test_run_debt.py:293 特意用不存在路径验证优先级）；只给 today 时保留合法历史纯检查。新写从锁内 moment 派生 day。测试同瞬间两种 offset、当地午夜两侧、到期日可用/次日到期、now/today 冲突；参考 tests/test_run_debt.py:143、:151、:260、:283。ARCH 语义检查另在 arch_register.py:208 自取 day，迁移时宜传同一锁内 day，免得跨午夜与收据时点分裂。操作员已确认基线与当前都是 2 failures / 1 error，本轮未重跑，不把 B18 作为 b9 新增失败。|

**验收结论。** 以“无许可的四种新写均拒、有效收据的真实 apply 与三种委托路径均能通过、精确重放不增加事件”共同判定。只数通过的定向测试，无法发现 drawing.py:803 的合法候选误拒；只看正常 CLI，也无法发现 arch_register.py:72 与 ledger_store.py:245 的内部旁路。

RECOMMEND: 先回退 r2 的日期短路和图纸代签默认文本写出再修；保留已验证的锁内取时、ARCH 授权复核与重放语义，并将四类新写收束到核过实际候选及授权的持锁事务。
