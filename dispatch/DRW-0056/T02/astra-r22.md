verdict: fail

R21 的七组原始反例都有对应断言，但仍有两条路径会把已经失去可见引文的项送入 `inherited`。重复 `id` 的两个出口都有实际派题断言，不过局部核验还会把一段原样保留的宽引文误送 `delta_current`。

### P1

1. **上游引文移到新版第 160 字符之后，仍可继承。** rev1 的 `statement` 行只出现一次 `QMARK`，且在摘录内。rev2 只在该行前增加 161 个空格，JSON 解码值不变。内存复核中，新版摘录经 `verify_evidence` 返回 `quote_not_at_line`，同一引文经 `_evidence_preserved` 却返回 `ok`。来源端保存了展示范围，逐跳核验时又搜索了目标完整对象。最小修法是按每跳的 scope 重建上游摘录，要求绑定位置仍在被选行的可见前缀内，无法证明时返回 `unverifiable`。[摘录生成](F:/codist/src/codist/review_checks.py:1443) · [来源归一化](F:/codist/src/codist/review_checks.py:1792) · [目标重搜](F:/codist/src/codist/review_checks.py:1824)

2. **分片切在词元内部时，片外同词仍能替代片内命中。** 令图纸 `T01.title` 为 `QMARK`、180 个 `x`、再接一个 `QMARK`。实际 `shard_text` 生成的 T01 分片只展示第一处。rev2 仅将第一处改写成等价的 `\u0051MARK`，任务摘要不变；逐跳核验命中第二处，实得 `ok`。同片有两处时，`dict.fromkeys` 也会把两次命中压成一个字符串。里程碑的带标签用例通过，PRD、ARCH、图纸共用的 `obj_slice` 仍有这个缺口。最小修法是为每次可见命中保留所属词元和词元内区间，逐一核对。[命中去重](F:/codist/src/codist/review_checks.py:1791) · [目标重搜](F:/codist/src/codist/review_checks.py:1824) · [现有分片断言](F:/codist/tests/test_doc_review_run.py:3440)

3. **重复 `id` 的局部核验把“引文超出可证明范围”判成“已变”。** 让 M1 最后一项为 `"to_state":"alpha"`，引用 `alpha"},`，其中逗号属于外层数组。rev2 只给 M2 加重复同值 `id`。M1、引文和逗号均原样保留，实得 `cur_changed`。原因是来源索引有效时，L1815 接受这条 `wide` 绑定，目标核验却要求整段都在 M1 对象内。最小修法是两侧使用同一个局部可核验条件，越过对象边界返回 `unverifiable`，只有在可定位范围内找到不一致才返回 `cur_changed`。[来源准入](F:/codist/src/codist/review_checks.py:1815) · [对象边界](F:/codist/src/codist/review_checks.py:1749) · [分流](F:/codist/src/codist/review_checks.py:1935)

4. **无标签文档的跨围栏行范围仍可绕过原始换行核验。** 图纸引文是围栏前的 `first\nsecond`，申报的 `end_line` 包含下一行开围栏。真实 `verify_evidence` 接受这段引文，归一化得到 `untagged_ctx`、空绑定。仅将两个词之间的 LF 改成 CRLF，逐跳仍返回 `ok`，因为 `_line_ctx` 用 `\n` 重拼了两行。最小修法是按每次实际命中保存原文区间和围栏归属，无标签分支也逐跳比对命中原文。[空绑定分支](F:/codist/src/codist/review_checks.py:1791) · [行上下文](F:/codist/src/codist/review_checks.py:1751) · [逐跳放行](F:/codist/src/codist/review_checks.py:1825)

### P2

1. **散文判定把申报行范围当成了命中范围。** 引用闭围栏下一行唯一的 `alpha`，让 `line` 从闭围栏那行开始。将前面的 JSON 示例改为正式机器块后，`alpha` 仍在栏外，原文及邻行都相同，实得 `cur_changed`。最小修法是用已有的 `rel_s/rel_e` 对每个命中判围栏归属。[散文绑定](F:/codist/src/codist/review_checks.py:1779) · [整段判定](F:/codist/src/codist/review_checks.py:1810)

2. **引文恰从换行开始时会误判跨截断。** 上游长行之后引用 `\n"title"`，引文本身连续存在于原文；展示验证通过，命中枚举却返回 `([], True)`。另用含汉字的正文让实际分片恰从 CRLF 的 LF 开始，片内原文为 `\nQ\n`，引用 `\nQ` 得到相同误判。UTF-8 字节转字符的累计位置正确，错误发生在把换行本身标成缺口。最小修法是把展示换行映回实际可见分隔符，仅在一次命中连接了缺口两侧字符时判跨截断。[分片字符边界](F:/codist/src/codist/review_checks.py:1362) · [换行映射](F:/codist/src/codist/review_checks.py:1687) · [跨界判定](F:/codist/src/codist/review_checks.py:1693)

3. **`_str_units` 已按快照隔离，目标端仍有平方级复制。** 每个 `tinfo` 自建缓存，键为物理区间 `(ts, te)`，同 tag 跨版本不会串用。但每次核验一个 `Z`，L1742 都先切出整个 `tok2`。含 256 个 `Z` 的字段会在同一目标快照切出整词元 256 次。最小修法是算出 `ps/pe` 后直接比较 `rj[ts2+ps:ts2+pe]`。现有断言只计 `_str_units` 调用次数。[缓存归属](F:/codist/src/codist/review_checks.py:1660) · [整词元切片](F:/codist/src/codist/review_checks.py:1742) · [计数断言](F:/codist/tests/test_doc_review_run.py:3464)

P0、P3 未发现独立问题。

### R20 七项对照

| R20 项 | R22 判定 | 已核到的断言或历史材料 |
|---|---|---|
| P1-1 散文迁移 | 部分关闭 | 里程碑纯散文和混合命中均覆盖 `missing/current/inherited`。无标签回退和宽报行范围仍有上述反例。[断言](F:/codist/tests/test_doc_review_run.py:3244) |
| P1-2 摘录截断 | 部分关闭 | 旧例的跨截断逗号进 `delta_missing`，未截断正例继承。目标版移出 160 字符仍可放行。[反例](F:/codist/tests/test_doc_review_run.py:3295) · [正例](F:/codist/tests/test_doc_review_run.py:3321) |
| P1-3 历史换行读取 | 原缺陷关闭 | 两处读取均保留原始换行。三代图纸覆盖 `LF→CRLF/CR→LF` 被拒及三代同换行继承。上游另有读取断言。无标签回退丢换行是另一条路径。[三代反例](F:/codist/tests/test_doc_review_run.py:3352) · [正例及上游](F:/codist/tests/test_doc_review_run.py:3368) |
| P1-4 重复 `id` | 部分关闭 | 干净且唯一的 M1 字段互换进 `current`，歧义 M2 进 `missing`；实际派题名单也检查了两项。重复键仍在、M1 未变的合同结果是 `missing`，干净对照另有继承断言。跨对象边界仍会误派。[实际派题](F:/codist/tests/test_doc_review_run.py:2812) · [保持未决](F:/codist/tests/test_doc_review_run.py:2820) · [干净对照](F:/codist/tests/test_doc_review_run.py:2726) |
| P2-1 跨分片候选 | 部分关闭 | 带标签 M1/M2 的片内、片外及同片多命中均有断言；`obj_slice` 丢位置和重数。[断言](F:/codist/tests/test_doc_review_run.py:3428) |
| P2-2 数组形状 | 关闭 | 非对象元素被拒，合法无标签样例通过。另只读核对仓内 52 份 PRD 版本 JSON、67 份 ARCH 版本正文、97 份归档图纸及当前里程碑计划，全部 `ok=True`。[形状校验](F:/codist/src/codist/review_checks.py:1563) · [正反断言](F:/codist/tests/test_doc_review_run.py:3446) |
| P2-3 词元缓存 | 缓存修复关闭，性能部分关闭 | 来源、目标各建一次边界表；目标逐命中复制整词元的开销仍在。[缓存实现](F:/codist/src/codist/review_checks.py:1640) · [断言](F:/codist/tests/test_doc_review_run.py:3467) |

四组 P1 回归都用 `run_document_review` 生成真实前报。散文、截断、CRLF 的新版断言止于 `document_receipt_inputs` 分流；重复 `id` 另跑了新版执行器并检查派题名单。因此不能把四组都记为“反例已实际派发重审”。本次未写文件、未运行测试套件；新增反例核到生产函数的内存返回值，最终分流按源码核对。16/16、159 项回归及 `git diff --check` 的退出码沿用 R21 收据。