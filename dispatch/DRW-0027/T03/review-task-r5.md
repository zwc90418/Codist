# DRW-0027/T03 R2 repair 复审任务（R5，只读，不跑测试套件）

请对 `DRW-0027/T03`（REQ-171 / AC-197 c2）在 `codex-r4.md` 之后的修复做**只读静态复审**（严禁修改文件，严禁运行测试套件）。

## 上轮（`dispatch/DRW-0027/T03/codex-r4.md`）唯一 P2 及本轮修复
- 上轮检出：`src/codist/drawing_relations.py:325` 使用 `text.splitlines()`，会将生产端可写出的 Unicode 行分隔符（如 `2026-11-17\u202816:00:00Z`）截断后再交给共享解析器，导致误报 `E_DRY_RUN_OPEN`。
- 本轮修复：
  1. `src/codist/drawing_relations.py` 将 `_DRY_RUN_HASH` / `_DRY_RUN_AT` 行尾锚定改为 `\Z`，将 `lines = text.splitlines()` 改为 `lines = [line.removesuffix("\r") for line in text.split("\n")]`（与 `dry_run.py` 全部解析器统一按 `\n` 分行，同时兼容 CRLF），保留完整单行 `at:` 字段交给 `worker_runtime.parse_event_at`；行数仍为 **385/400**。
  2. `tests/test_dry_run_timestamp_gate.py` 增补由 `dry_run.run()` 生成的 `2026-11-17\u202816:00:00Z` 等时放行（`test_dry_run_at_before_or_equal_registration_passes`）与 `2026-11-17\u202816:00:01Z` 晚 1 秒按时序阻断（`test_dry_run_producer_late_is_blocked`）；行数仍为 **200/200**。
  3. 重跑 C-02/C-03/C-04、新模块全部 6 项、97 项回归及 `codist.arch check` 全部退出 0，并重建 `task.diff` 与 `code-bundle.json`。

## 请阅读并核对
- `src/codist/drawing_relations.py`
- `tests/test_dry_run_timestamp_gate.py`
- `dispatch/DRW-0027/T03/task.diff`
- `dispatch/DRW-0027/T03/code-bundle.json`
- `dispatch/DRW-0027/T03/codex-r4.md`
- `run/workers/402a8acf651d46c2acc25f7fb06f52c6/` 下全部门禁输出与 `gate-results.json`

## 输出格式要求
1. 首行逐字写严重度计数：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`
2. 明确说明是否放行，`T03-BREAK-01`、`T03-BREAK-02` 及 `codex-r4.md` 的 `U+2028` P2 是否均已闭环。
3. 如有发现按 P0/P1/P2/P3 列出；核对行数、守界与收据哈希一致性。
