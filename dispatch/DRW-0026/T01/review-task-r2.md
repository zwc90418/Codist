# DRW-0026 T01 独立只读代码复审任务（Round 2 / Delta）

你是只读代码评审者。**严禁修改任何文件，严禁运行测试套件（不要执行 unittest / pytest / gates.py）**；只阅读相关源码、图纸、r1 评审报告（`dispatch/DRW-0026/T01/review-r1.md`）与最新证据文件并给出 Round 2 复审结论。

## Round 1 Findings 逐条修复清单

1. **F01 (P1) — 段尾截断校验**：`src/codist/ledger_query.py:load_verified_events` 在 `Ledger.verified_events()` 后只读调用 `ledger._read_head()`，若存在有效 `HEAD.json` 且 `stored` 为空、`stored[-1]["seq"] < head["last_seq"]` 或同 seq 但 `hash != head["last_hash"]`，立即抛 `LedgerError(..., code="E_SEGMENT_TAMPERED")`（退出 2、stdout 空）；缺失 `HEAD.json` 仍按冷启动放行且零写盘。`tests/test_ledger_query.py:test_query_rejects_tampered_segment` 新增段尾删末行用例覆盖 `query` 与 `view --tier 3` 两入口。
2. **F02 (P2) — `proposal.decided` 任务关联**：`_resolve_event_tasks` 维护 `proposals` 映射，按 `proposal_id` 将 `proposal.decided` 继承回 `proposal.raised` 的已确认任务坐标；测试新增双任务（`DRW-0001/T01`、`DRW-0001/T02`）申请与裁定断言不漏不串。
3. **F03 (P2) — 冲突坐标归属判定**：`task.*` 与 `proposal.raised`（object 为 task/drawing）复用 `deferred_resume.task_fact_drawing`；冲突坐标返回 `(None, None)`，无过滤 L3 仍保留原事件但不虚构 `task` 字段，且不命中任一限定图纸或裸 `--task` 查询。测试新增冲突 `task.completed` 断言。
4. **F04 (P2) — 真实生产者归档路径**：`_extract_receipt_paths` 补齐 `dispatch.ended.excerpt.envelope_path`（`supervisor_reconcile.py:318`）与 `review.requested.package.artifact.path`（`submit.py:683`）；测试使用互不相同的真实外部归档文件并断言单事件、顶层汇总与禁止打开正文监控。
5. **F05 (P2) — 缺 `actor.id` 兼容**：`_summarize_event` 保留 `actor.role`，仅在源事件含 `id` 时输出 `id`，不抛 `KeyError` 也不虚构身份；测试新增仅含 `role` 的已验证事件覆盖 `query` 与 `view --tier 3`。
6. **F06 (P2) — 超长零值/大整数越界**：新增共用 `_parse_positive_int` 处理 `--since-seq` 与 `--object ...@rev`，先去前导零判零值并捕获 `int()` 转换上限 `ValueError`，统一返回 `ViewInputError("E_FIELD_OUT_OF_RANGE", ...)`（退出 3、stdout 空）；测试新增 5000 位全零与 5000 位正整数断言。
7. **A01 (Advisory) — 固定进程内 CLI 时钟**：`tests/test_ledger_query.py:_run_inprocess` 注入固定 `clock.utc_now` 返回 `NOW`。

## 复审纪律

- **Delta 锁焦**：请逐条核销 F01–F06 及本轮增量改动引入的新风险；每条 P0/P1/P2 finding 仍须显式引用 `drawings/DRW-0026.md`（T01 `expect`/`must_not`/`W-01`/`W-02`/`done_when.fail`）或 `PRD-0001` `AC-195`，否则记 `advisory`。
- 核对行数上限：`src/codist/ledger_query.py` ≤400、`src/codist/ledger_view.py` ≤400（净增 ≤0）、`src/codist/ledger.py` ≤400。
- 已知外部施工期状态（`ARCH` 标 `planned` 导致 `09-closure` 报 `E_ARCH_MODULE_UNMAPPED`、冻结摘要同步不在 T01 写集、c2/c3 归 T02/T03）不计入缺陷。

## 输出格式

1. `VERDICT: pass` / `pass-with-notes` / `fail`
2. `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n> advisory=<n>`
3. F01–F06 核销状态表
4. 三透镜复审结论：`biz` / `break` / `arch`
5. 剩余 `Findings`（无则 `None`）与 `Advisory`
