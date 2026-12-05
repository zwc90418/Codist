# 代码评审复审任务（R5）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第五轮（R5）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r4.md`，核对 R4 全部 2 条 P1 与 3 条 P2 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R4 评审报告：`dispatch/M9/REVIEW-LENSES/review-r4.md`（含 2 P1 + 3 P2）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 ≤400 行，上限 400 行）
   - `src/codist/review_channel.py`（当前 ≤1415 行，`arch/ratchet.json` 上限 1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R4 5 条未决 Finding 修复对照（请逐条严审代码确认）

1. **P1-3（短 `{}` 前缀成功扣整窗预算）**：`_scan_lenses_text` 每次交给 `raw_decode` 前统一扣除整个 UTF-8 窗口字节 `len(chunk.encode("utf-8"))`（无论成功或失败），并优先从 `"lenses"` 附近向前回溯花括号；单测覆盖 20 个 `{}` 短前缀加 300 KB 后缀，断言 `sum(handed_bytes) <= MAX_ANSWER_BYTES`。
2. **R4 新 P1（终态处冻结正文候选）**：`_native_terminal`（agy 与 codex）及 `read_channel_outputs` 均在首次收到终态事件（`result` / `turn.completed` / `turn.failed`）时冻结正文候选，终态之后的 `assistant`/`agent_message` 不再更新正文；单测覆盖 agy 与 codex 终态后追加消息场景。
3. **R2 新 P2（传本轮 mode 与实际 findings 给正式校验）**：`_prompt_context` 从提示词/快照解析本轮 `is_delta` 与 `rules`，`_structural_problem` 将实际 `is_delta` 传给 `review_lenses._biz`、将实际 `findings` 与 `rules` 传给 `review_lenses._arch`；单测覆盖 baseline 空 `coverage`、P1 arch finding 缺 `basis` 触发回退，以及合法带观察事实的 P1 arch finding 正常通过不换组。
4. **R4 新 P2-1（解包后孤立代理严格拒绝不改写成 `?`）**：`_scan_lenses_text` 在入口与字符串解包后均严格执行 `.encode("utf-8")`（不再用 `errors="replace"`），遇孤立代理直接返回 `encoding_error`；单测覆盖双重编码 JSON 字符串含 `\ud800` 被报 `encoding_error`。
5. **R4 新 P2-2（近 1 MiB 紧凑 JSON 不因重排版超限被误拒）**：`_check_lenses_obj` 改用紧凑序列化 `separators=(",", ":")`，且顶层完整 JSON 走 `check_size=False`（按实际保存的原始 `raw` 字节在入口已判限）；单测覆盖接近 1 MiB 的紧凑 JSON 正常通过。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R4 的 5 条未决 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
