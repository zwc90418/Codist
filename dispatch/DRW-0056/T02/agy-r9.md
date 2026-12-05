已完成 DRW-0056/T02 R27 修复，关闭 [astra-r26.md](file:///F:/codist/dispatch/DRW-0056/T02/astra-r26.md) 全部 **6 P1 + 2 P2 + 1 P3**，收据已落盘至 [report-r27.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r27.md)。

### 关键改动

- **P1-1 上游依赖展开**：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1706-L1730) 中 `_hop_objects_status` 通过 `_cmp_prd_pair` 展开上游被引 PRD `REQ` 的关联 `AC` 与涉及术语，并在 PRD 等价换钉时同步核对消费项的 `req_refs`/`ac_refs` 原始区间；[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L4072-L4121) 新增 AC 与术语转义换钉夹具并断言 `T01` 实派。
- **P1-2 任务 pin 类型校验**：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1198-L1211) 与 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1600-L1610) 统一以 `_valid_prd_pin` 走整数与 64 位 hex 契约校验，非法 `traces.prd.rev=2.0` 拒 `E_REVIEW_RECORD_STALE` 且不登记排除区间。
- **P1-3 单一已验证字节与上游快照复用**：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1453-L1480) 新增 `_verified_registered_doc` 从同一份已验证字节生成块与原文索引（归档矛盾 `stale`、缺归档 `delta_missing`）；[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1313-L1447) 与 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1680-L1705) 让上游展示与归属复用同一已验快照 `ev_vis["snap"]`。
- **P1-4 旧图纸投影按投影处理**：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1569-L1576) 与 `_mat_skind` 将所有注册图纸 JSON（含省略 `schema` 的旧件）按 `"projection"` 拒绝生成区间，并拒作候选。
- **P1-5 缺直接前驱不派题**：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1844-L1854) 区分前版/摘要不可核（`delta_missing[prior_evidence_unverifiable]`）与前版已证无此项/摘要已证不同（`delta_current`）；[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L434) 在 `ok=False` 且 `pending=[]` 时跳过 `_execute_shards`。
- **P1-6 历史策略版本兼容**：[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L14) 新增 `DELTA_POLICY = "s4-object-v1"` 写入宿主受信 `exec`；[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1794-L1804) 按 `exec.delta_policy` 验历史旧策略真实 `current` 执行，本轮仍按 S4 判继承，并补固定旧收据正例与 S4 负对照。
- **P2-1 / P2-2 / P3**：[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1773-L1779) 与 [doc_review.py](file:///F:/codist/src/codist/doc_review.py#L252) 分开缺 `.raw`（逐项 `prior_evidence_unverifiable`）与篡改 `.raw`（`stale` 零派发）；[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L427-L435) 删计划换预算保留 S4 分流重建分片、冲突计划单报 `/input/shard_plan` 且零派发不改写 `inherited`；[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py) 全部负例回放收据均已断言。

### 验收结果

| 项 | 结果 |
|---|---|
| 行数预算 | [review_checks.py](file:///F:/codist/src/codist/review_checks.py) **1917/1920**，[doc_review.py](file:///F:/codist/src/codist/doc_review.py) **477/500**，[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py) 5448 |
| `tests.test_doc_review_run` | **19/19** OK（16.922s） |
| 6 组回归 | **159/159** OK（3.890s） |
| `git diff --check` | 退出码 **0**；未 commit、未动写集外文件、未自发评审 |
