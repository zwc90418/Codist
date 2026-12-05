STATUS: done

# DRW-0056/T02 收尾修复报告（R17 P1）

## 1. 结论

已关闭 `dispatch/DRW-0056/T02/astra-r17.md` 中的唯一 P1（多行引文越过空白行后丢失字段标签、退回行上下文比较导致跨字段误继承）。本轮未自行发起评审、未 commit，仅修改允许写集内的 `src/codist/review_checks.py`、`tests/test_doc_review_run.py` 与本报告。

## 2. 改动明细（文件与行号）

1. `src/codist/review_checks.py`（净增 0 行，仍为 1817 行）：
   - `L1579-L1580`（`_slice_spans`）：为 `milestones` 的带标签词元区间带上里程碑 ID `(mid, "scope"|"id"|"from_state"|"to_state")`、`(mid, "after", i)`、`(mid, "rm", rq)`，防止跨里程碑同名字段互相替代。
   - `L1606-L1613`（`_in_spans`）：在既有整段 `in_slice` 判定之前，先定位 `quote` 在 `lines[ln-1:eln]` 对应 `rj` 交集区间的实际命中位置，跨 `spans.values()` 收集所有相交的带标签词元及其命中片段 `(tg, sub)`，并记录是否全部命中严格落于 JSON 内的带标签词元（`_tags[1]`）；`in_slice` 的既有整段判定返回值保持不变（包括 `sp_key is None`、含空白行、跨围栏时返回 `False`）。
   - `L1630-L1631`（`_norm_evidence`）：不再以 `in_blk` 短路跳过 `_in_spans` 的标签收集，独立产出 `span_tags`（含 `(tg, sub)`）与 `tags_exact`，保留 `in_slice = bool(in_blk and in_sl)`。
   - `L1632-L1645`（`_evidence_preserved`）：每跳只要来源 `span_tags` 非空，强制在目标版本所有 `spans.values()` 的同标签词元中逐字核验每个 `(tg, sub)`，不得退回行上下文放行；若 `tags_exact` 为假（存在命中超出词元边界或跨出 JSON 围栏）且 `not in_slice`，再叠加 `_line_ctx` 校验；无 `span_tags` 时保持原有 `in_slice` / `_line_ctx` 逻辑。

2. `tests/test_doc_review_run.py`（`DocReviewRun.test_delta_confirmed_milestone_round_trip`，`L2632-L2742`）：
   - 新增「4) 分行 + 空白行 + 互换字段端到端反例与正例（R17 P1）」，保留 R16 单行互换用例（`L2604-L2631`）与 `prefixABC → prefix\u0041BC` 正例（`L2585-L2603`）。
   - 断言覆盖：
     - **R17 核心反例（端到端）**：rev1 将 M1 `"title":` 与 `"\u0041",` 分行并夹两个空白行，另有 `"from_state": "A"`（且 M2 保留 `"title": "\u0041"` 与分行含空白行的 `"after": ["\u004d1", "M1"]`）；验证 `_in_spans(..., ml_ln1 - 1, ml_ln1, "\\u0041")` 保持 `False` 且两版 `_line_ctx` 完全相等；rev2 互换 M1 的 `title`/`from_state` 与 M2 的 `after` 位置后，断言 `REQ-01` 与 `REQ-02` 均在 `delta_current` 且不在 `inherited`。
     - **宽引文变体（端到端）**：多行带缩进与逗号引文 `quote = '\n      "\\u0041",'` 在互换字段后断言 `REQ-01` 在 `delta_current`、不在 `inherited`；在正文未变（仅改 M2 `to_state`）时断言 `REQ-01` 在 `inherited`、不在 `delta_current`。
     - **合法多行正例（端到端）**：含空白行的多行引文 `quote = "\\u0041"` 在 M1 正文未变（仅改 M2 `to_state`）时断言 `REQ-01` 在 `inherited` 且不在 `delta_current`。
     - **空 `slice_pair=None` 与跨围栏边界**：模拟 `cands=[]` 导致 `slice_pair=None` 时，`_evidence_preserved` 跨 `spans` 全键按标签核验，正文未变返回 `"ok"`、互换返回 `"cur_changed"`；引文 `end_line` 扩至结束围栏时，互换返回 `"cur_changed"`、未变返回 `"ok"`。

## 3. 验证收据

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 文档评审端到端套件 | `python -X utf8 -m unittest tests.test_doc_review_run` | `0` | `Ran 16 tests in 5.811s — OK` |
| 6 个关联回归套件 | `python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | `Ran 159 tests in 3.485s — OK` |
| 空白/格式检查 | `git diff --check` | `0` | 无输出（0 问题） |

## 4. 文件行数核对

| 文件 | 当前行数 | 上限 | 判定 |
|---|---:|---:|---|
| `src/codist/review_checks.py` | 1817 | ≤ 1817 | 通过（净增 0） |
| `src/codist/doc_review.py` | 398 | ≤ 400 | 通过（未改动） |
| `src/codist/review_model.py` | 616 | ≤ 616 | 通过（未改动） |
| `src/codist/milestones.py` | 934 | ≤ 948 | 通过（未改动） |

## 5. 结构性风险与最小重构方案

### 结构性风险

本条已是「引文跨字段/编码替代」的第 5 次修补。根因不在于某一处行范围边界，而在于当前证据协议只要求评审输出 `(material, line, end_line, quote)` 字符片段，复核器不得不在事后用正则/JSON 偏移扫描反推「这条引文究竟证明了哪个语义字段」：

1. **非 `milestones` 文档仍无字段级标签**：`prd` / `arch` / `drawing` 在 `_slice_spans` 中仅划分对象级区间，没有字段级 tag；若同一对象内两字段解码值相同（如 `title="A"` 与 `statement="A"`）且仅互换转义拼写，对象级 `quote in rj[sp[0]:sp[1]]` 仍存在同类跨字段替代面。
2. **行范围与词元边界天然失配**：`verify_evidence` 允许任意包含 `quote` 的连续行区间（空白行、键行、围栏行、跨对象行），与 JSON 词元边界不在同一抽象层，任何只做字符级反推的启发式都会持续产生长尾边界。
3. **文件体量触顶**：`review_checks.py` 已贴死 1817 行上限，后续继续叠加特判既增加维护复杂度，又无行预算空间。

### 最小重构方案（不改本轮协议，供后续里程碑立项）

1. **证据协议显式字段锚定（schema 演进）**：在文档评审答卷的 `evidence` 中为机器块引用增加可选（V2 必填）JSON Pointer `pointer`（如 `"/milestones/0/title"` 或按 ID 稳定的逻辑路径 `("milestone", "M1", "title")`）；`verify_evidence` 在收卷时直接按 `pointer` 定位唯一 AST 词元并校验 `quote` 落在该词元内，不接受「只给行号、由复核器猜归属」的模糊引用。
2. **统一四类文档的字段级词元表**：将 `_slice_spans` 抽离到独立小模块（如 `review_evidence.py`，解除 `review_checks.py` 行数压力），由统一 JSON 词元遍历器为 PRD / ARCH / DRAWING / MILESTONES 四类文档生成 `logical_path -> (start, end)` 映射，避免四套手写切片解析分叉。
3. **继承判定去启发式**：`delta` 继承仅认「绑定了合法 `logical_path` 且每一跳该路径词元（或规范化语义值，视是否要求保留原始转义拼写而定）未变」的证据；未绑定 `logical_path` 的自由正文引文只允许在整段字节哈希完全一致时继承，否则一律进入 `delta_current`。
