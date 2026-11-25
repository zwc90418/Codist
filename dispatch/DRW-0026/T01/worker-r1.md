root agent idle; waiting up to 2h0m0s for 1 background task(s)
Implemented `src/codist/ledger_query.py`, wired `tier=3` forwarding into `src/codist/ledger_view.py` and `query`/`view --tier 3` into `src/codist/ledger.py`, registered the 5 new CLI capabilities in `docs/capability-baseline.json`, added W-01/W-02 negative tests in `tests/test_ledger_query.py`, and upgraded the 3 out-of-range tier probes in `tests/test_ledger_view.py`. Waiting for the acceptance test suite and 13 gates run to complete before initiating self-review.
Checking whether the concurrent `DRW-0027` registration finished updating review debt and `docs/PROGRESS.md` in the 13 gates recheck.
Checking the exact output of `codist.closure check --milestone M8`.
Refreshed all T01 test logs (`C-02`..`C-05` and `gates.log`) and launched Round 1 read-only self-review via `scripts/review.py` (`gpt-6.2-astra`). Waiting for the review to complete.
Addressed all 6 findings (F01–F06) and Advisory A01 from Round 1 review:
- **F01 (P1)**: Added read-only tail-truncation / HEAD mismatch check in `load_verified_events` (preserving cold-start when `HEAD.json` is absent) + tail-truncation test for `query` and `view --tier 3`.
- **F02 (P2)**: Linked `proposal.decided` back to its task via `proposal_id` from `proposal.raised`.
- **F03 (P2)**: Reused `deferred_resume.task_fact_drawing` so conflicting task coordinates never attribute to either drawing.
- **F04 (P2)**: Extracted real producer archive paths `excerpt.envelope_path` and `package.artifact.path` with distinct un-opened archive fixtures.
- **F05 (P2)**: Handled role-only `actor` events without `actor.id` gracefully without fabricating an identity.
- **F06 (P2)**: Added `_parse_positive_int` for `--since-seq` and `--object ...@rev` to handle overlong digit strings cleanly as `E_FIELD_OUT_OF_RANGE` (exit 3).
- **A01**: Pinned `clock.utc_now` to `NOW` for in-process CLI tests.

Re-verification passed and Round 2 delta self-review (`review-r2.md`) is now running. Waiting for completion.
Fixed all 4 Round 2 findings (F07, F08, F09, F03):
- **F07 (P1) + F08 (P2)**: Read `HEAD.json` *before* scanning `verified_events()`, and verify `head["last_seq"]` against `stored[seq - 1]` so stale-HEAD hash conflicts fail closed (`E_SEGMENT_TAMPERED`, exit 2) while concurrent appends never false-flag.
- **F09 (P2) + F03 (P2)**: Added `_proposal_task()` to parse both bare and qualified `task_id` references on `proposal.raised` and reject any conflicting drawing/task coordinates across `object` and `payload` (including when `task_id` is omitted).

All unit tests (`C-02`..`C-05`) are green; Round 3 delta self-review (`review-r3.md`) is now running. Waiting for completion.
**结论**：`DRW-0026/T01`（L3 历史查询 `ledger query` + `ledger view --tier 3`）已完成实现、验收与 3 轮只读自评审（`P0=0 / P1=0 / P2=2`），报告已落盘至 [report.md](file:///F:/codist/dispatch/DRW-0026/T01/report.md)（`STATUS: done`）。

### 交付与行数实测

| 文件 | 动作 | 实测行数 | 说明 |
|---|---|---|---|
| [ledger_query.py](file:///F:/codist/src/codist/ledger_query.py) | 新建 | **392** / 400 | 四项过滤、紧凑事件摘要、归档收据路径引用、共享 verified-event 加载器与 L3 投影 |
| [ledger_view.py](file:///F:/codist/src/codist/ledger_view.py) | 修改 | **384** / 400 | 净减 16 行；只保留 `--tier 3` 薄转发与 canonical 渲染 |
| [ledger.py](file:///F:/codist/src/codist/ledger.py) | 修改 | **143** / 400 | 显式逐个 `add_argument` 接入 `query` 与 `view --tier 3` |
| [test_ledger_query.py](file:///F:/codist/tests/test_ledger_query.py) | 新建 | **575** | 先红后绿（[01-red.out](file:///F:/codist/dispatch/DRW-0026/T01/run/01-red.out)）；覆盖 `AC-195/c1`、`W-01`、`W-02` 与 `Path.open`/`builtins.open` 双监控 |
| [test_ledger_view.py](file:///F:/codist/tests/test_ledger_view.py) | 对齐 | **610** | 按图纸 §4 风险 2 升级 3 处旧越界探针（`--tier 3→5`、`{1,2}→{1,2,3}`），未删断言 |
| [capability-baseline.json](file:///F:/codist/docs/capability-baseline.json) | 修改 | 3411 | 登记 5 条 `REQ-169` CLI 能力，`ratchet.total: 486` == `inventory: 486` |

### 验收与自评审摘要

- **Steps**：`C-01` exit `1`（`AssertionError`），`C-02`–`C-05` 全部 exit `0`（日志位于 `dispatch/DRW-0026/T01/run/`）。
- **测试**：`tests.test_ledger_query` **3/3 OK**，`tests.test_ledger_view` **27/27 OK**，`test_plan_segments` 白名单 **OK**，详见 [gates.log](file:///F:/codist/dispatch/DRW-0026/T01/run/gates.log)。
- **自评审（`gpt-6.2-astra`）**：[review-r1.md](file:///F:/codist/dispatch/DRW-0026/T01/review-r1.md)（1P1/5P2）→ [review-r2.md](file:///F:/codist/dispatch/DRW-0026/T01/review-r2.md)（1P1/3P2）→ [review-r3.md](file:///F:/codist/dispatch/DRW-0026/T01/review-r3.md)（**0P0 / 0P1 / 2P2**）。

### 移交督导项（详见 [report.md](file:///F:/codist/dispatch/DRW-0026/T01/report.md) §⑥）

1. 跑全量套件前同步冻结基线测试常量：`tests/test_code_capability_trace.py:51`（新摘要 `f118d74c485845418407691feba63515ed7b903a9cb707f7e80bc4a407493640`）与 `tests/test_capability_claim_binding.py:61-62`（`481 → 486`）。
2. `09-closure` 因 `arch/ARCH-0001.md` 仍标 `ledger_query=planned` 报 `E_ARCH_MODULE_UNMAPPED`，待督导按 ARCH 流程转正；另工作区外部并行改动（`doctor.py` 1065→1066 与 `DRW-0028` 影响面）影响了末轮 `05-arch` 与 `07-impact`。
3. r3 残余 2 条 P2（自动轮转并发重扫 `F08`、同 `proposal_id` 冲突使旧映射失效 `F03`）已移交督导记入 P2 清单或归并 T02 处理。
