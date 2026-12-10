## 1. 总体结论

**有条件推荐“全部写入口统一收敛”。督导修订稿仍有阻断项，当前应停在方案定稿，T01 保持未受理。**

推荐新建 `ledger_write_tx.py` 承担普通业务写事务，由 `ledger_time_view.py` 持有纯时间与后缀规则，`ledger_store.py` 独占普通事件的物理提交。`_ledger_recover.py` 保留恢复特权。实施前必须补齐三件事：**旧 API 在运行时如何拒绝裸写，已提交事件如何在崩溃后找回完整副作用，隐藏的 `requested/started` 如何阻止真实 worker 启动。** 只修 `append` 调用点，三者都可能漏过。

本次只读检查时，账本有 2,151 条事件，尾哈希 `3227a9fd…fb689`。`codist.next` 判为 `dispatch`，T01 缺 `task.completed / task.accepted`。操作员 `01:47:51+08:00` 的授权覆盖调查和三方会审，影响验收的绕过须单列签批。本报告是方案意见，不能充当正式代码 HostReview 或实施许可。[操作员授权](/F:/codist/dispatch/M10/operator-authorizations.md:749)

## 2. 已证实事实与两稿勘误

| 项目 | 独立核对结果 |
|---|---|
| 输入与版本 | agy 原报告 SHA-256 与题给值一致。督导稿 SHA-256 为 `39475818e297ea7244a093135306a1b7f16884e116226eeb1d497736d25affab`。操作员计划与 `REMEDIATION-PLAN-V2.md` 字节相同。账本 seq 2021–2023 分别注册 PRD 54、ARCH 76、plan 43。0064 rev3 仍钉 53/75/42，0065 已于 seq 2065 关图。 |
| 写点规模 | 对 193 个 Python 文件及登记表独立做了 AST 核对。该表是 **56 项、55 项非零、60 个调用表达式、21 个文件**。既含业务包装器也含底层调用，不能据此推出有 55 个独立业务入口。生产源码和 `scripts` 中实际 `.legacy_stamp(...)` 调用为 **34**，agy 写成 41。另一个现有测试的 **59/65** 统计的是时间与写辅助调用，两个分母应分别保留。[写边登记](/F:/codist/tests/test_ledger_time_view.py:6383) · [另一套登记断言](/F:/codist/tests/test_ledger_time_view.py:4845) |
| 副作用统计 | 督导稿的 **174** 只累计命中写边、视图或构造器等条件的文件。同一审计 JSON 的全扫描 `side_effect_call_count` 是 **309**。扫描器只认七个方法名，连 `open("ab")`、`os.fsync`、启动进程都不在其中。174、309 和 agy 的“24 类”都不能作覆盖分母。[审计器的筛选和汇总](/F:/codist/run/root-convergence-supervisor-audit.py:46) |
| 已复现缺陷 | 第四轮原始探针哈希与 `blocked.md` 相符。11 个探针中独立确认为 **8 个**，即 P-01、02、03a、03b、04、05、06、07，其中 7 个在当轮八路径之外。P-08、09 观察到返回隐藏事实，未观察到重复追加。P-10 是 F-03 的子门证据。N-01–05 是后续源码发现，不能把全部相加写成“17 处均已独立复现”。[原始探针](/F:/codist/run/workers/e7d44c2abcd34ce39af1481a090860d5/r4-readonly-probes.out) |
| 两处源码误读 | `_record_review_fact` 的 `find_event` **在锁内**，问题是它走未验哈希、未切可见前缀的 `events()`，且只按对象查重。`_recover` 先扫描并验链，再按条件补当前段、记 `system.recovered` 或修 HEAD。agy 表中所称“坏 UTF-8/半行直接截断”和 `(truncated_from_seq, byte_offset)` 恢复键不符合当前实现。[事实登记](/F:/codist/src/codist/ledger_store.py:319) · [恢复实现](/F:/codist/src/codist/_ledger_recover.py:189) |

共同根因是**决策、物理追加、对外生效分属不同代码路径，系统没有强制三者引用同一次决定**。它能解释 F-01–04 和多数探针。仍有两个需要独立修的原因：N-05 是豁免匹配粒度错误，即便只有一个可见视图，同码两个 finding 仍会一起放行；两次独立文件写之间掉电，即便时钟完全正确，也会丢一次结算。[豁免实际循环](/F:/codist/src/codist/drawing.py:412) · [P2 落盘次序](/F:/codist/src/codist/submit.py:560)

## 3. 必须修改项

**P0-1　给事件和副作用规定同一个可恢复提交点。** 督导稿说“锁内追加账本、再写轻量 outbox”，仍有双写窗口。`note.closed` 持久化后、outbox 创建前掉电，事件只留下 `rows_sha256`，重启不能由哈希还原操作员选定的债表行。`milestone.closed` 也只有摘要，closure 投影还需要 `entries`、`previous` 和人工证据。当前 `closure.confirm` 只在 `appended=True` 时写投影，恰好说明重复调用未必能补文件。[P2 接受](/F:/codist/src/codist/submit.py:549) · [closure 投影内容](/F:/codist/src/codist/closure.py:1341) · [重入分支](/F:/codist/src/codist/closure.py:1453)

准出条件应写成：**任何已提交事件，其必要副作用要么可由已固化输入确定重建，要么在提交前已经有可持久寻址、可唯一绑定该事件的意图和字节。** 可复用既有事件摘要、不可变内容及操作键。需要单独清单时，先持久化清单，由已验证事件唯一选中它，避免两个文件互引哈希。目标写完而确认标记未写时，按事件身份、目标版本及内容验证重放。若现有事件确实无法建立唯一绑定，列为契约变更。rev3 明禁新增事件类型，不能暗加通用 `outbox.pending`。

**P0-2　真实执行和租约交接必须有独立的启动门。** `start_dispatch` 在同一锁内追加 `requested`、`started`，出锁就 `pool.submit`。adhoc 也在 `_start_tx` 后调用真实 runner。反例是生效前链上已有 `10:02` 屏障，`10:01` 的物理 `started` 追加成功，worker 已启动，而同截止时刻恢复器看不到它。修 `_poll` 只能管终态，管不到这次启动。两个事件之间、启动之前、进程已起但未记确认，这三个断点要分别可恢复。启动须绑定可见 `started`、`dispatch_id/run_id` 和有效租约。外部通道不能证明是否已启动时保留待核对状态，禁止盲目重发。[常驻启动](/F:/codist/src/codist/supervisor_wake.py:384) · [adhoc 启动](/F:/codist/src/codist/supervisor_adhoc.py:290)

`_handover` 当前先 `guard.rotate` 后追加事件，简单倒序又会留下“交接已入账、旧 key 尚可用”的窗口。应在仓外租约权威处按项目、目标会话和预期 epoch 预留交接，冻结冲突写，待可见且匹配的交接事件提交后幂等完成轮转。无事件的预留可撤销，有事件的预留只能完成或显式处理冲突。必须保住跨项目 session 唯一性、旧 epoch 失效和 key 不入仓这三项现有保证。[交接顺序](/F:/codist/src/codist/supervisor.py:320) · [跨项目检查与租约验证](/F:/codist/src/codist/supervisor_lease.py:354)

**P1-1　把“双视图”做成接口边界，并补齐多事件语义。** 冻结数据类中同时放 `physical` 和 `visible`，再要求 `decide` 自律，仍会重现 `registration_transaction.py:52`。元组里的字典也仍可变。推荐契约如下。

- 中央协调器在同一活锁内取得已验证物理链和物理尾 `(seq, hash)`。业务判定只收不可变的可见事件、判定时刻和已绑定输入。物理后缀仅交给中央的相关性、唯一性和冲突检查。`entrypoint_id` 绑定允许的事件、策略和权限，调用方不能任意选择宽松策略。
- 生效边界由物理链中真实的 0064 激活事件决定。生效后显式 `at` 在读钟前拒绝，正常写恰读一次锁内钟，`gate_at` 与盖章共用 `max(读钟值, 前驱前缀最大时刻)` 并保留精度。生效前沿用合法显式时点或一次注入钟。不能对所有后缀冲突都许诺“零读钟”，有些冲突必须先确定截止时刻才能分类。[时间规则](/F:/codist/src/codist/ledger_time_view.py:67)
- 分开记录锁外准备时的预期头和锁内实测物理尾。锁内现取一个 hash 再跟自己比较，不能防住准备期间的漂移。登记收据还须绑定同一候选字节、对象、revision、pins、actor 和一次性许可。现有 `consume` 的保护必须保留。[注册许可](/F:/codist/src/codist/registration_transaction.py:177)
- 角色及能力在返回幂等结果前核验。相同操作键还须验证语义相等，包括影响决定的对象、来源、payload 与因果绑定。同键异义、两个隐藏同写、同写夹有相关冲突都须有确定结果。唯一生命周期可拒绝撞号，隐藏同写可延迟，真正冲突要可诊断。`capability.denied` 限拒绝审计，`system.recovered` 限恢复器。保留现有 `grant.revoke` 对重复可见撤销的公开行为，或明确变更并测消费者。[现行后缀优先级](/F:/codist/src/codist/ledger_time_view.py:130) · [撤销契约](/F:/codist/src/codist/grant.py:185)
- 每个事件物理落盘后更新会话尾及可见前缀；第二个事件不能沿用第一笔之前的视图。多行 JSONL 写入有可恢复中间态。`requested → started`、图纸 `validated → activated`、裁决多事件都需给出部分成功后的唯一续步。隐藏结算在下一次正常 tick 或冷启动按新截止时刻重判，无须原 `Future` 或原进程仍在；不得直接把时钟拨过屏障。[图纸多事件入口](/F:/codist/src/codist/drawing_rituals.py:251)

**P1-2　封住底层、子门和归档调用方。** `Ledger.append` 内的 `prepare_append_payload` 仍吃全物理链，进而用隐藏的 `requested/started` 判生命周期前件。只改业务调用方和 `_approve_ratchet` 不够。`review_record_gate.gate` 又会经 `review_checks.document_policy_findings` 重新读账本。注册的 `tx.events` 改对了，这一层仍能另取事实。另有 `_LedgerHead.last()` 在缓存失效时写 HEAD，`closure.run_waiver_rerun` 会向**隔离副本**写 `ledger.path`。前者应登记为维护写，后者要验证目标确实是暂存根。把二者都按普通业务 `append` 计数会得出错误结论。[底层前件](/F:/codist/src/codist/ledger_core.py:352) · [注册子门重读](/F:/codist/src/codist/review_checks.py:988) · [HEAD 回填](/F:/codist/src/codist/_ledger_recover.py:109) · [隔离副本](/F:/codist/src/codist/closure.py:980)

`Ledger.append / append_planned` 可保留签名。受支持的生产调用只能路由到有明确入口与策略的包装器，未知或缺少有效事务许可的裸写应在运行时拒绝。历史种子走测试侧临时根夹具。`locked=True`、调用栈、环境变量、可自行设置的 `legacy_compat=True` 都不能授予写权。反例已在仓内：`dispatch/M9/ledger_task_event.py` 仍调用公开 `append`，不在 193 文件的扫描范围；生效前显式 `at` 本来就合法。无需改写历史脚本，须用隔离根证明该脚本不能借生产门面绕过前件。旧 `gate_view()` 三元组**不必立即改成不可解包对象**；新事务接口从首日起仅提供命名字段，旧调用存量逐批减至零，并在第六批明确退役或只读兼容范围。[历史 helper](/F:/codist/dispatch/M9/ledger_task_event.py:72) · [受支持 helper 的拒写行为](/F:/codist/scripts/ledger_task_event.py:35)

**P1-3　逐个所有者规定文件顺序、并发和重放。**

| 对象 | 必须写入方案的协议与反例 |
|---|---|
| 注册快照 | 锁外准备并持久化不可变字节，锁内复核候选摘要、收据和头后提交，最后发布可见索引。ARCH 的现行 `write_snapshot` 按 `id/rev` **允许覆盖不同字节**。照搬到锁外会出现 A 提交成功、B 覆写同版本快照后 CAS 失败。固定路径必须同内容幂等、异内容拒绝，并处理未提交占位。PRD、图纸、plan 要分别保存足以重建产物的字节。`OWNERS`、registry 和当前 plan 只按可见提交推进。[快照覆盖语义](/F:/codist/src/codist/arch_snapshot.py:50) · [图纸现行顺序](/F:/codist/src/codist/drawing.py:486) |
| P2 债表 | 同时迁移 `submit.accept_p2`、`review_debt.argue`、旧 pending WAL 的写恢复和只读投影。`_project_pending` 今天会把物理隐藏的 dispute 当 `argued`，即使没有新追加也会污染结果。重放按行身份与预期状态合并，保留其他人的更新及已清状态。[旧 WAL 消费端](/F:/codist/src/codist/review_debt.py:1111) |
| 预算、队列、adhoc | 它们各有账本外的命令和状态。只重放本事件负责的状态转移，按 `dispatch_id`、queue pin、epoch 或操作键做 CAS。延迟回放不能用旧 `budget.json` 覆盖后来的干预，也不能弹掉新队首。adhoc 的 finalize、镜像及 baseline 要保留到可见结算成功；失去原进程也要能续办。[队列出队](/F:/codist/src/codist/supervisor_queue.py:366) · [adhoc 清理](/F:/codist/src/codist/supervisor_adhoc.py:193) |
| closure | 固化证据字节、人工项及已验证摘要。相同关闭事件可见而投影缺失时应可补写；隐藏时不发布 `closed`。多个恢复者不能争写同一个固定 `.tmp`，旧事件的投影不能覆盖新版本。[closure 投影](/F:/codist/src/codist/closure.py:1341) |

现有锁边包括 `queue → activate → ledger`、`adhoc state → ledger`、`ledger → P2`、`ledger → lease runtime`。重放器再持 `ledger` 去拿这些锁，会造成反向等待、`busy` 或重试饥饿。应列出迁移期间每一条锁边。外部准备、全树扫描、评审、子进程和投影应用在账本锁外完成；短暂的提交复核必须说清使用什么不可变句柄、版本或协调锁。仅把 `_waiver_tree`、`_closure_tree` 移到锁外，无法防止文件在复核后替换。现存 `_approve_waiver` 和 `closure.confirm` 的锁内全树读取也不能留作“纯内存判定”。[P2 锁序](/F:/codist/src/codist/review_debt.py:1556) · [adhoc 锁序](/F:/codist/src/codist/supervisor_adhoc.py:222) · [锁内快照复核](/F:/codist/src/codist/closure.py:1389)

## 4. 建议修改项

- **覆盖表分三层**：公共入口、实际提交边、可观察副作用。分别登记 CLI、常驻、冷启动、管理工具和恢复特权，再建立映射。多个入口共用一个包装器时，运行时只命中一次包装器不能代表多个入口已测。允许逐场景填写有理由的 `N/A`。纠正把隐藏终态预期写成 `channel_cooled/killed` 的既有断言。[错误预期](/F:/codist/tests/test_ledger_time_view.py:3759)
- **先迁移一个纵向样例再铺开。** 用 `grant.revoke` 验证中央门能同时处理截止时点、隐藏同键、真实物理尾和旧 CLI 错误语义。N-05 单列为“同码不同 finding 身份”负例，不以“已经过 write_tx”核销。
- **把实际运行的评审器也钉入证据。** `_snapshot_code_dir` 归档的是 `commit or HEAD`。记录 dispatch 时的 `code_commit`，核对快照中确有链接化改动，再验证两通道能在只读根打开正确的 diff 和 brief。单报 prompt 大小或进程退出 0 都不足以证明拿到了材料。[评审器快照](/F:/codist/src/codist/review_channel.py:769)

## 5. 可接受项与合法性

- **模块归属**：接受督导推荐的 `ledger_write_tx.py`（`ledger/io`）。纯时间、策略计算和结果类型留在 `ledger_time_view.py`；外部副作用的具体应用留给各资源所有者。存储层通过窄的内部提交接口调用物理写，避免 `ledger_store ↔ ledger_write_tx` 运行时循环。`_ledger_recover` 对 `Ledger` 的反向引用现为 `TYPE_CHECKING`，不能作为业务事务放入恢复模块的理由。[现有依赖](/F:/codist/src/codist/_ledger_recover.py:17)
- **ARCH 路径**：`arch.module.provisional` 当前 payload 只声明 `module/layer/reason`。完整性检查另查 ARCH `modules` 的 `existing`；施工期容许已落盘 `planned` 也要求其在 `target_state`。单发 provisional 不能得到严格 `arch check` 全绿。优先由有权角色按注册流程规划、转正并评估图纸重钉。若该流程实测受阻，再单列具体门码、影响、期限、补登人和拍板记录。T01 worker 的 `arch/**` 禁写与新增模块未声明是两件事；普通超声明须披露，禁写或改契约须另行处理。[完整性判定](/F:/codist/src/codist/arch_model.py:90) · [provisional 形状](/F:/codist/src/codist/ledger_shapes.py:343)
- **C-01 推荐一次性 operator override**。当前 scope 闭集无 `red_evidence_waiver@1`。原验证器查原始输出、退出码、报告及收据哈希、早于实现的 mtime，常驻入口遇错直接暂停。新增通用 grant 会扩大长期授权面，单发 override 又不会自动通过这个门。最小做法是保留机器结果 `missing/open`，在**签批的验收例外**中绑定 T01/rev3、C-01、原命令、原 SHA、受审包、一次性用途、债务与签批引用。若需要机器消费，只在验收决策处返回独立的 `operator-waived`；必须验证可见授权及精确绑定，不能写 `red_verified`。另测 scope 不会被图纸解冻等旧消费者宽匹配。没有这条可核验路径时，T01 继续待裁决。[红证验证器](/F:/codist/src/codist/worker_receipt.py:381) · [常驻暂停点](/F:/codist/src/codist/supervisor_wake.py:312) · [override 宽匹配反例](/F:/codist/src/codist/drawing.py:278)

## 6. 最终推荐架构与分批顺序

保留“准备批 + 六个串行实施批”。**把真实写入口试点提前，把所有不可逆消费者与其生产者放在同一批准出。**

| 批次 | 交付与准出 | 回退点 |
|---|---|---|
| 0　基线与评审通路 | 排空，冻结 WIP、账本头、受保护文件及 `2246982d` 累计基线。提示词链接化单列两文件，按 `01:12:36` 的范围验证大型 baseline、小型 baseline、delta、完整 `evaluate()` 与两通道可读性。 | 前置工具独立回退，保留累计基线及既有失败报告。 |
| 1　中央事务与一个真实入口 | 建纯域规则、私有提交许可、深只读业务视图、物理 CAS、恢复分类。先接 `grant.revoke`；过并发、前后生效边界、旧调用拒写、旧链回放。 | 只在隔离根切换。持久格式与旧读者兼容方可回退代码。 |
| 2　注册、授权与快照 | 一起迁 `registration_transaction`、PRD、ARCH、milestones、图纸注册及底层审批、收据子门。覆盖 P-04/08、N-01/04/05、同 revision 异内容争用、快照或投影缺失后的重启。 | 未提交准备物可丢弃；已提交快照以原摘要恢复，保留注册事件。 |
| 3　图纸生命周期与队列 | 迁激活、关图、重开、amend、精确豁免、队列 admission/出队。验证多事件部分成功、隐藏激活不出队和旧队首 CAS。 | 停新领取，重放到明确水位；不得回放旧队列整表。 |
| 4　派工、提交、评审、P2 | 将 `dispatch`、`supervisor_preview.custom_dispatch`、常驻/adhoc 启动端、`worker_runtime` 与 `submit/review/review_channel/review_debt` 按调用链迁入。准出须见隐藏 `started` **零启动**、review tick 同时点去重、P2 新旧 WAL 均可恢复。 | 保留运行身份、请求和外部回执；未决启动先核对。 |
| 5　督导恢复、租约与收口 | 迁 wake 终态、预算、裁决 journal、lease、adhoc finalize、冷启动及 closure。分别验证 event 已落但 HEAD/投影/确认缺失，旧 lease 竞争及晚到回放。 | 先冻结写入，完成或隔离 pending；已有事件、已轮转 epoch 及已启动任务只向前协调。 |
| 6　退役与总验收 | 清生产裸写和 `legacy_stamp` 旧路，核对入口映射、真实副作用覆盖、基线差分及正式累计 HostReview。 | 已产生新持久事实后，仅可回退到能读该事实并完成 pending 的版本。 |

**OP-00–09 对照裁定**

| 原包 | 对本次的处置 |
|---|---|
| OP-00、01 | **吸收**零写基线、恢复依赖闭包和干净 checkout 快检。**保留** OP-01 独立恢复包及 V3 对抽取未验收 T01 的限制。 |
| OP-02 | **吸收** `backoff` 同视图接缝及宿主快照隔离验证。`channel_argv_guard`、`review_host`、去动态化及 POSIX 探针仍按原包验收。 |
| OP-03a/b/c | **保留**债务按图去重、历史/当前分流，影响面的“候选→登记→解阻”，以及历史治理队列。本次修 P2 重放或传入可见视图，只核销对应接缝。改 pin 时实际执行 03b。 |
| OP-04a/b/c | **吸收**闭包需要的时间语义及精确豁免绑定。普通 claims 路径已有 0065 交付记录，独立引用。`cases` 暂存隔离须另证；编码、候选隔离、wait/TEMP 保留原归属。 |
| OP-05、06 | **吸收**新增写边和 AST 指纹防回退。单文件二次分配、隔离白名单、编审三级 diff 规约分别保留。否决以全仓禁用所有 `exec` 或统计分号总数代替原计划。 |
| OP-07a/b、08a/b | **吸收** 08a 在队列 admission 上的锁内复核。导航、条件性 prescreen、完整修复插队及动态恢复、观察式选测暂留原包；一次队列测试不能核销这些包。 |
| OP-09a/b/c | **延期到各自准入条件**：外部双里程碑 E2E、0064/M10B 收口、M10C 三卡。否决用 T01 专项绿或本报告提前关闭任何一项。 |

以上按操作员计划原义以及 V3 的执行修订划分。[统一计划](/F:/codist/docs/codist_optimal_remediation_plan.md:45) · [V3 执行修订](/F:/codist/docs/REMEDIATION-EXECUTION-V3.md:20)

## 7. 仍需操作员拍板

1. **实施范围与 ARCH 路线。** 推荐批准独立 `ledger/io` 模块及上述分批边界，先走正式映射。若阻断，以具体失败证据签一项限时例外，不能复用第四轮八路径授权。
2. **C-01 一次性验收例外。** 推荐签一次范围精确的 `operator-waived`，保留原 SHA `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406` 和缺件事实。通用 schema 延后到出现第二个真实用途再议。[历史记录](/F:/codist/dispatch/DRW-0064/T01/report.md:49)
3. **B74 准出及复跑权限。** 推荐批准在隔离副本重建基线、执行全量差分。第四轮明确禁止当轮跑全量，新的实施裁决需写明替代准入和执行环境。[第四轮验收边界](/F:/codist/dispatch/DRW-0064/T01/adjudication-fourth-bounded-repair.md:84)

## 8. 不可绕过的安全底线

历史事件字节、哈希链、原始收据及正式评审记录保持可验。历史缺件按缺件登记。隐藏授权不能放行，隐藏终态不能结算，隐藏启动不能执行。锁外准备物、孤儿 outbox、过期租约和调用方自报身份均不能成为授权来源。硬禁写、注册许可、旧 epoch 隔离和逐例棘轮不得靠改校验器、伪造通过或退回旧写者解除。只有完整、哈希绑定的累计包及有效独立报告可以进入正式验收。

## 9. 已跑检查与督导复跑清单

**本次已跑** `codist.next`、`codist.rules check --root .`、`codist.ledger verify --full`、`--schema`、`--payload-limit`。后三种账本校验及规则检查均退出 0。当前封套 11 字段、47 类、2,151 个事件，payload 上限 4,096 字节。另以只读 AST 和文件哈希核对了上文数字。按 reviewer 规则，本次未运行 unittest、故障注入或 HostReview，未写仓库或 Git，未派工、未启动子代理。

**督导实施后必须复跑：**

1. 按 **0064 rev3 注册机器块**原命令跑 C-02–C-08，覆盖 AC-236 四个 case、九类消费者、三条恢复路径和公开 API。C-01 单列。补跑 F-01–04、P-01–10、N-01–05 对应真实入口，区分当前实测与历史探针。[注册图纸](/F:/codist/drawings/DRW-0064.rev3.json)
2. 专项加入同截止时刻重入、隐藏同键及异义、准备后推进头、同 revision 快照争用、跨进程锁争用。故障注入覆盖意图持久化、事件 fsync、HEAD 更新、每个目标替换、确认标记、进程启动及租约轮转的前后。每个断点冷启动两次，核对事件数、文件字节、epoch 和实际执行次数。
3. 跑 `{python} -m codist.arch check arch/ARCH-0001.md --root .`、规则和三种账本校验、棘轮/指纹及受影响恢复、注册、评审桥套件。便携性在 Git 树用 `codist.portability check --all --root .`，在导出副本用 `--paths-from`。验证真实导入的 `code_root/code_commit`，以及 Codex、agy 均能读取链接所指字节。
4. **B74 按结果逐项比对。** 已有记录为 4,689 项、248 failures、41 errors、3 skipped，不能当作新实施基线。对同一解释器、平台、依赖、测试集合和 TEMP/ACL 条件下的修前 WIP 与候选运行 `{python} -m unittest discover -s tests -t .`。比较测试 ID、结果类别和失败原因，检查测试消失、新 skip、failure 变 error、同 ID 换成新错误。受影响契约专项必须绿；历史无关红逐项留债。旧数字或净失败总数持平都不足以准出。[B74 原记录](/F:/codist/docs/TODO.md:48)
5. 最后核对累计 diff、实际写集、受保护文件零漂移，生成正式累计 HostReview `@2` 并经 `codist.review check` 验真。**P0/P1 为零、剩余 P2 有可复核归宿、C-01 签批与机器结果分别可见**，三项同时成立，才具备把 T01 交督导验收的条件。