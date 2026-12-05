# DRW-0056 / T02 自评审复审（R18：回应 R17 唯一 1 条 P1）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请复核 DRW-0056 rev1 / T02 对 R17（`dispatch/DRW-0056/T02/astra-r17.md`）唯一 **1 条 P1** 的修复是否彻底、无新回归或绕路。

## 写集与边界

- 写集：`src/codist/review_checks.py`（1817/1817，净增 0）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`；`doc_review.py` 398/400、`review_model.py` 616/616、`milestones.py` 934/948 本轮未改。
- 零改动：`src/codist/review.py`、`review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**`；不新增事件类型。
- 工作区另有 DRW-0058/T03 未开工、无并行改动；`ledger/current.jsonl` 的 4 行是 0058/T02/T04 受理事件，不在评审范围。

## R17 P1 与声称的修复（请逐项源码复核）

**R17 P1**：多行引文包含紧邻空白行时，`_in_spans` 因空白行不与词元相交而提前返回，`_tags` 未收集；`span_tags=None`、`in_slice=False`，`_evidence_preserved` 退回 `_line_ctx` 比较并放行，于是 rev1 引用 `title` 的 `\u0041`、rev2 互换 `title`/`from_state` 后仍进 `inherited`，应进 `delta_current`。

**声称的修复**（`review_checks.py` L1579–L1645，净增 0 行）：

1. `_slice_spans`：里程碑标签从 `("scope",)` 等升级为 `(mid, "scope"|"id"|"from_state"|"to_state")`、`(mid, "after", i)`、`(mid, "rm", rq)`，防跨里程碑同名字段替代。
2. `_in_spans`/`_norm_evidence`：先按 `quote` 在行范围与 JSON 的交集命中位置、跨 `spans.values()` 收集带标签词元及命中子串 `(tg, sub)` 与 `tags_exact`，独立于整段 `in_slice` 与 `in_blk` 短路；`in_slice` 既有判定不变。
3. `_evidence_preserved`：来源有 `span_tags` 时，每跳强制在目标版本所有 `spans.values()` 的同标签词元里逐字核验，不得退回 `_line_ctx` 放行（即使 `slice_pair=None`）；`not in_slice and not tags_exact` 时额外叠加 `_line_ctx` 校验。

## 本轮已跑证据（督导复跑，无需重跑）

- `tests.test_doc_review_run`：16 tests，exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`：159 tests，exit 0
- `git diff --check`：exit 0
- 行数：`review_checks.py=1817/1817`、`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`

## 请重点追问

1. R17 反例（分行 + 空白行 + 互换字段）现在是否确实进 `delta_current`？`tags_exact`、`(tg, sub)`、`(mid, …)` 三者在什么输入下可能同时为空/为空标签，从而仍退回 `_line_ctx` 放行？
2. 合法多行引文（含空白行、正文未变）是否仍能继承？有没有把合法继承误判成 `cur_changed` 的回归？
3. `(mid, …)` 标签引入后，跨里程碑同名字段、`requirement_milestone` 归属值、`after[i]` 位置是否都被锁死？有没有新的替代路径（例如同一 `mid` 内两个字段值相同、或标签集合只取到部分命中）？
4. `not in_slice and not tags_exact` 叠加 `_line_ctx` 的分支，是否会成为新的误放行入口（例如宽引文上下行相同）？
5. 净增 0 行的压缩是否引入了语义变化（默认参数、短路顺序、异常路径）？

## 输出

按 P0 / P1 / P2 / P3 给出问题（含文件行号、反例路径、最小修法），并给出 R17 唯一 P1 的契约核对表与明确结论（首行或末行 `verdict: pass` 或 `verdict: fail`）。
