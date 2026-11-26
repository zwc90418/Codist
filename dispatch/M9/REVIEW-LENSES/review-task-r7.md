# 代码评审复审任务（R7）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第七轮（R7）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r6.md`，核对 R6 全部 2 条 P1 与 4 条 P2 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R6 评审报告：`dispatch/M9/REVIEW-LENSES/review-r6.md`（含 2 P1 + 4 P2）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 ≤400 行，上限 400 行）
   - `src/codist/review_channel.py`（当前 ≤1415 行，`arch/ratchet.json` 上限 1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R6 6 条 Finding 修复对照（请逐条严审代码确认）

1. **P1-3（解包成功直接返回递归结果，不把余额花两次）**：`_scan_lenses_text` 解包 JSON 字符串后直接 `return _scan_lenses_text(unwrapped, depth=depth + 1, budget=rem, ...)`，不再 fall-through 到外层扫描；单测中 500 KB 内文包含 `{` 与 `"lenses": {}`，确认递归与外层合计字节严格 `<= MAX_ANSWER_BYTES`。
2. **R4 新 P1（Codex 兼容路径先检查 stdout 终态冲突与 `turn.failed` 再读 `output.json`）**：`read_channel_outputs("codex", ...)` 先扫 `stdout` 检测 `truncated`、重复终态与 `turn.failed`（命中即返回 `stdout_truncated` / `codex_duplicate_terminal` / `codex_turn_failed`），确认无冲突且未失败后再取 `output.json` 或冻结于 `turn.completed` 的 `last_msg`；单测覆盖 `turn.failed` 与重复终态时即使存在合法 `output.json` 亦被拒。
3. **R5 新 P2-1（词法识别 `"lenses":` 对象键，不被字符串值误导）**：`_brace_positions` 单趟解析字符串字面量，仅当字符串字面量等于 `"lenses"` 且紧随空白后的字符为 `":"` 时将 `stack[-1]` 记为 `key_roots`；单测构造 `message: "lenses"` 且含 600 KB `evidence` 的 finding 位于真实 `"lenses": {...}` 之前的非围栏正文，一次命中根对象。
4. **R5 新 P2-2（delta 漏报/非法核销纳入选组前校验）**：`_structural_problem` 在 `delta and ctx is not None` 时调用 `review_lenses._delta(findings, ctx.get("pending", []), review_lenses._added_lines(...))`；单测覆盖 delta 遗漏 `pending` 中旧未结 finding 时在 `review_once` 内触发回退到 priority=2。
5. **R6 新 P2-1（`_readonly_prompt` 只改写前两行不破坏 U+2028）**：`_readonly_prompt` 改用 `text.split("\n", 2)` 仅改写第 0、1 行，原样保留余文；单测直接校验 `execute` 收到的 `req.prompt` 中快照 JSON 可合法 `json.loads` 且完整保留 `\u2028`。
6. **R6 新 P2-2（复用 `CODE_REVIEW_FINDING_CODES` 白名单校验 `finding.code`）**：`review_channel.py` 直接从 `.codes` 导入 `CODE_REVIEW_FINDING_CODES` 并在 `_structural_problem` 校验每条 finding 的 `code`；单测覆盖首组返回未知 `UNKNOWN_CUSTOM_CODE` 时触发回退、次组合法通过。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R6 的 6 条 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
