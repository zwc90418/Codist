已完成 `DRW-0026` rev2 草稿修订与交付报告落盘：

- 修订草稿：[DRW-0026.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0026.draft.md)（纯 LF、`62274` 字节）
- 交付报告：[report-DRW-0026-rev2.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0026-rev2.md)（首行 `STATUS: done`）

### 关键结果

| 项 | 结果 |
|---|---|
| `revision` / 新 `drawing_hash` | `2` / `cc82851aaaf1aacc88c31caf0b99100a78169729e5c921cb71a78f17dba37e7b` |
| `architecture.arch` | `ARCH-0001` rev44（`8f859d3fc07a3002f3ecbfe8c626a26bc3f944b8aa061219e0dcf133ef1c9ce1`，`seq=454`） |
| `architecture.modules` | `['ledger_view', 'ledger', 'ledger_query', 'ledger_close']`（并补 `W-05` 接线保证 `ledger_close` 可达） |
| `T02` 边界迁移 | L4 聚合与确定性渲染交付从 `src/codist/ledger_query.py` 移至新建 `src/codist/ledger_close.py`；同步 `order_reason`、`deliverables[]`、`declarations.created` / `modified` / `authority_of`（及 `T03.declarations.modified`） |
| 不变式自证 | 任务数（3：`T01`、`T02`、`T03`）、`scope`、`forbidden`、`T01` 整块定义，以及全部 `steps[].run.cmd` 与 `expect_exit`（含 `AC-195` 三条及 `T02` 三条命令）与 rev1 [DRW-0026.md](file:///F:/codist/drawings/DRW-0026.md) 逐字一致 |
| `--stage list` 计数 | `E_PLACEHOLDER_MISSING` (`block`: 1)、`W_ARTIFACT_UNUSED_EXEMPT` (`warn`: 1)，其余架构/模块/接线/交付物规则 **0** 条报错；另检出 `E_CREATED_COVERAGE` (`block`: 12)，经核对与当前工作树对已注册 rev1 跑 `--stage list` 产出**逐条完全一致**（因 T01 已落盘共享文件 `tests/test_ledger_query.py`，而 T02/T03 尚未施工写入其 4 个测试方法，本轮严守禁写 `tests/` 与禁改 `run.cmd`，已在报告中完整说明供督导 amend 时处理） |

### 写集核验

`git status --porcelain` 确认仅改动 [DRW-0026.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0026.draft.md) 并新建 [report-DRW-0026-rev2.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0026-rev2.md)，未触碰 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`src/`、`tests/`，未注册、未跑套件、未写 Git。
