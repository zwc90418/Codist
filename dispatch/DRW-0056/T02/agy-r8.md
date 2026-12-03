已完成 DRW-0056/T02 修复 R25：按 `approval-s4.md` 切换为 **S4 保守判据**，删除全部跨版目标窗口命中算法，关闭 R24 的 5 条 P1 与 3 条 P2，并落盘收据 [report-r25.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r25.md)（`STATUS: done`）。

### 改动与预算

| 文件 | 变更摘要 | 行数 | 预算 |
|---|---|---:|---|
| [review_checks.py](file:///F:/codist/src/codist/review_checks.py) | 删除 `_str_units` / `_kmp_find_all` / `_span_visible` / `_hit_binding` / `_build_replay_window` / `used_spans` 等目标窗口匹配逻辑；重写 `_slice_spans`、`_attribute_for_vis`、`_norm_evidence`、`_obj_raw_bytes`、`_hop_objects_status` 与逐跳 `_hops_preserve_item`，实现来源版唯一业务对象归属、逐跳身份 + 原始 UTF-8 比对、`traces.prd` 条件排除与三态分流 | **1897** | ≤ 1920 |
| [doc_review.py](file:///F:/codist/src/codist/doc_review.py) | `build_window_span` 上游分支改用 `clens` 修复 U+2028 行长偏移；`run_document_review` 强制校验 delta 继承态下冻结 `shard_plan` 的存在性与匹配性 | **479** | ≤ 500 |
| [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py) | 按 `approval-s4.md` 注释并更新改判夹具断言，保留全部必保回归；新增 `test_delta_object_identity_and_raw_bytes`、`test_delta_object_chain_gap_precedes_later_difference`、`test_delta_object_equivalence_is_budget_independent` 三个完整端到端用例 | **5188** | — |
| [report-r25.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r25.md) | 完整实现摘要、改判与保留对照表、行数与命令退出码收据 | **54** | — |

### 关键改判与保留（详表见 [report-r25.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r25.md#L21-L34)）

- **改判重审 / 链缺口**：`prefixABC → prefix\u0041BC`、`😀 ↔ \ud83d\ude00`、`prior_chain` 数组重数变化、宽引文跨字段/同对象无关成员变化、引用 `traces.prd` 后换钉。
- **改判不可核**：`alpha"},` 跨对象逗号、散文区引文、重复 `id` 局部反证删除、跨对象多候选、中间跳缺原文（不以 rev1/rev3 差异覆盖 rev2）。
- **保留继承**：U+2028 外部位移、对象内连续宽引文、合法等价换钉（pins 等价 + 消费切片可证 + 未引用 `traces.prd`）；仅改分片预算或上游选行排名不再破坏对象等价。

### 验证结果

- `tests.test_doc_review_run`：**19/19 通过**（原 16 + 新增 3，exit `0`）
- 6 组关联回归（`test_review_channel` / `test_review_run_path` / `test_milestones` / `test_review_model` / `test_milestones_confirm` / `test_m6_review`）：**159/159 通过**（exit `0`）
- `git diff --check`：**0 问题**（exit `0`）
- 未执行 commit，未改动写集以外文件，未自发评审。
