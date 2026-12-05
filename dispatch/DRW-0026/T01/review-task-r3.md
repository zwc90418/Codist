# DRW-0026 T01 独立只读代码复审任务（Round 3 / Final Delta）

你是只读代码评审者。**严禁修改任何文件，严禁运行测试套件（不要执行 unittest / pytest / gates.py）**；只阅读相关源码、图纸、r2 评审报告（`dispatch/DRW-0026/T01/review-r2.md`）与最新证据文件并给出 Round 3 复审结论。

## Round 2 Findings（F07 / F08 / F09 / F03）逐条修复清单

1. **F07 (P1) + F08 (P2) — HEAD 先读后扫 + 按 `head["last_seq"]` 精确核对目标事件哈希**：
   - `src/codist/ledger_query.py:load_verified_events` 改为**先**只读 `head = ledger._read_head()`，**再**调用 `stored = ledger.verified_events()`。
   - 若 `head` 非空，取 `seq = head["last_seq"]`，断言 `len(stored) >= seq and stored[seq - 1]["seq"] == seq and stored[seq - 1]["hash"] == head["last_hash"]`，否则立即抛 `LedgerError(..., code="E_SEGMENT_TAMPERED")`（退出 2、stdout 空）。
   - 效果：正常并发追加时（读者读 HEAD=N 后写者追加 N+1 并更新 HEAD）`stored[N-1]` 哈希仍等于 `head["last_hash"]`，零误报（F08）；若 HEAD 落后指向第 N 条但链中第 N 条哈希冲突，立即 fail-closed 拒收（F07）；段尾截断（`len(stored) < seq`）仍拒收（F01）；缺 HEAD 仍按冷启动放行且零写盘。
   - `tests/test_ledger_query.py` 新增：并发追加模拟测试（覆盖 `query` 与 `ledger_view.build_tier(..., 1)`）与落后 HEAD 哈希冲突测试（覆盖 `query` 与 `view --tier 3`）。
2. **F09 (P2) + F03 (P2) — `_proposal_task` 统一解析申请坐标**：
   - `src/codist/ledger_query.py` 新增 `_proposal_task(obj, payload, drw_now)`：同时解析 `object`（`drawing`/`task`）、`payload.drawing_id` 与 `payload.task_id`（支持裸 `T01` 与完整引用 `DRW-0001/T01`），当出现多个不同 drawing 或 task 数量不为 1 时返回 `(None, None)`，否则返回确定坐标。
   - `proposal.raised` 与 `proposal.decided` 同步受保护：完整引用 `task_id="DRW-0001/T01"` 在 `--task DRW-0001/T01` 与 `--task T01` 下均可精准命中（F09）；省略 `task_id` 且对象与负载图纸冲突的申请及其裁定保留在无过滤历史但不派生 `task`，不命中任何 `--task` 查询（F03）。
   - `tests/test_ledger_query.py` 新增 F09 完整引用申请+裁定用例与 F03 省略 `task_id` 冲突图纸申请+裁定用例。

## 复审纪律

- **Delta 锁焦**：请核销 F07 / F08 / F09 / F03 及本轮增量改动；每条 P0/P1/P2 finding 须显式引用 `drawings/DRW-0026.md` 或 `PRD-0001` `AC-195`，否则记 `advisory`。
- 核对行数上限：`src/codist/ledger_query.py` ≤400、`src/codist/ledger_view.py` ≤400（净增 ≤0）、`src/codist/ledger.py` ≤400。
- 已知外部施工期状态（`ARCH` 标 `planned`、`doctor.py` 外部改动、冻结摘要同步不在 T01 写集、c2/c3 归 T02/T03）不计入缺陷。

## 输出格式

1. `VERDICT: pass` / `pass-with-notes` / `fail`
2. `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n> advisory=<n>`
3. F07 / F08 / F09 / F03 核销状态表
4. 三透镜复审结论：`biz` / `break` / `arch`
5. 剩余 `Findings`（无则 `None`）与 `Advisory`
