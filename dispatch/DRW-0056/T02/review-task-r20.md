# DRW-0056 / T02 复审（R20：R19 根治后的独立复核）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，不要跑测试套件或写文件）。复核 DRW-0056 rev1 / T02 按 `dispatch/M10/investigation-0056-evidence-design-result.md` 完成的 R19 根治是否成立、R18 的 3 P1 + 1 P2 是否真正关闭、是否引入新绕过或误杀。

## 写集与边界

- `src/codist/review_checks.py`（1807/≤1817，净减 10）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`；`doc_review.py` 398/400、`review_model.py` 616/616、`milestones.py` 934/948 未改。
- 未改 `review.py`/`review_transport.py`/`prd/**`/`arch/**`/`drawings/**`/`reviews/**`/`ledger/**`；工作区另有 0058/T03 的未提交改动，不在评审范围。

## R19 声称的改动（请逐项源码复核）

1. `_text_info`（约 L1553–L1563）：保留与 `doc_review.shard_text` 一致的展示行号，直接从受信原文切片取原始 JSON `rj`，不再 `"\n".join(lines)`；`_quote_hits`（约 L1564–L1571）把展示区间命中映射回原文偏移。
2. `_slice_spans`（约 L1494–L1546）：返回 `(spans, tags, ok)`；索引失败（非法 JSON、重复键、重复逻辑 tag、结构异常）时机器块内引文一律 `index_failed → unverifiable`，不回退 `_line_ctx`。
3. 删除 `span_tags`/`tags_exact`；`_norm_evidence`/`_hit_binding`/`_rel_ovs`/`_str_units` 为每次完整 `quote` 命中派生有序绑定：材料身份、完整原文、逻辑 tag `(mid, field)`/`(mid, after, i)`/`(mid, rm, rq)`、字段解码值摘要、解码字符单元边界、宽引文交叠相对区间。
4. `_evidence_preserved`/`_check_binding`：每跳核对同一段完整命中；带绑定证据遇 `tinfo is None` 一律 `unverifiable`；散文保留 `_line_ctx`；PRD/ARCH/图纸有效整对象区间保留 `obj_slice` 分支，并报告 §6 列为后续缺口。

## R18 四例（必须逐条核对断言与真实入口）

- P1-1：U+2028 + 重复 `id` 成员两种变体，均必须进 `delta_current`、不在 `inherited`；
- P1-2：宽引文跨两处、rev2 末尾另写 `title`，完整引文只在一处时不得放行；
- P1-3：`REQ-01` 引用 `M2.title` 的 `enabled`，rev2 改成 `no longer enabled`，不得继承；
- P2：仅另一里程碑加 U+2028，合法未变引文仍 `inherited`。

## 已跑证据（督导复跑，无需重跑）

- `tests.test_doc_review_run`：16/16，exit 0
- 159 项回归（`test_review_channel test_review_run_path test_milestones test_review_model test_milestones_confirm test_m6_review`）：exit 0
- `git diff --check -- src/codist/review_checks.py tests/test_doc_review_run.py`：exit 0
- `review_checks.py`：1807 行

## 请重点追问（给文件行号、反例、最小修法）

1. `_quote_hits` 的展示位置→原文偏移映射在 CRLF、`\r`、字符串内 U+2028/U+2029、非 BMP 字符、引文前后有等价转义时是否精确？有没有「映射偏一位仍能命中」的路径？
2. `_slice_spans` 的 `ok` 语义是否真的区分「索引失败」「索引有效但无标签整对象」「索引有效且带标签」？`ok=False` 有什么路径能被当成 `ok=True` 继续走？
3. `_hit_binding`/`_check_binding` 的绑定是否对「同一 tag 两个物理词元」「同一完整引文多次命中」「重叠/相邻词元」「宽引文只覆盖部分词元」封闭？有没有可以只满足一半命中就放行的分支？
4. 解引用摘要（解码值）与单元边界（原文）的组合，能否被「解码值相同、原文拼写不同」的互换绕过？`prefixABC → prefix\u0041BC` 两个方向的合法正例是否都保住？
5. 「带绑定证据遇 `tinfo is None` 一律 `unverifiable`」会不会误杀已有合法中间版（例如 `PLAN_SCHEMA` 确认投影、`prior_chain` 快照）？测试是否覆盖「有快照可核 → inherited、无快照 → unverifiable」两条？
6. `obj_slice` 分支保留的整对象风险是否在报告 §6 如实披露、未被宣称为已根治？

## 输出

首行或末行 `verdict: pass` / `verdict: fail`；按 P0/P1/P2/P3 列问题；并给 R18 四例逐条对照表。
