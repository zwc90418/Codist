# 自评审提示词（REVIEW-BASIS r3 复审）

你是独立只读代码评审者（不要修改文件，也不要运行测试套件）。

## 本轮复审目标

逐条复核上一轮（`dispatch/M9/REVIEW-BASIS/review-r2.md`）留下的 4 条 P1 + 1 条 P2 是否全部彻底关闭且未引入新问题：

1. **P1（新增，`review.py:1011`）**：新增纯函数 `review_schema.conclusion_from_findings(findings)`：存在未核销的 `P0`/`P1`/`P2` 阻断发现时 `conclusion = "fail"`，否则 `"pass-with-notes"`；`run_brief` 同步接收 `conclusion`，`fail` 时写「存在阻断发现，暂不作为放行依据。」；`tests/test_review_schema.py` 补测端到端 P1 finding 报告 `conclusion == "fail"` 且 `check_release_basis` 在 `/conclusion` 拒绝。
2. **P1（#1，`review_schema.py:878`）**：去掉 `req.get("kind", "worker")` 缺省值，显式派发与探针两条分支都要求 `req.get("kind") == "worker"`；补测缺 `kind` 两条路径均返回 `None`。
3. **P1（#2，`review_schema.py:876, 883`）**：
   - 显式派发命中条件改为 `dispatch_id in requested or dispatch_id in started`（仅有 `started` 而无 `requested` 时直接返回 `None`，绝不滑落到探针分支）；
   - 当 `bundle_run_id` 存在时改为严格 `runner.get("run_id") != bundle_run_id`（`runner` 缺 `run_id` 或类型不符即返回 `None`）；补测两项反例。
4. **P1（#4，`review_inputs.py:112`）**：`trace_anchors` 强制要求传入 `drawing` 并以 `drawing["prd"]` 为唯一权威 pin（缺 `drawing` 或缺 `drawing["prd"]` 返回 `()`）；若 `traces["prd"]` 存在且与 `drawing["prd"]` 的 `(id, rev, hash)` 不一致直接返回 `()`；补测缺 `drawing` 与冲突 pin 均返回 `()`。
5. **P2（#6，`review_inputs.py:109, 132`）**：`traces["req_refs"]` 含任意非字符串/空项即整组返回 `()`；PRD `requirements` 中任意条目不是对象或 `req_id` 非非空字符串即整组返回 `()`；补测 `req_refs=["REQ-170", 1]` 与混合损坏 `req_id` 条目。

请只读核对最新 `git diff`、`tests/test_review_schema.py`、行数上限与 `dispatch/M9/REVIEW-BASIS/run/C-01.out`，不要修改文件，不要运行测试套件。
输出格式：findings 表格（如有）+ 末行 `SUMMARY: P0=<n> P1=<n> P2=<n> P3=<n> VERDICT=<pass|pass-with-notes|fail>`。
