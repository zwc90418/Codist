**结论摘要：R10 不通过。P0: 0 / P1: 2 / P2: 1 / P3: 0。** R9 的四个原始触发条件均已修复，但仍有两种输入会把旧的空示例当成正式结论，使 `review_once` 不换组。以下为源码、diff 与测试断言的静态核查；未修改文件，未运行测试。

**R9 逐条核销**
- **R8 P1-2 · 转义键：`resolved`。** `src/codist/review_channel.py:1099` 按解码后的键名识别外层对象；36 个字符足以覆盖 `lenses` 六个字符全部写成 `\uXXXX` 的情况。`tests/test_review_channel.py:1446` 同时核对选中备组、返回备组答案及保留 `UNKNOWN_BAD_CODE`。
- **R8 P1-3 · 前言中的独立双引号：`resolved`。** `src/codist/review_channel.py:1087` 在栈为空时不进入字符串扫描。`tests/test_review_channel.py:1458` 在两份答案之间放入独立 `"`，并断言只返回 `P1-FINAL`。
- **R9 P1-1 · 已选候选解析失败：`resolved`。** `src/codist/review_channel.py:1139` 对超预算和解析异常均直接返回，不再扫描旧围栏。`tests/test_review_channel.py:1466` 核对尾逗号变体无答案且有“最新候选 JSON 解析失败”诊断。
- **R9 P1-2 · 平方跨度过滤：`resolved`。** `src/codist/review_channel.py:1108` 只从尾部移除被包裹的跨度，每个跨度最多入列、出列各一次。`tests/test_review_channel.py:1475` 确实断言识别全部 30,000 个同级对象且耗时 `< 1.0s`；本轮未实测耗时。

**新发现**
- **P1 · 截断的正式答案仍会让旧示例通过。** `src/codist/review_channel.py:1105` 只在读到 `}` 时登记候选。保留现有“旧空示例 + 正式 P1”用例，仅删掉正式答案最后一个 `}`，其外层虽已识别到 `lenses`，却不会进入 `spans`；`outer[-1]` 因而仍是旧示例。应保留已识别但未闭合的候选，在它晚于旧示例时返回截断诊断，并断言 `review_once` 换组。
- **P1 · 前言中带引号的字面量 `"{"` 会吞掉完整的正式答案。** `src/codist/review_channel.py:1087` 在对象外忽略第一个 `"`，却把中间的 `{` 压栈，再把第二个 `"` 当作 JSON 字符串开头。若该前言位于旧空示例与正式 P1 之间，正式对象的起始 `{` 就被跳过，旧示例胜出。应在识别到对象成员语法后才把前言中的 `{` 确认为对象起点，并为这个字面量补上 `P1-FINAL` 断言。
- **P2 · 转义键解码未计入解析字节预算。** `src/codist/review_channel.py:1101` 对短转义键逐个调用 `json.loads`，而 `src/codist/review_channel.py:1139` 仍按未扣减的 `rem` 解析整个候选。接近上限、带前言且含转义键的对象可使累计送入解码器的字节数超过 `tests/test_review_channel.py:1350` 声明的上限。建议在扫描中直接比较这六个字符及其 Unicode 转义形式，不额外调用 JSON 解码器，并用现有字节计数断言覆盖该变体。