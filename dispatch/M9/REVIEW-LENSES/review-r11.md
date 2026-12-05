**结论摘要：R11 不通过。P0: 0 / P1: 1 / P2: 2 / P3: 0。** R10 的三个原始样例均已针对性修复，但正式答案若先写 `findings`、再于 `lenses` 前截断，旧的空示例仍会被当成最终结论。以下为静态复审；未修改文件，未运行测试。

**R10 逐条核销**
- **P1-1 · 截断答案：`open`。** `tests/test_review_channel.py:1467` 的确覆盖“仅缺最后一个 `}`”，并断言切到 priority=2、保留截断诊断。但 `src/codist/review_channel.py:1083` 只登记已见 `lenses` 键的未闭合对象。若旧空示例之后的正式答案以 `{"findings":[{"id":"P1-FINAL","severity":"P1"}],` 截断，该对象不会登记，`outer[-1]` 仍是旧示例。应把已见顶层 `findings` 的未闭合答案也视为截断候选，并补同一条 `review_once` 回退断言。
- **P1-2 · 前言中的 `"{"`：`resolved`。** `src/codist/review_channel.py:1071` 在栈空时先检查成员键和冒号；指定前言中的 `{` 不再入栈。`tests/test_review_channel.py:1458` 使用了该前言，并断言唯一返回的 finding 是 `P1-FINAL`。
- **P2 · 转义键额外解码：`resolved`。** `src/codist/review_channel.py:1035` 直接比较字符与 Unicode 转义，不再为键调用 `json.loads`。实现已消除这笔解码开销；回归断言的区分能力仍有缺口，见下。

**新发现**
- **P2 · 较早的残缺示例会否决较晚的完整答案。** `src/codist/review_channel.py:1085` 在扫描结束后按起点删除后代跨度，却不区分 Markdown 围栏。若第一段围栏只展示 `{"lenses":`，第二段独立围栏给出完整正式答案，第二段会先被识别，随后被第一段的截断标记删除，导致误换组或全组失败。建议让独立围栏的扫描栈互不继承，再按文本顺序选择候选；回归断言应确认第二段的 `P1-FINAL` 被保留。
- **P2 · 字节预算测试不能检出原回归。** `tests/test_review_channel.py:1488` 按 `MAX_ANSWER_BYTES - 1024` 填充单个字段；加上其余字段后，候选仍留有超过一次短键解码的余量。因此，即使恢复旧的逐键 `json.loads`，`:1494` 的总量断言仍会通过。建议保留预算断言，同时断言 `handed_bytes` 只含完整候选的 UTF-8 字节数；这样重新引入任何单独的键解码都会失败。