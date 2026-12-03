verdict: B

**AC-228/c1 不能在 T03 现有四文件写集内关闭。** 最直接的反例是，D2 派发前确实选中了 D1/r2，但生成 D2/r1 时没有传前报，产出的是 baseline。随后 `accept_code` 同时返回 `accepted` 和 D1/r2 的正确摘要。由此能证明选择器选对了报告，却不能证明评审使用过它。建议 amend DRW-0058，在同一张图内新增 T05，保留 PRD 原定的三个测试入口，把 c1 的最终验收交给 T05。T05 未通过时，M10B 的 AC-228 保持未满足。[R2 正例](/F:/codist/tests/test_m10_cross_dispatch.py:290) · [受理出口](/F:/codist/src/codist/submit.py:748) · [AC-228 原判据与三个命令](/F:/codist/prd/PRD-0001.md:6928)

### 1. 缺哪几处接线

| 接缝 | 最小改动与写集冲突 |
|---|---|
| 派发输入 | `dispatch._execute/request` 与常驻 `supervisor_wake.start_dispatch` 共用准备和登记逻辑。常驻入口目前直接从 `run.prompt` 生成 `prompt.txt`、请求和启动摘要，完全绕开 `persist=True`。`dispatch.py` 在 T03 内，`supervisor_wake.py` 与 0059 直接重叠。[常驻启动](/F:/codist/src/codist/supervisor_wake.py:377) |
| 评审消费 | `review._run_report` 读取本派发已登记的前报，交给 `ReviewLenses` 生成实际 delta 题面。`review_lenses.prior_path/pins/_prior_findings`、`review_model._axes_core`、`review_report.verify_run_evidence` 必须接受并回验这条特定跨派发边。宿主 `HostReview._process_request` 目前只给本派发第二轮及以后传前报和预期 SHA，也要覆盖首轮。上述文件均属 0058 的 `review*.py` 禁写族，其中 `review.py`、`review_model.py`、`review_channel.py` 与 0056 有直接写集重叠。[CLI](/F:/codist/src/codist/review.py:949) · [轮次约束](/F:/codist/src/codist/review_model.py:493) · [证据回读](/F:/codist/src/codist/review_report.py:197) · [宿主桥](/F:/codist/src/codist/review_channel.py:1344) |
| 受理落账 | `submit.accept_code` 产出可复核的受理依据，由 `supervisor_wake.WakeService._append_at_head` 和 `supervisor.SupervisorDryRunCli.record_adjudication` 在实际 append 时消费。两处都属 0059 写集。`supervisor.py` 虽不匹配 `supervisor_*.py`，也不在 T03 的正向写集中。[唤醒受理](/F:/codist/src/codist/supervisor_wake.py:317) · [独立裁决](/F:/codist/src/codist/supervisor.py:227) · [0059 文件归属](/F:/codist/drawings/DRW-0059.md:29) |

**评审消费和两个落账入口都要接。** 前者证明“用过”，后者保证“被受理的是刚才核过的那一轮”。真实派发还须提供先于两者的可信输入。仅在 CLI 加 `--prior-review`，常驻派发仍可漏绑；仅在受理处比 SHA，baseline 反例仍成立。

### 2. A、B 的取舍

- **A 可行，但须先改图并串行施工。** 给 T03 增加上述精确写集，依赖 0056、0059 对应任务受理并交接，安排报告发布、宿主桥和两条落账路径的联测。全部通过后 c1 可随 T03 关闭。代价是整个 T03 等待并行图，且要一次结算三个图交界处的代码与行数预算。直接突破当前 `forbidden` 施工不具备这个条件。[0056 预算和分工](/F:/codist/drawings/DRW-0056.md:36) · [0059 预算和分工](/F:/codist/drawings/DRW-0059.md:70)
- **推荐 B。** T03 修完选择、连续性、三个 P2，交付派发绑定构造及供追加者调用的锁内复核接口。T03 的“受理边界绑定”验到**能携带和复核预期值**为止；“两个生产追加者都调用过”由 T05 举证。T05 成为 M10B 强制任务，依赖 T03、`DRW-0056/T03`、`DRW-0059/T04`。这样可以先验收 T03 的服务能力，并保留 c1 原文、原测试名和最终落账要求。若某次实际受理已启用新契约且缺少消费收据，该次受理仍须拒绝，不能为过渡期放行。
- **两条路径均可符合四禁区。** 差别在排期和文件归属。会导致 M10B 缺证据的是当前图纸的组合——对照表把三个 case 全记给 T03，机器接线止于 `select → verify`，真实消费者只写了“后续接线图”。选 B 而不登记 T05、把 c1 移出 M10B，或把 R2 的 P2 记作豁免，都不能收口。[现图对照表](/F:/codist/drawings/DRW-0058.md:38) · [W-07/W-08](/F:/codist/drawings/DRW-0058.md:1483) · [四禁区授权边界](/F:/codist/dispatch/M10/operator-authorizations.md:186)

### 3. 怎样让绑定成为派发输入

1. **用现有 prompt 摘要正向钉住绑定。** 工具生成唯一、可严格解析的版本化输入块，含任务、受审束路径、图纸 pin、本派发 ID，以及前报五元组 `path/report_sha256/answer_sha256/dispatch_id/round`。启用契约但确实无前报时显式写 `prior=null`。把块放入实际发送的 prompt 字节；若采用独立清单，则把清单路径和内容 SHA 放入该块。请求的 `prompt.sha256`、启动的 `prompt_sha256`、实际交给 worker 的字节必须相等。受理沿已验证请求向下核对。现旁文件反向引用旧 `ledger_head_hash` 只能证明该旧头存在，不能证明旁文件早于请求。[当前旁文件写入](/F:/codist/src/codist/cross_dispatch_prior.py:383) · [请求指纹构造](/F:/codist/src/codist/dispatch.py:250)
2. **`dispatch.requested.payload` 不能直接加键。** `requested_payload(fields=…)` 和 `ledger_shapes` 各有白名单，账本拒绝未登记键。新增 `prior` 即使设为 optional 也属于事件形状变更。本方案复用现有 prompt 字段，无须改事件形状，也无需给 `task.accepted.basis` 塞前报字段。[派发白名单](/F:/codist/src/codist/dispatch.py:38) · [事件形状](/F:/codist/src/codist/ledger_shapes.py:231) · [未知键拒绝](/F:/codist/src/codist/ledger_shapes.py:525)
3. **在请求的账本临界区登记。** 锁外可准备候选字节；锁内从已验证历史复核任务、pin、最近合格报告和本派发是否已登记，再发布不可覆盖的输入并 append `requested`，按原生命周期写 `started`。`dispatch._execute` 与 `start_dispatch` 走同一规则。每个写者使用同目录独立临时文件，写完并刷盘，以 `os.link(temp, target)` 或等价的原子禁止覆盖操作发布。已存在时，同请求同字节可幂等复用，异字节报冲突。崩溃遗留的孤立文件没有请求背书；重试必须重新选取并比对。当前“先 `exists`、后 `os.replace`”及 PID 临时名均须退役。[现有覆盖窗口](/F:/codist/src/codist/cross_dispatch_prior.py:399) · [仓内禁止覆盖操作先例](/F:/codist/src/codist/review.py:113)
4. **报告发布与受理使用同一顺序。** 最小方案是让正式报告发布的最后一步、派发登记和受理 append 共用账本锁。评审通道调用、材料计算均在锁外；发布时在锁内重验前驱、当前派发和期望轮次，然后发布正式报告标记。现有 `.publish.lock` 只锁一个派发的一个轮次，挡不住另一轮发布。若普通写者有权绕过发布器直接改正式证据目录，共享锁只约束协作写者；此时须以宿主保护的发布收据或不可变快照为权威，受理核对其版本及字节摘要。只读属性不能提供这项保证。[现有发布锁](/F:/codist/src/codist/review_channel.py:716) · [正式报告最后发布](/F:/codist/src/codist/review.py:884)

### 4. `accept_code` 返回后的竞态怎样关

`submit.accept_code` 对启用契约的请求应返回受理依据，至少含请求身份及 prompt 摘要、预期跨派发前报（允许显式空）、当前派发和本地轮号、当前正式报告路径与 SHA。首轮必须把已验证报告的 `mode`、`input.prior`、前报的派发和轮号、`prior_report_sha256`、`delta_diff_sha256` 对回派发输入。后续本地轮次逐轮核到首轮跨派发边。`recheck_cross_dispatch_prior` 应有一个接收**调用者已经持锁取得的已验证历史**的内部入口，避免再次取锁或退回旧快照。[现有函数内复核](/F:/codist/src/codist/submit.py:769) · [报告和作答摘要校验](/F:/codist/src/codist/review_lenses.py:165)

- **唤醒路径**由 `_advance` 把受理依据传给 `_task_event → _append_at_head`。在 `_verify_no_drift_check` 后、`land_p2` 和 `store.append(..., locked=True)` 前，比对前报、当前报告及该派发最新已发布轮次。已有 relevant-ledger-drift 检查应保留；即使账本头和原三个文件摘要都没变，新发布一轮也必须使旧轮失效。[追加临界区](/F:/codist/src/codist/supervisor_wake.py:323) · [现有漂移检查](/F:/codist/src/codist/supervisor_wake.py:366)
- **独立裁决路径**由 `_load_verified_review` 将同一依据传给 `record_adjudication`。首次提交在锁内写 pending journal 和追加受理事件之前复核；pending 恢复若仍需补写 `task.accepted`，须按原先钉住的依据再核。事件已经落账的重放只核对并返回原事件。这样重试既不能接受换过的一轮，也不会推翻合法历史受理。[裁决取证](/F:/codist/src/codist/supervisor.py:227) · [裁决锁与 journal 恢复](/F:/codist/src/codist/supervisor.py:236)

### 5. 三条 P2 的最小修法

| P2 | 修改与验收 |
|---|---|
| 契约受工作树影响 | 在 `submit.accept_code` 和派发准备时，先从**该请求对应时点**的已验证登记、激活事实解析图纸 ID、revision、hash，再取匹配机器块中的任务声明。可复用 `ledger_view._registered_contract` 的校验和历史版本读取；同 revision 正文哈希漂移须拒绝。无图纸生命周期且无可信新输入的旧任务走明确兼容分支。未注册草稿、裸旁文件或提交自报字段都不能切换规则。测试覆盖注册 pin、同版正文漂移、派发后 amend、无生命周期四种情形。[注册契约读取](/F:/codist/src/codist/ledger_view.py:35) · [当前开关](/F:/codist/src/codist/cross_dispatch_prior.py:108) |
| 失败派发贡献前报 | `_verified_dispatches` 保留请求序号用于排序；历史派发取得贡献资格，须有完整且有序的生命周期，并复用提交的 `outcome == "returned" and exit_code == 0` 谓词。当前运行中的请求仍可读取前驱、在本派发内承接上一轮；它在成功结束前不对下一派发贡献前报。覆盖“先发正式报告、后 timeout／非零退出”，并断言仍能选中更早的成功派发。[资格枚举](/F:/codist/src/codist/cross_dispatch_prior.py:166) · [提交成功谓词](/F:/codist/src/codist/submit.py:74) |
| ID 规则分叉 | 让 `_safe_dispatch_id` 和 `dispatch._require_dispatch_id` 使用同一纯校验权威，保留各入口的结构化错误映射。正式规则是 `D-` 后 1–64 个合法字符；覆盖总长 65、66 合法，67、缺 `D-`、非法字符拒绝。评审运行目录另有限制，特别是点号，需在接线测试中区分正式 ID 合法性与路径安全性。抽取谓词时避免 `dispatch → cross_dispatch_prior → dispatch` 或经 `submit` 形成反向导入。[正式 ID](/F:/codist/src/codist/dispatch.py:43) · [当前副本](/F:/codist/src/codist/cross_dispatch_prior.py:32) · [评审路径](/F:/codist/src/codist/review_lenses.py:95) |

### 6. Amend 内容、可保留代码与验收

**图纸改动。** 在 DRW-0058 同一次 amend 中，更新 T03 正文、缺口对照表、`steps/expected/done_when`、D-15 至 D-18、EP-06、W-07/W-08。T03 保留 C-07/X-07、C-08/X-08，并为选择、可信输入和受理依据增加独立服务测试。将 **C-06/X-06 的完整断言及 PRD 原命令**移给 T05，T05 `depends_on` 明列 `T03`、`DRW-0056/T03`、`DRW-0059/T04`。补齐 T05 的 `traces`、精确文件写集、真实入口、发布和两条落账接线、永久负例及证据命令。图级 `forbidden` 须给 T05 的精确文件让出合法写集，同时把原禁令保留在 T03 的 `must_not` 和正向写集。同步核准图纸与 ARCH 行数额度；R2 收据里三个生产文件为 597/826/782 行，`arch check` 仍报增长未结算。[T03 机器块](/F:/codist/drawings/DRW-0058.md:965) · [T03 写集](/F:/codist/drawings/DRW-0058.md:1114) · [R2 棘轮收据](/F:/codist/dispatch/DRW-0058/T03/report-r2.md:52)

**代码取舍。** 保留工具自读已验证历史、任务和受审束过滤、正式报告与候选及作答的字节校验、按派发请求序和轮次排序、重复轮与缺轮拒绝、五字段摘要、结构化错误码。必须替换可后补的旁文件权威、工作树开关和函数返回前充当最终落账的复核。R2 中“提前绑过但本轮为 baseline 仍 accepted”的用例改作永久负例；原有只读、c2、c3 断言继续运行。[选择与连续性实现](/F:/codist/src/codist/cross_dispatch_prior.py:279) · [须翻转的正例](/F:/codist/tests/test_m10_cross_dispatch.py:290)

**最终验收建议采用以下四组离线证据。**

1. **c1 原名正例。** `CrossDispatch.test_accept_latest_persisted_same_task_report` 从注册图纸起步，用常驻 `start_dispatch` 建 D2，经真实 `HostReview → codist.review run`，只替换外部评审通道。让 D1/r2 有可辨认的未决 finding，断言 D2 实际题面承接该 finding，正式报告为 delta，前报、作答、diff 摘要相符，D1 文件逐字节不变，最后读到账本里的 `task.accepted`。建议明确轮号为 **D1/r2 → D2/r1 → D2/r2**，保留每派发的预算和本地目录编号；第二条边仍严格承接本派发上一轮。不能沿用 `_run_report` 的“前报轮号加一”把 D2 首轮写成 r3。此轮号约定是本调查的设计建议。[当前轮号计算](/F:/codist/src/codist/review.py:961) · [宿主对本地轮号的核对](/F:/codist/src/codist/review_channel.py:945)
2. **两条真实拒绝路径。** 分别经 `WakeService._advance` 和 `record_adjudication`，在 `accept_code` **已经返回**后，用同步屏障发布本派发下一轮，另测替换前报或作答。断言结构化 stale/冲突、没有针对旧轮的新 `task.accepted`，并覆盖 pending 恢复。反向顺序下先完成的合法受理可幂等重放。现有测试在 `resolve_acceptance_basis` 内注入，须保留并补上这个更晚的窗口。[现有竞态测试](/F:/codist/tests/test_m10_cross_dispatch.py:594)
3. **原子性与反例。** 两个写者同时准备同一派发，分别测相同、不同输入；在选择后、登记前插入报告；在输入发布后、请求追加前模拟中断。断言只有已登记输入能使用、异摘要不能覆盖。另测原 C-07 更早前报得到 `E_FIELD_OUT_OF_RANGE`、C-08 同派发漏轮及跨派发漏中间报告得到 `E_REVIEW_RECORD_STALE`，以及有可信绑定却提交 baseline 必拒。
4. **兼容与收口。** 运行 AC-228 三个原命令、上述 P2 边界，以及 `test_review_bridge`、`test_review_lenses`、`test_review_report`、`test_supervisor_wake`、`test_supervisor_authority`、派发事件和既有提交回归。收据须含两条落账路径的事件或拒绝证据、原报告前后摘要、图纸检查和 `arch check` 结果。无前报首轮、旧任务、既有同派发 delta、code 三栏及 `exits[]` 均保留原判据。

本次结论来自只读源码和图纸核对，未运行测试、未写文件。上述验收项是 T03/T05 应取得的证据，当前没有据此签发 c1 通过结论。