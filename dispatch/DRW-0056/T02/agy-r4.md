正在跑 16 项文档评审测试与 159 项关联回归套件，等后台任务完成通知后继续。
正在运行 `tests.test_doc_review_run` 与 159 项关联回归套件及 `git diff --check`，等待后台任务完成通知。
**结论：已完成 DRW-0056/T02 R19 根治修复（`STATUS: done`），R18 全部 3 P1 + 1 P2 均以正反双向端到端断言关闭，报告已落盘至 [report-r19.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r19.md)。**

### 核心改动

- [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1494-L1635)（**1807 行**，≤ 1817 硬上限，净减 10 行）：
  1. **三态区分与原文偏移映射**：`_text_info`（`L1553-L1563`）保留与 `doc_review.shard_text` 一致的展示行号并直接从原文切片取原始 JSON `rj`（不再 `"\n".join(lines)` 破坏 U+2028）；`_quote_hits`（`L1564-L1571`）将展示区间命中精确映射回原文偏移；`_slice_spans`（`L1494-L1546`）显式返回 `(spans, tags, ok)`，索引失败（JSON 非法、重复键、重复逻辑 tag、结构异常）时机器块内引文一律 `index_failed` → `unverifiable`，绝不回退 `_line_ctx`。
  2. **里程碑结构绑定**：删除 `span_tags`/`tags_exact`，由 `_norm_evidence` / `_hit_binding` / `_rel_ovs` / `_str_units` 为每次完整 `quote` 命中派生有序绑定（材料身份、完整原文、逻辑 tag `(mid, field)`/`(mid, after, i)`/`(mid, rm, rq)`、字段解码值摘要、解码字符单元边界及宽引文交叠相对区间）。
  3. **逐跳核验**：`_evidence_preserved` / `_check_binding` 每跳核对同一段完整命中（单词元核解码值摘要与单元边界原文，保留 `prefixABC → prefix\u0041BC` 与 `\u0041BCprefix → ABCprefix`；跨词元/宽引文锚定连续原文并核对交叠顺序、重数、解码摘要与相对区间）；带绑定证据遇 `tinfo is None` 一律 `unverifiable`。散文保留 `_line_ctx`，PRD/ARCH/图纸有效整对象区间按调查结论 D 暂保留 `obj_slice` 分支并在报告 §6 单列为后续缺口。
- [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L2740-L2941)：在 `test_delta_confirmed_milestone_round_trip` 内新增 R18 四例（P1-1 U+2028 与重复 `id` 成员变体、P1-2 宽引文拆分、P1-3 跨项 `enabled → no longer enabled`、P2 无关里程碑加 U+2028 含行号位移）的正反双向真实入口端到端断言及 `tinfo is None` / 引文前转义边界断言。

### 验证收据

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 文档评审测试 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_doc_review_run` | `0` | 16 tests OK |
| 关联回归测试 | `PYTHONPATH=src python -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | 159 tests OK |
| 写集格式检查 | `git diff --check -- src/codist/review_checks.py tests/test_doc_review_run.py dispatch/DRW-0056/T02/report-r19.md` | `0` | 0 问题（注：全仓 `git diff --check` 仅报写集外的 `dispatch/M10/status.md:2789-2790` 行尾空白） |
| 文件行数 | `review_checks.py=1807`（≤1817），`doc_review.py=398`、`review_model.py=616`、`milestones.py=934`（均未动） | `0` | 全部达标 |
