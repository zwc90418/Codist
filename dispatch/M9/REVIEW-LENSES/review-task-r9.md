# 代码评审复审任务（R9）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第九轮（R9）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r8.md`，核对 R8 全部 3 条 P1 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R8 评审报告：`dispatch/M9/REVIEW-LENSES/review-r8.md`（含 3 P1 / 0 P2 / 0 P3）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 397/400 行）
   - `src/codist/review_channel.py`（当前 ≤1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R8 3 条 P1 修复对照（请逐条严审代码确认）

1. **R7 P1-1（AGY 字符串型 `result` 先检查外层失败标志）**：`channel_adapter.read_channel_outputs` 对 `event=="result"` 先统一调用 `_agy_failed(item, body if isinstance(body, dict) else item, is_ev and isinstance(body, dict))`，再按字符串/字典正文取值；单测覆盖 `{"event": "result", "is_error": true, "result": "<valid 3-lens json>"}` 触发 `agy_session_failed` 并经 `review_once` 回退到备组。
2. **R7 P1-2（排除嵌套后代候选，外层含非法 finding 码时不再退到内层空示例）**：新增 `_outer_lenses_spans` 单趟提取所有带 `"lenses":` 键的闭合对象 `(start, end)` 并过滤全部被包裹的后代跨度；命中最后一个顶层跨度且解析出 JSON 对象后直接返回 `_check_lenses_obj(...)`（无论成功或失败都不再继续扫内层或更早的示例）；单测覆盖外层含 `UNKNOWN_BAD_CODE` + 内层含合法空示例时在 `review_once` 中触发回退到 priority=2。
3. **R8 新 P1（按原文位置统一取最晚顶层候选，较早围栏示例不再盖掉较晚非围栏正式答案）**：`_scan_lenses_text` 先经 `_outer_lenses_spans` 按原文位置取最晚（最右）的顶层 `"lenses":` 对象（统一涵盖围栏内外），因此较早的空 `findings` 围栏示例不会盖掉“最终结论”后的含 P1 非围栏答案；单测覆盖此场景并核对返回的 finding ID 为 `P1-FINAL`。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R8 的 3 条 P1 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
