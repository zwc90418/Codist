# DRW-0064/T01 第二轮修复后新 findings 独立只读调查

## 1. 结论

**NO-GO。六条 finding 均成立，维持 P0=0、P1=3、P2=3、P3=0。** T01 尚不具备受理条件，PR #6 不宜合并，T02 继续冻结。推荐方案 A：先追索 C-01 原件，同时把三个 P1 收敛到同一条可验证的入口契约；待范围、预算和授权明确后，再决定是否施工。

| Finding | 判定 | 严重度 | 决定性事实 |
|---|---|---:|---|
| F-01 | 真 | P1 | 隐藏的 `task.accepted` 能使历史任务选中 `legacy@1`；隐藏的 `milestone.closed` 也能使未到日历期限的债务提前逾期。 |
| F-02 | 真 | P1 | 恢复按旧时点选图，激活按写者有效时间落账，随后仍按旧时点重读。同一次恢复可重复追加激活，也可能调用错误分支。 |
| F-03 | 真 | P1 | `begin_code_review` 虽已持锁，仍把物理全链送入收据检查。地基生效前的合法显式截止点足以复现。 |
| F-04 | 真，另有两个同构命令 | P2 | `waive` 两个写分支都吞空串。`request` 与有到期项的 `tick` 还经共用 `_append_event` 吞空串。 |
| F-05 | 真，限于当前证据包 | P2 | 旧记录有原运行、目标断言和 SHA-256。本机可读候选未命中。当前首条门禁记录明确为退出 `0`。 |
| F-06 | 真，规则为 R16 | P2 | 工作区审计与行级写权的生产消费者集中在 adhoc。现有导入是跨组件的私有依赖；未发现由该边构成的现行静态环。 |

**证据边界。** 本次逐字节核对了累计包的 28 个成员，即 27 个变更路径和 934,371 B 的 `task.diff`，长度及 SHA-256 全部匹配。正式报告文件在本会话直接读取被拒，故报告摘要 `941b3c3b5985d6483fab550b14a1824d781d4b52a2f402003a2acb9b92512284` 由桥回执和宿主事后核验日志交叉确认。回执为 `completed / ok=true / exit_code=0`，报告结论为 `fail`。以下六项另以源码、夹具和证据文件独立核验。所有测试结果引用旧收据，本次仅作静态阅读，未运行测试或项目命令，未写文件、账本或 Git，未启动子代理。[桥回执](../../../dispatch/DRW-0064/T01/review-result-1.json) · [宿主核验日志](../../../run/workers/e50fd880c2ef44d2982462b03c9b8868/03-post-hostreview-verify.out) · [工人收据第十节](../../../dispatch/DRW-0064/T01/receipt.md:163)

**版本口径。** T01 的注册合同是 DRW-0064 rev3、PRD rev53、ARCH rev75、plan rev42。账本 seq 1903、1906 可对齐该 ARCH 与计划，seq 1925 激活本图 rev3。工作树最新注册材料已是 PRD rev54、ARCH rev76，seq 2023 的计划和 seq 2028 的 DRW-0065 激活属于后续链。本报告以 T01 的 pin 判断验收，以最新注册状态判断将来升版的影响。seq 2136 的 `proposal.decided` 授权转调查。[T01 图纸](../../../drawings/DRW-0064.md:3) · [AC-236 注册快照](../../../prd/PRD-0001.rev53.md:7169) · [督导裁决](../../../dispatch/DRW-0064/T01/adjudication-hostreview-r2-astra-investigation.md)

## 2. 逐条证据

### F-01　收口重判消费隐藏验收与关口事实

**调用链。** `closure.check:1346 → _collect:1114 → _events:122 → verified_events → _collect_fixed:1139`。`confirm:1395` 走同一个准备入口，锁内 `settle:1404` 校验物理头和输入快照，`:1412` 算出提交时刻，`:1418 → recheck:1146` 却再次把捕获的整条 `events` 交给 `_collect_fixed`。后者在 `:1171` 提取受理依据，`:1172` 绑定红证，`:1173` 选择 L1 策略，`:1205` 生成双栏。另一支为 `:1175 → check_debt_tables:711 → closed_milestones:721 → is_overdue:766/794`。独立 `closure_debt.check:408` 已经截前缀，未覆盖这条里程碑收口调用链。[收口准备与重判](../../../src/codist/closure.py:1114) · [受理依据提取](../../../src/codist/closure_policy.py:219) · [L1 选策](../../../src/codist/gate_pairing.py:190)

**最小反例。** 取现有 `build_root(red_control=True)` 的 `@2` 任务，C-01、C-02 为同命令，当前复跑均为干净退出 `0`，缺当前策略所需的修前红依据。按 seq 排列为 `10:00 可见前件 → 10:02 无关屏障 → 09:59 同任务、无 basis 的 task.accepted`。在 `10:01`，任务本应为 `unaccepted`，保留 C-01 gap。实际 `key in task_bases` 为真，`ver < 7` 且 `basis is None`，选中 `legacy@1`，可记录 `pair_id=C-02` 并消掉 gap。其余门全绿时，历史时点的 `check` 可从 `2` 变 `0`，允许历史显式时点的 `confirm` 可追加 `milestone.closed`。债务反例把第三条换成另一里程碑 `M2.closed`，给待检 M1 配一条锚在 M2、日历期限尚未到的合法债，结果方向相反：凭空增加逾期 gap。历史 `@7+` 不满足上述 legacy 分支。[既有正反夹具](../../../tests/test_milestone_close.py:264) · [债务到期规则](../../../src/codist/debt_due.py:124)

**修复落点。** 把传入收口判定的前缀在 `_collect_fixed` 共同边界定下来，准备阶段用准备截止点，锁内用实际提交截止点。L1、红证绑定、债务、裁决、豁免、双栏、`closed`、图级汇总和计数共用它。物理头单独保留给 `:1125` 的快照一致性和 `:1407` 的 CAS；把 `:1212` 的 `ledger_head` 换成可见头会使有无关后缀的合法确认反复重试。若门时推进使证据依赖变化，回锁外补取，再复核。时间计算继续归 `ledger_time_view`，无需在 `gate_pairing` 和各债表分别发明过滤规则。

同截止点重入先用可见证据独立算出可关闭结论，再按同里程碑、兼容摘要和原提交身份识别自己的既有写入；精确重放零追加，冲突后缀拒绝。保留可见历史 `@1–@6` 的 legacy 配对、既有 digest 兼容和合法的新证据重判。`drawing-summary` 本身没有 `--now`，是全史摘要；受影响的是带截止点的 `check/confirm` 内嵌摘要。地基生效后的正常提交若有效时间已覆盖物理头，也应照常成功。**把握高。** [CAS 与确认](../../../src/codist/closure.py:1404) · [同截止点现有断言](../../../tests/test_ledger_time_view.py:4466)

### F-02　adhoc 恢复选图、追加和重读分属两个时点

**状态与反例。** 写类 adhoc 经 `draining → drained → running → awaiting_confirm`，确认令牌匹配后 `confirm:351` 写 `idle + resume_pending`，并钉 `confirmed_dispatch_id`、`resume_base_seq`、预期图和任务。`guard_tick:399 → resume_once:370` 持状态锁。设已登记且未关的恢复目标为 A@1，观察前缀的活动图为 B，或没有活动图，基线后没有目标任务进展。物理头有 `10:02` 屏障，当前 tick 回拨至 `10:01`。`:374–379` 按 `10:01` 决定恢复 A，`append_planned` 另取账本锁，地基生效后盖 `10:02`，随后 `_events(moment)` 仍看不见 A。若前缀有 B，`:382` 可对 B 调 wake；若没有活动图，`:387` 可误入 design/queue。没有匹配进展时 `:390` 保留 pending，下个同截止点 tick 可再次追加 A。开放图分支的 `_has_progress:367` 认目标任务或派发，单独激活 A 不代表恢复完成。[恢复状态机](../../../src/codist/supervisor_adhoc.py:351) · [追加与门时](../../../src/codist/ledger_store.py:149)

**修复落点。** 恢复操作的逻辑身份取现有确认派发、基线 seq、目标图 ID/rev，以及已钉任务；匹配激活时核验基线之后的事件与中间切图、关图、升版。当前追加没有持久化的“恢复键”。普通 `activation.activate:136` 搜全史首次同图同版，直接改调它会破坏合法的 `A → B → 恢复 A`。[普通激活语义](../../../src/codist/activation.py:104) · [现有切图恢复用例](../../../tests/test_supervisor_adhoc.py:1251)

沿用 `状态锁 → 账本写锁`，锁内重读确认身份、观察前缀、门时前缀、物理头，重判 pin、关闭状态和基线后进展。同键激活仅在观察后缀时，保持 pending，零追加、零回调、零计数；冲突目标拒绝或重新计划。对本次新追加取得真实事件，按提交点核对结果。尤其是宿主的 `refresh/run_wake/run_queue` 闭包捕获旧 `at`，因此若它们尚读不到本次写入，应先返回 pending，等可见 tick 再执行。账本锁不跨这些回调；跨锁阶段重新核对头或使用原 `expected_head`。已经追加但尚未来得及写状态的崩溃重试，也只能推进一次。继续支持新可见修订优先、空队列、已有 wake packet、阻塞回调及普通同点恢复。**把握高。** 与 F-01 同属可见性边界失守，F-02 另有跨锁选图和恢复计数问题。[既有锁序](../../../src/codist/supervisor_adhoc.py:249) · [宿主回调绑定](../../../src/codist/supervisor.py:385)

### F-03　公开提交入口用全链验证 worker 收据

**调用链。** `begin_code_review:683` 要求 supervisor、`status=completed` 且尚无报告，返回 `reviewing` 和 `code:<dispatch_id>`。`:689` 取得账本锁，`:690` 却传入 `_events(store)` 全链。`register_code_review:669–679` 检查显式时间、制品和登记键，再由 `_receipt:195–205 → dispatch_events / _require_success / require_receipt_for_submit` 验证生命周期并追加 `review.requested`。登记绑定还包括规范化制品路径与 SHA-256，同一 review ID 换包必须拒绝。源码中常驻生产路径直接调用 `register_code_review`，公开包装器另有合同、制品和接线测试直接调用。[公开 API 与登记](../../../src/codist/submit.py:642) · [收据判据](../../../src/codist/submit.py:188)

**最小反例。** 地基生效前，合法包和匹配收据齐备，`requested/started` 在 `10:00` 已可见，后接 `10:02` 屏障和原始时间 `09:59` 的同派发成功 `dispatch.ended`。调用 `begin_code_review(..., at=10:01)`。正确前缀缺 `ended`，应沿现有 `E_FIELD_MISSING` 拒绝并保持零追加。现实现可取得 `returned / exit_code=0`，登记评审并返回 `reviewing`。地基生效后显式 `at` 已有独立拒绝；合法无参写在有效时间覆盖终态时应成功。

**修复落点。** 两入口共用一个持锁登记契约。公开包装器校验显式参数后取得 `gate_view`；常驻路径传入自己在 `supervisor_wake:321` 已取得的同锁视图，保留制品摘要、活动图和派发漂移检查。`_receipt` 与可复用请求的业务匹配只吃 `visible`；物理历史只查同键、冲突与 CAS。隐藏同键不得让 `request is not None` 跳过首次包校验或提前返回 `reviewing`。不重入账本锁，不为登记再读一次钟。`accept_code:699` 还有全史读：公开无截止点的只读调用要保兼容，常驻路径内参与 `task.completed/accepted` 写入的校验则应消费调用者已经钉住的视图。收据的三轴、目标、成功终态、制品 hash 和报告 hash 校验均须保留。**把握高。** [常驻登记与验收](../../../src/codist/supervisor_wake.py:320) · [双入口载荷合同](../../../tests/test_m10_dispatch_wiring.py:1019)

### F-04　`review waive` 丢失显式空参数

`review.py:169` 未传 `--at` 得 `None`，传 `--at ""` 得 `""`。在合法身份、授权、版本、到期日和全新对象下，`:1649` 将空串改为 `None`，`record_waiver → _record_review_fact:320` 因而允许写入。`:1658` 的备用写分支也有相同转换。现有 `argue` 回归明确测了空串拒绝、错误码、全树字节不变和省略参数成功，但只走 `argue` 自己的传参链。[豁免写入](../../../src/codist/review.py:1644) · [存储层先验参再去重](../../../src/codist/ledger_store.py:311) · [argue 回归](../../../tests/test_ledger_time_view.py:1224)

**最小修复是透传原值，并同时修复已证实的同构写入口。** `review request → _land:1692` 和有 due 项的 `review tick:1338` 最终都在 `_append_event:714` 做 `at or None`。测试须让 tick 真有待登记项，否则空列表也能“通过”。地基后空串和合法非空显式时刻都应拒绝，包括已有同键；省略可写。地基前合法的带偏移时刻继续可用，空串走现有格式拒绝。另查到 `prd confirm:673/725/574` 也合并空值，但它首先形成签名业务时间，重签才经 `append_planned` 写事件，应按签名合同比对，不能直接套用 `review waive` 的结论。报告展示用的 `AT_UNSPECIFIED` 也不属于账本写入。**把握高。** [共用写函数](../../../src/codist/review.py:705) · [PRD 重签时间语义](../../../src/codist/prd.py:512)

### F-05　C-01 原红证在当前包中缺失

旧 `blocked.md:86–98` 把首轮绑定到运行 `d0f2261c99c14787b4b225def0afbf2a`，记退出 `1`；`:158` 给出目标断言 `PayloadSchemaError not raised`。旧收据的原件摘要为 `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406`。此次核查了以下明确位置：

- 原运行的 `run/workers/d0f2261c99c14787b4b225def0afbf2a/C-01-unittest.out` 和任务归档 `dispatch/DRW-0064/T01/run/C-01-d0f2261c-unittest.out`。
- 旧记录点名的 `6bf3dec657394612a55055a2d0d5311d`、`6018d7f25d3a4edda9059280861ee617` 两个 worker 运行目录，以及本机传输副本中的对应位置。
- 在 `run/` 与本任务目录按 C-01、红测等候选文件名筛选出的 **3,195 个可读输出**，逐一核对摘要，零命中。遍历有 160 个目录或文件访问失败，原机及其备份仍有找回可能。

当前 HostReview 运行的 `gate-results.json` 首项确实是 `exit_code=0 / C-01-current-green.out`。`gate_receipts:55` 检查数量、命令、退出码类型与输出字节；因此“8 条可解析”可以与“C-01 缺红证”同时成立。真正消费红证的 `_verify_red_evidence:381` 还核对预期退出码、报告记录、原始输出、收据摘要及先于实现的时序。**把握高；原机是否仍存原件未知。** [原运行记录](../../../dispatch/DRW-0064/T01/blocked.md:86) · [旧收据](../../../dispatch/DRW-0064/T01/receipt.md:34) · [当前门禁记录](../../../run/workers/e50fd880c2ef44d2982462b03c9b8868/gate-results.json:1) · [红证消费端](../../../src/codist/worker_receipt.py:381)

**处置顺序。** 首选从原机运行目录、归档或带来源元数据的备份取回原字节，连同命令、断言、原运行和可信时序核验。仅摘要相同而时序已不可核，仍须列明缺口。若找不回，可在授权的隔离环境固定实施前快照、对应窄断言与当前实现，重做一组有当日时间和新摘要的红绿对照，补证行为；旧 C-01 继续标缺。把当前绿输出改名、把 `0` 改成 `1`、据旧表重造 stdout、倒填 mtime 或账本都会破坏证据链。

REQ-185 要求操作员先授权性质评审，再独立授权豁免。当前机器白名单仅有 `E_RUN_DEBT_EXPIRED`、`E_TEACHING_MISSING`、`E_REVIEW_DEBT_UNCONSUMED`，且硬门要求原证可核、L1 绿、未解 P0/P1 为零。**当前 C-01 缺件不能直接消费为 `evidence.waived`。** 即使操作员决定豁免某项 P2，其效果也不等于 worker 红证门通过。若确需改变验收义务，应走正式合同变更并保留旧版缺件记录。[豁免范围与硬门](../../../src/codist/evidence_waiver.py:16)

### F-06　工作区审计职责落入绘图激活模块

`activation.py:156/165/170/202` 分别承担注册制品保护目标、文件哈希、任务声明及行级写权解析、受保护对象指纹。生产调用定位为 `supervisor_adhoc.py:127/135` 的保护目标，`:148/153` 的文件哈希，`:152/189` 的基线及 owner 交接指纹，`:259/294` 的首次授权与锁内复核。`activation.py:204` 还向上借用 `supervisor_loop._is_link` 判断祖先与叶节点的 symlink/reparse point。ARCH rev75 把 `activation` 放在 `ownership/service`，把 adhoc 和 loop 放在 `supervisor/service`。同层导入可通过层检查，无法证明职责归属正确。[实现](../../../src/codist/activation.py:156) · [实际消费者](../../../src/codist/supervisor_adhoc.py:127) · [ARCH 映射](../../../arch/ARCH-0001.rev75.md:1959)

**触发与影响。** 单独改变 adhoc 的工作区保护或行级授权规则，便要修改绘图激活模块。静态导入中未找到 `supervisor_loop → … → activation` 的回边；若为迁移再让底层导回 adhoc 协调器，则会引入反向依赖。F-06 是可复核的 R16 问题，未据此判定已有运行故障。

**最小职责迁移。** 将上述四个函数、`_REGISTERED_SPEC` 和紧邻的工作区快照职责放在同一 supervisor 工作区服务。协调器保留状态机、最终授权裁决及锁内复核；新服务不导回协调器或 loop。链接检测可复用 `supervisor_lease.py:62` 已有的等价 stat 谓词，提供稳定入口，并保留 loop 既有调用面。`activation.registered_contract` 仍有 `ledger_view` 消费，不应随这批函数搬走。直接回填 `supervisor_adhoc.py` 仅余 1 行，容不下这组职责。**把握高。** [链接谓词](../../../src/codist/supervisor_lease.py:62) · [既有注册图消费者](../../../src/codist/ledger_view.py:8)

## 3. 共同根因与门禁失效链

F-01 至 F-03 的共同机制是：**一个函数已持锁、调用过时间地基或登记过写点，后续业务判据却仍可拿到另一份事件集合。** F-01 拿物理全链算受理，F-02 把旧观察授权与新写入时刻拼接，F-03 绕过常驻路径的前缀构造。F-04 在到达地基之前丢掉了“显式传入”这一事实。F-05 是原证传输缺口，F-06 是模块归属问题，各自需要独立判据。

现有门有四个具体盲区：

1. **25×4 按手列路径计数。** 现有矩阵有 `closure.confirm`，但其历史屏障是无关 note，夹具预期成功；有常驻登记，却无公开 `begin_code_review`；adhoc 有 start、readonly_end、write_finalize，却无 `resume_once`。上一轮调查第 175 行其实已点名 `resume_once`，说明旁路被发现后没有转成阻断用例。[矩阵定义](../../../tests/test_ledger_time_view.py:4672) · [上一轮调查](../../../dispatch/M10/investigation-t01-hostreview-r1.md:175)
2. **隐藏事实测试缺少“事实能改变哪个入口决定”的绑定。** 已测 `evidence.waived`、重开、关 note、grant、`finding.adjudicated@2`，其他测试也涉及 `dispatch.ended`。它们未验证“隐藏 accepted 改 L1 策略”或“隐藏 ended 满足公开提交收据”这两条因果链。[隐藏事实用例](../../../tests/test_ledger_time_view.py:4707)
3. **AST 门登记的是调用表达式。** 写点集合关注 `legacy_stamp/append_planned/write_time/gate_time/gate_view` 五个名字。当前精确匹配为 56 个不同表达式、62 次出现，时间源是 97/98。`resume_once` 的错误调用本身就在登记表；普通 `append` 的上游把哪个列表传给 `_receipt`，以及 `at or None`，均无需新增一次时间比较。[扫描范围](../../../tests/test_ledger_time_view.py:91) · [计数断言](../../../tests/test_ledger_time_view.py:4840)
4. **C-01–C-08 的绿灯各有边界。** C-02/03 验写时钟和历史前缀，C-04/05 验九类消费者及回放，C-06–08 运行已有套件。它们既不自动发现遗漏的公开包装器，也不能复原跨机丢失的红证。层检查同样不会因为两个 `service` 模块按错误职责分工而报错。

**建议增加一条入口契约。** 凡公开 API、CLI、tick 或恢复路径能写账本或产生可推进的状态，都要登记其实际写点、正向前件、观察截止点、锁内有效时刻、业务幂等键及冲突处理。**允许推进的每个前件，都必须来自该决定指定的同一连续可见前缀。** 物理后缀限用于完整性、CAS、拒绝冲突、抑制重复。观察点与提交点不同，必须显式重判两者之间的相关变化；不能靠推进观察钟取得原先缺失的前件。精确重放必须先独立满足该入口的可见前件。外部显式时间要原样到达验参边界。

门禁同时比对“实际写点及其公开调用方”“入口登记”“真实入口测试”三份集合。新增裸写、包装器、未绑定的正向事实或没有锁内复核的入口都应使门失败。时间解析、连续前缀及后缀分类继续复用已有地基。[连续前缀与后缀分类](../../../src/codist/ledger_time_view.py:94) · [持锁视图](../../../src/codist/ledger_store.py:169)

## 4. 方案 A/B

| 维度 | A　先取证，再做一次有界结构修复（推荐） | B　保持冻结，只取证并重拟交付 |
|---|---|---|
| 根因关闭 | 三个 P1 共用入口契约；补齐 F-04 同构路径；F-06 按职责拆分。F-05 独立验真。 | 可解决原件来源问题，保留已查明的软件缺陷，当前 T01 继续 NO-GO。 |
| 写集、架构 | 以 §5 为预算。一个新生产模块需登记既有层，重核 T01 pin、声明及累计包。 | 当前生产写集为零。若旧证无法恢复，由操作员决定是否正式重拟证据义务。 |
| 回归风险 | 历史同点重放、恢复 A@rev 和常驻收据是主要风险，§6 给出对照。 | 当前运行行为无变化；后续新图仍须承接全部未结 finding。 |
| 代价 | 需第三轮单次授权、架构及图纸准备、定向回归和一次零改动官方复核。 | 眼前成本较低，冻结持续。不能用原件调查完成来代替软件修复。 |

推荐 A 的前提是先确认原证处置路径，且下面的预算能通过静态预演。若任一前提不成立，选 B 比再做一轮无法受理的修复成本更低。

## 5. 推荐方案的文件级清单

以下为**施工预算估算**。当前行数按工作树物理行统计，封顶文件另受图纸“净增 ≤0”限制。53 个声明路径是影响面声明，实际越出须说明并复核；禁写树和架构门另行生效。[图纸预算](../../../drawings/DRW-0064.md:32) · [当前棘轮](../../../arch/ratchet.json)

| 文件 | 当前 / 上限 | 预计净变 | 职责及声明边界 |
|---|---:|---:|---|
| `src/codist/closure.py` | 1498 / 1500 | −5～0 | 声明内。集中准备与重判，保留物理头、输入快照及锁外取证。 |
| `src/codist/closure_model.py` | 908 / 930 | +12～20 | 声明外。仅承接受理摘要兼容、已有关闭事实匹配等纯判据，为 `closure.py` 腾出实际空间。 |
| `src/codist/submit.py` | 720 / 720 | −3～0 | 声明内。双入口共享登记视图；可用 `_receipt` 已验证的唯一 `lifecycle.ended` 消除 `_require_success` 的重复扫描，保留失败码。装不下即停。 |
| `src/codist/supervisor_wake.py` | 400 / 400 | 0 | 声明内。沿用现有门时、输入摘要和漂移复核，把同一视图传至参与写入的收据检查。 |
| `src/codist/supervisor_adhoc.py` | 399 / 400 | −15～0 | 声明内。迁出工作区快照后，恢复分支才有空间写清选图、同键、锁序及回调条件。 |
| `src/codist/activation.py` | 222 / 400 | −65～−35 | 声明内。移走审计、指纹和行权；如需共用持锁图激活原语，只接收已核实的图身份及视图。 |
| `src/codist/supervisor_adhoc_workspace.py`（拟） | 0 / 400 | +100～160 | 新增、声明外。承接工作区和注册制品审计，不拥有状态推进或时间判定。 |
| `src/codist/supervisor_lease.py`、`supervisor_loop.py` | 各 400 / 400 | 各 0 | 均在声明内。复用相同的链接判定，保持 loop 的兼容入口。 |
| `src/codist/review.py` | 2069 / 2090 | 0 | 声明内。原位修正 `:714/1649/1658` 的参数透传。 |
| `tests/test_ledger_time_view.py` | 5664 / 测试不限 | +275～410 | 声明内。入口登记、时点反例、CLI 和证据互验。 |
| `tests/test_supervisor_adhoc_workspace.py`（拟） | 0 / 测试不限 | +45～75 | 声明外。新模块的离线职责、指纹、链接及写权回归。 |

`ledger_time_view.py` 为 207/400，`ledger_store.py` 为 423/423，`gate_pairing.py` 为 289/400。推荐方案预计三者净变均为 0。F-01 要修调用者交给策略的事实，F-02/F-03 已有 `gate_view` 与 `classify_suffix` 可用。F-05 的原件、传输清单或正式缺件记录属于证据处置，须与生产 diff 分开核验。

新生产模块需依 REQ-184 挂既有层并办理相应临时登记；本仓 `arch check` 的完整性判断还读取 ARCH `modules`。已有事故表明只记 `arch.module.provisional` 仍会遇到 `E_ARCH_MODULE_UNMAPPED`。方案 A 应由有权角色先完成模块映射、图纸 amend 和 pin 对齐，必要时先 `planned`、落盘后按门转 `existing`。工作区服务不得靠平移到另一个无关模块来省去登记。[登记前例](../../../arch/ARCH-0001.md:56) · [完整性检查](../../../src/codist/arch_model.py:90)

## 6. 收敛测试矩阵与验收标准

以下均为**待授权执行**的测试。每行先用冻结实现取得能命中目标原因的失败，再在修复后运行同一断言。F-05 的红是当前证据包核验失败，F-06 的红是静态职责门失败，两者都应按真实性质出收据。

| 建议测试名与预算 | 能证伪当前实现的场景 | 绿例及隐藏、倒序、幂等对照 |
|---|---|---|
| `test_closure_cutoff_controls_acceptance_and_due`，65–90 行 | 同一 `@2` 夹具分别藏入 accepted 和另一里程碑 closed。走真正 `check/confirm`，断言策略、gap、退出码、追加数。 | 在 `10:02` 恢复 legacy 配对和真实到期；无关后缀不误伤。精确同截止点重放不改账本、HEAD、投影；冲突摘要不复用。 |
| `test_resume_restore_uses_one_locked_decision`，65–95 行 | A/B 漂移、回拨、重复 tick、追加后状态尚未更新的崩溃恢复。断言无重复激活、无错误 wake/design/queue、计数未冒增。 | 正常 `A→B→A` 成功；匹配任务进展后 `resumed_count=1`。同键隐藏只延期；竞态关图、升版或抢先激活时重判。保留空队列与较新修订。 |
| `test_public_and_resident_review_share_receipt_prefix`，45–65 行 | 真实包和收据，成功 ended 藏在屏障后。公开 API 在旧截止点拒绝，正式请求数为零。 | 终态可见后两入口得到相同 actor/object/payload，只登记一次；隐藏同键不授益，换包拒绝。覆盖显式 at 重放、收据失配和锁内读钟次数。 |
| `test_review_write_cli_preserves_explicit_at`，25–40 行 | 参数化 `waive/request/tick(due)`，地基后传 `--at ""`，断言退出 `2`、`E_FIELD_OUT_OF_RANGE`、文件字节不变。 | 省略成功；合法非空显式值地基后拒绝、地基前兼容；同键已存在时空值仍拒绝，先验参再去重。 |
| `test_c01_transfer_distinguishes_original_from_rerun`，20–35 行 | 核对当前真实包，首行 `0` 和当前绿输出必须报红证缺失，即使 8 条门禁记录均可解析。 | 用独立离线夹具交付真实断言失败的原输出、匹配收据及时序，消费端通过。仅绿、错 hash、后生成文件、仅有清单均拒绝。找回历史件后对实际消费端另行验真。 |
| `test_adhoc_workspace_has_one_owner`，45–75 行 | 静态边界在现状命中 `activation → supervisor_loop._is_link` 及工作区审计定义；迁移后禁止反向导入。 | 同一注册主件、历史归档及行范围产生相同指纹和裁决；祖先链接、Windows reparse、越行修改拒绝。重复快照一致，锁前后换 pin 仍拒绝。 |
| `test_registered_entrypoints_cover_actual_writes`，55–85 行 | 用源码夹具分别引入未登记裸 `append`、新包装器、把 `physical` 传给收据，以及锁外选图后仅盖章。每种都必须使门失败。 | 实际入口、写点、前件与可执行场景逐项匹配；合法只读全史、CAS、精确去重通过。保留原表达式精确比对。 |

**验收底线。** 保留原 25×4 的全部 100 格及其断言，另表增补新入口；现有 `test_f01–test_f06`、`test_r2_f01–test_r2_f04`、五类隐藏事实、九消费者、四项全史回放、`[1] / [1,2,3]` 等号可见、单次读钟、CAS、历史字节不变及 C-01–C-08 均继续生效。写点或时间源确实变化时，逐项解释登记增删并继续精确比对。新增断言不能仅检查“调用过 `gate_view`”。

授权后的验收应覆盖 `test_ledger_time_view`、`test_milestone_close`、`test_closure_replay_basis`、`test_m10_gate_consistency`、`test_supervisor_adhoc`、`test_m10_dispatch_wiring`、`test_worker_contract`、新增工作区测试，以及图纸原命令。架构、棘轮、规则和累计包重新核验。旧收据中 `test_supervisor_wake` 为 **25 failures / 3 errors**，必须逐项与同基线比对并证明零新增。最后用冻结制品做一次独立官方复核，核对实际输入字节、完整写集及全部证据。[既有验证基线](../../../dispatch/DRW-0064/T01/report.md:69)

## 7. 四禁区与止损条件

| 四禁区 | 本案边界 |
|---|---|
| PRD 代签或实质需求调整 | 推荐技术方案沿用 REQ-210/AC-236。若因红证缺失改变验收义务，交操作员决定并正式修订。 |
| ARCH 根本变更 | 新模块预计可挂既有 `supervisor/service`。若必须改 ADR、删层或既有边、增删技术选型，停止该方案。 |
| 范围与预算 | 第三轮尚无授权。缩范围、P2 豁免、REQ-39 预算调整均需单独决定；REQ-185 的两次授权也有独立效力。 |
| 二次 argue | 本次是静态调查。如进入二次 argue，按 `BLOCK_VERDICT_CONFLICT` 交操作员。 |

**任一条件触发即止损：** 封顶文件无法通过真实职责迁移守住净增预算；必须新增分号压缩、删注释或弱化断言；新模块尚未映射或产生反向依赖环；需要越过旧图 pin 或禁写树施工；C-01 仍缺却被要求标 verified；扩大后的累计包无法完整送入官方评审；或授权后的单次复核仍有 P0/P1、新的同类旁路、旧 finding 复发。此时保留证据并交督导裁决，不连续追加修复轮次。[四禁区原文](../../../docs/roles/SUPERVISOR.md:24)

## 8. 未决问题

1. **C-01 的原机与可信备份能否调取？** 推荐先追索点名运行及复用副本。若最终不可恢复，需操作员决定继续冻结，还是正式重拟未来证据义务；当前合同下历史原证仍记缺件。
2. **追索结果与预算预演明确后，是否授权方案 A 的一次有界结构修复？** 授权应点名 T01、架构与图纸准备范围、F-04 已确认的同构入口、累计包复核和一轮止损。已有第二轮授权及 seq 2136 均不包含这次施工。