verdict: fail

T02 还不能收口。无前报时主动补答、PRD 的 `A→B→A`、图纸生产投影与归档正文分离，这三条修复在源码和断言中都已落地。阻断仍在继承与重放路径上：缺少宿主受信事实可以继承，合法历史题面可能重放失败，正式确认后的里程碑 delta 也没有可通过的完整正例。

## P0

未发现 P0。

## P1

1. **缺少宿主受信事实时，前报仍能取得继承资格。** `trusted_exec_sha256` 和 `author_channel` 只有传入时才校验，递归祖先也允许两者缺省。可以直接沿用新增测试中的 `spoof_rep`：保留原始执行摘要，只省略 `prior_author_channel`，同 worker 的两份 `declared=True` 就能通过最后的独立性判断。全副本重绑用例省略受信执行摘要也有同样缺口。最小修法是在 `_verify_prior_node` 授予继承资格前，要求每个来源节点都有宿主提供的执行摘要和作者身份，缺一就将受影响行列为 `missing`。生产发布接线仍可留给 T03。[执行摘要检查](F:/codist/src/codist/review_checks.py:1365) · [作者检查](F:/codist/src/codist/review_checks.py:1391) · [祖先调用](F:/codist/src/codist/review_checks.py:1642) · [同 worker 反例](F:/codist/tests/test_doc_review_run.py:2483)

2. **历史事实内容相同，合法题面仍会被判 stale。** 生成题面时 `_js` 保留字典插入顺序，`facts_file` 则按键排序保存。我从 `prd_delta_impact` 的源码独立核对了顺序：生成时第二个键是 `milestones`，从证据包回读后第二个键是 `drawing_for_req`。已确认计划下的 PRD delta 因此可以在下一版重放时得到不同的 `prompt_sha256`，即使文件和答卷均未改动。最小修法是让生成与重放共用确定性的题面序列化，并用一份含真实 `impact` 的通过报告做落包再回读的正例。[题面序列化](F:/codist/src/codist/doc_review.py:43) · [事实落包](F:/codist/src/codist/doc_review.py:305) · [影响面字段顺序](F:/codist/src/codist/review_checks.py:732) · [题面重算](F:/codist/src/codist/review_checks.py:1519)

3. **三类分流没有成为生成和重放共同遵守的合同。** `run_document_review` 不读取 `delta_current`，只从全 scope 减去传入的 `inherited` 和 `delta_missing`。现有测试把一个已经判为本轮变化的 `REQ-02` 再塞进 `inherited`，并明确断言生产者返回 `ok=True`。反方向也有缺口：重放用收据自述的 `source` 推导本应分给模型的键，即使传了 `expected_inherited`，标成 `current` 的行也不会与该表核对。最小修法是验证三类互斥且并集等于 scope，只用 `delta_current` 派题；重放时由宿主的历史分流决定预期来源，逐行比对。[生成端](F:/codist/src/codist/doc_review.py:355) · [重放端](F:/codist/src/codist/review_checks.py:1503) · [已断言生产端误放的用例](F:/codist/tests/test_doc_review_run.py:2142)

4. **旧答卷引用的正文已改变，旧 clear 仍可继承。** 例如 rev1 的理由引用 Markdown 正文中对某项验收条件的说明，rev2 删除或反转这句话，但保留相同的 REQ/AC 机器记录和 pins。旧引文能在 rev1 快照上重放，随后 `_hops_preserve_item` 只比较机器项摘要与 pins，仍会把该行计入 rev2 覆盖。调查明确点名了这种“引文原本真实、所依赖材料后来改变”的反例。最小修法是沿来源行提取实际引用的材料片段，逐边核对其内容；片段发生实质变化则归本轮审，无法核实则列缺口。[原答卷引文重核](F:/codist/src/codist/review_checks.py:1528) · [继承边判据](F:/codist/src/codist/review_checks.py:1607) · [进入继承的位置](F:/codist/src/codist/review_checks.py:1679)

5. **历史跨图依赖可能按今天的版本重建，掩盖中间切片变化。** 对未显式带版号的跨图 `depends_on`，重建中间节点时没有传入该节点当时的 pins，解析器会取目标图当前最新版。例如来源版和候选版消费的导出都是 A，中间版实际消费过 B，目标图现在又导出 A；重放中间版时可把当时的 B 读成今天的 A。最小修法是使用该版已绑定的历史 pin，或从该版注册时点还原。历史 pin 无从确认时，应列缺口。现有 `middle_hop_changed_slice_only` 覆盖了显式 PRD pin 的情形。[中间节点取 pins](F:/codist/src/codist/review_checks.py:1601) · [跨图版本解析](F:/codist/src/codist/review_checks.py:352) · [现有中间跳夹具](F:/codist/tests/test_doc_review_run.py:2312)

6. **正式确认后的里程碑 delta 会因缺少目标里程碑而失败。** `plan_document` 写出 `milestones[]` 和 `requirement_milestone`，没有顶层 `milestone`。T02 调用 `milestone_to_state_from_root(root_path)` 时也没有传目标 ID，最终得到 `provable=False`，delta rubric 随即阻断。真实 confirm 测试证明了 rev1 能确认、rev2 能算出继承表，但正例停在 `document_receipt_inputs`，没有让合法 rev2 跑完 `run_document_review`。最小修法是从候选变更确定受影响的里程碑，按 ID 计算并传入可证性事实，补一条合法 rev2 通过并可回放的断言。[T02 调用点](F:/codist/src/codist/review_checks.py:1736) · [缺目标时的返回值](F:/codist/src/codist/review_checks.py:890) · [正式计划结构](F:/codist/src/codist/milestones.py:710) · [正例终点](F:/codist/tests/test_doc_review_run.py:2183)

## P2

1. **里程碑候选入口与确认事件唯一性各漏一项。** 当前入口只显式拒绝图纸投影。把正式计划 JSON 放到草案 `.json` 路径，会得到 `MILESTONES/下一版` 身份，而正式计划行没有 `req_refs`，可导出空 scope。另一个反例是同一 `PLAN/rev` 有两条相同 `plan_digest` 的确认事件：`len(digs) == 1` 仍成立，不满足用户要求的事件唯一性。最小修法是候选入口校验草案 schema 与 `MILESTONES` 身份，来源端先要求 `len(evs) == 1` 再核摘要。[候选入口](F:/codist/src/codist/review_checks.py:1695) · [路径身份判断](F:/codist/src/codist/review_model.py:102) · [确认事件判定](F:/codist/src/codist/review_checks.py:1584)

2. **历史里程碑中间版只能从最新正式计划读取，合法继承会误拒。** 例如 rev4 引用 rev1，rev2、rev3 只修改其他里程碑，目标 REQ 始终未变。核 rev2 时，`_baseline_block_for` 实际读取已被 rev3 覆盖的同一份 `plan.milestones.json`，它无法匹配 rev2 的确认摘要。即使调用者提供了 rev2 历史证据，中间节点这条路径也不会读取。最小修法是优先读取该版证据包中的原文，以该版唯一确认事件核 `plan_digest`，再比较业务行。[历史基线读取](F:/codist/src/codist/review_checks.py:1567) · [中间节点调用](F:/codist/src/codist/review_checks.py:1598) · [确认覆盖单一计划文件](F:/codist/src/codist/milestones.py:904)

3. **逐项验边重复计算整份文档的摘要。** 对每一条可继承行，`_hops_preserve_item` 都重新计算每条边两端的全量 `_item_digests`。PRD 的每个单项摘要又会索引整份 REQ/AC 集合。大 PRD、多跳且大部分未变时，这段工作随行数叠加，现有 `mid_cache` 只缓存机器块和 pins。最小修法是每个节点只计算一次项摘要表，每条边只计算一次 pin 等价性，逐项核对只查表。本次未做耗时测量。[逐项入口](F:/codist/src/codist/review_checks.py:1677) · [重复计算处](F:/codist/src/codist/review_checks.py:1607) · [PRD 摘要构造](F:/codist/src/codist/review_checks.py:1283)

## P3

测试清理还剩一处固定提示词断言。`assertNotIn("完整三栏 JSON", seen_prompts[0])` 仍把业务验证绑在一句中文文案上。该用例已有原题面、正文标记、实际只读参数和结构化答卷断言，可以删除这条字串检查。[test_doc_review_run.py:166](F:/codist/tests/test_doc_review_run.py:166)

## 七项契约核对

| 必做项 | 判定 | 源码核对结果 |
|---|---|---|
| 1．三类分流 | 部分落实 | 普通无前报、坏前报且模型主动答全时，未改行确实为 `missing`，有原因且不进 coverage。生成与重放仍可接受和权威分流矛盾的来源。 |
| 2．两层快照 | 已落实 | 原文按 SHA 入包，执行重放核字节，缺显式旧原文可回读。图纸三个指定入口均拒正式投影，基线走 `require_text=True`。 |
| 3．收据链与历史事实 | 未通过 | 附件齐全，六项继承出处齐全，答卷可重建 findings、rubric、ARCH lines。受信事实可缺省，历史题面也不能稳定逐字节重建。 |
| 4．逐边转移 | 部分落实 | `max(prev_revs)`、严格降版和 PRD `A→B→A` 已落实。未定版跨图 pin、正文引文和历史里程碑中间版仍有漏验或误拒。 |
| 5．里程碑正式确认 | 部分落实 | rev1 确实把生成的报告送入真实 `confirm`，摘要篡改与旧原文缺失均有负例。合法 rev2 的完整执行、当前候选 schema、事件唯一性尚有缺口。 |
| 6．等价换钉与生产夹具 | 已落实所列修复 | 先核任务 `traces.prd`，再从业务行摘要剥离重复 pin。夹具使用 `drawing_registry.artifact_bytes(block)` 并保存归档正文。 |
| 7．测试清理与新增入口 | 部分落实 | 静态核到 8 个原入口、8 个新增入口，C-03 直接调用全部 8 个新增方法。固定提示词断言仍有残留，部分正例也未覆盖上述失败路径。 |

本次只读复核，没有运行测试套件或写入命令。用户列出的退出码作为既有运行证据。四个受限模块行数复核为 **399、615、934、1739**，均在上限内；`doc_review.py` 的项目内导入符合单向依赖约束。0058/0059 的工作区变化未计为 T02 问题。