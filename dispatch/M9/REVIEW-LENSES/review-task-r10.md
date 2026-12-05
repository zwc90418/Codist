# 代码评审复审任务（R10）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第十轮（R10）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r9.md`，核对 R9 全部 4 条 P1 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R9 评审报告：`dispatch/M9/REVIEW-LENSES/review-r9.md`（含 4 P1 / 0 P2 / 0 P3）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 397/400 行，本轮未改）
   - `src/codist/review_channel.py`（当前 ≤1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R9 4 条 P1 修复对照（请逐条严审代码确认）

1. **R8 P1-2（解码后键名识别 `"l\u0065nses"` 等价键）**：`_outer_lenses_spans` 遇到对象键字面量含 `\` 且长度 `<= 36` 时按 `json.loads(text[i:j+1]) == "lenses"` 判定，确保外层含转义键与 `UNKNOWN_BAD_CODE` 时不被内层空示例覆盖；单测覆盖 `"l\u0065nses"` 变体触发回退到 priority=2 并保留错误原因断言。
2. **R8 P1-3（对象外独立 `"` 不吞掉后续正式对象）**：`_outer_lenses_spans` 将字符串扫描限定在 `ch == '"' and stack`（仅在 JSON 对象内部有效），对象外前言里的独立 `"` 不会破坏后续正式对象识别；单测覆盖两段之间带 `此处缺少一个 " 字符` 仍返回 `P1-FINAL`。
3. **R9 新 P1-1（最新候选解析失败直接返回诊断，不回退到旧围栏示例）**：`_scan_lenses_text` 命中 `outer[-1]` 后，若超预算或 `json.loads` 抛异常直接返回 `(None, "最新候选 JSON 解析失败：...")`，不再继续扫描旧围栏；单测覆盖较早合法空示例 + 较晚带尾逗号 P1 对象被拒绝并报 `最新候选 JSON 解析失败`。
4. **R9 新 P1-2（消除平方跨度过滤，改 O(N) 栈尾维护）**：`_outer_lenses_spans` 在出栈且 `has_key` 时用 `while spans and spans[-1][0] > start: spans.pop()` 均摊 O(1) 清除被包裹的后代跨度，总复杂度 O(N)；单测构造 30,000 个同级 `{"lenses":{}}` 断言全部识别且耗时 `< 1.0s`。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R9 的 4 条 P1 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
