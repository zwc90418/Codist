已完成 DRW-0056/T02 修复 R23（按第二次调查落实「受信可见窗口」），关闭 R22 全部 4 条 P1 + 3 条 P2 及中间版缺窗口缺口，并写入 [report-r23.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r23.md)（`STATUS: done`）。

### 改动摘要

- **[doc_review.py](file:///F:/codist/src/codist/doc_review.py)**（556 行 ≤ 600）：
  - 新增 `SHARD_METHOD`、`plan_content_shards`、`shard_char_windows`、`replay_shard_plan`、`build_window_span`；
  - `_assemble_bundle` 将 `content_shards` 与 `shard_method` 纳入宿主受信 `exec` 文件；
  - `run_document_review` 校验冻结分片计划（`max_prompt_bytes`、`shard_method`、`artifact_sha256`）与执行预算一致，不一致时拒绝继承（`E_REVIEW_RECORD_STALE`）。
- **[review_checks.py](file:///F:/codist/src/codist/review_checks.py)**（2157 行 ≤ 2200）：
  - `_verify_shard_executions` / `verify_document_receipt` 核对 `exec.content_shards` 与 `shard_method`，导出 `window_ctx`；无 `content_shards` 的旧包自动枚举全部相容 CRLF 切口，仅全部一致时放行，否则 `unverifiable`；
  - `_tag_json_node` / `_ms_obj_tags` / `_slice_spans` 为 PRD / ARCH / 图纸 / 里程碑统一建立对象身份与字段/元素/键标签；
  - `_kmp_find_all` + 单调游标 `_rel_ovs_sorted` + 零整词元复制 `_tok_slice_eq` + `_span_visible` + `_check_binding_target` 实现逐处命中核对（含重叠与 `used_spans` 去抵偿）、每跳目标可见窗口与半 CRLF 对齐校验、按命中实际区间认定 `outside`/`fence`/`block`/`cross`；
  - 源/目标对称局部证明（`_extract_bindings_for_vis` 对 `milestones` 两侧共用 `_local_ms_info` + `_binding_within_local_ms`）；删除 `obj_slice` 与 `tinfo is None` 的 `continue` 放行，`_load_mid_node` 传递 `prior_chain` 受信窗口；`document_receipt_inputs` 先计算 `facts`/`upstream_excerpts` 并冻结 `shard_plan` 后再分流。
- **[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py)**（4928 行）：
  - 为 `in3_rev`、`test_delta_reverted_item_cannot_skip_registered_predecessor`、`nl_pos`、`mh_root` 补齐 `prior_chain[2]` 受信窗口正例，同时保留无窗口中间跳落 `prior_evidence_unverifiable` 对照；
  - 新增 `_assert_r23_visible_window_regressions` 端到端覆盖 R22 4 P1 + 3 P2（含实派 `ASSIGNED_KEYS` 与收据重放）、CRLF 切口歧义与受信篡改、以及 256/512/1024 线性性能计数。

### 验证结果

- `tests.test_doc_review_run -v`：`Ran 16 tests in 16.042s — OK`（退出码 `0`）
- 6 个关联回归套件：`Ran 159 tests in 4.330s — OK`（退出码 `0`）
- `git diff --check`：退出码 `0`（无输出）
- 未 commit、未修改写集外文件、未自发评审。
