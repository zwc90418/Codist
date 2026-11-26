**结论摘要：R8 不通过。P0: 0 / P1: 3 / P2: 0 / P3: 0。** R7 四项中，2 项 `resolved`、2 项 `open`；另发现 1 条 P1。仅做静态核查，未修改文件、未运行测试。

**R7 逐条核销**
- **P1-1｜AGY 失败终态：`open`。** 字典型 `result` 已调用共享判据，`tests/test_review_channel.py:1459` 也覆盖了 `status: "FAILED"`。但 `src/codist/channel_adapter.py:373` 对字符串型 `result` 直接取正文，跳过 `_agy_failed`。当事件外层有 `is_error: true`、`result` 是合法三栏答案字符串时，兼容路径仍会选中失败组。应先检查事件外层的失败标志，再按正文类型分支，并覆盖实际回退。
- **P1-2｜嵌套示例覆盖外层：`open`。** `src/codist/review_channel.py:1121` 已让外层先于内层接受校验，`tests/test_review_channel.py:1408` 核对了合法外层的 `P1-OUTER`。但对于带前言的非围栏正文，若外层 P1 使用未知 finding 码，`src/codist/review_channel.py:1162` 只记录错误并继续扫描；合法的内层空示例仍可让首组通过，而不是回退。应排除已识别答案的后代候选，并断言此例选中备组。
- **P2-2｜delta 选组与正式校验一致：`resolved`。** 当前生产调用 `src/codist/review.py:975` 的闭包直接捕获本轮 `lenses`，`src/codist/review_channel.py:1065` 调用该实例的 `evaluate`。`tests/test_review_channel.py:1605` 同时核对了备组索引、返回正文和“未改旧行”拒绝原因。
- **P3｜解包预算回归断言：`resolved`。** `tests/test_review_channel.py:1385` 同时记录两个扫描函数的实参；`tests/test_review_channel.py:1392` 分别断言只调用一次且输入不以引号开头。恢复旧的外层重复扫描会触发断言失败。

**新发现**
- **P1｜较早的围栏示例会盖掉较晚的正式答案。** `src/codist/review_channel.py:1143` 先遍历所有围栏，命中即返回，不再比较围栏之外的答案。若回复先给出一个合法的空 findings 围栏示例，再在“最终结论”后给出含 P1 的非围栏 JSON，实际会采纳前者。这与嵌套问题不同：两个对象互不包含。建议按原文位置统一比较顶层候选；无法判定时拒绝该组，不因围栏格式优先判空。回归断言应核对最终 P1 的 ID。