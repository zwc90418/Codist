STATUS: done

# DRW-0056/T02 根治修复报告（R19：结构绑定 + 三态区分）

## 1. 结论

已按独立调查结论 `dispatch/M10/investigation-0056-evidence-design-result.md` §5（1–3）彻底替换里程碑证据的「`span_tags`/`tags_exact` 子串 + 标签」判据，关闭 `dispatch/DRW-0056/T02/astra-r18.md` 的全部 **3 P1 + 1 P2**，保留所有既有正例，并将 `src/codist/review_checks.py` 控制在 **1807 行**（硬上限 1817，净减 10 行）。未 commit、未自发评审、未改图纸/账本/PRD/ARCH/reviews，未改动 `doc_review.py`/`milestones.py`/`review_model.py`。

## 2. 三态区分与结构绑定的实现位置（`src/codist/review_checks.py`）

| 能力 | 函数与行号 | 实现要点 |
|---|---|---|
| 原文切片 + 展示行号→原文偏移映射 | `_text_info`（`L1553-L1563`）、`_quote_hits`（`L1564-L1571`） | 用 `text.splitlines(keepends=True)` 与 `.rstrip("\r\n")` 保持与 `doc_review.shard_text` / `shard_line_maps` 完全一致的展示行号 `1..N`，同时记录逐行原文字符偏移 `roffs` 并直接从受信快照 `text[j_off : roffs[je]]` 切片取得原始 JSON `rj`（不再用 `"\n".join(lines)` 重造 JSON，U+2028/CRLF/裸 CR 原样保留）。`_quote_hits` 把 `verify_evidence` 展示区间 `ln..eln` 中每次 `quote` 命中精确映射回 `text` 原文偏移 `(rs, re_)`（含 U+2028 拆行合成 `\n` 边界处理）。 |
| 三态索引产出 | `_slice_spans`（`L1494-L1546`） | 返回 `(spans, tags, ok)` 三元组。JSON 解析失败、任何对象存在重复键（`no_dup`）、结构类型非法、里程碑重复逻辑 tag（含重复 `id`）均返回 `({}, {}, False)`。对 `milestones` 为每个逻辑 tag `(mid, field)` / `(mid, "after", i)` / `(mid, "rm", rq)` 记录 `(start, end, sha256(canonical_bytes(decoded_value)))`；同时合并单洞减法并移除一次性辅助 `_sub_spans`。 |
| 三态分类与结构绑定生成 | `_norm_evidence`（`L1605-L1620`）、`_hit_binding`（`L1581-L1588`）、`_rel_ovs`（`L1578-L1580`）、`_str_units`/`_upos`/`_uoff`（`L1547-L1552`） | 删除 `span_tags`/`tags_exact`。生成端按三态（加散文）归类：`prose`（行范围不触及机器块）、`index_failed`（触及机器块且 `mr is None` 或 `not ok` 或无法定位命中）、`tagged`（索引有效且命中带标签里程碑字段）、`obj_slice`（索引有效且命中 PRD/ARCH/图纸无标签整对象切片）、`untagged_ctx`（索引有效但未命中标签/切片）。为每次完整 `quote` 命中生成有序结构绑定：材料身份 `target`/`material`、完整原文 `raw_q`、逻辑 tag、被引字段解码值摘要 `vd`、命中边界（单词元用 JSON 解码字符单元 + 转义内子偏移 `_upos`/`_uoff`；宽引文/跨词元/跨围栏用首词元锚点 `lead`/`tail` + 围栏裁切量 `pre`/`post` + 全部交叠词元有序相对区间 `rel`）。 |
| 逐跳核验同一段完整命中 | `_evidence_preserved`（`L1621-L1635`）、`_check_binding`（`L1589-L1598`） | `state == "index_failed"` 或目标跳 `mr is None` / `not ok` 一律返回 `unverifiable`，绝不回退 `_line_ctx`。`state == "tagged"` 在无正文中间版 `tinfo is None` 时一律返回 `unverifiable`（不再走旧 `continue`）。每跳核验所有候选命中：单词元核同 tag、同解码值摘要、解码单元边界映射回目标原文等于 `raw_q`（保留 `prefixABC → prefix\u0041BC` 与 `\u0041BCprefix → ABCprefix` 正例并拦截半截转义）；宽引文/跨词元由首词元锚定同一段连续原文等于完整 `q_rj`/`raw_q` 并核对交叠词元的顺序、重数、解码值摘要与相对区间。散文保留 `_line_ctx`；有效整对象区间 `obj_slice` 按调查结论 D 暂保留原分支。 |

## 3. R18 四例与既有正例的回归断言明细（`tests/test_doc_review_run.py`）

全部新增断言位于真实入口端到端用例 `DocReviewRun.test_delta_confirmed_milestone_round_trip`（`L2743-L2941`，同时被 `test_delta_coverage_needs_prior_evidence` 复用）：

| 案例 | 覆盖段与变量 | 方向 | 断言与结果 |
|---|---|---|---|
| R18 P1-1（U+2028 变体） | `5a)` `u28_in2_swap` / `u28_in2_keep`（`L2744-L2771`） | 反向 + 正向 | `u28_t1[6]` 为 `True`（U+2028 原文可索引）；反向（M2 含 U+2028 + M1 空白行字段互换）：`REQ-01` 在 `delta_current` 且不在 `inherited`（PASS）；正向（M2 含 U+2028、M1 未互换）：`REQ-01` 在 `inherited` 且不在 `delta_current`（PASS）。 |
| R18 P1-1（重复 `id` 成员变体） | `5b)` `did_in2_swap` / `did_in2_keep` / `ml_in2_dup_tgt`（`L2772-L2805`） | 反向（源+目标 / 未互换 / 仅目标重复） | `did_t1[6]` 为 `False` 且 `did_t1[5] == {}`；三组均不在 `inherited` 且 `delta_missing[("req_refs", "REQ-01")] == "prior_evidence_unverifiable"`，绝不回退 `_line_ctx`（PASS）。 |
| R18 P1-2（宽引文跨 `title`/`to_state` 拆分） | `5c)` `sp2_in2_split` / `sp2_in2_keep`（`L2806-L2872`） | 反向 + 正向 | 锁住原处 `_line_ctx` 与 `REQ-01` 项摘要两版完全相等；反向（rev2 改原处为 `from_state` 并在末尾另写 `title`）：`REQ-01` 在 `delta_current` 且不在 `inherited`（PASS）；正向（完整连续未变）：`REQ-01` 在 `inherited` 且不在 `delta_current`（PASS）。 |
| R18 P1-3（跨项残留短词） | `5d)` `xi_in2_neg` / `xi_in2_pos`（`L2873-L2896`） | 反向 + 正向 | 锁住 `REQ-01` 项摘要两版相等；反向（`M2.title` `enabled → no longer enabled`）：`REQ-01` 在 `delta_current` 且不在 `inherited`（PASS）；正向（`M2.title` 不变、仅改 `M2.to_state`）：`REQ-01` 在 `inherited` 且不在 `delta_current`（PASS）。 |
| R18 P2（无关里程碑加 U+2028） | `5e)` `p2_in2_pos` / `p2_in2_neg` / `ml_in2_u28`（`L2897-L2928`） | 正向 + 反向 | 含前置 M2 加入 U+2028 导致 M1 展示行号 +1 的位移场景与 `ml_res1` 多行空白行场景；正向（M1 未变）：`REQ-01` 在 `inherited` 且不在 `delta_current`（PASS）；反向（同轮改 M1 拼写）：`REQ-01` 在 `delta_current` 且不在 `inherited`（PASS）。 |
| 既有正例与补充边界 | `pfx_in2`（`L2586-L2603`）、`ml_in2_keep`/`ml_in2_wide_keep`（`L2721-L2730`）、`5f)` `pre_ev`（`L2929-L2941`） | 正向 + 不可核 | `prefixABC → prefix\u0041BC` 引 `prefix`、`\u0041BCprefix → ABCprefix` 引 `prefix`、含空白行窄/宽合法多行引文均保持 `inherited`；带结构绑定证据经 `tinfo is None` 中间版返回 `unverifiable`（PASS）。 |

## 4. 验证收据

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 文档评审端到端套件 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_doc_review_run` | `0` | `Ran 16 tests in 9.744s — OK` |
| 6 个关联回归套件 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | `Ran 159 tests in 3.915s — OK` |
| 写集空白/格式检查 | `git diff --check -- src/codist/review_checks.py tests/test_doc_review_run.py` | `0` | 无输出（0 问题；注：全仓无过滤 `git diff --check` 仅报未在写集内的 `dispatch/M10/status.md:2789-2790` 行尾空白） |

## 5. 文件行数核对

| 文件 | 当前行数 | 上限 | 判定 |
|---|---:|---:|---|
| `src/codist/review_checks.py` | 1807 | ≤ 1817 | 通过（净减 10 行；合并了单洞裁剪并回收了若干纯多行折行，无逻辑删减） |
| `src/codist/doc_review.py` | 398 | ≤ 400 | 通过（未改动） |
| `src/codist/review_model.py` | 616 | ≤ 616 | 通过（未改动） |
| `src/codist/milestones.py` | 934 | ≤ 948 | 通过（未改动） |

## 6. 剩余缺口与后续建议（调查结论 D）

1. **有效整对象区间（`obj_slice`）仍未升格为字段级结构绑定**：PRD、ARCH、图纸在索引有效且引文落入 `sp_key` 时，按调查结论 D 暂保留原有整对象重搜分支（`all(any(rq in rj[sp[0]:sp[1]] ...))`）。若同一 `sp_key` 内不同字段或 REQ 与关联 AC 之间互换等价转义拼写（解码摘要不变），该分支尚不能像里程碑一样逐字段锁定，因此本轮结论覆盖**里程碑带标签证据及四类文档的索引失败防线**，尚未宣称四类文档全面根治。
2. **里程碑未覆盖字段（如草案 `req_refs`、`prd`、`arch` 区域）**：索引有效时落入 `untagged_ctx`，仍依赖 `_line_ctx` + 目标侧未变身为带标签词元的复核；在无正文中间版一律记 `unverifiable`。
3. **后续里程碑建议**：单开图纸拆分独立模块（如 `review_evidence.py`）解除 `review_checks.py` 1817 行硬顶，把统一 JSON AST 逻辑路径绑定推广到 PRD / ARCH / 图纸三类文档及里程碑 `req_refs`，在协议 V2 中考虑由收卷端显式落盘字段指针。
