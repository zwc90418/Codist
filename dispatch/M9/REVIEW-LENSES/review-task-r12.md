# 代码评审复审任务（R12）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第十二轮（R12）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r11.md`，核对 R11 全部 1 条 P1 与 2 条 P2 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R11 评审报告：`dispatch/M9/REVIEW-LENSES/review-r11.md`（含 1 P1 + 2 P2）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 397/400 行，本轮未改）
   - `src/codist/review_channel.py`（当前 ≤1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R11 3 条 Finding 修复对照（请逐条严审代码确认）

1. **R11 P1（先写 `findings`、再于 `lenses` 前截断的正式答案也视为截断候选）**：`_match_key` 无 `json.loads` 识别 `"lenses"` 与 `"findings"`（含 `\uXXXX` 转义）；`_scan_segment_spans` 记录顶层对象（`len(stack) == 1`）的 `has_findings`，段尾逆序处理未闭合栈项时将 `has_lenses or has_findings` 均登记为 `(start, -1)`；单测覆盖“旧空示例 + `{"findings":[{"id":"P1-FINAL","severity":"P1"}],`”在 `review_once` 中触发回退到 priority=2 并保留 `"最新候选 JSON 未闭合"` 诊断。
2. **R11 P2-1（独立 Markdown 围栏扫描栈互不继承）**：新增 `_fence_segments` 按行首围栏边界把文本切分为顺序分段（不匹配合法 JSON 行或单行内联围栏），每段以独立栈运行 `_scan_segment_spans`，按文本顺序合并跨度；单测覆盖“第一段围栏 `{"lenses":` + 第二段独立围栏完整 `P1-FINAL` 正式答案”在 `_extract_lenses` 与 `review_once` 中均保留 `P1-FINAL` 且停留在 priority=1（不误回退）。
3. **R11 P2-2（字节预算测试可检出逐键 `json.loads` 回归）**：在近 1 MiB 转义键单测中保留 `sum(handed_bytes) <= MAX_ANSWER_BYTES`，同时新增精确断言 `self.assertEqual(handed_bytes, [len(esc_cand.encode("utf-8"))])`，保证只对完整候选调用一次 `raw_decode`。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R11 的 3 条 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
