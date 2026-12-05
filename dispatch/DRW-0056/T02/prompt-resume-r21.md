# DRW-0056/T02 R21 续跑：修完两个测试夹具错误并交收据

上一轮 worker 在写测试夹具时通道 404 断线，code 改动已在树上。现状：

- `src/codist/review_checks.py` 1999/2000 行，`read_bytes`、`_visible_line_ranges`、prose/`index_failed` 状态均已落地。
- `tests.test_doc_review_run` 跑出 2 个 ERROR，都出自夹具 `_sh_ans`：`tests/test_doc_review_run.py:3382` 的 `next(ln for ln, txt in sorted(lines.items()) if "QMARK" in txt)` 抛 `StopIteration`。受影响用例：`test_delta_confirmed_milestone_round_trip`、`test_delta_coverage_needs_prior_evidence`。

## 本轮只做三件事

1. 修 `_sh_ans` / 相关夹具：让 QMARK 只在其分片展示范围内查找，找不到时给出明确断言失败（不是 `StopIteration`），并保证分片构造与 `doc_review` 的 `start_byte/end_byte` 语义一致。若这是实现缺陷（P2-1 跨分片候选枚举）而非夹具问题，改实现，不要放宽断言。
2. 确认 R21 的 4 条 P1 都有真实入口正反双向断言（散文迁移、截断绑定、CRLF 折叠、重复 `id` 进 `delta_current`），缺哪条补哪条。
3. 全绿后写 `dispatch/DRW-0056/T02/report-r21.md`（`STATUS: done`）：逐条 P1 断言名、行数、命令退出码。

## 约束

- 只改 `src/codist/review_checks.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`；行数 ≤2000；不许删断言/放宽判据/压成一行。
- 测试：`tests.test_doc_review_run` 16 项 + 159 项回归全绿，`git diff --check` 0。
- 不 commit、不碰 0058 的 `dispatch.py`/`submit.py`/`cross_dispatch_prior.py`、不碰 ARCH/账本/图纸/PRD。
- 若 30 分钟内修不完，写 `blocked-r21.md` 说明卡点。
