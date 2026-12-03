STATUS: done

# DRW-0056/T02 修复收据（R25：按操作员批准 `approval-s4.md` 切换 S4 保守判据）

## 1. 结论

已按 `dispatch/M10/approval-s4.md`、`dispatch/M10/investigation-0056-conservative-rule-result.md`（§2/§4/§5）及 `dispatch/DRW-0056/T02/astra-r24.md` 完成 S4 保守判据切换，整体删除跨版目标窗口命中算法并关闭 R24 全部 5 条 P1 与 3 条 P2：

- **写集与行数预算**：仅修改 `src/codist/review_checks.py`（**1897** / ≤1920）、`src/codist/doc_review.py`（**479** / ≤500）、`tests/test_doc_review_run.py`（5188 行）并落盘 `dispatch/DRW-0056/T02/report-r25.md`；未 commit，未改图纸/账本/PRD/ARCH/reviews，未自发评审。
- **验证结果**：`tests.test_doc_review_run` **19/19** 全绿（含原四项验收、3 项既有必保用例与 3 项新增 S4 端到端用例），6 组关联回归 **159/159** 全绿，`git diff --check` 退出码 **0**。

## 2. S4 实现要点与删除/保留清单

| 模块与要求 | 实现要点 | 位置 |
|---|---|---|
| **1. 来源版归属一次** | 从受信快照/执行/原始答卷/实际展示材料重放 `covered\|clear` 后，在 `_attribute_for_vis` / `_norm_evidence` 将完整引文归入**唯一业务对象**；接受同对象内连续无截断的来源区间；多候选跨对象、旧包 CRLF 切口歧义改变归属区间、引文伸出对象边界、散文区未定义或重复键/重复 ID 均返回 `None` → `prior_evidence_unverifiable`；采用 O(1) 归属统计，无平方级字符串复制；`build_window_span` 上游分支改用 `clens`（`splitlines()` 行长）修复上游 U+2028 截断误判。 | `src/codist/review_checks.py`（`_slice_spans`、`_text_info`、`_attribute_for_vis`、`_norm_evidence`）；`src/codist/doc_review.py`（`build_window_span`） |
| **2. 每跳按身份比原文** | 保留 `_item_digests` 与 `_pins_status` 消费切片判定；`_hop_objects_status` 逐跳核对依赖业务对象（含 PRD `REQ` 关联 `AC` 与术语、ARCH 组件/模块/层/ADR、图纸任务、里程碑）及实际被引对象（含跨项引用的 `M2`、上游已注册材料）的身份、成员关系与原始 UTF-8 区间；确认投影 `PLAN_SCHEMA` 与图纸投影均不作原文；图纸 `traces.prd` 仅在「与顶层 `prd` 一致 + 消费切片已验等价换钉 + 证据未引用 `traces.prd` 成员」三条件同时成立时从业务字节比较中排除。 | `src/codist/review_checks.py`（`_slice_spans`、`_obj_raw_bytes`、`_hop_objects_status`、`_reg_material`） |
| **3. 三态分流与冻结计划** | `_hops_preserve_item` 严格按相邻跳顺序推进：全链可证相同 → `inherited`；中间跳缺原文/不可核立即停于 `prior_evidence_unverifiable`，绝不拿 rev1 与 rev3 差异覆盖 rev2；中间跳已证变更 → `prior_chain_changed_intermediate`；仅当直接前驱可独立证明当前版有变化 → `delta_current` 并实派；包与受信身份矛盾 → `stale`。`run_document_review` 在 `delta` 含继承项时强制校验存在且匹配的冻结 `shard_plan`，删计划或换预算均拒 `E_REVIEW_RECORD_STALE`。 | `src/codist/review_checks.py`（`_hops_preserve_item`、`_check_prior_inputs`、`document_receipt_inputs`）；`src/codist/doc_review.py`（`run_document_review`） |
| **4. 删除与保留** | **已删除**：`_str_units`、`_token_units`、`_upos`、`_uoff`、`_kmp_find_all`、`_tok_slice_eq`、`_local_ms_tags`、`_local_ms_info`、`_binding_within_local_ms`、`_binding_mids`、`_span_visible`、`_check_binding_target`、`_hit_zone`、`_rel_ovs_sorted`、`_hit_binding`、`_in_spans`、`_line_ctx`、`_extract_bindings_for_vis`、`_evidence_preserved`、`_build_replay_window`、`used_spans`、`window_ctx`。**已保留**：独立收据、真实分片重放（`replay_shard_plan`、`exec.content_shards`、`prompt_sha256`）、pins/消费切片、逐跳链、SHA、rubric 与 64 KB 上限。 | `src/codist/review_checks.py`、`src/codist/doc_review.py` |

## 3. 改判与保留对照表（对应 `approval-s4.md`）

| 类别 | 场景 / 夹具 | 旧判据（窗口） | S4 现判据 | 测试留痕（`tests/test_doc_review_run.py`） |
|---|---|---|---|---|
| **改判重审** | `prefixABC → prefix\u0041BC`（引文外转义，双向） | `inherited` | `delta_current`（对象原始 UTF-8 改变） | `test_delta_confirmed_milestone_round_trip`（`pfx_in2`、`pre_ev`）；`_assert_r21_evidence_regressions`（`rev_prefix_esc`） |
| **改判重审** | `😀 ↔ \ud83d\ude00`（代理对双向） | `inherited` | `delta_current` / `changed`（对象原始 UTF-8 改变） | `_assert_r21_evidence_regressions`（`non_bmp_fwd`、`non_bmp_rev`） |
| **改判重审 / 链缺口** | `prior_chain` 数组重数变化（`["REQ-01","REQ-01"] → ["REQ-01"] → ["REQ-01","REQ-01"]`） | `inherited` | rev1→rev2 归 `delta_current`；三代恢复归 `prior_chain_changed_intermediate` | `test_delta_confirmed_milestone_round_trip`（`dr_in2_with`、`dr_in3_val`） |
| **改判重审** | 宽引文跨字段 / 同对象无关成员变化（含跨项引 `M2.title` 改 `M2.to_state`、同任务 `T01` 改片外第二处 `QMARK`、引用 `traces.prd` 后换钉） | `inherited` | `delta_current`（相关/被引对象原始字节改变） | `test_delta_confirmed_milestone_round_trip`（`xi_in2_pos`、`sp2_in2_split`）；`_assert_r23_visible_window_regressions`（`it_in2_split_pos`）；`test_delta_object_identity_and_raw_bytes`（`r4_in2`） |
| **改判不可核** | `alpha"},` 跨对象逗号（干净源 → 干净目标） | `inherited` | `delta_missing[prior_evidence_unverifiable]`（引文伸出对象边界） | `_assert_r23_visible_window_regressions`（`w_in2_cc`）；`test_delta_object_identity_and_raw_bytes`（`in3_comma`） |
| **改判不可核** | 散文区引文、重复 `id` 局部反证删除、单分片跨对象多候选 | `inherited` / `delta_current` | `delta_missing[prior_evidence_unverifiable]` | `test_delta_confirmed_milestone_round_trip`（`did_in2_swap`、`ml_in2_dup_tgt_sw`）；`_assert_r21_evidence_regressions`（`pr_in2_*`、`sh_in2_full`）；`_assert_r23_visible_window_regressions`（`f4_in2`、`p21_in2`）；`test_delta_prior_replay_requires_historical_facts`（`in2_pchg`、`ex_in2`）；`test_delta_object_identity_and_raw_bytes`（`in3_dup`） |
| **改判继承** | 仅改分片预算或上游选行排名（相关对象原始字节逐跳未变） | `delta_current` | `inherited`（单改预算/排名不改变对象等价） | `_assert_r23_visible_window_regressions`（`u160_in3`）；`test_delta_object_equivalence_is_budget_independent` |
| **保留继承** | U+2028 外部位移（含前置 `M2` 致行号位移、上游 `REQ-01` 含 U+2028） | `inherited` | `inherited` | `test_delta_confirmed_milestone_round_trip`（`p2_in2_pos`、`ml_in2_u28`）；`test_delta_object_identity_and_raw_bytes`（`cr_in2_ok`） |
| **保留继承** | 对象内连续宽引文（同对象内跨字段/含空白行，本对象原文未变） | `inherited` | `inherited` | `test_delta_confirmed_milestone_round_trip`（`ml_in2_wide_keep`、`sp2_in2_keep`） |
| **保留继承** | 合法等价换钉（`pins` 等价 + 消费切片可证 + 证据未引用 `traces.prd`） | `inherited` | `inherited` | `test_delta_equivalent_repin_with_valid_task_traces`；`test_delta_object_identity_and_raw_bytes`（`r4_in2` 中 `T01`） |

## 4. 新增端到端测试覆盖（均走 `run_document_review → document_receipt_inputs → run_document_review → verify_document_receipt`）

- `test_delta_object_identity_and_raw_bytes`：相邻 `T01`/`T02` 独立行 `[]` 互换顺序 + 改 `[ ]`（实派 `T01`）与仅换顺序正例（继承不派）；裸 CR→CRLF 尾换行引文（实派 `T01`）与上游 U+2028 正例（继承不派）；外层逗号 `alpha"},` 与重复 `id`（均 `prior_evidence_unverifiable` 且不派）；`traces.prd` 等价换钉下未引用的 `T01` 继承、引用了 `traces.prd` 的 `T02` 进 `delta_current` 并实派。
- `test_delta_object_chain_gap_precedes_later_difference`：PRD rev1 `QMARK` → 无原文 rev2 → rev3 `\u0051MARK`（落 `prior_evidence_unverifiable` 且不派，不拿 rev1/rev3 差异覆盖 rev2）；补 `prior_chain[2]` 后进 `delta_current` 并实派重放通过；中间跳已变后恢复（rev1 `QMARK` → rev2 `\u0051MARK` → rev3 `QMARK`）记 `prior_chain_changed_intermediate` 且不派；篡改快照 SHA 与篡改 `exec` SHA 均拒 `E_REVIEW_RECORD_STALE`、零派发。
- `test_delta_object_equivalence_is_budget_independent`：大小两种 `max_prompt_bytes` 下分片数不同但 S4 分流完全一致，叠加 PRD 前置 10 条填充挤出上游选行排名，`T01` 仍合法继承不派、`T02` 实派且重放通过；删除 `shard_plan` 后换预算执行及保留旧计划换预算均拒 `E_REVIEW_RECORD_STALE`（`/input/shard_plan`）且零派发。

## 5. 文件行数与验证收据

| 文件 | 当前行数 | 预算上限 | 判定 |
|---|---:|---:|---|
| `src/codist/review_checks.py` | 1897 | ≤ 1920 | 通过 |
| `src/codist/doc_review.py` | 479 | ≤ 500 | 通过 |
| `tests/test_doc_review_run.py` | 5188 | 测试文件 | 通过 |

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---:|---|
| 文档评审端到端套件（19 项 = 原 16 + 新增 3） | `$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v` | `0` | `Ran 19 tests in 16.068s — OK` |
| 6 组关联回归套件（159 项） | `$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | `Ran 159 tests in 4.336s — OK` |
| 写集空白/格式检查 | `git diff --check` | `0` | 无输出（0 问题） |
