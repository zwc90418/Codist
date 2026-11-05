# B4 codex 复核（第 4 轮）：只核环判定改为强连通分量之后的两种形态

只读评审。仓库 `F:\codist`（Python 3.12；`$env:PYTHONPATH='F:\codist\src'`）。
**不改任何文件、不写账本、不跑会写盘的命令。**

第 3 轮（`dispatch/M3/B4/codex.round3.md`）只剩一项 P1：环判定用 DFS 环标签差集，
会漏列“先发现外图内部环”后的本图环（你给的复现），并把原本存在的环误报成改指环（P2）。
本轮把 `drawing_graph.check_skipped_dependency` 的环判定换成 **Tarjan 强连通分量**：

- 对“本图 + `cross_drawings`”的有效（改指后）依赖图求 SCC；
- 只报“含本图节点、且分量内部至少有一条 moved 边（改指后新增的边）”的环；
- 自环由逐依赖检查报一次，SCC 阶段跳过；纯本图原始环由 `check_graph` 报，
  `check_cross_dependency` 不再重复报（`len(mine) == len(cycle)` 时跳过）。

`tests/test_skip_resume.py::CrossDrawingSkipTest` 新增两条测试：
`test_multi_hop_cross_retarget_cycle_is_refused_from_either_side`（你的 P1 复现）
与 `test_pre_existing_cycle_is_not_reported_as_a_retarget_cycle`（你的 P2 复现）。

请只复核：
1. 你第 3 轮给的两段只读复现现在的输出（P1 应从两边都报 `E_DEPEND_SKIPPED`；
   P2 应只在原始图报 `E_DEPENDS_CYCLE`，skip 检查为空）；
2. SCC 判定是否还有漏检/误报（自环、多跳、第三图承接、环里既有原始边又有改指边）；
3. 是否引入了重复报告（原始本图环 / 原始跨图环 / 改指环各应报几次）。

输出：`P0 / P1 / P2` + 文件:行 + 结论 + 只读复现；最后一句是否可交督导验收（P0=0/P1=0）。
