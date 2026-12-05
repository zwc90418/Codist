verdict: fail

T02 仍不能收口。最直接的阻断有两条：R7 测试里那份“未改项全部算作 `current`”的报告，在成为下一版的前报时仍可取得继承资格；里程碑 delta 虽然传入了目标 ID，闭包实际核验的仍是上版确认计划的需求分配。

## P0

未发现 P0。

## P1

1. **历史前报重放仍可接受错误的三类分流。** 现有测试已经生成 `fc_res`，并断言这份全 `current` 报告生成成功。直接重放时，测试显式传入 `expected_inherited` 和 `expected_missing`，所以能拒绝它。但把同一份 rev2 注册后作为 rev3 的前报，`_verify_prior_node` 调用重放时两张表都没传。此时预期派题键又从收据行推导，`fc_res` 的真实执行摘要恰好与全量派题一致，rev3 可以继承本应在 rev2 列缺口或继承的行。最小修法是让每个历史 delta 节点从宿主受信事实取得当版分流，再核题面和逐行来源。回归断言可直接沿用 `fc_res`，把它送入 rev3 的 `document_receipt_inputs`。另有一处生成端行为也应一起修：`split_bad` 已成立时仍构造 `pend` 并调用执行器，应在派题前返回 stale。[现成反例](F:/codist/tests/test_doc_review_run.py:2158) · [历史调用](F:/codist/src/codist/review_checks.py:1705) · [派题键回退](F:/codist/src/codist/review_checks.py:1507) · [生成端回退](F:/codist/src/codist/doc_review.py:204) · [执行调用](F:/codist/src/codist/doc_review.py:358)

2. **引文在别处出现，就能掩盖所引正文已经反转。** 首次验证使用 `material/line/end_line`，继承时却只查 `quote in txt`。沿用新增测试，让 rev2 在原位置把“必须校验签名”改为“允许跳过签名”，再在文末“旧版说明”中保留原句。机器项、pins 和原句字串都满足当前检查，`REQ-01` 会继续继承。上游材料走同样的全文查找。中间版缺原文时，`quote` 出现在 `json.dumps(blk)` 的任意位置也会被当成保留。最小修法是保留原始引用范围及其上下文，逐边核对可定位的对应片段。当前位置已变就归 `delta_current`，历史位置无法确认就列缺口。[首次定位](F:/codist/src/codist/doc_review.py:150) · [继承比较](F:/codist/src/codist/review_checks.py:1612) · [现有正文反例](F:/codist/tests/test_doc_review_run.py:2509)

3. **历史跨图 pin 无从还原时，未改行仍会被派为 `current`。** `_historical_cross_pins` 找不到注册时点或当时的目标版会返回 `None`。在直接前驱分支，这只会留下 `base_pin_map=None`，随后 `base_pins_eq=False`，即使任务摘要完全相同也会进入 `delta_current`。例如注册投影可读、今天能解析目标图，但缺少历史目标版本事件，且没有可用前报时，模型仍可答全并取得覆盖。最小修法是区分“已证实切片改变”和“历史 pin 不可核”，对后者把受影响的同摘要行列入 `delta_missing`。现有 `A→B→A` 用例提供了完整事件，只覆盖前一种情况。[历史还原失败出口](F:/codist/src/codist/review_checks.py:1585) · [直接前驱](F:/codist/src/codist/review_checks.py:1725) · [分流](F:/codist/src/codist/review_checks.py:1741) · [现有用例](F:/codist/tests/test_doc_review_run.py:2472)

4. **里程碑 delta 用旧需求映射和旧 PRD pin 证明新计划。** 调用方从候选选出 `mid`，`milestone_to_state_from_root` 又从磁盘加载已确认计划，使用其中的 `requirement_milestone` 和 PRD pin。若候选给已有 M2 新增一条没有图纸覆盖的需求，旧 M2 已覆盖就可能误报 `provable=True`；若候选新增 M3，即使其需求和 AC 已有图纸覆盖，旧映射中没有 M3，也会误报缺口。现有正例只改 `to_state` 字符串，需求归属和 pin 均相同。另一个可见偏差是 `downstream_drawings` 取了全仓所有最新图纸，插入或重排时，无关图纸也能触发 impact 要求。最小修法是用 `milestones.plan_document(block)` 和候选 pin 做闭包，从前后计划差异选受影响 ID，按这些 ID 的下游关系收集图纸。[候选调用与图纸集合](F:/codist/src/codist/review_checks.py:1804) · [实际闭包输入](F:/codist/src/codist/review_checks.py:910) · [候选计划投影](F:/codist/src/codist/milestones.py:694) · [现有正例](F:/codist/tests/test_doc_review_run.py:2256)

5. **历史 `downstream_drawings` 可以改变，受信执行摘要仍然匹配。** 里程碑题面只序列化 `to_state`，重跑 rubric 却还消费 `downstream_drawings`。不传 `expected_facts` 时，把事实附件中的下游图纸清空并更新附件与收据的引用，既不会改变 `prompt_sha256`，也不会触发 `_facts_valid`。这会改变“插入或重排是否必须有 impact 记录”的阻断判据。最小修法是把完整规范化 `facts_sha256` 纳入宿主受信的执行事实，重放时核对；增加只改变 `downstream_drawings`、保留原受信执行摘要的负例。[题面字段](F:/codist/src/codist/doc_review.py:120) · [rubric 消费字段](F:/codist/src/codist/doc_review.py:192) · [执行事实内容](F:/codist/src/codist/doc_review.py:318) · [历史事实校验](F:/codist/src/codist/review_checks.py:1445)

## P2

1. **里程碑候选身份和中间版确认唯一性各有一条漏路。** 将合法草案字节交给 `docs/plan.milestones.json` 路径，schema 检查通过，`candidate_axes` 会给它 `PLAN/当前版` 身份，候选入口没有再要求 `MILESTONES`。此外，直接来源和带包中间版会核 `len(evs) == 1`，无包中间版却走 `_baseline_block_for` 并跳过里程碑身份检查。例如 rev3 引 rev1，只有中间 rev2 有两条同摘要确认，此路径没有执行唯一性判据。最小修法是在 T02 候选入口检查解析后的 ID，并让每个参与验边的里程碑版本共用唯一确认事件及 `plan_digest` 检查。[候选入口](F:/codist/src/codist/review_checks.py:1763) · [路径身份](F:/codist/src/codist/review_model.py:102) · [无包中间版](F:/codist/src/codist/review_checks.py:1641)

2. **递归引文丢失原材料身份，合法多跳会误拒。** `inh_ev[pair]` 原样保留祖先的 `material`，下一跳却拿直接前报的候选路径识别“本制品正文”。若 rev1、rev2 使用不同的合法草案路径，rev2 可以继承 rev1 的正文引文；到 rev3，rev1 路径会被当作上游 pin 路径查找，最终得到 `unverifiable`。上游等价换 pin 后，原快照路径变化也有同一问题。最小修法是随引文保存“本制品”或上游 `(kind,id)` 的稳定身份，以及原始位置，逐跳解析到该节点的材料。[材料识别](F:/codist/src/codist/review_checks.py:1612) · [递归传递](F:/codist/src/codist/review_checks.py:1703) · [下一跳调用](F:/codist/src/codist/review_checks.py:1743)

3. **带包中间节点缺宿主凭据时，stale 原因被吞掉。** 在四代正例中只省略 `prior_chain[2]` 的作者通道，中间节点确实不能授予继承，但调用处只取 `_verify_prior_node(...)[0]`。外层最终得到 `prior_evidence_unverifiable`，丢失承诺的 `E_REVIEW_RECORD_STALE` 和 `/input/prior/trusted_host`。最小修法是连同节点缓存并上送结构化 findings，对受影响行标记 `prior_evidence_stale`。[中间节点调用](F:/codist/src/codist/review_checks.py:1637) · [原始错误](F:/codist/src/codist/review_checks.py:1666) · [最终原因](F:/codist/src/codist/review_checks.py:1747)

4. **节点摘要和边 pin 已缓存，逐项重放仍有重复全量工作。** `1507` 行在每个 scope 项上重新构造两个集合的并集；大部分行继承时，这一处就会产生平方级集合复制。对多行引用同一上游快照的情况，`_try_reg_path` 还会逐行调用 `read_registered` 读取并哈希整份文件，随后再读正文。最小修法是把并集提到推导式外，并在本次核验内按 pin 缓存已验证的材料路径和正文。此项依据调用次数判断，未做耗时测量。[集合构造](F:/codist/src/codist/review_checks.py:1507) · [逐行材料读取](F:/codist/src/codist/review_checks.py:1618) · [路径解析](F:/codist/src/codist/review_checks.py:1627)

5. **确定性修复适用于新包，旧题面没有版本区分。** 例如旧图纸 baseline 的 pin 按 `kind,id,rev,hash` 插入顺序生成题面，新代码按键排序后得到不同字节。旧包保存的受信 `prompt_sha256` 会被判 stale，即使证据完整。当前收据仍使用 `@1`。若需消费 R7 前生成的证据包，最小修法是记录题面格式版本，按版本重放，并用一份旧 pin 题面固定兼容行为。[收据版本](F:/codist/src/codist/doc_review.py:14) · [序列化](F:/codist/src/codist/doc_review.py:43) · [pin 进入题面](F:/codist/src/codist/doc_review.py:129) · [重算](F:/codist/src/codist/review_checks.py:1511)

## P3

指定的固定提示词断言已删除。测试说明另有一处小偏差：省略作者通道的普通前报和 `spoof_rep` 两个分支都断言了拒绝及空 `inherited`，但没有逐项断言 `REQ-01` 为 `missing/prior_evidence_stale`。可复用相邻的缺执行摘要分支断言，补齐本轮声称的测试覆盖。[普通前报](F:/codist/tests/test_doc_review_run.py:2633) · [同 worker 前报](F:/codist/tests/test_doc_review_run.py:2681)

## R6 十项契约核对

| R6 项 | 判定 | 源码核对结果 |
|---|---|---|
| P1-1 宿主受信执行与作者 | 部分落实 | 直接、递归和带包中间来源都要求两项凭据；中间节点的 stale 原因未上送。 |
| P1-2 确定性题面 | 新包通过 | 多键 `impact` 的生成和回读共用键排序，正例未传 `expected_facts`；旧题面兼容见 P2-5。 |
| P1-3 三类分流 | 未通过 | 显式传宿主分流的直接重放能拒绝错报，授予下一代继承资格的调用仍可绕过。 |
| P1-4 逐边核引文 | 未通过 | 原句完全消失的单跳可识别；异处同句会误继承，多跳路径变化会误拒。 |
| P1-5 历史跨图 pin | 部分落实 | 有完整注册事件时可识别 `A→B→A`；直接前驱历史 pin 不可核时误归 `current`。 |
| P1-6 里程碑 `to_state` | 未通过 | 改目标态文案的 rev2 已有执行与重放正例；新增里程碑或变更需求归属仍使用旧映射。 |
| P2-1 候选与唯一确认 | 部分落实 | 正式计划冒充草案、直接来源重复确认均被拒；反向路径身份及无包中间版仍漏检。 |
| P2-2 历史里程碑证据包 | 通过所列正例 | 四代夹具确实提供 rev2、rev3 包，逐版核 `plan_digest`，并断言 rev4 可继承 `REQ-01`。 |
| P2-3 节点与边缓存 | 指定缓存已落实 | 项摘要和相邻边 pin 已移出逐项全算；另有集合复制及上游快照重复读取。 |
| P3 固定提示词断言 | 通过 | 指定 `assertNotIn` 已删除；其余同文案出现于夹具输入。 |

本次仅作静态只读复核，未运行测试套件或写入命令。四个受限模块行数已用两种只读方式核对，分别为 **399、615、934、1813**，均在上限内。测试退出码和 `git diff --check` 沿用本轮提供的记录，未独立验证工作区差异。0058/0059 未纳入判定。