已完成 R17 唯一 P1 修复，测试全绿，行数未超限，收据已落盘至 [report-r17.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r17.md)（本轮未自发评审、未 commit）。

### 改动摘要

- [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1579-L1645)（净增 0 行，仍 1817 行）：
  - `_slice_spans`（L1579–L1580）：为 `milestones` 的字段/元素标签带上里程碑 ID `(mid, "scope"|"id"|"from_state"|"to_state")`、`(mid, "after", i)`、`(mid, "rm", rq)`，防止跨里程碑同名字段互相替代。
  - `_in_spans`（L1606–L1613）与 `_norm_evidence`（L1630–L1631）：独立于整段 `in_slice` 判定与 `in_blk` 短路，先按 `quote` 在行范围内与 JSON 的交集命中位置跨 `spans.values()` 收集带标签词元及命中子串 `(tg, sub)` 与 `tags_exact`；`in_slice` 既有整段判定保持不变。
  - `_evidence_preserved`（L1632–L1645）：只要来源有 `span_tags`，每跳强制在目标版本所有 `spans.values()` 的同标签词元里逐字核验，不得退回行上下文放行（即使 `slice_pair=None`）；当 `not in_slice` 且 `not tags_exact`（如宽引文或跨围栏）时额外叠加 `_line_ctx` 校验。
- [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L2632-L2742)（`DocReviewRun.test_delta_confirmed_milestone_round_trip`）：
  - 新增「分行 + 两个空白行 + 互换 `title`/`from_state` 与 `after` 位置」端到端反例（含 `_in_spans=False` 与两版 `_line_ctx` 相等证明，双向断言 `REQ-01`/`REQ-02` 在 `delta_current`、不在 `inherited`）；
  - 新增宽引文变体、合法多行含空白行正文未变正例（`REQ-01` 在 `inherited`、不在 `delta_current`），以及 `slice_pair=None` 和跨围栏扩行核验；保留 R16 单行互换与 `prefixABC → prefix\u0041BC` 用例。

### 验证与行数

| 检查项 | 结果 |
|---|---|
| `python -X utf8 -m unittest tests.test_doc_review_run` | 退出码 `0`，16 tests OK |
| `python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | 退出码 `0`，159 tests OK |
| `git diff --check` | 退出码 `0` |
| 行数上限 | `review_checks.py` 1817/1817，`doc_review.py` 398/400，`review_model.py` 616/616，`milestones.py` 934/948 |

结构性风险（非 `milestones` 文档仅对象级区间、字符反推与行范围天然失配、文件体量触顶）及最小重构方案（显式字段 `pointer` + 独立词元表模块）已单列于 [report-r17.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r17.md#L40-L54)。
