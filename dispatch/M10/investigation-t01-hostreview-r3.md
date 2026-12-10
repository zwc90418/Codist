# DRW-0064/T01 第三轮修复后新 findings 独立只读再调查

## 1. 结论

**NO-GO。T01 目前不能受理，第四轮修复尚无授权，T02 继续冻结。** 四条新代码 finding 均有可复核的源码路径。F-02 还揭示了一条方向相反的测试断言。即使四处代码都修好，C-01 的历史证据义务仍独立存在。

| Finding | 判断 | 严重度 | 决定性事实 |
|---|---|---:|---|
| F-01 | 成立 | P1 | 派工已取得锁内可见前缀，影响面门却重新读全链。隐藏注册能换掉参与判定的 PRD/ARCH 对。 |
| F-02 | 成立 | P1 | 同一隐藏终态由别处先写时，常驻机保留 active；由本分支刚写时，它立即结算。两条路径在相同截止点应得相同结果。 |
| F-03 | 成立 | P2 | `tick` 根据通道时钟判到期，账本写者另选盖章时刻。请求可以盖在 `next_due` 之前，并发 tick 也能同时通过锁外去重。 |
| F-04 | 成立 | P2 | 可见撤销集合不足以保护物理唯一性。屏障前连续撤销同一 `grant.recorded.seq` 可追加两条 `grant.revoked`。 |
| F-05 | 成立，仍 open | P2 | 当前包的 C-01 实际退出 `0`，合同要求实施前目标断言失败、退出 `1` 的原件。 |
| F-06 | 实际写集差异成立，已授权、已披露 | P3 | 53 条声明路径与 30 条累计变更相比，唯一越出项是 `scope_drift.py`。可按影响面记录复核，无须仅为这条记录 amend。 |

**边界判断。** 上一轮关于“业务判定与实际写入未绑定同一份证据”的判断仍成立。本轮已经超出其文件清单、测试证明和第三轮施工授权。确认机制、列方案仍在调查 worker 职责内。裁定相反的测试预期、批准新增实际写集、接受证据处置或再开施工轮，归督导与操作员。

**推荐 A。** 先用现有模块建立“入口能到哪个写点、哪个真实场景证明这条边”的机器门，再在这个门内修四处。若边界测试发现第五条需要改生产代码的独立路径，或不能守住文件预算，转 B 重定施工范围。这是重新授权前的方案，不是第四轮派工。

**证据口径。** 我直接核对了宿主回执、工人报告、阻断记录、收据、源码、测试文本、累计包全部 31 个文件记录的 SHA-256，以及 957,343 B 的 `task.diff`。正式报告正本在本会话直接打开返回 `EPERM`。其 20,743 B、SHA-256 `18b38317d08cfe8e2157540f4e24602e01cb6d6160442a193518b9c3cc8e44df`、六项明细和 `fail` 由回执及宿主逐字节核验记录交叉支持。通道结果是 `completed / ok=true / exit_code=0`。合同按 DRW-0064 rev3 钉住的 PRD rev53、ARCH rev75、plan rev42 判断。账本中后续的 rev54、rev76、plan rev43 和 DRW-0065 激活没有替换 T01 的 pin。本次仅做静态读取与搜索，未运行项目命令或测试，未写文件、账本或 Git，未启动子代理。[宿主回执](dispatch/DRW-0064/T01/review-result-1.json) · [宿主核验](run/workers/306c41169b8e432bbe0917db50e55c89/03-post-hostreview-verify.out) · [累计包](dispatch/DRW-0064/T01/code-bundle.json) · [T01 图纸](drawings/DRW-0064.md)

## 2. 逐条证据

### F-01　派工影响面门重新读取全链

**调用链。** 一次性入口是 `dispatch.once:604 → _execute:627 → 持锁:699 → _request_gates:703`。常驻入口是 `WakeService._launch → start_dispatch:372 → 持锁并核 run.head_hash:384–385 → check_request_gates:386 → _request_gates:538`。两者在 `dispatch.py:519–533` 已有 `at, visible, physical`。关闭图检查消费这两份历史，随后 `impact_gate(root, spec, now=now)` 丢失 `visible`。`impact_gate:477` 新建 `Ledger(root)` 读取验过的**物理全链**，再经 `check_hold:1360 → point_verdict:1318–1320 → evaluate_state:1229–1241` 选择最新注册对、参照对及影响等级。无影响、自举或解阻通道可在 `impact_points.py:171` 放行。持有同一把锁能防止并发改链，不能把全链变成截止点前缀。

**最小触发。** 使用生效前合法历史，固定一个已激活、可派工的目标，清掉无关 review 阻断。`10:00` 的可见注册对 A 有有效 `major`，目标没有命中授权或解阻通道。随后按 seq 追加 `10:02` 无关事件和原始 `09:59` 的新 PRD **或** ARCH 注册，使新对 B 有经验证的 `none` 记录。其余文件固定，`10:01` 发起派工。可见前缀仍只有 A 的事实；现实现选择 B，可写 `requested/started`。反向对照更容易构造：A 可放行，B 缺有效影响面记录，`level_state:842–849` 把 B 判为 `major`，旧截止点的派工被误拒。另一条短反例是让首条 `arch@3` 注册隐藏，直接翻转 `point_verdict:1318` 的规则生效分支。以上反例只需一个隐藏注册，不要求 PRD 和 ARCH 同时升版。

**落点与兼容。** 在 `_request_gates` 将已验证前缀传给 `impact_gate`。把“有截止点的阻塞判定只消费相应前缀”固定在 `arch_impact.point_verdict` 这一共同入口，位置必须早于 `adoption_seq`，只改 `latest_prd_rev` 已经太晚。保留 `impact_gate` 独立调用、验链失败拒绝、无截止点全史查询、显式 pin，以及 dry-run 从真实根取判断快照的行为。注册图模块应与所选可见注册版核对，尤其要测 minor/已重钉分支。来自锁外准备的 `run.head_hash` 仍与**物理头**比较。隐藏注册不能提供放行依据，真实准备头漂移仍须拒绝。**把握高。** [派工门](src/codist/dispatch.py#L466) · [常驻启动](src/codist/supervisor_wake.py#L372) · [共同判据](src/codist/arch_impact.py#L1301) · [等级放行](src/codist/impact_points.py#L169)

### F-02　刚写入的隐藏终态触发了结算

**触发与结果。** 令本地 worker 已有可见 `requested/started`。静默分支已取消进程树，或操作员 kill 已进入回收，`future.done()` 为真。在当前截止点 `t` 前的物理链尾已有一条 `t+2s` 的无关屏障。`_poll:233–237` 看不到既有 ended，按历史规则用原始 `at=t` 追加 timeout ended。按 seq 前缀最大值折叠，新行的**有效时间仍是 `t+2s`**。`_poll:238–249` 随即清空 active。静默分支完成预算、增加 stalls 并冷却或暂停；kill 分支确认 killed、请求停机；失联回收分支也可提前发布暂停。相同 ended 若由另一写者预先放在同一屏障后，`:235` 却返回 `in_flight`。

**合同依据。** REQ-210 与 AC-236/c2、c4 要求历史倒序按前缀最大时间折叠，冷启、常驻、裁决在同一截止点见同一事实。REQ-172/AC-198 区分正常终态与断电对账，REQ-174/AC-200 约束终态后的推进，REQ-176/AC-202 要求真实 kill 及时回收进程树。这些要求可以同时满足。`future.done()` 与 `future.result()` 足以说明本地执行已退出；它们不能使账本里的结束事件提前可见。现有 `test_f01_visible_ended_reclaims_active_and_budget:5033–5046` 已为“别处先写”规定了正确的前后两拍。

**应延期逻辑结算，并在可见时重判。** 可以在真退出后把结束事实持久化一次，进程句柄照常回收。按原观察截止点检查该次 ended 的 seq 是否在写后前缀内；若隐藏，保留该 dispatch 的待结算身份和预算，返回 `in_flight`。重复 tick 不追加、不重复 cancel、不累计冷却。到屏障等号处，从可见 ended 的实际 outcome/excerpt 决定完成、冷却、kill 停机或失联暂停。若别处已写非 timeout，走该真实终态。冷启应能由同一 dispatch 的持久事实接手。`_finish_budget:99` 还应测试另一派工的隐藏终态能否提前释放值班熔断。不能删除已落账事件，也不能把观察时钟直接抬到物理屏障。DSH 仍走 `remote_unconfirmed` 的独立语义。

**测试冲突须明裁。** `tests/test_ledger_time_view.py:3727–3759` 在 `same_cutoff_reentry` 要求等可见，在 `historical_barrier` 却要求本拍已经 `channel_cooled/killed`。两者仅差 ended 是谁写的。建议保留两类场景、原始盖章和读钟断言，把后一场景拆成“本拍已落账但未结算，到屏障才结算”。这一处旧预期必须由督导依 AC 明确裁定；照原样全绿与修复 F-02 不能同时作为验收条件。**把握高。** [时间合同](prd/PRD-0001.rev53.md#L7169) · [回收分支](src/codist/supervisor_wake.py#L217) · [相反预期](tests/test_ledger_time_view.py#L3727) · [已存在的可见终态对照](tests/test_ledger_time_view.py#L5023)

### F-03　review tick 的 due 与盖章属于两次决定

**最小触发。** 建一条合法的首次失败记录，失败于 `10:00`，按 `review_channel._next_due:292` 到期于 `10:15`。保持该 attempt 未派发。地基已激活，既有前缀最大时刻不超过 `10:14`，账本注入钟为 `10:14`，`review-clock.json` 为 `10:16`。省略 `--at`。`command_tick:1311 → backoff:743–760` 得到 due ID，`:1338 → _append_event:705 → Ledger.append:264–267` 可以把 `review.requested` 盖在 `10:14`。反向偏差也存在：只把锁外 due 列表带入锁内，会漏掉在真正提交时已经到期的项。两个 tick 同时通过 `_already_dispatched:725` 后也可先后追加同一 attempt。

**锁序。** 锁外可以读取、严格验证失败记录并准备候选，候选必须包含可能到期的 waiting 项及记录身份。取得**同一个 Ledger 实例的一次写锁**后，复核候选文件身份、显式参数、物理同键及冲突；取一次锁内有效时刻，用同一个时刻判断 `next_due <= effective_at` 并盖章。在锁内做本地纯判定，不调探针、不启动评审、不再造 Ledger 叠加锁。多项沿用既有排序；逐项复核或批内更新已派发集合，部分落盘后重试不得重复。实际派发键是 `dispatch_review_id` 生成的 `review_id.config_sha256前12位.a<attempt>`。失败记录的分组还包括 artifact、artifact hash 和完整 config hash，不能把同一材料的下一次 attempt 吞掉。

**兼容。** 保留 REQ-19/AC-28 的 `900/3600/10800` 秒、等号到期、耗尽、缺时钟拒绝、backoff 只读接口及 `due` 的字符串/对象两种既有形状。生效前允许合法带偏移 `--at`；省略时保留注入的历史 review 时钟，并把该次历史判定时刻用于本次写入。生效后写路径保留原始 `None` 与 `""` 的区别；显式值按既有错误码拒绝，省略时以账本锁内有效时刻作最终决定。给纯 backoff 传内部计算时刻，不得把该值伪装成调用者显式 `--at` 传给 `append`。新测要使用真实失败文件；现有 `:6106/6119/6134` 把通道替成固定 due，只能证明参数透传。**把握高。** [tick](src/codist/review.py#L1299) · [退避与查重](src/codist/review_channel.py#L725) · [派发 ID](src/codist/review_channel.py#L225) · [真实既有夹具](tests/test_review_channel.py#L766)

### F-04　隐藏撤销不能保护同键重入

**触发与精确键。** `10:00` 有可见 `grant.recorded`，seq 为 `g`。先追加 `10:02` 屏障，再以生效前注入钟 `10:01` 调用 `GrantCli.revoke(str(g))` 两次。每次都在锁内，但 `grant.py:186` 丢掉物理历史，`:187–195` 的 `revoked` 两次均为空。第一次撤销已物理落盘、尚未可见，第二次仍追加。新式撤销的业务唯一键是 **`(grant.revoked, 被撤销的 grant.recorded.seq 的规范十进制串)`**。操作者、撤销理由、此次授权凭证和对象 revision 都不是新的撤销键。同对象、同授权串的两条 grant 可以有不同 seq。

**落点。** 保留 `project_grants(visible, now)` 作为目标存在与可见撤销的权威。以同锁取得的 `physical` 检查后缀。一个精确同键已经物理占位时零追加，向调用者报告冲突或待可见；可见后保持既有 `E_GRANT_REVOKED`。同键换理由或凭证不能覆盖首次记录；多个同键或相互矛盾的绑定须明确报冲突。不同 grant、无关 note 不应阻断。历史撤销可能通过 `cause_seq`、历史授权引用和撤销当时的候选集绑定，必须沿用 `_revoke_target / resolve_revocation`；一条历史歧义记录不能使所有同授权 grant 都被视作已撤销。校验目标、分类、追加在同一写锁内；有锁外快照就核物理头，不能对可见头做 CAS。

**同构入口。** 搜到的专用 `grant.revoked` 写点是 `GrantCli.revoke`，CLI 经 `grant.py:233` 动态分派到它。`GrantCli.record:122` 本来允许产生不同 seq 的授权，并由 `list` 报对象冲突。`Ledger.record_grant/record_waiver:303–328` 则按事件类型和对象版本物理去重；`review waive` 还有直接追加分支。它们需要各自登记“返回既有事实能否推进调用者”，不能套用撤销唯一键。**把握高。** [撤销服务](src/codist/grant.py#L178) · [历史解析](src/codist/grant.py#L49) · [后缀分类](src/codist/ledger_time_view.py#L130) · [同凭证及歧义反例](tests/test_m10_grant.py#L443)

### F-05　当前合同下不能关闭 C-01

图纸 `:100–105` 要求实施前执行指定测试，目标断言失败，退出 `1`。本轮 `gate-results.json` 第一项明确为 `0 / C-01-current-green.out`，其实际 SHA-256 为 `69e41c867f3e62bb090d23aa788a442c6133f207f6b256da99b055e12c38e00c`。旧记录指向运行 `d0f2261c99c14787b4b225def0afbf2a`，原件摘要为 `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`。上轮 3,195 个可读候选零命中、160 个访问失败，只能说明已查范围未找回。此次没有重复大搜。

首选从原机该次运行、任务归档或可信备份找回原字节，核对命令、目标断言、退出码、收据摘要及可信的先于实现时序。`worker_receipt._verify_red_evidence` 还会核对报告、输出和实现时间。只有旧表、摘要或合计八条门记录均不足。若原件确已不可恢复，可以固定实施前快照另做有新日期的红绿对照，证明行为，历史缺件继续记 open。继续冻结的代价是延迟受理；另立未来证据义务的代价是正式修订、重新评审和重新绑定。

REQ-185 另有两次独立授权、`discipline_only`、适用码及硬检查。当前 `red_evidence_missing` 不在 `evidence_waiver.py:18` 的三项许可码内，仍有两个 P1。没有“操作员同意一次即可把本项改为 verified”的现行路径。**把握高；原机是否尚有原件未知。** [图纸](drawings/DRW-0064.md#L100) · [当前门记录](run/workers/306c41169b8e432bbe0917db50e55c89/gate-results.json) · [原件追索](dispatch/M10/investigation-t01-hostreview-r2.md#L56) · [红证消费端](src/codist/worker_receipt.py#L381) · [豁免适用范围](src/codist/evidence_waiver.py#L16)

### F-06　保留 P3 记录即可复核授权扩张

`scope_drift.py:286` 起承接注册制品保护目标等工作区审计职责。第三轮实施裁决点名授权该路径，实施核验 `:19/29–35` 说明它属于既有 `ownership/service`，累计包也确实包含它。我核得 `changed − declared = {"src/codist/scope_drift.py"}`。若只按声明列表取 diff，会实际漏审这一文件；本轮 30 路径包已包含其字节。

**最小合法处置**是保留 `BREAK_UNDECLARED_FILE`、授权出处、迁移理由、实际差集、文件哈希和复核结论，由督导按影响面完成处置。原正式报告的 open 状态不能由调查 worker 改写。没有发现为这次授权越出而必须补 amend 的合同依据。仅在要改变未来任务的声明、冻结字段、pin 或所有权时另走相应手续；为消去历史差集而升图会额外引入版本、预算、重评和既有收据绑定成本。**把握高。** [迁移实现](src/codist/scope_drift.py#L286) · [授权](dispatch/DRW-0064/T01/adjudication-third-bounded-structural-repair.md#L78) · [实际写集核验](dispatch/DRW-0064/T01/adjudication-third-implementation-verified.md#L19)

## 3. 共同根因与门禁失效链

时间地基已经提供两个正确原语。`ledger_time_view.py:67–106` 按 seq 求前缀最大时间，并在第一个超出截止点的位置截断。`ledger_store.py:169–185` 在持锁期间返回判门时刻、可见前缀、物理历史，地基生效后的写时刻有锁内缓存。问题出现在原语的消费者：

| 入口 | 已有保护 | 穿过保护的路径 |
|---|---|---|
| dispatch | 取得锁内前缀；已有隐藏激活、关闭图及到期授权测试 | 嵌套影响面门只收 `now`，自行读取第二份全链。 |
| wake reclaim | 追加前已经分类后缀 | 只防“进来时已有隐藏 ended”，没检查“我刚追加的 ended 是否可见”。矩阵同时奖励提前结算。 |
| review tick | 显式 `--at` 传到写者；顺序重复 tick 有测试 | due 在锁外选完。七项测试中的相关用例 mock 掉了真正选择时刻的代码。 |
| grant revoke | 写锁、可见授权投影及历史歧义测试都在 | visible 同时被拿来回答“目标可否撤销”和“物理上是否已经撤销过”。后一个问题需要后缀。 |

**三集合门只实施了一部分。** `test_registered_entrypoints_cover_actual_writes:6379` 确实扫描 `src/codist` 与 `scripts`，对 `Counter` 做精确相等比较，并有四个负夹具。当前那张表去掉零值后为 **55 个位置/调用类别、60 次调用**。另一张旧表的 **59/65** 是五种时间/写入 helper 表达式；**98/99** 是时间来源表达式。三种数字测的是不同东西。

缺口在 `:6443–6455`。八个手写入口标签只检查 `callable(getattr(...))`，既不从实际写点反查入口，也不证明该测试经过该写点，更不检查相应的拒绝或延期结果。`physical_to_receipt` 只盯少数变量名和函数；`append_planned` 的“只盖章”规则只特判 `drawing.activated`。一条新包装器若调用已登记的 `begin_code_review`，或直接经 `_append_recovered` 写段文件，均说明还需要独立于这张名字表的发现机制。F-01 至 F-04 无需增加一个裸 `append`，原计数完全可以继续相等。[现行扫描器](tests/test_ledger_time_view.py#L6330) · [入口绑定与负夹具](tests/test_ledger_time_view.py#L6443) · [旧精确门](tests/test_ledger_time_view.py#L4845)

**最小机器门**可落在现有测试文件中。登记单位取“**入口、实际写点或推进状态的副作用、决定该动作的前件**”三元组。静态从写点反向追本地直接调用、导入别名、CLI 命令表、tick 与回调；动态派发、注册事务、文件级专用写者显式列边。真实测试运行时在写者和结算动作处记录命中边、持锁状态、物理头、可见 seq、时钟次数及输出。分别比对“发现边＝登记边”和“必测边＝实际执行并验证结果的边”。同一入口的 `append` 与 `clear active` 是两条边；只执行到前者不能为后者取证。静态无法解析的生产边必须点名解释，不能当作零条。

## 4. 全入口清点

下表按共同生产写点合并公开别名。`O` 为调用者观察截止点，`W` 为锁内判门/盖章时刻，`V` 为相应可见前缀，`P` 为验过的物理链。生效前 `W` 可以早于物理屏障；生效后 `W` 覆盖已验证前缀的最大时间。测试栏表示源码中已有的绑定或相关测试文件，**不代表每一条调用边都已有历史屏障断言**。“待证”是下一轮门应辨明的边界，不计入官方六项。

| 入口及实际写点 | 观察点 / 锁内时点 | 正向前件 | 幂等键 / 物理后缀处理 | 现有测试绑定 |
|---|---|---|---|---|
| `Ledger.append/append_planned`，`ledger_store:149/231/292`；能力拒绝 `:330` | 调用参数或计划 / 持锁 W | 能力、形状、注册 permit；部分生命周期完整性检查用 P | 普通事件没有统一业务键；`expected_head` 对 P 尾；拒绝审计另计 | `writer_stamps_monotonic_time`、`test_ledger_capability_denied` |
| `ledger recover/rotate`，`_ledger_recover:165/189`、`ledger_store:210` | 物理损坏或轮转 / 修复锁 | 验链、头摘要、段结构 | `system.recovered` 按坏 `head_last_hash` 查整链；专用 `open("ab")`；rotate 不产生业务放行 | `test_ledger_recover`、`test_ledger_split` |
| `worker_runtime.require_initiator/authorize_worker_request/append_worker_event:75/330/355`；lease、PRD 身份拒绝 | 请求身份 / 当前或借用写锁 | 能力、目标、角色 | 业务调用者提供键；拒绝留痕是独立写点，不能把“拒绝业务追加”误测为“绝无审计行” | `test_worker_contract`、`test_supervisor_lease_guard` |
| PRD confirm/re-sign/register，ARCH register，milestones confirm，drawing register/check；`prd:484/549`、`arch_register:457`、`milestones:849`、`drawing_rituals:130 → registration_transaction:200` | 候选、签字或准备快照 / tx W | 候选 hash、签字、审查收据、授权 | 类型+对象+rev+digest，permit 绑物理头；重签另以 PRD+rev+digest 重建。`tx:52/64` 暴露 P，授权消费者须逐一证明取 V | `test_registration_transaction`、`test_registration_idempotent`、`test_registration_r4`、`test_arch_register` |
| drawing amend/apply 及委托注册回调，`drawing_rituals:232/262/267/271` | prepare / 锁内重做 preflight | 候选版、原图、改图授权、激活条件 | 已应用 revision/事件、准备指纹；注册、task 激活、drawing 激活是不同写点 | `test_drawing_amend`、`test_supervisor_amend_budget` |
| dispatch activate API/CLI、队列 activate 回调，`activation:97/125/132` | `--at` 或 `_planned_at` / 写锁 | 已注册图版；`:126` 实读 P | 图 ID/rev；已有 activation 返回。历史显式时点与隐藏注册的组合待证 | `activate_cli_obeys_the_real_foundation_boundary`、`test_worker_contract` |
| `dispatch.once/main/_execute`、dry-run，`dispatch:693–725` | 请求时点 / `_write_gate` | 图、review、impact、轴、runner | dispatch ID+spec；`:373` 物理重入，未终态冲突；dry-run 临时写者与真实根读取须分别证明 | 25×4 `request_start`；`:987`、`:5198`；F-01 缺 |
| `dispatch.request/end` 公开 API、`_probe_request`、once runner 返回，`:384/397/586/596/721` | 各阶段计划 / 各自写锁 | 请求角色、探针选择、started、预算或结果 | dispatch ID+事件阶段；`end:403` 从 P 取 started/ended。独立调用能否由隐藏 started 推进须单测 | 25×4 `end/defer`、`dispatch_ended_budget_and_append_share_effective_time` |
| 常驻 `_launch/start_dispatch:372`、自定义 `supervisor_preview.custom_dispatch:354` | 准备头、图 pin / 锁内复核 | 前者走公共请求门；后者复核轴、提示、pin、关闭状态 | dispatch ID、run ID、准备头；自定义写者有专用合同。提示、inflight 与失败回收也是可观测副作用 | `resident_bundle_prepares_outside_lock_and_rechecks_head`、`:2218`、25×4；F-01 缺 |
| `WakeService.tick/_poll:217`，静默、kill、失联及已暂停轮询；`_finish_budget:94` | tick O / `gate_view:234` | future、控制器、预算动作、**可见** ended | ended 按 dispatch ID；已存在隐藏同键延期，首次自写后过早结算；stalls/stop 要独立绑定 | 25×4 `silent_reclaim/timeout_reclaim`、`:4985`；F-02 预期冲突 |
| `_consume:262 → _finish_terminal:252 → _terminal`；冷启 `_reconcile_startup → supervisor_loop:349` | 信封与 inflight 快照 O / 锁内重计划 W | 可见 request/start、信封绑定、时长、所有权 | dispatch ID、run ID、ended/reconciled；隐藏终态抑制重复补写，冷启无信封死进程走 reconciled | `:1838/1900/2806/3084/5614`、`test_supervisor_loop` |
| `_advance:282`、`_task_event/_append_task_event:342–350` | 选中任务 O / 证据准备后再取 W | V 内 pin、状态、收据、报告、债与门结果 | 目标+图版+事件种类，受理另绑 review ID；后缀、文件摘要、物理漂移复核 | 25×4 的 activate/complete/review/accept，`:5948` |
| `submit.begin_code_review/register_code_review:662/681`，含常驻包装器 | 显式历史 O 或调用方 V / 同锁 W | 成功 ended、绑定收据和制品 | `code:<dispatch_id>` 加 dispatch、规范路径、digest；隐藏请求拒绝推进，异绑定拒绝 | `public_and_resident_review_share_receipt_prefix`、`test_m10_dispatch_wiring` |
| `submit_gate/sign/register_submission:576/600/618`、`accept_code:699` | 显式传 events 或默认全史 / 自身不落生命周期事件 | 收据、签名、报告、basis | 返回 submitted/registered/completed/accepted 的数据也能驱动上层；常驻调用须给 V；无截止点全史 API 保持兼容 | `test_submit_review_report`、`test_worker_contract`、`:5948` |
| `submit.handoff_p2/accept_p2:465/519 → note.recorded/closed:487/573` | 无显式 O / 同锁读 P；accept 到 `:564` 才取 W | `_receipt`、handoff note、所选债行 | handoff key；accept 再绑 note seq、rows hash；`:572` 先落债表。锁内也可能用 P 做正向前件，需历史与失败恢复绑定 | `test_m10_dispatch_wiring`；未见本轮三集合按此边绑定 |
| `review request/_land`、`waive` 两分支、`review_debt.argue/reconcile_pending` | 显式历史 at 或默认 / Ledger 或争议恢复锁 | 角色、授权、报告、争议及债表 | request 的普通追加无通用去重；waiver 按类型+对象版；argue 按 fid/review 和 pending 记录复原，P 可用于核实部分落盘 | `:1229/6097`、`test_review_debt_dispute_atomic` |
| `review tick:1299 → _append_event:705` | review-clock 或 `--at` / 写者 W | 当前用锁外 due | attempt 派发 ID；锁外读 P 查重，锁内无 due/同键复判 | `test_review_channel:413/498/766`、`:6097`；F-03 缺 |
| `grant record/revoke:122/178`、`Ledger.record_grant/record_waiver:303` | 注入 now / 写锁 W | record 的能力，revoke 的可见目标 | record 分配新 seq；对象版事实有另一种幂等键；revoke 按目标 seq，漏隐藏占位 | `test_m10_grant:443`、`:1499/1523/2742/2774`；F-04 缺 |
| `drawing.record_evidence_waiver/close_drawing/reopen_drawing:1129/1177/1276` | 手工记录、历史 at 或当前 / 结算写锁 | 候选/性质评审/授权、可见 accepted、图版 | waiver 有绑定及物理头；close 有 V/P；reopen `:1301` 以 P 折叠既有 close 与重开预算，历史条件待证 | `:1116/1989/2644/3015/5051`、`test_drawing_close_cli` |
| `closure.check/confirm:1330/1380` 和 `settle:1387` | 准备快照 / 锁内重判与 W | V 上的策略、债务、证明、双轨报告 | milestone+匹配 evidence digest；P 头和文件快照防漂移；隐藏同意图不再追加，异摘要拒绝 | `closure_cutoff_controls_acceptance_and_due`、`test_milestone_close` |
| 督导 `adjudicate`、显式/常驻 convergence、warm/takeover handover、lease denial，`supervisor:33/258/269/335/381` | 申请或 tick O / 租约与写锁重判 | V 上授权、终态、图 pin、证据与 lease | 裁决幂等键及计划事件，收敛按目标/尝试，交接绑原状态；另有 ops/拒绝写点 | `:1361/1426/1932/5272`、25×4、`test_supervisor_authority` |
| adhoc dispatch 的 `_start_tx`、readonly end、write `_finish`，`supervisor_adhoc:172/258/281/288` | 申请、探针及终结观察 / 启动与结束各自持锁 | 授权、工作区及目标、预算、已验证 owner | dispatch/run+配置与输入摘要；requested 重试、started 部分落盘、漂移拒绝和终态恢复分支 | `:559/592/2303/2468/2509/2678`、25×4 |
| adhoc pause/drain/confirm/guard/resume，`:312/320/324/343/367/393` | 确认身份、基线 seq、tick O / 状态锁→账本锁 | O 与 W 两份前缀中的目标 pin、关闭、进展 | 确认 dispatch、基线 seq、目标图版/任务；隐藏激活保持 pending；解账本锁后 refresh/design/wake/queue，复核物理头 | `resume_restore_uses_one_locked_decision`、`test_supervisor_adhoc` |
| `SupervisorQueue.add/drop/push_repair/tick`、`Runtime.design_confirmation`、`queue_tick`、`on_tick` 回调 | 队列、tick O / 各注册或激活消费者的锁 | 依赖、已签版、stage grant、可见任务状态 | 队列 pin/rev、确认目标、注册或激活键；写 `queue.json` 后继续的边也须登记 | `test_supervisor_queue`、`test_registration_r4`、`test_supervisor_resume` |
| `SupervisorBudget.start/evaluate/intervene/confirm_killed/complete_run/on_inflight_settled`；wake/pause/stop | 运行观测或上游判定 / 预算自己的锁 | 真实进程事实与上游可见终态分别提供 | dispatch/run、wake ID、intervention 幂等键；预算锁自身不能证明 ended 可见 | `test_supervisor_budget`、`test_supervisor_wake`、`:4985` |
| worker `run/execute_prepared`、信封发布、HostReview admission/claim/complete、`review run` | run/轮次与材料快照 / 各自发布或 claim 锁 | 运行结果、绑定材料及回执；下游进账另经 consume/submit | run/dispatch/round 及材料哈希；发布完成不可直接替代可见 `dispatch.ended` 或受理 | `test_worker_contract`、`test_supervisor_bundle_state`、`:2129` |
| `scripts/ledger_task_event.py:35–69`、全史 view/query、diagnostic、只读 backoff | 明示截止点或全史 / 无业务写锁 | 预览或诊断 | 生命周期脚本的危险 `--write` 分支实际拒绝；保留零写和历史诊断测试 | `:1062/3121/3432`、`test_ledger_read` |

清点中最值得作为**扩围探针**的是 `dispatch.end:403`、`activation.activate:126`、`registration_transaction:52/64`、`submit:472/534` 和 `_finish_budget:99`。这些地方均可定位到 P；其中有些承担合法的完整性或全史重放，有些还把数据交给正向业务判据。应逐条用真实入口区分，不能因源码出现 `verified_events()` 就定缺陷，也不能据本轮六条报告给它们签发通过。

## 5. 方案 A/B

| 维度 | A　现有模块内绑定写入决定，先建机器门 | B　保持冻结，另定跨入口改造合同 |
|---|---|---|
| 根因 | 保留唯一时间算法；让判门者显式消费 V、去重者消费分类后的后缀、结算者验证终态可见。用真实边验收 | 将注册、发起、恢复及结算系统性迁到受约束的写入接口，逐批退役旧调用形状 |
| 写集 | 四条代码路径、现有纯投影和测试；预计新增两条声明外既有文件，须点名 | 涉及 registration、submit、activation、预算和回调生产者的可能性高，须重新算写集与 pin |
| 行数 | 以 §6 的净变上限为施工前预算，先核最紧的 400/400、423/423 | 有机会按职责重新拆分；需要新模块时先办架构映射与图纸手续 |
| 架构影响 | 预计无新增事件、生产模块、层、技术或 ADR；保留调用者兼容面 | 涉及接口版本、双路径退出及既有消费者迁移；是否触及架构禁区由设计定稿 |
| 回归风险 | 最大风险是把全史查询改成时点查询，或把物理退出与逻辑结算捆在一起；用成对反例锁定 | 最大风险是注册、部分落盘恢复和旧账本回放需要同时迁移 |
| 代价 | 一次有限施工、一次冻结累计包复核；C-01 另行追索 | 更长冻结、额外设计/评审/注册成本；适合机器门已证明无法在 A 内封闭时采用 |

不建议单改 `Ledger.append`。它能统一盖章和 CAS，却无法从 payload 还原一次派工采用的注册对、某次退避的失败记录，也不知道清空 active 是否过早。反过来，只在四个报错行加条件又会留下同类包装器。A 的分工是**时间与后缀原语共享，业务键归其拥有者，入口与副作用覆盖可检查**。

设计对照范围如下：本次覆盖 REQ-210/AC-236、四条新代码路径、原三集合门缺口及 F-06 影响面记录。F-05 原证由督导独立追索。T02 的谱系止损、M10B、通道改造和 V2/V3 总计划其他事项沿各自里程碑，不作为本次第四轮的搭车范围。

## 6. 推荐方案的文件级清单

净变为**提案上限**，未经施工验证。图纸对已封顶文件另有净增 `≤0` 的约束；棘轮尚有数行余量也不能拿来替代图纸预算。

| 文件 | 当前 / 上限 | 预计净变 | 职责与声明情况 |
|---|---:|---:|---|
| `src/codist/ledger_time_view.py` | 207 / 400 | +8～24 | 声明内。确有两个使用者时加入“已写 seq 在指定前缀可见”等纯操作；复用现有 `visible_prefix/classify_suffix`，不另建时间算法。 |
| `src/codist/ledger_store.py` | 423 / 423 | 0 | 声明内。保留 `gate_view`、锁内缓存、物理头 CAS 和原有调用形状。A 不要求在此加入业务回调框架。 |
| `src/codist/dispatch.py` | 789 / 791 | −5～0 | 声明内。透传已取的 V，独立调用委托共同影响面判据，保留验链错误映射和 dry-run 数据源。 |
| `src/codist/arch_impact.py` | 1571 / 1571 | −3～0 | **声明外。** 将“选事件来源并按截止点固定前缀”放在现有 `point_verdict` 决策边界。保留 `evaluate_state` 与各点共用的判定。 |
| `src/codist/supervisor_wake.py` | 400 / 400 | −4～0 | 声明内。保留取消、future 回收、预算和 stop 的编排；把既有重复终态匹配委托给纯投影，腾出写后可见性分支。 |
| `src/codist/supervisor_recovery_projection.py` | 289 / 400 | +12～32 | 声明内。承接“同派工 ended 的身份、后缀分类、结算许可”的纯判断；不持锁、不操作进程或预算文件。 |
| `src/codist/review.py` | 2069 / 2090 | −8～0 | 声明内。改造 `command_tick` 既有循环，保留 CLI 校验、输出、无账本分支及错误码。 |
| `src/codist/review_channel.py` | 1373 / 1402 | −4～+14 | **声明外。** 复用失败记录选择、`_next_due`、attempt ID 与 backoff 格式；给锁内调用提供已验证材料和指定视图。若适用净零约束，则以 **0** 为硬上限，先消除重复的查重/选时职责。 |
| `src/codist/grant.py` | 249 / 400 | +15～35 | 声明内。保留可见投影，新增目标 seq 的物理后缀分类，复用历史撤销解析。 |
| `tests/test_ledger_time_view.py` | 6487 / 图纸不限 | +240～420 | 声明内。整合发现、登记、运行命中与负控；保留原精确门和矩阵。包大小另受宿主上限约束。 |
| `src/codist/closure.py`、`submit.py`、`supervisor_adhoc.py`、`scope_drift.py` | 1495/1500、720/720、399/400、398/400 | 各 0 | 前三项声明内，`scope_drift` 为既有授权越出。作为消费端和回归边界，不预授权新增修改。 |

A 的可行性取决于 `arch_impact` 和 `supervisor_wake` 能否通过**真实职责复用**做到净零。它也取决于含新增测试的完整 U=0 累计包能否送审。上次优先通道请求为 1,001,741 字符，距 1,048,576 只余 **46,835 字符**。最终应重建完整 prompt 实测，不能根据 Python 净行数估算放行。若需要删注释、叠分号、把逻辑挪进无关模块或漏送测试 diff，立即转 B。[图纸预算](drawings/DRW-0064.md#L32) · [棘轮基线](arch/ratchet.json) · [宿主长度实测](run/workers/306c41169b8e432bbe0917db50e55c89/01b-prompt-length-check.json)

## 7. 收敛测试矩阵与验收标准

以下均为**建议新增或明确修订的测试**。本调查没有运行它们。

| 测试名 | 应先暴露的真实失败 | 绿例与必须保留的反例 |
|---|---|---|
| `test_dispatch_impact_uses_request_prefix_once_and_resident` | 真 `once`、真 `start_dispatch`，隐藏新注册令 `major→none`，旧截止点错误启动 | 等号时新对生效；反向 `none→major`、隐藏首条 `arch@3`、无关后缀、陈旧准备头分别核对。拒绝时 runner/pool 未启动，requested、started、HEAD 与临时准备物符合合同。 |
| `test_reclaim_settles_only_after_ended_is_visible` | 真 wake tick，silent/kill 各跑一次，已退出且首次写 ended 后立即结算 | 重复旧截止点只存在一条 ended，active 与预算身份保留，冷却、停机计数为零；等号处只结算一次。再覆盖他人先写、非 timeout 终态、失联、暂停与冷启，真实进程只回收一次。 |
| `test_review_tick_rechecks_due_and_attempt_under_write_lock` | 真 `retry-due` 文件，通道钟 `10:16`、写者 `10:14`、到期 `10:15`，观察到提前请求 | `10:15` 恰写一条；通道钟落后而 W 已到期也能发现。两实例同 attempt、隐藏已请求、下一 attempt、耗尽、材料改变、批中断重试均作断言。计数时钟记录“锁内一次”，显式空串与非空、历史时钟和无记录分支保留。 |
| `test_revoke_reserves_hidden_recorded_seq_once` | 真 `GrantCli.revoke`/CLI 在同截止点撤销两次，物理链出现两条 | 第一次一条、重试零条；到屏障才显示 revoked；重复可见撤销仍按既有错误返回。不同 seq 共用凭证、异理由同键、`001`、歧义 legacy、无关后缀、并发两写者分别核对。 |
| `test_c01_original_receipt_is_required_for_real_transfer` | 当前真实转移包交给红证消费端，缺件或退出码不匹配必须被拒 | 独立夹具中真实目标失败原件、匹配 hash 及先后时序可过。当前绿、仅摘要、错断言、实现后取得的输出、同一鉴别器重跑都不可充当历史原件。只有找回原件才能给实际 C-01 出通过收据。 |
| `test_scope_drift_expansion_matches_authorization_and_bundle` | 用本轮真实差集，移去授权绑定、漏送文件、将实际路径冒列为声明内，均须报错 | 53 条声明、30 条实际、1 条有授权的声明外路径通过；额外未说明路径、受保护路径及历史批准用于另一对象均拒。当前正确披露本来即可通过，无须制造产品红灯。 |
| `test_write_entrypoint_registry_matches_exercised_edges` | 分别插入裸写、借别名裸写、只调用已有包装器的新入口、动态未绑定的回调、专用段写者遗漏 | 逐一报出未登记边或未执行边。合法全史诊断、物理 CAS、拒绝审计、`system.recovered` 专用写入有明确登记且通过。 |
| `test_decision_inputs_and_postwrite_effects_are_bound` | 分别用 P 替换影响面/收据的 V，锁外选 due 仅在锁内盖章，去掉 grant 后缀分类，隐藏 ended 后直接 settle | 每个变体应由对应**语义断言**杀死，即使写点数、方法名和 `gate_view` 调用次数完全不变。只因夹具文件名陌生而被 AST 拒绝，不算该语义负控通过。 |

**保留的基线。** 保留 C-01～C-08 原命令、原预期，AC-236 的九消费者、`[1] / [1,2,3]`、等号可见、单次锁内读钟、物理 CAS、四项全史回放与历史字节不变。保留原 25×4 的 100 个场景、`test_f01–f06`、`test_r2_f01–f04`、第三轮七项、真实可见 ended 的立即结算及显式 `--at` 反例。唯一已识别的相反预期是 `:3759` 对 `historical_barrier` 的**结算时机**；修订后仍须检查本拍原始盖章与读钟次数，并在到屏障时检查原先要求的冷却或 kill 结果。不得删掉该格、放松为多个结果任选、skip 或 expectedFailure。

**放行条件。** 真实红测有目标断言和原始输出；上述负控分别因预期原因被拒；生产根入口、写点/副作用与真实命中边精确对账；所有已披露基线红与同基线逐项比较；架构、棘轮、规则和完整累计包通过；独立官方复核 P0/P1 清零；F-05 按有效合同处置。C-02～C-08 的既往绿和七项测试的既往绿均不能单独满足这些条件。

## 8. 四禁区与止损条件

1. **PRD 与证据义务。** 四项技术修复可以沿现有 REQ-210/AC-236 实施。若要改变 C-01 的历史证据义务，需操作员决定并按正式版本程序处理。新的行为证据只能按产生时间登记。
2. **ARCH。** A 预计只用既有已映射模块。若必须增加模块、改变已有边或版本语义，应先单列设计、映射与 pin 影响。删除或推翻 ADR、删层或既有层间边、增删 technology 属操作员禁区。
3. **范围与预算。** 第三轮授权已经以“正式复核再次出现 P0/P1 或同类旁路”触发止损。seq 2144 的 `propose_pending` 与调查授权均不能充当第四轮施工授权。新增两条声明外路径应预先说明。缩范围、免 P2、提高 REQ-39 上限及超额棘轮均需对应权限。
4. **二次 argue。** 对同一争议再次 argue 时按 `BLOCK_VERDICT_CONFLICT` 提交操作员。对 `:3759` 应保留 AC、两条相反用例及其裁决轨迹，不以删除证据解决冲突。

**A 的停止线**是任一扩围探针证明存在清单外必改生产入口、无法在净行数内作可读实现、需要修改受保护对象或新增未登记模块、证据缺失仍要求写 verified、完整包无法送审，或下一次已授权的独立复核再出现同类旁路/P0/P1。届时保留失败证据，转 B 由督导重新定界。不连续追加补丁轮。[第三轮止损授权](dispatch/DRW-0064/T01/adjudication-third-bounded-structural-repair.md) · [本次调查裁决](dispatch/DRW-0064/T01/adjudication-hostreview-r3-astra-investigation.md#L31) · [四禁区](docs/roles/SUPERVISOR.md#L24)

## 9. 未决问题

1. **是否在督导裁定 F-02 相反预期、核清文件与送审预算后，另行授权方案 A 的一次有界修复？** 推荐 A，授权中写明扩围探针、声明外文件和一次复核止损线。若这些条件无法同时满足，维持冻结，转 B。
2. **若原机和可信备份均无法恢复 C-01，是否维持现合同冻结，或正式修订未来证据义务？** 推荐先按旧运行 ID 和已知摘要定点追索。现阶段 F-05 继续 open。F-06 的既有授权与披露可以由督导复核，不需要操作员为同一迁移再授权。