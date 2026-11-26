**结论摘要：R14 的 P1 已修复；R15 新发现 1 条 P2。P0: 0 / P1: 0 / P2: 1 / P3: 0。** 本轮仅做静态复审，未修改文件，未运行测试。

**R14 核销**
- **P1 — resolved。** `src/codist/review_channel.py:1053` 在字符串遇到实际 CR/LF 时停止，即使换行前紧邻反斜杠也不会跳过。`src/codist/review_channel.py:1091` 保留已识别的截断候选、清空受损栈，并从 LF、CRLF 或 CR 后重新扫描。下一行的正式对象因此成为最新候选，不再误选旧空示例。`tests/test_review_channel.py:1477` 覆盖两种 LF 输入；`tests/test_review_channel.py:1493` 断言 `review_once` 返回第二通道的答案，且回退原因为“缺少 lenses”。

**新发现**
- **P2 — 换行恢复引入二次方扫描。** `src/codist/review_channel.py:1093` 每遇到一行未闭合字符串，都分别向段尾搜索 LF 和 CR。若多行损坏草稿仅使用 LF，每次搜索不存在的 CR 都会扫完整个剩余段，使解析耗时从线性退化为 `O(n²)`，拖慢正式结论识别和通道回退。建议让 `_scan_str_end` 同时返回已遇到的换行位置，恢复时直接推进游标，不再搜索段尾。