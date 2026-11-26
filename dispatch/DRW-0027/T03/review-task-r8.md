# DRW-0027/T03 R3 repair 终审复核（R8，只读，不跑测试套件）

请对 `DRW-0027/T03`（REQ-171 / AC-197 c2）在 `dispatch/DRW-0027/T03/codex-r7.md` 之后的修复做**只读静态复审**（严禁修改文件，严禁运行测试套件）。

## 上轮（`codex-r7.md`）仅剩 2 条 P2 及本轮逐项修复
1. **P2-1（`"at: 2026-11-17\t\n16:00:00Z\n"` 双分隔符被去尾空白后拼成合法单 LF）**：
   - 修复：`src/codist/drawing_relations.py:38,362` 将 `_DRY_RUN_AT` 改为 `r"^at:[ \t]*(.*)\Z"`，单行仍用 `_moment(val.rstrip(" \t"))`，仅在单行失败时以**原始未截尾**的 `f"{val}\n{lines[idx + 1]}"` 尝试跨行拼接；TAB+LF 与 SPACE+LF 均返回 `None` 报 `E_DRY_RUN_OPEN`。
   - 负例验证：`tests/test_dry_run_timestamp_gate.py` 中 `test_valid_at_with_wrong_hash_and_legacy_gates_unchanged` 新增 `"at: 2026-11-05\t\n00:00:00Z\n"` 与 `"at: 2026-11-05 \n00:00:00Z\n"` 两条阻断用例；合法单 LF/CR 仍放行。
2. **P2-2（LF 晚到未走真实 `dry_run.run()` 生产路径）**：
   - 修复：`tests/test_dry_run_timestamp_gate.py:_matrix_cases()` 新增 `lf_sep_d9_late1ns`（`"2026-11-17\n16:00:00.000000001Z"`）与 `cr_sep_d9_late1ns`（`"2026-11-17\r16:00:00.000000001Z"`），均经真实 `_produce_and_check()`（`dry_run.run()` 写盘 → 断言原始字节落盘 → `check_relations()` 断言 `E_DRY_RUN_OPEN` 且含「晚于注册时刻」）。矩阵总计 **286 格**。

## 请阅读并核对
- `src/codist/drawing_relations.py`（398/400 行）
- `tests/test_dry_run_timestamp_gate.py`（199/200 行）
- `tests/change_support.py`
- `dispatch/DRW-0027/T03/codex-r7.md`
- `dispatch/DRW-0027/T03/task.diff`
- `dispatch/DRW-0027/T03/code-bundle.json`
- `run/workers/29df0a6ef58647d6a1a4cb73a9083611/gate-results.json` 及全部 8 份门禁输出

## 输出格式要求
1. 首行逐字写严重度计数：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`
2. 明确说明是否放行，`T03-BREAK-01`、`T03-BREAK-02`、`T03-BIZ-03` 及 `codex-r7.md` 两条 P2 是否均已闭环。
3. 如有发现按 P0/P1/P2/P3 列出；核对行数（`≤400` / `≤200`）、守界与收据哈希一致性。
