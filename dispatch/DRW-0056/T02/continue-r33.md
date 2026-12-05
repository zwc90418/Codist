预算裁定（督导，图纸已升 rev4，`drawing_hash=309720e6…`）：

1. **新增 `src/codist/doc_materials.py`（≤400，已写入写集）**。把 `doc_snapshot` 里的材料视图搬过去：图纸候选/归档解析、上游摘录、跨图 pin，以及正文区间索引器（`_slice_spans`/`_text_info`）。`doc_snapshot` 只留：会话、三态读、注册核验、`SealedBytes`/`seal_prior_bytes`。
2. `doc_delta` 移出索引器后应回落到 ~254 行；`doc_materials` 里索引器**按正常排版展开**，不许保留那 25 个语句分号。四个新模块一律 ≤400、零语句分号。
3. **`review_checks` 以硬锚 1817 为准，1672 可接受**，不必再挤到 1460；`review_store` 1148 保持 ≤1202；`milestones` 874、`review_model` 613 都保留。

然后修 13 红，按 `blocked-r33.md` §1B 的分组：

- **前驱/继承组**（7 项）：「来源元数据残缺」与 `prior_evidence_unverifiable` 是回归，不是新判据；`merged` 后应恢复 R32 的 pass 语义，hop 状态回 `prior_pins_unverifiable`。同版双源冲突必须在 `merge_prior_chain` 层拒绝（含 `True` 键）。
- **操作视图组**（3 项）：一次操作只能 1 次 `verified_events()`；provisional 夹具的 ARCH 完整性读次按归因断言（账本固有 2 次/条，不许改 `ratchet_inputs`，也不许从计数器里删）。
- **结构/预算组**（2 项）：AST 规则口径对齐实现（`operation.registered_revisions` 不算读盘 helper）。
- **事实入口组**（1 项）：错误码落到 `E_RUBRIC_FACTS_UNREADABLE` 不合格，ARCH 哈希篡改与计划首读的断言按新判据收敛到 `E_REVIEW_RECORD_STALE`。

收尾：`tests.test_doc_review_run` 38 项全绿 + 6 组关联回归 159 全绿 + `git diff --check` 0；行数复量表；把 `blocked-r33.md` 留作过程记录，另写 `report-r33.md`。若仍被合同卡住，写 `blocked-r33b.md` 并点名「文件/上限/还差多少行」。

不改账本/ARCH/图纸/`reviews/`，不 commit，不自发评审。`arch check` 仍会红（ARCH rev70 未登记），不计入本轮。
