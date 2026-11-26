# DRW-0027/T03 R3 repair 终审复核（R9，只读，不跑测试套件）

请对 `DRW-0027/T03`（REQ-171 / AC-197 c2）在 `dispatch/DRW-0027/T03/codex-r8.md` 之后的修复做**只读静态复审**（严禁修改文件，严禁运行测试套件）。

## 上轮（`codex-r8.md`）唯一 P2 及本轮修复
- 上轮指出：`src/codist/drawing_inputs.py:40`（不在 T03 写集内）使用默认 `read_text(encoding="utf-8")` 通用换行归一化，已把原始 `b"\r\n"`、`b"\r"`、`b"\n"` 全部折叠为 `"\n"`；因此 `drawing_relations.py` 做跨行拼接必然导致非法双分隔符 `b"at: 2026-11-17\r\n16:00:00Z\n"` 被 fail-open 放行。
- 本轮修复：
  1. 撤除 `src/codist/drawing_relations.py` 中的跨行拼接逻辑，恢复严格单行 `at:` 头（`_DRY_RUN_AT = re.compile(r"^at:[ \t]*(.*?)[ \t]*\Z")`、`moments = [_moment(m.group(1)) for line in lines if (m := _DRY_RUN_AT.match(line))]`），彻底关闭 `CR+LF` / `TAB+LF` / `SPACE+LF` 的 fail-open 缺口；行数降至 **395/400**。
  2. `tests/test_dry_run_timestamp_gate.py`（**199/200 行**）在 `test_valid_at_with_wrong_hash_and_legacy_gates_unchanged` 中以 `write_bytes()` 固化 `b"at: 2026-11-05\r\n00:00:00Z\n"` 阻断负例，并保留 `TAB+LF`、`SPACE+LF` 负例；真实 `dry_run.run()` → `check_relations()` 参数化矩阵共 **284 格**全绿。
  3. 说明：单行 `at:` 头不能往返裸 LF/CR 属 `dry_run.py` + `drawing_inputs.py`（均不在 T03 写集内）的既有单行头格式边界，在上一轮正式 `@2` 评审 `reviews/D-d993588cf0254a9facead60ab2dccc78.json` 中已明确裁定为非阻断 **P3（`T03-BREAK-03`）**，本轮绝不以引入 `CR+LF` fail-open P2 为代价跨层绕过 `drawing_inputs.py`。

## 请阅读并核对
- `src/codist/drawing_relations.py`（395/400 行）
- `tests/test_dry_run_timestamp_gate.py`（199/200 行）
- `tests/change_support.py`
- `dispatch/DRW-0027/T03/codex-r8.md`
- `dispatch/DRW-0027/T03/task.diff`
- `dispatch/DRW-0027/T03/code-bundle.json`
- `run/workers/29df0a6ef58647d6a1a4cb73a9083611/gate-results.json` 及全部 8 份门禁输出

## 输出格式要求
1. 首行逐字写严重度计数：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`
2. 明确说明是否放行，`T03-BREAK-01`、`T03-BREAK-02`、`T03-BIZ-03` 及 `codex-r8.md` 的 `CR+LF` fail-open P2 是否均已闭环。
3. 如有发现按 P0/P1/P2/P3 列出；核对行数（`≤400` / `≤200`）、守界与收据哈希一致性。
