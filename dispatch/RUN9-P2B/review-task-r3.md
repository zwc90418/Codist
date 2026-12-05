# 只读复审 r3：只核 r2 的 P3 注释修正

你只读复审，**不要运行测试套件、不要修改文件、不要 Git**。仓库根 `F:\codist`。

r2 结论在 `dispatch/RUN9-P2B/codex-r2.md`：**P0=0、P1=0、P2=0、P3=1**。
唯一的 P3 是 `tests/test_review_model.py` 的 c5 docstring 误述旧算法行为：
夹具已注册 rev1，旧“最新注册 + 1”会得到 rev2；碰巧得到 1 的是未注册的 c1。

本轮只把该 docstring 改成：

> 该分支能区分旧算法（旧算法会把已注册 rev1 推到 rev2），并防止修复变成
> “已注册工作稿一律拒绝”。

请只核这一处：
1. 新注释是否准确描述旧算法（已注册 rev1 → 旧算法 target 2；c5 修复后 target 1）；
2. c5 的夹具与断言是否仍正确（注册 rev1 + 同内容工作稿 → target 1 / previous [] /
   baseline / `revision_source=declared` / 报告 `input.artifact.rev=1`）；
3. 除该 docstring 外，是否没有其他改动或新问题。

`review-model` 的实现、其他测试、三份 skill 均沿用 r2 已关闭的结论，不必重读全文；
如需抽查可读 `src/codist/review_model.py`、`tests/test_review_model.py`。

## 输出

给出 `P0=<n>、P1=<n>、P2=<n>、P3=<n>`；若全部关闭，明确写 0/0/0/0。
