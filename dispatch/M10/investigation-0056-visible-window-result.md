verdict: sound-with-changes

**“每跳都在实际可见窗口内核对同一次命中”可以关闭 R22 四条 P1，但需要改两处定义。** 第一，跨版本保持的是**同一结构位置上的命中**，窗口内的字节偏移可以随合法转义或前文移动。第二，窗口本身必须有受信依据。当前版先分流、后切片，历史版的 `prompt_sha256` 也未必能唯一确定原始字节边界。只改 `_evidence_preserved` 会留下缺口。[当前版分流](F:/codist/src/codist/review_checks.py:1983) · [执行器切片](F:/codist/src/codist/doc_review.py:248) · [历史请求重放](F:/codist/src/codist/review_checks.py:1398)

### 1. 四条 P1 与旧例能否同时关闭

我用生产函数做了只读内存复核。上游新版实际返回 `quote_not_at_line`，逐跳返回 `ok`。词元内切片只展示一次 `QMARK`，改掉该处后仍返回 `ok`；同片两次命中只生成一个绑定。无标签跨围栏例得到 `untagged_ctx`、空绑定和 `ok`。跨 M1 末尾逗号的引文得到 `cur_changed`。上游例注入了两版材料，未运行测试套件。[R22 反例](F:/codist/dispatch/DRW-0056/T02/astra-r22.md) · [来源归一化](F:/codist/src/codist/review_checks.py:1760) · [逐跳核验](F:/codist/src/codist/review_checks.py:1793)

| 情形 | 足以关闭的判据 |
|---|---|
| 160 字符上游摘录 | 按**该跳**的 pins、scope 和模块键重算选行。现行规则取前 10 个匹配行，无匹配取前 6 行，各取前 160 **字符**。同一命中移出前缀、所在行被挤出选集，已有可信目标窗口时均可证变。 |
| 词元内切片、同词多处 | 来源枚举展示行范围内全部命中，含重叠命中。每处保留对象身份、字段或数组元素、词元内区间。目标须在对应项的窗口里逐处一一匹配。同一目标命中不能抵偿两处来源命中，关联 AC、相邻任务或另一分片也不能代替。 |
| 无标签、散文、换行与围栏 | 每次实际命中分别认定栏外、围栏行、块内或跨界。把展示的逻辑换行映回片内实际可见的 LF、CRLF、裸 CR 或分隔符残段。只有引文连接了截断缺口两侧才算跨断口。申报行范围碰到围栏，不改变栏外 `alpha` 的归属。 |
| 重复 `id` 与跨对象宽引文 | 源、目标两侧使用同一局部证明条件。整段引文都落在可唯一定位的干净对象内，才可局部证变。`alpha"},` 的尾逗号属于外层数组，局部证明在此结束，结果为 `unverifiable`。 |

[选行与前缀规则](F:/codist/src/codist/review_checks.py:1435) · [分片及行表](F:/codist/src/codist/doc_review.py:62) · [展示验证](F:/codist/src/codist/doc_review.py:145) · [局部对象边界](F:/codist/src/codist/review_checks.py:1721)

**R18/R20 的正反例要求同时保留结构身份与原始拼写。** 单词元用逻辑字段、完整解码值摘要、解码字符位置及转义内偏移定位，再核对引用部分的原始字节。这样 `enabled → no longer enabled` 可证变，前置 `😀 ↔ \ud83d\ude00` 后面的 `prefix` 仍可继承，前文插入 U+2028 导致行号移动也可继承。宽引文要在目标找到**一个连续原文区间**，并核对所有交叠字段的顺序、重数和相对引文的区间。单纯要求“窗口内相同偏移”会误拒前两种合法位移，也挡不住同位置换字段。[R18 宽引文与字段变更断言](F:/codist/tests/test_doc_review_run.py:2844) · [行号位移断言](F:/codist/tests/test_doc_review_run.py:2935) · [等价转义断言](F:/codist/tests/test_doc_review_run.py:3472)

**另有一个窗口边界歧义。** 我用 `shard_text` 和 `build_doc_prompt` 独立验证了 `20 个 x + CRLF + Q + LF`。启用行号开销后，正文预算分别为 25、26 字节，第二片分别从 `CRLF` 和其中的 `LF` 开始，但两次生成的各片 prompt **逐字节相同**。因此，只有受信 `prompt_sha256` 时，无法确定第二片开头的 `\nQ` 对应哪段原文。正文 SHA、分片连续、展示重放成功这三项合起来，仍需补上对**实际切片清单**的信任，或证明所有相容切法对这次命中给出相同结果。[分片实现](F:/codist/src/codist/doc_review.py:62) · [清单校验](F:/codist/src/codist/review_checks.py:1260) · [受信执行文件内容](F:/codist/src/codist/doc_review.py:315)

### 2. 中间版缺窗口时如何分流

| 已有证据 | 结果 |
|---|---|
| 只有 `PLAN_SCHEMA` 确认投影、项摘要，或只有归档正文且无法确定该跳窗口 | `unverifiable → delta_missing[prior_evidence_unverifiable]`。删除 `tinfo is None` 时对 `obj_slice` 的 `continue`。rev3 恢复 rev1 原文也不能补证 rev2。 |
| `prior_chain` 有受信原文、执行绑定，且能为该项重建对应窗口 | 逐跳核验。全链保留才 `inherited`。已证中间跳变更走 `prior_chain_changed_intermediate`。已提供的链包若身份或摘要矛盾，保留 `stale`。 |
| 全局索引因重复 `id` 失败，但本轮可独立证明唯一、干净的 M1 对象内原绑定已变 | `cur_changed → delta_current`，实际派发 M1 对应项。M1 未变、M2 有歧义、M1 身份冲突，或宽引文伸出对象，均为 `unverifiable`。局部核验只提供反证。 |

不必要求中间版对继承项再答一次。`inherited` 行原本就没有本轮 `shard_index`。需要的是该版已执行的分片清单，以及能为该项**唯一选出对应分片**的宿主规则。不能从全部分片里挑含有引文的一片。现有 `_load_mid_node` 即使收到已核 `prior_chain` 节点，也只传下 block、pins、摘要和 `tinfo`，窗口在这里丢失。[中间节点装载](F:/codist/src/codist/review_checks.py:1827) · [投影与受信包正反例](F:/codist/tests/test_doc_review_run.py:2528) · [重复 id 实际派题断言](F:/codist/tests/test_doc_review_run.py:2812)

### 3. 持久化、写集与行数

- **现有收据已有** `content_shards[].start_byte/end_byte`、起止行、分片 SHA、原文快照，以及当前答题项的 `shard_index`。`upstream_lines` 只存选中行号。摘录前缀文本从该版材料重放；围栏归属、词元和命中偏移在内存派生。`inherited_from.shard_sha256` 指向来源**证据分片**，不能充当目标正文窗口。[收据生成](F:/codist/src/codist/doc_review.py:297) · [逐项窗口派生](F:/codist/src/codist/review_checks.py:1408) · [继承记录](F:/codist/src/codist/review_checks.py:1934)
- **无需逐项持久化前缀、围栏和命中表。** 若要在 CRLF 歧义处也作肯定判定，最小持久化改动是在宿主受信 exec 中绑定已有收据 SHA，或绑定版本化窗口清单摘要，重放时核对。旧收据若有独立受信锚或能证明该命中映射唯一，照常使用；其余歧义项为 `unverifiable`。`review_report.py` 无需参与。[执行文件生成](F:/codist/src/codist/doc_review.py:315) · [执行绑定校验](F:/codist/src/codist/review_checks.py:1267)
- **当前版还需解决切片时序。** `document_receipt_inputs` 在 facts、上游摘录及最终正文分片齐备前就分流。`_execute_shards` 又用实际 `max_prompt_bytes`、题头和待审键调整切片。建议先按本次预算、完整 scope 和实际题头冻结一份能容纳派题的分片计划，为每项确定对应片；随后分流、执行、重放共用这份计划。沿用旧版字节边界、默认预算或相同片号，均无法证明本次窗口。[分流入口](F:/codist/src/codist/review_checks.py:1983) · [按预算与待审键调整分片](F:/codist/src/codist/doc_review.py:248)
- **预算不能按“只加一行”承诺。** 实测 `review_checks.py` **1999/2000**，`doc_review.py` **398/400**。原 T02 写集含这两个模块，`review_report.py` 在写集外；R21 修复派工把生产写集收窄到 `review_checks.py`。只读可核的预算是：若整段替换 `_visible_line_ranges` 到 `_quote_hits`、`_norm_evidence` 到 `_evidence_preserved`，共可回收 **104 行**；连同其他接线净增，替代实现最多用 **105 行**才守住 2000。冻结计划、exec 绑定与重放能否一并放下，尚无补丁证明。完整方案超出 R21 的窄写集，需在后续派工明确恢复 `doc_review.py` 写权并落实行数预算。[T02 写集](F:/codist/dispatch/DRW-0056/T02/prompt.md:38) · [R21 修复边界](F:/codist/dispatch/DRW-0056/T02/prompt-repair-r21.md:3)

### 4. 线性性能

按**快照、窗口、引文**计成本。快照缓存键含材料身份和原始内容 SHA；词元表在该快照内按物理 `(start, end)` 缓存。窗口缓存键再含请求或计划身份、正文分片区间，或该跳选行与前缀。相同 pin 被不同 scope 摘录时不能共用窗口。来源原文、上游材料与窗口映射都复用同一份已核字节。[现有词元缓存](F:/codist/src/codist/review_checks.py:1640) · [上游摘录规则](F:/codist/src/codist/review_checks.py:1435)

每个窗口一次建立展示位置到原文的映射、断口前缀计数和按物理位置排序的词元索引。对同一引文线性枚举含重叠的命中，用单调游标关联词元；目标按绑定直接定位。重复长引文用区间和预先匹配结果比较，避免逐命中复制整词元、逐命中扫全部标签，或每次遍历所有断口。单个引文可做到 `O(窗口长度 + 引文长度 + 命中数 + 实际交叠数)`。多个不同引文共享窗口时，要么批量多模式匹配，要么按各次扫描分别计费。现有只统计 `_str_units` 调用次数的测试不足以证明线性。[断口扫描](F:/codist/src/codist/review_checks.py:1679) · [标签全表扫描](F:/codist/src/codist/review_checks.py:1706) · [整词元复制](F:/codist/src/codist/review_checks.py:1742) · [现有计数断言](F:/codist/tests/test_doc_review_run.py:3464)

### 5. 最小实现与回归

1. **窗口生成与重放。** 从 `_execute_shards` 提取确定性计划；`verify_document_receipt` 输出经核验的材料窗口和项到窗口的对应关系；`_verify_prior_node`、`_load_mid_node`、`_hops_preserve_item` 传递该版窗口。覆盖同正文不同预算、待审键变化、继承项无本轮答卷、相同 prompt 对应不同 CRLF 切口，以及缺包和损坏包的不同出口。
2. **命中绑定。** `_visible_line_ranges`、`_quote_hits_ex`、`_hit_binding`、`_norm_evidence` 共用展示到原文的映射。删除 `dict.fromkeys` 和空绑定放行。给 PRD、ARCH、图纸增加可定位的对象及字段身份。回归覆盖 160 字符内外、选行被挤出、词元内切片、同片两处只改一处、REQ 与关联 AC 互换拼写、引文恰从分隔符开始、申报范围跨围栏但命中仍在栏外。
3. **逐跳判定。** `_check_binding`、`_evidence_preserved` 区分“已保留、已证变、不可核”；`_line_ctx` 仅可作为已证明等价窗口内的辅助比较，并保留原始换行。回归保留 R18 宽引文、字段完整解码值、U+2028/U+2029、代理对和等价转义正例。重复 `id` 增加源端、目标端、两端及跨对象逗号四组，检查 `ASSIGNED_KEYS`。现有“三代同 CRLF 可继承”正例的 rev2 只做了注册，需补受信窗口；另留一条无窗口的 `unverifiable` 对照。[三代图纸现有夹具](F:/codist/tests/test_doc_review_run.py:3356)
4. **成本与真实入口。** 以长字段 256、512、1024 次命中检查扫描字符数、整词元复制量和索引建立次数。四条 P1 均从真实前报经过 `document_receipt_inputs`，再让 `run_document_review` 检查实际派题，并用收据重放复核同一分流。[既有实际派题范例](F:/codist/tests/test_doc_review_run.py:2803)

**必须改的四处是：冻结并绑定每跳实际窗口；按结构坐标逐一保留全部可见命中；把局部证变与不可核分开；让生成、继承和历史重放使用同一份窗口判据。**