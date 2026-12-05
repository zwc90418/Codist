**P0=0 / P1=0 / P2=0。第 4 轮自环重复报告已修复，本轮限定范围内通过。**

[drawing_graph.py:558](/F:/codist/src/codist/drawing_graph.py:558) 在 SCC 的新增边筛选中排除已报告的自环，仍保留新增非自环边。

只读复现结果：

| 场景 | `E_DEPEND_SKIPPED` 次数 | 结论 |
|---|---:|---|
| 第 4 轮原样 `duplicate-self` | 1 | 自环不再重复报告 |
| 新增自环 + 另一条新增非自环成环边 | 2 | 自环与 SCC 各报一次，符合预期 |

第二例在原复现上增加 `T02→T04`、`T05→T01`，并令 `T04 superseded_by T05`；新增有效边 `T02→T05` 构成非自环。两个报告路径分别为 `/tasks/0/depends_on/1` 和 `/tasks/0/depends_on`。

指定测试 `CrossDrawingSkipTest.test_retargeted_self_loop_is_reported_once` **1/1 通过**。复现与测试均使用 Python `-B`，未改文件、未写账本。

**可交督导验收（本轮限定范围：P0=0/P1=0）。**