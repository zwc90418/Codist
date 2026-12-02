**结论：T02 目前不能收口，但不应原样重做 R4 的两条修复。** R4 看到的里程碑身份错配、继承只验祖先不验中间边，都是真问题；当前工作树已经改了这两条路径。现在最值得先修的是：**合法图纸会因拿注册投影重算正文哈希而被误拒；无可用前报时，未改项又可能被送去本轮作答，变成 `covered/current` 而不是缺口。** 八测全绿是 worker 在 R5 请求中记录的结果，不是第五轮评审通过。此次只读核对并复算了实际图纸哈希，没有运行测试、改文件或写账本。`dispatch/DRW-0056/T02/astra-r4.md:11`、`src/codist/review_checks.py:1632`、`src/codist/review_checks.py:1717`、`src/codist/review_checks.py:1761`、`src/codist/doc_review.py:358`、`dispatch/DRW-0056/T02/review-task-r5.md:41`

**1．AC-234/c3 到底在比什么**

PRD 原文是：“delta 继承只在前版收据与它自己的快照仍匹配、且项与相关输入未变时成立；来源收据失真不继承；新旧上游 pin 不同但消费切片经验证等价时不得仅因换版拒绝。”T02 第 3 步要求分别改来源、改相关输入、仅换等价 pin；`W-04` 把错候选版钉为 `E_REVIEW_RECORD_STALE`。讨论原文还明确了容易遗漏的反面：“不得把未改项说成本轮重审”。`prd/PRD-0001.md:2546`、`prd/PRD-0001.md:7088`、`drawings/DRW-0056.md:278`、`drawings/DRW-0056.md:919`、`reqdiscuss/codist/2026-12-01-m10b-doc-review.md:27`

- **快照有两层，不能互换。** 第一层是前报实际审过的原始字节，由 `kind/id/rev/path/sha256/bytes_len` 标识，用来重放分片和引文；第二层是从该字节解析出的机器内容，按制品自己的算法与注册事实对账。改 Markdown 措辞可能不改注册内容哈希，却会改原文哈希；反过来，一份自带正确字节哈希的未注册草稿也不是合法前版。`src/codist/doc_review.py:20`、`src/codist/review_checks.py:1664`、`src/codist/review_model.py:221`、`src/codist/review_store.py:559`
- **收据不是顶层 `coverage`，也不是一个 64 位十六进制串。** 主报告绑定版本化收据和执行事实；收据绑定正文分片、各片执行、原始答卷和逐项证据分片。重放后，具体行必须能落到原答卷，或落到可递归验证的来源。继承出处含来源版、制品字节 SHA、规范化报告 SHA、收据 SHA、该行所在分片 SHA 和项摘要。`src/codist/doc_review.py:311`、`src/codist/doc_review.py:319`、`src/codist/review_checks.py:1495`、`src/codist/review_checks.py:1559`、`src/codist/review_checks.py:1733`
- **项是 `(coverage 字段, 业务 ID)`；相关输入是该行所依据的内容，不是版号。** 注册对象决定 scope，不能反过来用待验报告的 coverage 定义 scope。下表区分现有行键与内容比较；四类文档在此入口的 `anchors` 均为空。`drawings/DRW-0056.md:11`、`src/codist/review_checks.py:1249`、`src/codist/milestones.py:635`

| 对象 | 行键、内容和上游 |
|---|---|
| PRD | 全量 `req_refs/REQ`、`ac_refs/AC`。REQ 摘要含需求记录、它引用的 AC 和命中的术语；AC 摘要取该 AC，包含 `criterion/verify`。所以只改 AC，也会使引用它的 REQ 不可继承。本入口无制品上游 pin。`src/codist/review_checks.py:1250`、`src/codist/review_checks.py:1284`、`src/codist/slice_digest.py:199`、`tests/test_doc_review_run.py:1517` |
| ARCH | `req_refs/REQ`。当前 delta scope 取新旧组件 REQ 集合的对称差；层或模块变化时，满足条件还加入 `REQ-94`。行摘要取关联组件、其模块、层和关联 ADR；上游是钉住的 PRD 订阅切片。scope 中的删除项或特殊项若无可核对的两端摘要，不能继承。`src/codist/review_checks.py:1255`、`src/codist/review_checks.py:1289`、`src/codist/slice_digest.py:158` |
| 图纸 | `tasks/Txx`、`req_refs/REQ`、`ac_refs/AC`。当前分别哈希整项任务、所有引用该 REQ/AC 的任务；上游为 PRD、ARCH 及跨图依赖的已注册导出。**任务内重复保存的 `traces.prd` 也是 pin 身份，不应在已证明切片等价后再被当作业务变化。** `src/codist/review_checks.py:1266`、`src/codist/review_checks.py:1302`、`src/codist/slice_digest.py:105`、`src/codist/slice_digest.py:119`、`src/codist/drawing_graph.py:283` |
| 里程碑 | `req_refs/REQ`，取所有里程碑 REQ 并集；当前行摘要是该 REQ 所属里程碑记录，改归属、前驱或目标状态都会影响它。上游从计划的 PRD/ARCH pin 取得，现有订阅规则走 `full`，不能凭空假定有更窄切片。`MILESTONES/rev` 是受评对象身份；`PLAN/rev + plan_digest` 证明哪份计划获确认，**两者都不是行键**。`src/codist/milestones.py:619`、`src/codist/milestones.py:635`、`src/codist/review_checks.py:1297`、`src/codist/slice_digest.py:161`、`src/codist/review_model.py:102` |

**2．四轮为什么一直 fail，两个反例现在怎样**

四轮不是同一个错误反复出现。R1 能在删原答卷后通过；R2 虽读答卷，却不能从它独立推出同一行；R3 能识别来源引用，却不一定读取原文和祖先；R4 终于读到祖先，仍没证明**从祖先到继承方的那次转移是否合法**。共同根因是把“附件能读、摘要相符”当成“业务结论成立”。`dispatch/DRW-0056/T02/astra-r1.md:3`、`dispatch/DRW-0056/T02/astra-r2.md:3`、`dispatch/DRW-0056/T02/astra-r3.md:3`、`dispatch/DRW-0056/T02/astra-r4.md:12`

- **① 里程碑：原来既找错对象，也走错事件字段；不是把 rev 换成内容哈希就好。** R4 版外层要求来源和候选同 ID，内层却只认 `PLAN`，且查 `subject`。正式确认门审的是 `MILESTONES` 的草案原文；写事件时才用 `object={kind:milestone,id:PLAN,rev:n}`，载荷为 `SHA256(canonical(plan_document(block)))`。当前代码已按 `object` 查并核 `plan_digest`，同一前报的正反摘要测试也已有。**但现有正例不是生产确认成功的证据**：它注册两个 REQ，前版计划只分配一个，随后手写确认事件；真实 `confirm` 会先报 `E_MS_REQ_ORPHAN`。这条夹具证明了读取器联接，没证明确认端到端。`dispatch/DRW-0056/T02/astra-r4.md:11`、`src/codist/milestones.py:603`、`src/codist/milestones.py:852`、`src/codist/milestones.py:879`、`src/codist/milestones.py:897`、`src/codist/review_checks.py:1628`、`tests/test_doc_review_run.py:1692`、`tests/test_doc_review_run.py:1704`、`src/codist/milestones.py:310`
- **② 多跳：R4 验了节点，漏了边；当前已补上显式边。** `rev1:A(clear) → rev2:B(声称继承 A) → rev3:B` 中，祖先文件全真、末端 `B==B` 也全真，但 `A→B` 不合法。现在递归传入继承方机器块和 pins，逐边比较两端项摘要与上游切片，再核来源分片，已有三代正反例。不应再报告“当前回调只有版号”。**尚有绕路**：直接给 rev3 一份 rev1 前报时，入口只要求是某个更早注册版；最终继承推导仍直接比 rev3/rev1。现有 `A→B→A` 测试只断言 rev2 被用于计算差异，没断言该行不在 `inherited`。旧报可以是证据，不能让本轮相对 rev2 的真实变更消失。`src/codist/review_checks.py:1660`、`src/codist/review_checks.py:1689`、`src/codist/review_checks.py:1708`、`src/codist/review_checks.py:1715`、`src/codist/review_checks.py:1736`、`tests/test_doc_review_run.py:1506`、`tests/test_doc_review_run.py:1749`

**3．最小正确判据**

先由宿主把本次 scope 分成三类：**新增或确有变化，本轮审；未变且继承证据齐，继承；应继承但证据不足，列缺口。** 下面是建议验收的判据。`E_REVIEW_RECORD_STALE` 是来源绑定或继承声明失真；`E_FIELD_MISSING` 是应审行没有合格证据；**合法的业务变化本身不是 stale**。`drawings/DRW-0056.md:278`、`drawings/DRW-0056.md:385`、`src/codist/doc_review.py:368`

| 必须证明 | 验证数据源；失败表现 |
|---|---|
| 1. 是同一对象的合法 delta，且本轮变化基线独立于调用者给的前报 | 当前原文一次解析、注册版本序列、最近已注册前版。基线不可读是 `E_RUBRIC_FACTS_UNREADABLE`；错对象、同版或未来版来源是 `E_REVIEW_RECORD_STALE`。不能用任意更早报告替换基线。`src/codist/review_model.py:512`、`src/codist/review_checks.py:542`、`src/codist/review_checks.py:1755` |
| 2. 前报确实审过这份已注册或确认内容 | 旧原文 SHA/长度与旧报告、旧收据相符；再由原文机器块核注册内容哈希，里程碑核对应确认事件的 `plan_digest`。原文、确认、摘要任一不符，不以最新文件或相同计数替代；已提供的失真来源报 `E_REVIEW_RECORD_STALE`。`src/codist/review_checks.py:1618`、`src/codist/review_checks.py:1664`、`src/codist/review_store.py:657` |
| 3. 前报的通过、独立性和具体行都能重放 | 核报告→收据→执行事实、分片、原答卷；按旧 scope、旧 pins、当时适用的 rubric 和机器事实重建。每片有对应的真实只读执行；原判断、理由、引文、阻断 findings 与结论一致；来源行为 `covered/clear`。来源自报 `pass/independent` 不够；不符报 `E_REVIEW_RECORD_STALE`。`src/codist/review_checks.py:1367`、`src/codist/review_checks.py:1413`、`src/codist/review_checks.py:1559`、`src/codist/review_checks.py:1574`、`src/codist/review_checks.py:1734` |
| 4. 每一条继承边都合法 | 两端都有同一业务行，语义摘要相同；两端 pins 分别通过注册核验，同版核哈希，换版用权威消费订阅验证切片等价。递归直到一条真实的 `current/clear`；来源版严格递减。不能漏掉中间变化，也不能把“相同 pin”当成“相同订阅”。伪称已继承报 `E_REVIEW_RECORD_STALE`；正常新增或变化转本轮应审。`src/codist/review_checks.py:1311`、`src/codist/review_checks.py:1639`、`src/codist/review_checks.py:1689`、`src/codist/review_checks.py:1715`、`src/codist/slice_digest.py:322` |
| 5. 结果能从证据重建，缺口不能被补答洗掉 | 合法继承保存完整 `inherited_from`；未改而无可用来源的行记 `missing` 和具体原因，不进顶层覆盖，结论失败。新增或真变更项可由同次真实答卷记 `current`；漏答报 `E_FIELD_MISSING`。已有 stale 的，保留来源错误和受影响行，不能只报“继承数 0”。`src/codist/review_checks.py:1736`、`src/codist/doc_review.py:361`、`src/codist/doc_review.py:369`、`tests/test_doc_review_run.py:997` |

当前最短的误放路径是 `prior_report=None` → 返回 `ok=True` 和空继承表 → 把**所有非继承行**送模型 → 只要答全就可被记作 `current`。即便坏前报使整单保持 fail，受影响行也可能错误地出现在顶层覆盖里。现有篡改测试让模型回空数组，只断言 fail 和继承数为零，区分不了这两种实现。`src/codist/review_checks.py:1653`、`src/codist/doc_review.py:347`、`src/codist/doc_review.py:358`、`src/codist/doc_review.py:370`、`tests/test_doc_review_run.py:1534`

**4．是否改图纸**

**建议维持 rev1，先修实现和验收夹具，不为这两个 R4 反例申请 repair。** T02 已拥有候选解析、里程碑确认接口、`document_receipt_inputs`、收据服务和测试的写集；读取注册正文、调用已有切片验证器不需要改所依赖模块。T02 应产出可回读的证据包，T03 才负责正式发布、受信生效点和真实消费门；不能提前启门，也不能把 T02 自己已经使用的继承判据推给 T03。`drawings/DRW-0056.md:15`、`drawings/DRW-0056.md:360`、`drawings/DRW-0056.md:427`、`drawings/DRW-0056.md:583`

具体交界是**旧原文从哪里来**。当前返回包有答卷、证据片、执行文件和收据，但不含候选原文字节；里程碑确认只覆盖写一份计划 JSON，不能用它复原旧 Markdown。最小方案是在 T02 证据包内按内容哈希保留受评原文及重放必需的当时事实，T03 用已有发布边界持久化、由可信读取方取回，缺失即列缺口。**只有**若决定再引入仓外执行证明或新增持久化权威、现有发布边界确实无法提供，才建议 `drawing amend --reason repair`：新增“历史证据受信保存与读取”任务，明确生产者、读取者、写集和“双向同改仍拒”的验收；不要给 T02 泛开账本或 `review_store` 写权。`src/codist/doc_review.py:313`、`src/codist/doc_review.py:394`、`src/codist/milestones.py:904`、`src/codist/review_store.py:36`、`src/codist/review.py:884`、`drawings/DRW-0056.md:456`

**5．还会误放或误拒什么**

- **已用真实制品复算的误拒：图纸注册 JSON 不是原机器块。** 当前基线读取默认返回 `codist/drawing-json@1` 投影，却用正文算法复核。对实际 DRW-0056 rev1，归档机器块去签名重算为 `8357e21b…e93b49`，与注册值一致；对正式 JSON 按当前路径去 `drawing_hash` 重算为 `da0436f6…835133`。测试 helper 却把“原机器块加一个哈希”直接写作注册 JSON，掩盖了差异。应走已有的已注册正文读取路径，并用生产投影生成器造夹具。`drawings/DRW-0056.rev1.json:1`、`src/codist/drawing_registry.py:500`、`src/codist/declarations.py:110`、`src/codist/review_checks.py:167`、`src/codist/review_checks.py:1761`、`tests/test_doc_review_run.py:868`
- **等价换钉正例并不合法。** 现有测试只换顶层 PRD pin，任务仍带旧 `traces.prd`；正式图纸要求两者完全一致。按正式要求一起换，整任务哈希就变了，即使消费切片等价也不继承。应先验证两处 pin 一致，再把重复的 pin 身份从业务行摘要中分离；不能简单删掉 pin 校验。现有“中间上游变化”负例还同时改了任务内 pin，单靠任务摘要不等就会拒，不能独证逐跳切片检查有效。`tests/test_doc_review_run.py:1611`、`tests/test_doc_review_run.py:1625`、`tests/test_doc_review_run.py:1762`、`src/codist/drawing_graph.py:283`、`src/codist/review_checks.py:1304`
- **多份文件一起改，不等于多份独立证明。** 当前 `exec` 与收据由同一份内存事实生成，交叉相等能抓单边篡改；若报告、收据、exec 和引用可一起替换，它们不能自证来源。祖先调用又未传 `expected_facts`，因而不重算历史题面 SHA；历史 rubric 可退到空 impact、空候选或“里程碑可证明且无缺口”。必须测试：同改所有副本、同 worker 双方都自报独立、原答卷没有 rubric 而报告补出 rubric。解法是以宿主可信来源核验，不是再加一层自签哈希。`src/codist/doc_review.py:318`、`src/codist/review_checks.py:1371`、`src/codist/review_checks.py:1553`、`src/codist/review_checks.py:1577`、`src/codist/review_checks.py:1584`、`src/codist/review_checks.py:1708`、`src/codist/review_checks.py:1725`
- **判据本身也有边界。** 它能证明“这位评审者在这份材料这一行给过这个判断”，不能仅凭哈希证明判断在业务上正确。当前引文校验只证明 quote 出现在展示范围；同页另一条真实但无关的句子不是伪造行号，却不必然支持该项。若行依赖正文而不只依赖机器块，正文证据实质改变也不能靠机器块摘要不变来继承。应分别测“引文不存在”和“引文确实存在但其所依赖的材料已变”。`src/codist/doc_review.py:161`、`src/codist/review_checks.py:1281`、`src/codist/review_checks.py:1570`、`prd/PRD-0001.md:2546`

**6．八个测试留什么、删什么**

**八个方法名都留。** 它们分别是已注册 AC-233/c1–c4 和 AC-234/c1–c4 的命令入口；可删的是方法内部锁死实现的断言，不是这八项业务。尤其第一项虽然叫 `execute_then_register`，当前方法自己声明只测传输前置，不能拿它当已过真实四类注册的证据。`prd/PRD-0001.md:7063`、`prd/PRD-0001.md:7092`、`tests/test_doc_review_run.py:99`、`drawings/DRW-0056.md:602`

| 必留方法 | 必留的业务断言 |
|---|---|
| `test_four_document_types_execute_then_register`；`test_probe_only_or_empty_answer_fails` | 四类实际读同次答卷；只探针、空答、零退出无答均不通过。前者真实 CLI→注册由 T03 补齐。`tests/test_doc_review_run.py:99`、`tests/test_doc_review_run.py:341` |
| `test_fallback_records_actual_exits`；`test_fallback_exhaustion_fails_without_fake_exit` | 回退成功记录实际赢家及前次失败；耗尽失败，未取得退出码不补零。`tests/test_doc_review_run.py:550`、`tests/test_doc_review_run.py:606` |
| `test_scope_is_local_and_missing_one_ac_fails`；`test_unknown_duplicate_or_forged_evidence_rejected` | 自报全覆盖仍只投影已证项，缺项被注册门拒；未知、重复、越界、伪造位置均拒。`tests/test_doc_review_run.py:990`、`tests/test_doc_review_run.py:1003`、`tests/test_doc_review_run.py:1263` |
| `test_delta_coverage_needs_prior_evidence`；`test_sharded_receipts_rebuild_coverage_within_size` | 合法来源可继承并留出处，失真来源列具体缺口，等价换钉不误拒；分片确定、全量可重建、主报告 ≤65,536 字节、缺一片即拒。`tests/test_doc_review_run.py:1423`、`tests/test_doc_review_run.py:1476`、`tests/test_doc_review_run.py:1825`、`tests/test_doc_review_run.py:1840` |

**T02 立刻可执行的修改清单**

1. **留**既有注册入口和四轮积累的业务反例；**删或下沉** `inspect.signature` 的指定参数名、AST helper 自测、固定提示词、必须 `>4` 正文片/`>2` 证据片、按内部 reserve 倒推的常数。替换为不能绕过只读、实际携带正文/rubric、确实分片、每片不超限且全量可重建。架构依赖约束本身保留。`tests/test_doc_review_run.py:101`、`tests/test_doc_review_run.py:994`、`tests/test_doc_review_run.py:1823`、`tests/test_doc_review_run.py:2034`
2. **补** `test_delta_missing_prior_keeps_unchanged_rows_missing`、`test_delta_reverted_item_cannot_skip_registered_predecessor`：让模型主动答全，仍断言受影响未改行为 `missing`、有来源原因、不进 coverage；对 `A→B→A` 则断言该行是本轮变化，不得跳到 rev1 继承。`src/codist/doc_review.py:358`、`tests/test_doc_review_run.py:1506`、`tests/test_doc_review_run.py:1534`
3. **补** `test_delta_confirmed_milestone_round_trip`：先用完整 REQ 分配跑成功产确认入口，再交同一份未改 ID 的旧候选报告；分别证明摘要相等可继承、只改确认摘要则 stale、删旧原文则列缺口。不要手写事件冒充确认成功。`src/codist/milestones.py:852`、`src/codist/milestones.py:897`、`tests/test_doc_review_run.py:1702`
4. **补** `test_delta_drawing_projection_is_not_source`、`test_delta_equivalent_repin_with_valid_task_traces`、`test_delta_middle_hop_changed_slice_only`：使用生产注册投影和归档正文；换 pin 时同步合法 traces；在最后一例中保持业务行摘要相同，只改变消费切片，让测试只能因那条非法边而失败。`src/codist/drawing_registry.py:516`、`src/codist/drawing_graph.py:283`、`tests/test_doc_review_run.py:873`、`tests/test_doc_review_run.py:1754`
5. **补** `test_delta_prior_replay_requires_historical_facts`、`test_delta_rebound_bundle_needs_trusted_execution`；让 C-03 的注册方法覆盖上述关键场景，而不只是另加不会被 C-03 命令调到的测试。验收看**逐行状态、来源、原因、顶层投影和指定错误码**，不再只看 `inherited == {}` 或“8 tests OK”。`src/codist/review_checks.py:1553`、`src/codist/review_checks.py:1584`、`tests/test_doc_review_run.py:1722`、`drawings/DRW-0056.md:927`