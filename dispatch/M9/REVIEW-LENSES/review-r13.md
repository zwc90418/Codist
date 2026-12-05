**结论摘要：R13 不通过。P0: 0 / P1: 1 / P2: 0 / P3: 0。** R12 指定的两个回归场景均已修复，但相邻场景仍可能把旧空示例当成正式结论。本轮仅静态复审，未修改文件、未运行测试。

**R12 逐条核销**
- **P1 — resolved。** `src/codist/review_channel.py:1101` 已登记闭合且仅含顶层 `findings` 的候选；`src/codist/review_channel.py:1145` 在最新候选缺 `lenses` 时直接返回错误，不再尝试旧示例。`tests/test_review_channel.py:1473` 包含指定输入，`tests/test_review_channel.py:1488` 同时核对第二通道的答案和回退原因。
- **P2 — resolved。** `src/codist/review_channel.py:1065` 对反引号和波浪号围栏采用同一切段逻辑，每段独立建栈。`tests/test_review_channel.py:1492` 对两种围栏复用同组断言：直接提取保留 `P1-FINAL`，`review_once` 也保留该 finding，并确认未回退。

**新发现**
- **P1 — 未加围栏的残缺片段仍能让旧空示例胜出。** `src/codist/review_channel.py:1088` 仅在栈深为 1 时标记 `findings`。若旧空示例之后有一行未闭合的说明片段 `{"note":`，下一行是 `最终结论：{"findings":[{"id":"P1-FINAL","severity":"P1"}]}`，正式对象会在栈深 2 处闭合而不被登记；残留的 `note` 外层也不被登记。于是 `src/codist/review_channel.py:1136` 仍选中旧空示例，主通道成功返回而不回退。建议让每层对象记录自己的 `findings`，在外层闭合时再判定归属；若残缺外层导致归属不明，应拒绝本通道，而不是采用更早的结果。补充该输入的 `review_once` 回归断言，确认回退到 priority=2。