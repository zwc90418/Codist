# 自评审提示词（REVIEW-BASIS r4 复审）

你是独立只读代码评审者（不要修改文件，也不要运行测试套件）。

## 本轮复审目标

逐条复核上一轮（`dispatch/M9/REVIEW-BASIS/review-r3.md`）留下的 2 条 P1 + 2 条 P2 是否全部彻底关闭且未引入新问题：

1. **P1（`review_report.py:260` / `review_schema.py:772`）**：`review_report._same_run_receipt(left, right)` 新增不可变结论约束 `(left.get("conclusion") != "fail" or right.get("conclusion") == "fail")`，在 `verify_run_evidence` 与 `latest_completed_round` 两处同步生效——任何试图将 `fail` 报告通过签字副本改写为 `pass`/`pass-with-notes` 的行为都会被两处以 `E_REVIEW_RECORD_STALE` 拒绝，且 `tests/test_review_schema.py` 补测两条路径均被拒。
2. **P1（`review_inputs.py:114, 122`）**：
   - `_read_prd_block` 入口即强制 `type(prd_rev) is int and prd_rev >= 1`，并对 `block.get("revision")` 严格校验 `type(...) is int and ... == prd_rev`（Markdown 回退不再可能跳过版本校验）；
   - `trace_anchors` 对 `drawing["prd"]["rev"]` 要求正整数、对 `traces` 改判 `"prd" in traces`（显式 `traces["prd"] = None` 直接返回 `()`），并对 `("id", "rev", "hash")` 同时校验精确类型与值（`2.0` vs `2` 被拒）；补测三类反例。
3. **P2（`review_schema.py:898`）**：新增 `_CLOSED_FINDING_STATUSES = frozenset({"cleared", "closed", "resolved", "fixed"})`，与 `review.py:2003` 对齐，补测四类已清状态均不判 `fail`。
4. **P2（`tests/test_review_schema.py:263`）**：将 `req_refs=["REQ-170", 1]` 反例移至有效 PRD 夹具在盘期间执行（紧跟正例返回 `("codist/doc#01", "codist/doc#02")` 之后），确保它真实证明混合类型拒绝而非借哈希不匹配通过。

请只读核对最新 `git diff`、`tests/test_review_schema.py` 与行数上限，不要修改文件，不要运行测试套件。
输出格式：findings 表格（如有）+ 末行 `SUMMARY: P0=<n> P1=<n> P2=<n> P3=<n> VERDICT=<pass|pass-with-notes|fail>`。
