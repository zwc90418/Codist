# 代码评审复审任务（R4）：REVIEW-LENSES

你正在对仓库 `F:\codist` 中当前工作区的未提交改动做第四轮（R4）只读独立代码复审。
**只读要求**：不得修改任何文件，不得运行测试套件，只阅读源码、`git diff` 与上轮评审 `dispatch/M9/REVIEW-LENSES/review-r3.md`，核对 R3 全部 4 条 P1 与 4 条 P2 是否彻底修复且未引入新问题。

## 请阅读的文件

1. R3 评审报告：`dispatch/M9/REVIEW-LENSES/review-r3.md`（含 4 P1 + 4 P2）
2. 修改的源码：
   - `src/codist/channel_adapter.py`（当前 400 行，上限 400 行）
   - `src/codist/review_channel.py`（当前 ≤1415 行，`arch/ratchet.json` 上限 1415 行）
   - `tests/test_review_channel.py`
3. `git diff -- src/ tests/`

## R3 8 条未决 Finding 修复对照（请逐条严审代码确认）

1. **P1-2（收据摘要绑定 / 禁止原生通道走旁路文件）**：`review_once` 仅在 `channel_name not in ("codex", "agy")` 时追加 `lens-answer.json` 兼容候选；原生 `codex`/`agy` 只接受通道自身已验签输出，不接受旁路文件。
2. **P1-3（解码前 UTF-8 字节窗口与保守扣费）**：`_scan_lenses_text` 在 `raw_decode` 前将候选裁为严格 `<= budget` UTF-8 字节的窗口，任何解码失败保守扣除整个窗口字节；单测拦截 `json.JSONDecoder.raw_decode` 断言 `_scan_lenses_text` 累计交付字节 `<= MAX_ANSWER_BYTES`（且 `_extract_lenses` 去除了重复顶层 `json.loads`）。
3. **P1-4（区分正常 EOF 与 I/O 失败）**：`read_channel_outputs` 的 `codex`/`agy` 扫描改用 `try / except OSError: return (("stdout_read_error", ...),)`，中途 I/O 异常立即丢弃已读草稿，不返回截断前缀。
4. **R3 新 P1（agy/codex 单趟终态与正文绑定）**：`ExecResult` 新增 `last_message: bytes | None = None`；`_native_terminal` 在校验终态与收据的同一次 `_records` 扫描中选定最终正文并存入 `ExecResult.last_message`；`read_channel_outputs` 命中 `result.last_message is not None` 直接返回内存字节，不再二次读盘（即使事后改写 `stdout.log` 也不影响）。
5. **R2 新增 P2（复用 `review_lenses` 正式校验）**：`_structural_problem` 直接调用 `review_lenses._findings` / `review_lenses._biz` / `review_lenses._break` / `review_lenses._arch`，不再维护弱副本（`biz.coverage = [{}]` 等格式不合格均被拦截并回退，合格答案里的代码 findings 不触发换组）。
6. **R3 新 P2-1（超长整数 `ValueError` 不跳出回退循环）**：`_scan_lenses_text` 捕获 `(ValueError, RecursionError)` 并有单测覆盖 `9*5000` 超长整数时回退二号成功。
7. **R3 新 P2-2（拒绝硬链接 `st_nlink != 1`）**：`_open_safe` 要求 `info.st_nlink == 1`，单测覆盖硬链接 `stderr.log` 不泄露外部内容到 `result_summary`。
8. **R3 新 P2-3（所有解析分支前严格 UTF-8 解码）**：`_extract_lenses` 首步严格 `raw.decode("utf-8")`，不再先把原始字节交给 `json.loads(bytes)`，单测覆盖 UTF-16 作答被拒并报 `非 UTF-8`。

## 输出格式

请按以下结构输出：
- 结论摘要（含 `P0: N / P1: N / P2: N / P3: N`）
- 对 R3 的 8 条未决 finding 逐条核销状态（resolved / open）
- 新发现的 finding（如有，标明级别、文件:行号、问题与修复建议；无则写无）
