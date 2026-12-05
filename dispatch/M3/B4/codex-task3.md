# B4 codex 复核（第 3 轮）：只核第 2 轮剩下的 2 项

只读评审。仓库 `F:\codist`（Python 3.12；`$env:PYTHONPATH='F:\codist\src'`）。
**不改任何文件、不写账本、不跑会写盘的命令。**

第 2 轮（`dispatch/M3/B4/codex.md`）只留下 2 项，本轮只核这两项：

## 1. P1-5 剩余：跨图改指成环

你给的复现（A/T01 → B/T01，B/T01 被 B/T02 取代，B/T02 又依赖 A/T01）现在两边都报
`E_DEPEND_SKIPPED`（含“改指后依赖成环”）。实现：`drawing_graph._edge_graph` 把所有
相关图（本图 + `cross_drawings`）的边按 `plan_model.resolve_dependency` 统一改指，
`check_skipped_dependency` 只报“原始图里没有、且含改指边（moved）”的新环。
测试：`tests/test_skip_resume.py::CrossDrawingSkipTest::test_cross_drawing_replacement_cycle_is_refused`。

请复核：
- 该复现是否确实被拒（只读运行上面的 unittest，或按描述手工构造）；
- 只报“改指引入的环”是否会把原始环漏掉/重复报（原始边由 `check_cross_dependency`、
  `check_graph` 判）；
- 是否存在“改指后环”逃过两边（例如多跳、跨图自环、承接任务在第三张图）的情况。

## 2. P2：说明残留

`amend_file` 的 docstring、`docs/DRAWING-CODES.md` §8.18、`drawing_registry.prior_revision`
的 docstring 已统一成：旧事件没有 milestone 时退回 hash 对得上的已注册正文，不
补写 enrichment；重放不追加事件；旧 revision 的补记路径是用普通 `check` 升一版。
请确认不再有“enrichment / 任何一步失败”这类与实现矛盾的表述，且
`tests/test_check_registry.py`、`tests/test_drawing_contract.py` 的断言变更仍是
“契约扩展”而不是“放宽”。

## 输出

`P0 / P1 / P2` + `文件:行` + 结论（已修/未修/新发现）+ 只读复现。
最后一句：是否可交督导验收（P0=0 / P1=0）。
