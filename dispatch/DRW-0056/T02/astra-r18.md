verdict: fail

R17 原反例已修复。含空白行的 `\u0041` 引文仍取得 `(M1, scope)` 标签，互换 `title` 与 `from_state` 后返回 `cur_changed`，`REQ-01` 进入 `delta_current`。但复核还确认了三条误继承路径，以及一条合法继承被误拒的路径。`ok`、`cur_changed` 到最终分流的映射见 [review_checks.py:1752](F:/codist/src/codist/review_checks.py:1752)。

### P1

1. **来源词元表建立失败时，R17 原反例仍能进入 `inherited`。** 在两版草案的 `M2.to_state` 中放入同一个合法 JSON 字符 U+2028，保留 M1 的空白行和字段互换。里程碑解析器接受原文，但 `_text_info` 用 `splitlines()` 拆行再以 LF 拼接，将字符串内的 U+2028 改成裸换行。`_slice_spans` 解析失败后返回空表，来源得到 `span_tags=None`、`tags_exact=False`、`in_slice=False`。内存复核中，引文验证通过，两版 `_line_ctx` 相等，逐跳结果为 `ok`。在 M2 重复一个同值的 `id` 成员也能触发同一路径。**最小修法**是保留原始 JSON 字符及行偏移，并区分“索引建立失败”和“索引有效、引文未命中标签”。前者涉及机器块引文时应返回 `unverifiable`。[草案解析](F:/codist/src/codist/milestones.py:121) · [索引失败](F:/codist/src/codist/review_checks.py:1566) · [正文重组](F:/codist/src/codist/review_checks.py:1603) · [上下文回退](F:/codist/src/codist/review_checks.py:1644)

2. **宽引文的标签和上下文可以在两个位置分别通过。** rev1 的引文从 M1 的 `title` 值行 `"\u0041",` 延伸到下一行 `"to_state":"done"`。rev2 将原位置的字段名改为 `from_state`，保留这两行及邻行，并在对象末尾写 `"title":"\u0041"`。两版解码值相同。复核得到 `tags_exact=False`，原位置的 `_line_ctx` 相等，逐跳仍返回 `ok`。此时完整引文只出现在 `from_state` 处，末尾的 `title` 只提供了第一个词元。**最小修法**是在比较宽引文上下文时，对目标位置的同一次完整 `quote` 命中重取标签及相对区间，逐一核对来源绑定。[片段收集](F:/codist/src/codist/review_checks.py:1611) · [逐跳比较](F:/codist/src/codist/review_checks.py:1644)

3. **跨项引文可以凭另一里程碑字段里的残留短词继承。** 让 M1 的 `REQ-01` 引用 `M2.title` 中的 `enabled`，rev2 只把该标题改成 `no longer enabled`。`REQ-01` 的项摘要不变，来源得到 `in_slice=False`、`tags_exact=True`。目标标签 `(M2, scope)` 内仍有 `enabled`，第 1644 行便跳过上下文比较。内存复核得到 `_line_ctx` 已变、逐跳仍为 `ok`。**最小修法**是仅在全部命中受当前已验证切片摘要覆盖时允许省略上下文校验。跨项命中继续核对原上下文，或单独核验被引字段的完整值。[项摘要范围](F:/codist/src/codist/review_checks.py:1281) · [全表标签收集](F:/codist/src/codist/review_checks.py:1611) · [短路条件](F:/codist/src/codist/review_checks.py:1644)

### P2

**无关里程碑的合法字符变化会让未变引文误入 `delta_current`。** 仅在 rev2 的 `M2.to_state` 加入 U+2028，完整保留 M1 的字段、引文及邻行。来源仍有 `(M1, scope)` 标签，目标词元表却整体变空，逐跳实得 `cur_changed`。P1-1 的原文偏移修复可同时消除此误拒。回归应补上这个单向变化，并断言 `REQ-01` 在 `inherited` 且不在 `delta_current`。[目标词元表](F:/codist/src/codist/review_checks.py:1605) · [变化判定](F:/codist/src/codist/review_checks.py:1644)

**P0、P3**　未发现独立问题。

### R17 唯一 P1 契约核对表

| 契约项 | 判定 | 复核结果 |
|---|---|---|
| 分行、空白行、字段互换 | 通过原例 | 窄引文实得 `cur_changed`。窄、宽两种引文均有进入 `delta_current`、排除 `inherited` 的双向断言。[回归断言](F:/codist/tests/test_doc_review_run.py:2707) |
| 合法多行引文继承 | 部分通过 | 普通未变正文可继承，窄、宽引文都有正例。目标索引受无关字段影响时仍有 P2 误拒。[正例断言](F:/codist/tests/test_doc_review_run.py:2721) |
| `mid`、归属值、`after[i]` 逐跳锁定 | 单词元通过 | 索引有效时，另一 `mid` 或同一 `mid` 的另一字段不能提供所需标签。交换 `requirement_milestone` 两个需求值的原始拼写、交换 `after` 两个索引的拼写，均实得 `cur_changed`。宽引文仍有 P1-2。[标签构造](F:/codist/src/codist/review_checks.py:1579) |
| `slice_pair=None`、上下文与短路 | 部分通过 | `slice_pair=None` 时仍会核验已收集的标签。`_tags=None` 的默认调用未见独立异常。影响结论的语义变化集中在索引失败后的回退、宽引文分开匹配，以及 `tags_exact=True` 时跳过上下文。[空键断言](F:/codist/tests/test_doc_review_run.py:2734) · [短路条件](F:/codist/src/codist/review_checks.py:1644) |

本轮只读，未写文件或运行测试套件。上述反例用工作区生产函数在内存中核到逐跳返回值，最终分流按源码确认。16 项、159 项测试及 `git diff --check` 的退出码采用题述收据。