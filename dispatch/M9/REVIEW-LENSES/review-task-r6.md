# 代码评审复审任务（R6）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第六轮（R6）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r5.md`，核对 R5 全部 2 条 P1、3 条 P2 与 1 条 P3 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R5 评审报告：`dispatch/M9/REVIEW-LENSES/review-r5.md`（含 2 P1 + 3 P2 + 1 P3）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 400 行，上限 400 行）
   - `src/codist/review_channel.py`（当前 ≤1415 行，`arch/ratchet.json` 上限 1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R5 6 条 Finding 修复对照（请逐条严审代码确认）

1. **P1-3（解包与递归共用预算）**：`_scan_lenses_text` 接受 `budget: int | None = None`，在调用 `json.loads(stripped)` 解包前扣除 `s_bytes` 并把剩余 `rem` 传入递归调用，确保整趟扫描交付给解析器的累计 UTF-8 字节严格 `<= MAX_ANSWER_BYTES`；单测覆盖 U+00A0 包裹的 600 KB JSON 字符串。
2. **R4 新 P1（兼容读取按事件类型锁定首次终态，畸形/重复终态拒绝）**：`read_channel_outputs` 对 `agy` 与 `codex` 按 `event=="result" or type=="result"` / `turn.completed|turn.failed` 锁定首次终态，重复终态返回 `*_duplicate_terminal`，畸形 `event=="result"` 返回 `agy_malformed_terminal`，终态后不再采纳 `assistant`；单测覆盖畸形与重复终态。
3. **R2 新 P2 + R5 新 P2-2（正式快照不截断 U+2028、不从答案反推规则、复用完整 `_biz`/`_break`/`_arch` 校验）**：`_prompt_context` 用 `split("\n", 1)[0]` 取代 `splitlines()[0]`（不被 U+2028 截断）并返回完整快照 `ctx`；`_structural_problem` 直接把 `ctx` 中的 `traces`、`code_facts.known_defects`、`code_facts.undeclared`、`rules` 和 `is_delta` 传给 `review_lenses._biz` / `_break` / `_arch` 并校验 baseline 无 `resolved` finding，从不从答案反推 `rules`；单测通过 `review_once` 覆盖 U+2028 快照、合法 P1 arch finding 不换组，以及未确认规则触发回退。
4. **R5 新 P2-1（单趟栈扫描定位包住 `"lenses"` 的根 `{`）**：`_brace_positions` 单趟词法跟踪字符串与 `{`/`}` 嵌套栈，到达 `"lenses"` 时栈内仅留真正包住 `"lenses"` 的未闭合祖先 `{`，已闭合的兄弟 `findings` 对象已出栈，避免短对象消耗大预算；单测覆盖非围栏正文中 `findings` 在前、600 KB `lenses` 在后一次命中根对象。
5. **R5 P3（近 1 MiB 紧凑测试验证 `compact <= MAX < spaced`）**：构造 9500 条 `biz.coverage` 使 `len(compact_raw) <= MAX_ANSWER_BYTES < len(spaced_raw)`，断言两条不等式及提取返回原始 `compact_raw`。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R5 的 6 条 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
