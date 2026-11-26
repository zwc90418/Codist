# 代码评审复审任务（R8）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第八轮（R8）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r7.md`，核对 R7 全部 2 条 P1、1 条 P2 与 1 条 P3 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R7 评审报告：`dispatch/M9/REVIEW-LENSES/review-r7.md`（含 2 P1 + 1 P2 + 1 P3）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 397/400 行）
   - `src/codist/review_channel.py`（当前 1411/1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R7 4 条 Finding 修复对照（请逐条严审代码确认）

1. **R7 P1-1（AGY 兼容路径共享失败判据）**：抽取共享 `_agy_failed(terminal, body, is_event)` 供 `_native_terminal` 与 `read_channel_outputs` 共同调用；兼容路径同时检查 `_AGY_DENIED` 拒绝词与 `_agy_failed`（`status != "SUCCESS"`、`is_error`、`denied_actions`、`error`），命中即返回 `agy_session_failed` 并回退；单测覆盖 `status: "FAILED"` 带合法三栏 `response` 时被拒。
2. **R7 P1-2（外层答案优先，嵌套示例不得盖掉外层 finding）**：`_brace_positions` 记录 `(len(stack), stack[-1])` 并按 `(depth, -pos)` 排序，始终优先尝试最外层对象（depth 最小），嵌套在其中的示例对象不会先于外层入选；单测构造外层含 `P1-OUTER`、尾部带嵌套 `example`（`findings: []`）的非围栏正文，断言返回结果保留 `P1-OUTER`。
3. **R5 P2-2（delta 选组直接复用当前 `ReviewLenses.evaluate`）**：`review_once` 支持显式 `evaluate=` 并经 `_resolve_evaluator` 从 `prompt` 闭包取出当前轮 `ReviewLenses.evaluate`（含由 `old_sources`/`sources` 精确计算的 `added`）；`_structural_problem` 在校验 `CODE_REVIEW_FINDING_CODES` 后直接调用 `evaluator(obj)`；单测构造真实 `ReviewLenses` 实例，首组在累计 diff 的未改旧行新增 P1 时在 `review_once` 内触发回退到 priority=2。
4. **R7 P3（预算用例验证解包后不再对外层调用 `_fenced_blocks` / `_brace_positions`）**：单测在 `nbsp_wrapped_json_str` 场景同时捕获 `_fenced_blocks` 与 `_brace_positions` 实参，断言各仅调用 1 次且实参为解包后的内层文本（不以 `"` 开头）。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R7 的 4 条 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
