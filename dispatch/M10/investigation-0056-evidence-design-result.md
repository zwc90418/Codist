verdict: sound-with-changes

R18 的三条误继承和一条误拒都能从当前源码推出。**B 单独只能关闭 P1-3。** P1-2 在所有相关 token 的原文哈希都相等时仍能成立，而且全 token 哈希会打破已有的合法继承正例。可以在 T02 内修复，判据应绑定到**受信快照中一次完整引文的结构位置**。如果保留 D，结论只覆盖里程碑带标签证据，不能宣称四类文档已全部根治。[R18 评审](F:/codist/dispatch/DRW-0056/T02/astra-r18.md) · [现行逐跳判据](F:/codist/src/codist/review_checks.py:1632)

### 1. B 能关闭哪些问题，偏移是否足够

| R18 项 | B 单独的效果 | 原因 |
|---|---|---|
| P1-1 来源索引失败 | 仍可误继承 | 源端没有 tag，自然也没有哈希可比。A 可修 U+2028 的实例，但解析器接受重复 JSON 成员、索引器拒绝的实例仍在。必须显式区分索引失败与合法空表。 |
| P1-2 宽引文分处匹配 | 仍可误继承 | rev2 末尾的 `title` 可以保留原 token，原处的 `to_state` 也保留原 token。两个 `(tag, hash)` 均相等，但按来源顺序连接这两者的完整引文已经消失。 |
| P1-3 跨项残留短词 | 能关闭 | `M2.title` 从 `enabled` 变成 `no longer enabled`，完整字段的原文和解码值都变了。这里比较被引字段的完整**解码值**就足够，包括 `REQ-01` 摘要未覆盖它时。 |
| P2 无关字段导致误拒 | 仍会误拒 | 目标索引已经为空，B 找不到 M1 的 tag。C 只会把结果改成 `unverifiable`。要恢复合法继承，必须让合法 U+2028 的原文可索引。 |

[重复键与索引失败](F:/codist/src/codist/review_checks.py:1566) · [标签构造](F:/codist/src/codist/review_checks.py:1575) · [命中集合](F:/codist/src/codist/review_checks.py:1606)

**单 token 情况**下，若同一材料中 tag 唯一指向一个物理 token，且整个原文相等，那么来源偏移上的片段必然相等。相同词在 token 内出现两次也不会使原偏移失效。真正的歧义在来源端：收据只有行范围和 `quote`，范围内可能有多个命中。应从评审实际看见的分片或上游摘录确定来源，无法唯一确定时，须证明所有候选均保留，否则记 `unverifiable`。多个 REQ 共享同一物理 span 可以去重，同一 tag 对应两个不同物理 span 则不能任选一个。[收据行范围语义](F:/codist/src/codist/doc_review.py:145) · [现行来源归一化](F:/codist/src/codist/review_checks.py:1620)

**跨 token 情况**下，给每个 token 加各自的内部偏移仍然不够，R18 P1-2 连这些偏移都可以保持。必须在每一跳由对应 tag 锚定目标位置，验证**同一段连续原文**等于完整 `quote`，并在这一次命中上核对来源各字段的顺序、重数和相对引文的交叠区间。键名、冒号、逗号、空白以及未标记内容都在完整引文比较内。这样两个位置无法各交一半证据。跨围栏扩大的**行范围**也应按实际命中分类，不能仅凭整个行范围是否在围栏内决定走散文分支。[跨围栏既有正反例](F:/codist/tests/test_doc_review_run.py:2731)

### 2. B 会误拒哪些合法继承

- **同字段、引文外的等价转义。** 已有明确断言：`"prefixABC"` 改成 `"prefix\u0041BC"`，只引用 `prefix`，必须进入 `inherited` 且不进 `delta_current`。整 token 原文哈希必然违反这条断言。应比较被引字段的完整解码值，并核验实际引用片段的原文。若等价转义发生在引文之前，原始字符偏移也可能移动；可按解码字符位置映射回原文，涉及半截转义时还须保留转义内边界。[R15 P2](F:/codist/dispatch/DRW-0056/T02/astra-r15.md:17) · [正例断言](F:/codist/tests/test_doc_review_run.py:2598)
- **空白与宽引文。** 仅改 `:` 后的缩进，且 `quote` 只引字段值，应继承。若宽引文本身包含被改的空白、键名或其他字段，即使语义等价，前报引用的完整原文也已改变，进入当前版重审合理。扩大 `line..end_line` 纳入空白行，但实际 `quote` 未变，仍应继承。字符串值内部空格改变了解码值时，应按字段变化处理。[窄、宽引文正例](F:/codist/tests/test_doc_review_run.py:2720)
- **草案与确认投影。** `title → scope` 已有同一逻辑 tag；若每跳都有受信原文，只引未变的值可以继承。若引文包含实际发生变化的键名，或从 `req_refs` 转为 `requirement_milestone` 后找不到原来的结构位置，则不能自动迁移。中间版只有 `PLAN_SCHEMA` 解码投影时，无法证明草案原始拼写，`prior_evidence_unverifiable` 是正确结果。[投影生成](F:/codist/src/codist/milestones.py:694) · [有无中间快照的契约](F:/codist/tests/test_doc_review_run.py:2513)

### 3. A 的行号语义

**只改 `_text_info` 会造成两套行号。** `l_offs` 和 `_line_ctx` 都依赖传入的 `lines`，可以跟随新规则。`verify_evidence` 自己不拆行，它消费实际展示的行表。当前候选分片与收据重放都用 `splitlines(keepends=True)`，提示词备用路径、上游摘录也用 `splitlines()`。U+2028 出现在引文之前时，评审看到的 `L<n>` 与仅改 A 后索引器解释的 `L<n>` 会指向不同内容。此外，直接 `split("\n")` 会在末尾换行后多出一条空行，空输入的结果也和 `splitlines()` 不同。[候选分片](F:/codist/src/codist/doc_review.py:62) · [重放行表](F:/codist/src/codist/doc_review.py:95) · [提示词备用路径](F:/codist/src/codist/doc_review.py:129) · [上游摘录](F:/codist/src/codist/review_checks.py:1476)

T02 内改动较小的做法是**保留已展示的行号，直接从受信快照切取原始 JSON，单独映射展示位置到原文偏移**。这样无需用 `"\n".join(lines)` 重造 JSON，也无需改变历史请求哈希。若选全链切换 LF 行号，则生产、摘录、重放和旧收据兼容必须一并处理。CRLF、裸 CR 的逻辑行映射也不能改变 `start_byte/end_byte`、分片哈希所用的原始字节。另已确认 PRD 与图纸的注册解析器也用 `splitlines()`；全仓改变注册解析语义会超出此次修复。[当前 JSON 重组](F:/codist/src/codist/review_checks.py:1595) · [重放请求哈希](F:/codist/src/codist/review_checks.py:1445) · [PRD 解析](F:/codist/src/codist/prd_parse.py:28) · [图纸解析](F:/codist/src/codist/drawing_parse.py:47)

### 4. REQ-208 与图纸边界

**上述局部修复属于 REQ-208、AC-234/c2–c3，T02 写集足够，无需 amend 或新任务。** 从已核验前报、分片和快照在宿主内存派生绑定，保留既有的独立执行收据、适用 rubric、项摘要、逐跳 pins 和来源链检查即可。已知当前版证据改变应进 `delta_current`；缺少可信来源、索引或中间原文应进 `delta_missing`。这两种结果在当前代码中有不同的后续动作。[REQ-208](F:/codist/prd/PRD-0001.md:2545) · [AC-234](F:/codist/prd/PRD-0001.md:7087) · [T02 验收与写集](F:/codist/drawings/DRW-0056.md:278) · [实际分流](F:/codist/src/codist/review_checks.py:1751)

**C 和 D 必须写清优先级。** 真正的索引失败不能回退散文上下文。索引成功时，PRD、ARCH、图纸的有效整对象区间本来就没有 tag，不能仅凭“无 tag”判索引失败。里程碑草案的 `req_refs` 等未覆盖位置也要单列：在补齐结构定位前可以记不可核，但这会拒绝一部分原文确实未变的继承。若保留 D，现有整对象分支仍允许在 `sp_key` 的任一区间重找子串；例如同一 REQ 与其关联 AC 之间互换等价转义的拼写，解码摘要可保持不变。这是**四类文档全面根治**仍缺的一步。[PRD 整对象区间](F:/codist/src/codist/review_checks.py:1571) · [无标签分支](F:/codist/src/codist/review_checks.py:1644)

### 5. 最小实现与行数

1. `_text_info`、`_slice_spans` 保留原文、展示位置映射、索引成功或失败状态，以及可唯一定位的物理区间。区分索引失败、有效无标签对象和有效字段标签。
2. `_in_spans`、`_norm_evidence` 保留现有整对象分支需要的 `in_slice/slice_pair`。里程碑分支用每次完整命中的有序绑定替换 `span_tags/tags_exact`，记录材料身份、完整 `quote`、逻辑 tag、字段解码值摘要、命中边界及其相对引文的位置。绑定从已验证的展示范围派生，无需扩充模型答卷或持久收据。
3. `_evidence_preserved` 每跳定位并核对同一次完整命中。带绑定证据必须有该跳受信原文，不能被 `tinfo is None` 的旧 `continue` 提前放行。散文保留 `_line_ctx`，有效整对象按 D 保留原分支。[缺正文分支](F:/codist/src/codist/review_checks.py:1637) · [前报证据派生入口](F:/codist/src/codist/review_checks.py:1723)

**净减行有可能，尚未证明。** 实测 `review_checks.py` 为 **1817/1817**，`doc_review.py` 为 **398/400**。旧标签收集和最终重搜各已压在一条物理行里，删掉 `tags_exact` 不会自然腾出完整定位所需的行数。可回收的空间主要来自合并源端与目标端重复的命中定位逻辑。验收应同时锁住 R18 四例、R15 的 `prefix` 正例，以及缺中间原文的分流，再按实际差量判断能否守住硬顶。本次结论来自只读源码和既有断言核对，未写文件、未运行测试套件。