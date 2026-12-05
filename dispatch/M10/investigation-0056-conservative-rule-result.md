verdict: switch-S4

**建议停止修补“目标版窗口内仍能命中”，改用 S4。** 来源版仍须证明独立评审确实看见并引用了证据。继承时，宿主逐跳证明承载该证据的同一业务对象及该项消费的相关输入原文未变。两者回答的是不同问题：一项可以合法继承，即使调整本轮分片预算后，它的旧引文不会出现在同一片里。这是需要明确批准的行为变化。[REQ-208](F:/codist/prd/PRD-0001.md:2545) · [AC-234](F:/codist/prd/PRD-0001.md:7087) · [R24 复审](F:/codist/dispatch/DRW-0056/T02/astra-r24.md)

### 1. 四种粒度会误杀什么

下表中，S2 比较有路径、含数组位置及重数的全部标量，S3 比较被引字段的**完整**原文。S4 的对象按材料身份、对象类型和业务 ID 定位，允许整体移行。“保住”指得到现有夹具要求的分流。

| 现有夹具与期望 | S1 整项 | S2 全标量 | S3 被引字段 | S4 对应对象 |
|---|---|---|---|---|
| `prefixABC → prefix\u0041BC`，只引 `prefix`，应继承 | 误杀 | 误杀 | 误杀 | 误杀 |
| 前置 M2 插入 U+2028，M1 原文未动但行号移动，应继承 | 保住 | 保住 | 保住 | 保住 |
| `😀 ↔ \ud83d\ude00`，引同字段后面的 `prefix`，双向均应继承 | 误杀 | 误杀 | 误杀 | 误杀 |
| M1 内跨字段、含空白行的宽引文，只改 M2，应继承 | 保住 | 需附加规则 | 需附加规则 | 保住 |
| 干净 M1 末尾引 `alpha"},`，逗号在对象外，只改 M2，应继承 | 需附加规则 | 需附加规则 | 需附加规则 | 需附加规则；严格对象边界会误杀 |
| 中间版只有 `PLAN_SCHEMA` 确认投影，末版恢复草案拼写，应为 `delta_missing` | 保住缺口 | 保住缺口 | 保住缺口 | 保住缺口 |
| 补齐真实 `prior_chain[2]`，引 `to_state`；M1 的 `req_refs` 由两个相同元素减为一个、末版再恢复，现应继承 | 误杀 | 误杀 | 保住 | 误杀 |

宽引文的 S2/S3 在正例上会碰巧放行，但两字段原 token 各自保留、调换顺序后，完整引文可以消失。要同时通过正反例，就得再证明字段间的标点、空白和顺序。`PLAN_SCHEMA` 一行则恰好相反：测试要求保留缺口。受信 `prior_chain` 只补足原文；若每一跳对象字节确实相同，四案都能保住继承。表中最后一行是仓内**实际改变了数组重数**的夹具。[宽引文正反例](F:/codist/tests/test_doc_review_run.py:2859) · [跨对象逗号](F:/codist/tests/test_doc_review_run.py:3733) · [投影与三代快照](F:/codist/tests/test_doc_review_run.py:2494) · [U+2028 位移](F:/codist/tests/test_doc_review_run.py:2948) · [等价转义双向例](F:/codist/tests/test_doc_review_run.py:3497)

还有两项影响决策。第一，REQ-01 可以引用 M2 的 `title`。只改 M2 的 `to_state`，现有正例继承，S4 会误杀；反过来，M2 的 `title` 从 `enabled` 变为 `no longer enabled`，只看 REQ-01 自身的 S1/S2 又会误继承。第二，合法换钉会同时改写任务内的 `traces.prd`。机械比较完整任务会拒绝 T01、REQ-01、AC-01 三个明确要求继承的键，违反 AC-234/c3。这一例必须保住。[跨项引文](F:/codist/tests/test_doc_review_run.py:2930) · [等价换钉与漏换反例](F:/codist/tests/test_doc_review_run.py:3990)

### 2. 能够封闭的判据

**四个裸方案都不充分。S4 加上宿主确定的对象归属、等价 pin 处理和三态分流，可以封闭。** 建议把以下三条写成同一份生产、执行和重放契约。

1. **在来源版证明一次归属。** 从受信快照、执行、原始答卷及其实际展示材料重放出 `covered/clear`，再把完整引文归入唯一对象。一个保守实现可以接受同一对象内、连续且无截断的来源区间。多处候选若不能全部归到同一对象、旧切口歧义会影响归属、引文伸到对象外或位于未定义的散文区，均为 `prior_evidence_unverifiable`。禁止猜最近对象或去相邻任务找同词。[来源执行与继承边校验](F:/codist/src/codist/review_checks.py:2003)
2. **每一跳比较有身份的原文。** 保留现有项摘要和消费切片判定；另比较该项依赖的业务对象及实际被引对象的身份、成员关系和原始 UTF-8 区间。REQ 对应的关联 AC、跨项引用的 M2、上游材料均不能漏。直接取受信字节，重序列化、换行归一化及确认投影都不能提供原始拼写。图纸 `traces.prd` 只有在与顶层 pin 一致、消费切片已验证等价、证据未引用该 pin 成员时，才可从业务字节比较中排除。归属与字节一旦对应，来源对象内部的顺序、重数、括号、转义和换行自然一起保留，目标端无需搜索。[_item_digests](F:/codist/src/codist/review_checks.py:1215) · [_pins_status](F:/codist/src/codist/review_checks.py:1501) · [现有图纸切片边界](F:/codist/src/codist/review_checks.py:1624)
3. **分清重审和缺口。** 全链可证相同才 `inherited`。可独立证明当前版相对直接前驱有相关变化，才 `delta_current` 并实际派题。已证中间变更保留 `prior_chain_changed_intermediate`；缺原文、归属有歧义或只有投影，走 `delta_missing`。已提供的包与受信身份矛盾，走 `stale`。尤其不能拿 rev1 与 rev3 的差异覆盖不可核的 rev2。冻结计划继续约束实际派题及其收据；单改预算不改变 S4 的继承结论。[现有三类派题](F:/codist/src/codist/doc_review.py:298) · [R24 的缺跳与重切片反例](F:/codist/dispatch/DRW-0056/T02/astra-r24.md)

这个选择明确放弃了几种合法继承，也改变了相反方向的一类结果：只因别的对象挤占上游前十选行、或预算改变而移出目标分片，只要相关对象逐跳相同，S4 允许继承。若操作员仍要求**目标版也必须展示同一次命中**，S1–S4 均不满足，应保留窗口路线。[现有目标窗口断言](F:/codist/tests/test_doc_review_run.py:3537) · [预算对照](F:/codist/tests/test_doc_review_run.py:3893)

### 3. 历史比例与成本

**仓内没有可实测的生产 delta 继承率。** 我扫描了 `reviews/*.review.json`，四类文档共有 **50 份**显式 delta 报告：图纸 29、ARCH 11、PRD 9、里程碑 1。没有一份绑定 `input.doc_receipt`。旧报告的 `coverage` 无法区分本轮作答和逐项继承。下面是我从相邻注册版本复算的代理量；其中项摘要结果另用独立的字段比较复核过。[历史报告实例](F:/codist/reviews/PRD-0001.rev52.review.json) · [历史报告生效边界](F:/codist/drawings/DRW-0056.md:25)

| 样本 | 测得的量 | 决策含义 |
|---|---:|---|
| 9 次有 delta 报告的 PRD 修订 | 3,309 / 3,418 个本版项摘要未变，**96.8%** | 这是继承候选上限。仅 rev51→52 就有 430 / 444 项未变 |
| 29 次图纸 delta 中有相邻两版机器投影的 27 次 | 175 / 678 项摘要未变，**25.8%** | 图纸不能套用 PRD 的 97%；另 2 次未计入 |
| 可取得相邻两版图纸原文的 65 对，含归档及匹配版本的正本 | 726 项中 459 项摘要相同，其中 **455 项**所属任务原文也相同 | 整任务原文比较在这批候选上额外筛掉 **4 / 459，约 0.9%**。未计上游引文、散文、归属歧义与缺包 |

**压力情景。** 对 rev52 规模的 PRD，如果原本可继承的 430 项全部成为可证的当前变更，答题量从 14 项到 444 项，约 **32 倍**。执行器本来就逐正文片发请求，不能把这个倍数乘在调用次数或整轮耗时上。若每个新增结构化答案为 60–150 个输出 token、有效输出速度为 30–80 token/s，则多出约 **2.6万–6.5万输出 token、5–36 分钟/轮**。这是容量假设；历史 rev52 三次静态外审实录为 175、142、87 秒，走的是旧入口，不能用来标定逐项答题速度。[逐片执行循环](F:/codist/src/codist/doc_review.py:399) · [rev52 外审日志](F:/codist/dispatch/M10/PRD52/review-r1.log)

就 **M10B 收口**，若关键路径上还有三次这种大 PRD 重审，新增模型输出时间约 **16–108 分钟**，即几十分钟到约两小时，另计重试。若损失主要来自无可信历史包，则项进 `missing`，追加答题时间也不能消掉缺口。仓内没有剩余大 delta 次数和这类缺包的发生率，无法给出可信的固定延期；M10B 还另有 T03 消费门、真实 RUN 和重钉工作。[M10B 交接余项](F:/codist/dispatch/M10/HANDOFF-SUPERVISOR-r4.md:49)

### 4. 可删代码、保留代码和行数

- **删跨版目标命中算法。** 可替换 `_str_units`、转义内偏移、逐 token KMP、重叠命中绑定、`used_spans`、`_span_visible`、目标窗口重搜、重复 ID 下的局部反证，以及仅为继承沿链传递的 `_build_replay_window`。`_slice_spans` 可缩为按业务身份取原始区间及组合关系；重复 ID 或键导致归属不唯一时直接返回不可核。来源侧只保留证明对象归属所需的展示边界。[待替换实现](F:/codist/src/codist/review_checks.py:1657) · [现行逐跳核验](F:/codist/src/codist/review_checks.py:1917)
- **保留独立收据和真正的分片重放。** 保留本地 scope、项摘要、pins/消费切片、注册身份、逐跳链、来源 SHA、作者独立性、rubric、原始答卷、正文与证据分片，以及 64 KB 上限。`verify_evidence`、实际请求哈希、派题分桶和新包的受信 `content_shards` 都还有独立用途。旧包缺新字段时，只有来源归属可证才可参与新继承；真实历史收据按其版本验真，新策略由受信版本或生效点选择。[收据重放](F:/codist/src/codist/review_checks.py:1340) · [执行包生成](F:/codist/src/codist/doc_review.py:439)
- **行数是估算。** 实测 `review_checks.py` **2,157** 行、`doc_review.py` **556** 行。前者从原始 JSON 定位到历史窗口构造约 450 行，整段替换并补回对象索引、来源准入和三态比较，预计 **1,820–1,920** 行；后者保留源端重放及确定性派题，预计 **440–490** 行。没有补丁证明能回到注册图纸的 **1,817 / 400**。R23 派工允许 **2,200 / 600**，但图纸的 `done_when.fail` 仍明写原硬顶，这是独立的收口问题。[图纸硬顶](F:/codist/drawings/DRW-0056.md:403) · [R23 派工预算](F:/codist/dispatch/DRW-0056/T02/prompt-repair-r23.md:5)

### 5. 推荐与最小实施清单

不建议再开一轮“修完 R24 即收口”的窗口补丁。R19、R21（含续跑）、R23 的 worker 收据合计 **5,217 秒，约 87 分钟**，尚未计独立评审；R24 仍列出 5 个 P1、3 个 P2。继续窗口路线，排期至少应留一轮实现加一轮独立复审；按最近三轮的表现，为再做 **2–3 个修复／复审循环**留量较合理。没有证据能保证第三轮封闭，剩余风险集中在历史切口、无标签容器和缺证时分流。[R23 收据](F:/codist/dispatch/DRW-0056/T02/report-r23.md) · [R24 复审](F:/codist/dispatch/DRW-0056/T02/astra-r24.md)

**S4 的生产改动仍属 T02 写集。** REQ-208 与 AC-234 的文字没有规定目标窗口，等价换钉正例必须继续通过。建议由督导先替换 R23 修复合同，登记哪些正例改判。**单因切换算法无需 amend；按目前行数估算，建议把图纸预算差异一并走正式 amend 或既有获授权的合同结算。** 若最终代码落回原硬顶、冻结的 C-01～C-04 全部满足，可省预算 amend。T03 负责 CLI、发布与正式注册接线。[T02 写集](F:/codist/drawings/DRW-0056.md:429) · [T03 边界](F:/codist/drawings/DRW-0056.md:17)

1. **先固定改判表。** 同字段引文外转义、代理对、同对象无关成员变化，按可证的当前原文变化派题；中间对象已变后恢复记链缺口。严格对象边界下，`alpha"},` 等越界证据记不可核。只改预算或选行排名，相关对象未动则继承。保留 U+2028 外部位移、对象内连续宽引文、合法等价换钉三组正例。
2. **把反例做成真实派题断言。** 建议新增 `test_delta_object_identity_and_raw_bytes`、`test_delta_object_chain_gap_precedes_later_difference`、`test_delta_object_equivalence_is_budget_independent`。每组都用 `run_document_review` 生成真实前报，再经 `document_receipt_inputs → run_document_review → verify_document_receipt`。同时断言 `inherited/current/missing`、适配器实际收到的 `ASSIGNED_KEYS` 和重放结果。覆盖相邻 T01/T02 的 `[]`、CR/CRLF、重复 ID、外层逗号、缺中间原文、篡改快照或执行 SHA，以及删计划后换预算。
3. **按原合同收据验收。** 在 `tests.test_doc_review_run.DocReviewRun` 下执行原四项 `test_scope_is_local_and_missing_one_ac_fails`、`test_unknown_duplicate_or_forged_evidence_rejected`、`test_delta_coverage_needs_prior_evidence`、`test_sharded_receipts_rebuild_coverage_within_size`，另点名 `test_delta_equivalent_repin_with_valid_task_traces`、`test_delta_confirmed_milestone_round_trip` 和 `test_delta_rebound_bundle_needs_trusted_execution`。最后跑全模块、R23 的六组关联回归及 `codist.arch check`。T03 再用 `codist.review run --type drawing` 产正式包，由注册门拒绝篡改件。本次只读调查做了源码核对与历史数据复算，未运行测试套件；16/16 与 159/159 是 R23 的既有收据。[原四项验收](F:/codist/drawings/DRW-0056.md:251) · [回归命令与既有结果](F:/codist/dispatch/DRW-0056/T02/report-r23.md)