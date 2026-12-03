verdict: fail

**DRW-0056 rev1 / T02 仍不能收口。** R7 原评审中的全 `current` 反例已被拦住，`split_bad` 也会在调用适配器前失败。但历史重放与生成端对同一行仍能算出不同分流，旧里程碑包也仍能在保留受信执行摘要的情况下改变 rubric 使用的事实。

## P0

未发现 P0。

## P1

1. **历史重放会把生成端判为 `missing` 的项接受为 `current`。** 设 rev1 报告为合法的 `pass-with-notes`，其中 `REQ-01` 是已覆盖的非阻断 `finding`。rev2 保持项摘要和 pins，只改该行引用的正文。生成端只对 `prior_clear` 中的项检查正文变化，因此此项应为 `prior_item_not_clear`。历史端却对前报所有有引文的项调用 `_evidence_preserved`，一旦返回 `cur_changed`，就允许该项按 `current` 派题。沿用 `fc_res` 的构造，只把这一项从 `missing` 移入 `current`，其余分流保持正确，rev3 带 rev1 包重放时便可接受 rev2 的错误覆盖。最小修法是让生成与历史重放共用逐项分流函数，至少让历史端的正文变化例外也要求前项为 `covered/clear`。[生成端](F:/codist/src/codist/review_checks.py:1726) · [历史端](F:/codist/src/codist/review_checks.py:1685) · [现有反例构造](F:/codist/tests/test_doc_review_run.py:2158)

2. **正文仍可被误认作机器块，机器块引文也可跨过失真的中间版。** `_machine_range` 取第一个以 ` ```codist-` 开头的围栏。合法 PRD 在正式 `codist-prd` 块前放一个 `codist-example` 示例，若引文在示例内，改掉原位置并把旧句留在示例另一行，重放仍能判保留。另一路无需示例围栏：rev1 的 `REQ-01` 引用了机器块中 `REQ-02` 的一句话，rev2 改掉该句且只有注册机器块，rev3 恢复原句。`REQ-01` 自身摘要三版相等，`txt is None` 分支直接跳过 rev2，于是错误继承。最小修法是按制品解析器的准确围栏确定范围，并把机器引文绑定到实际引用的字段或切片。中间版无法核对该字段时应列 `unverifiable`。[范围识别](F:/codist/src/codist/review_checks.py:1578) · [逐跳检查](F:/codist/src/codist/review_checks.py:1604) · [首次引文校验](F:/codist/src/codist/doc_review.py:145)

3. **历史 pin 可定位、消费切片不可核时，未改项仍进入 `delta_current`。** R8 修复了 `base_pin_map is None`。但两版目标图的 pin 和哈希都能还原时，`_pins_equivalent` 只保留 `PinVerdict.equivalent`。例如消费图的 `T01` 一直依赖 `DRW-0001/T99`，两个注册目标版都缺 `T99`，则切片比较没有两侧摘要，返回 `missing_subscribed_item`。此时 `base_pin_unverifiable=False`、`base_pins_eq=False`，同摘要的 `T01` 仍被派题。最小修法是保留“等价、已证实改变、不可核”三个结果，生成和历史重放共用，第三类进入 `prior_pins_unverifiable`。[比较结果被折成布尔值](F:/codist/src/codist/review_checks.py:1576) · [分流](F:/codist/src/codist/review_checks.py:1731) · [现有测试只覆盖历史版本找不到](F:/codist/tests/test_doc_review_run.py:2612)

4. **旧里程碑 delta 包仍能重绑 `downstream_drawings`。** 新包的 `exec.facts_sha256` 核对有效。对没有该字段且没有 `prompt_format` 的旧包，核对会被跳过；历史调用也允许省略 `expected_facts`。保留原执行记录、答卷及原题面中 `to_state` 的序列化顺序，只改变事实附件的 `downstream_drawings` 并更新附件和收据引用，受信 `prompt_sha256` 不变，但重跑 rubric 时插入或重排所需的 impact 判据会改变。最小修法是对这类旧包从宿主取得可信历史事实或摘要；缺少凭据时拒绝其授予继承资格。现有负例只用了含新字段的执行记录。[兼容分支](F:/codist/src/codist/review_checks.py:1345) · [事实来源](F:/codist/src/codist/review_checks.py:1445) · [题面字段](F:/codist/src/codist/doc_review.py:115) · [rubric 消费字段](F:/codist/src/codist/doc_review.py:187) · [现有负例](F:/codist/tests/test_doc_review_run.py:2302)

## P2

1. **已判 stale 的真实前报仍会调用外部执行器。** 直接把测试中的 `in_d3` 传给 `run_document_review` 即可。此时 `prior_check` 是 `supplied=True, ok=False, receipt_verified=False`，`inherited` 为空，三类集合完整。`unverified_prior` 却要求 `ok` 为真，因而返回空 `inh_findings` 并进入 `_execute_shards`，即使最后报告为 fail。应在已供前报验证失败时走现有零执行失败分支，保留原 finding，并给 `in_d3` 补适配器调用数为零的断言。[判据](F:/codist/src/codist/doc_review.py:193) · [执行分支](F:/codist/src/codist/doc_review.py:353) · [现成输入](F:/codist/tests/test_doc_review_run.py:2581)

2. **里程碑只删除独立末端时，影响面会扩大到所有保留里程碑。** 例如候选 PRD 与计划一起移除独立末端 M3 及其唯一需求，M1、M2 的签名和需求切片均不变。`target_mids` 先只遍历候选中的 ID，结果为空便回退到全部 M1、M2，随后才加入已删 M3。无关图纸因此进入 `downstream_drawings`，无关里程碑的既有缺口也能使 `provable=False`。应先在前后 ID 并集上求差，再分别确定需要证明的候选目标和需要追踪影响的旧目标。[目标选择](F:/codist/src/codist/review_checks.py:1750) · [下游闭包](F:/codist/src/codist/review_checks.py:1758)

3. **缺字段的里程碑候选会抛异常。** 在已有确认版时，提交 schema 和 pins 合法但缺 `milestones` 的草案，可通过解析和候选身份检查，随后 `_milestone_delta_facts` 调用 `plan_document`，直接索引 `block["milestones"]` 抛出 `KeyError`。应在投影前校验所需字段及行形状，返回带字段路径的 finding。[候选调用](F:/codist/src/codist/review_checks.py:1743) · [直接索引](F:/codist/src/codist/milestones.py:697)

4. **正式计划路径的同义写法仍能取得草案身份。** 把现有反例路径换成 `docs/./plan.milestones.json`，仍指向同一文件，但 `_is_confirmed_plan` 只清理开头的点和斜杠，返回假。`candidate_axes` 随后返回 `MILESTONES`，新增 ID 检查放行。应先规范化仓库相对路径，再识别正式计划，并把此路径加入现有双向身份测试。[路径判定](F:/codist/src/codist/review_model.py:79) · [候选检查](F:/codist/src/codist/review_checks.py:1775) · [现有测试](F:/codist/tests/test_doc_review_run.py:2278)

5. **无包中间版的确认冲突仍可能丢失 stale 原因。** 四代里程碑中，rev4 引 rev1，rev2 无包且有两条确认，磁盘计划已是 rev3。若注册读取先因 rev2 摘要与当前文件不符而抛错，`_baseline_block_for` 将其压成 `None`。`_load_mid_node` 随即跳过唯一确认检查并缓存 `(None, [])`，外层只得到 `prior_evidence_unverifiable`。重复确认本可仅凭账本确证。应独立检查确认事件唯一性，并把注册读取中的结构化冲突传回；单纯缺历史正文仍可保留 `unverifiable`。[异常丢失处](F:/codist/src/codist/review_checks.py:1531) · [中间节点](F:/codist/src/codist/review_checks.py:1621) · [外层归类](F:/codist/src/codist/review_checks.py:1634)

6. **无 `prompt_format` 的旧包仍有两类合法题面会误拒。** R7 本身已生成排序题面，却尚未写版本；当前读取器会一律按未排序重放。此外，更早的 PRD delta 用插入序生成多键 `impact`，事实附件经 canonical JSON 落盘后已经改变键序，单独恢复 pin 的顺序无法还原原题面。应按历史生产格式重建候选题面，并以原宿主 `prompt_sha256` 精确核对；用固定的 R7 排序包和更早的多键 `impact` 包验证。现有旧包测试用当前 builder 临时生成单一图纸题面。[版本选择](F:/codist/src/codist/review_checks.py:1431) · [旧题面重建](F:/codist/src/codist/review_checks.py:1488) · [原始 impact 字段顺序](F:/codist/src/codist/review_checks.py:732) · [旧包测试](F:/codist/tests/test_doc_review_run.py:2709)

7. **逐项重放新增了对本制品正文的重复全量扫描。** `non_cur` 和按 pin 的材料缓存均已落实。但每条本制品引文都会重新 `splitlines()`，随后 `_machine_range()` 再拆分并扫描同一正文；逐边检查还会为每条机器引文重新拼接整块。若有 N 项引用同一份 L 行正文，工作量仍随 N×L 增长。应按节点缓存正文行、准确机器块范围及用于引文核对的切片。本项按调用次数判定，未做耗时测量。[规范化](F:/codist/src/codist/review_checks.py:1595) · [逐边重复工作](F:/codist/src/codist/review_checks.py:1608)

## P3

未发现新增 P3。普通前报和 `spoof_rep` 省略作者通道时，现已分别逐项断言 `REQ-01 == prior_evidence_stale`。[普通前报](F:/codist/tests/test_doc_review_run.py:2850) · [同 worker 前报](F:/codist/tests/test_doc_review_run.py:2899)

## R7 全部 11 项契约核对

| R7 项 | 判定 | 源码核对结果 |
|---|---|---|
| P1-1 历史分流与零执行 | 部分修复 | `fc_res`、伪造 baseline、`split_bad` 已拦；非 clear 前项和已判 stale 前报仍有分歧。 |
| P1-2 引文逐边核对 | 部分修复 | 普通正文同位置及上下文已核；围栏误识别和无原文机器引文仍可误继承。 |
| P1-3 历史跨图 pin | 部分修复 | 历史版本找不到时已列 missing；pin 可定位而切片不可核时仍派 current。 |
| P1-4 里程碑候选闭包 | 部分修复 | 候选 PRD、M2 新增需求、M3 新增覆盖路径已接通；纯删除的影响面过宽。 |
| P1-5 受信事实摘要 | 新包通过 | 新执行摘要覆盖完整事实附件；旧里程碑包仍缺可信绑定。 |
| P2-1 候选身份与唯一确认 | 部分修复 | 标准正式路径和可读取中间版已拦；同义路径及先读失败的中间版仍有漏路。 |
| P2-2 稳定材料身份 | 通过 | `("self",)` 与 `("up", kind, id)` 随继承边传递，覆盖草案换路径和上游等价换钉。 |
| P2-3 结构化 stale 上送 | 部分修复 | 带包节点的 `/input/prior/trusted_host` 已能上送；无包节点可在缓存前丢失错误。 |
| P2-4 集合与材料缓存 | 指定两处通过 | 集合并集已移出推导式，上游材料已按 pin 缓存；本制品仍有逐项全量扫描。 |
| P2-5 旧题面兼容 | 部分修复 | 新格式和未知字符串版本已区分；无版本排序包及旧多键事实未完整兼容。 |
| P3 两条逐项断言 | 通过 | 两个省略作者通道的分支均已补齐指定断言。 |

本次只读静态复核，未执行测试或写入命令，0058/0059 未纳入判定。四个模块行数以两种只读方式核得 **395、615、934、1810**，均在上限内。测试退出码和 `git diff --check` 沿用题中记录；本次 Git 状态查询未成功，因此未独立确认零改动清单。