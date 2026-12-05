# DRW-0027/T03 R3 repair 复审任务（R7，只读，不跑测试套件）

请对 `DRW-0027/T03`（REQ-171 / AC-197 c2）在 `dispatch/DRW-0027/T03/codex-r6.md` 之后的修复做**只读静态复审**（严禁修改文件，严禁运行测试套件）。

## 上轮（`codex-r6.md`）全部 5 条 P2 及本轮逐项修复
1. **P2-1（`+00:60` 偏移二次 `time.fromisoformat` 抛未捕获 `ValueError`）**：
   - 修复：`src/codist/drawing_relations.py` 删除 `time.fromisoformat(tz_body)` 调用，直接消费 `parsed.utcoffset()` 计算 `offset_us`（仅当 `offset_us == 0 and tz_frac` 时补足 CPython 3.12 对 `+00:00:00.ffffff` 的归零缺陷）；新增 `+00:60` 等时（`tz_60m_eq`）与晚 1 纳秒（`tz_60m_late`）测试。
2. **P2-2（>4300 位小数偏移触发 `int()` 转换上限）**：
   - 修复：`src/codist/drawing_relations.py` 新增逐位十进制加减 `_combine_sub(clock_sub, tz_sub, tz_sign)`，零 `int(long_str)` 转换；新增 `f = "1" * 4307` 等时抵消（`long_frac_eq`）与严格晚到（`long_frac_late`）测试。
3. **P2-3（单字符 LF / CR 日期时间分隔符被按行切分误拒）**：
   - 修复：`src/codist/drawing_relations.py` 在 `_check_dry_run` 中当单行 `at:` 值无法独立成有效时刻时，尝试拼接紧邻下一行 `f"{val}\n{lines[idx + 1]}"` 再送入同一 `_moment()`（非法多行仍 fail-closed 返回 `None`）；新增真实 `dry_run.run()` 落盘的 `lf_sep_eq`、`cr_sep_eq` 与 `lf_sep_late` 测试。
4. **P2-4（测试文件 237 行超过图纸 D-02 `≤200 行` 上限）**：
   - 修复：`tests/test_dry_run_timestamp_gate.py` 收紧至 **199/200 行**（零删减任何断言或子例）；`src/codist/drawing_relations.py` 为 **398/400 行**。
5. **P2-5（分钟形态矩阵缺小数秒交叉格）**：
   - 修复：`tests/test_dry_run_timestamp_gate.py:_matrix_cases()` 补齐 `ext_min_dot`、`ext_min_comma`、`basic_min_dot`、`basic_min_comma` 四组分钟形态的小数秒 9 位等时、6 位晚 1 微秒、7 位晚 100 纳秒、9 位晚 1 纳秒（共 16 格，矩阵总计 **284 格**，全由真实 `dry_run.run()` 写出再经 `check_relations()` 消费）。

## 请阅读并核对
- `src/codist/drawing_relations.py`
- `tests/test_dry_run_timestamp_gate.py`
- `tests/change_support.py`
- `dispatch/DRW-0027/T03/codex-r6.md`
- `dispatch/DRW-0027/T03/task.diff`
- `dispatch/DRW-0027/T03/code-bundle.json`
- `run/workers/29df0a6ef58647d6a1a4cb73a9083611/gate-results.json` 及同目录下全部 8 份门禁输出

## 输出格式要求
1. 首行逐字写严重度计数：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`
2. 明确说明是否放行，`T03-BREAK-01`、`T03-BREAK-02`、`T03-BIZ-03` 及 `codex-r6.md` 全部 5 条 P2 是否均已闭环。
3. 如有新发现按 P0/P1/P2/P3 列出具体文件、行号与复现输入；核对行数（`≤400` / `≤200`）、守界与收据哈希一致性。
