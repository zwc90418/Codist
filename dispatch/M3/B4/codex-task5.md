# B4 codex 复核（第 5 轮）：只核第 4 轮 P2（自环重复报告）

只读。仓库 F:\codist（$env:PYTHONPATH='F:\codist\src'）。不改文件、不写账本。

第 4 轮（dispatch/M3/B4/codex.round4.md）只留一项 P2：新增自环落在已有多节点 SCC 内时，
逐依赖检查与 SCC 各报一次。本轮在 `drawing_graph.check_skipped_dependency` 的 SCC 阶段
排除了“已由逐依赖检查报过的自环”（moved 边集合去掉 (u,u) 且 u 在 self_loops 里）。
测试：`tests/test_skip_resume.py::CrossDrawingSkipTest::test_retargeted_self_loop_is_reported_once`。

请只复核：第 4 轮 `duplicate-self` 复现现在是否只报 1 次 E_DEPEND_SKIPPED；
“新增自环 + 另一个新增非自环”时是否仍然报 2 次（这是合理的）。
输出 P0/P1/P2 + 结论 + 只读复现；最后一句是否可交督导验收（P0=0/P1=0）。
