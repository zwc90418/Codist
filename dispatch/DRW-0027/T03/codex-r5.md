P0: 0 | P1: 0 | P2: 1 | P3: 0

**不放行。** `T03-BREAK-01`（分钟精度）、`T03-BREAK-02`（基本格式）及 R4 的 `U+2028` P2 **均已闭环**。`U+2028` 不再被截断；真实生产记录的等时放行、晚一秒按「晚于注册时刻」阻断，分别由 `tests/test_dry_run_timestamp_gate.py:113` 和 `tests/test_dry_run_timestamp_gate.py:126` 覆盖。剩余一项 P2 是不同的换行边界。

**P2 — 生产端可写出的 LF／CR 分隔时间戳，首次注册仍会误拒。** 以 Python 字符串 `"2026-11-17\n16:00:00Z"` 为例：共享解析器接受它，且它等于夹具确认时刻。生产端在 `src/codist/dry_run.py:319` 原样写入；消费端在 `src/codist/drawing_relations.py:325` 按 LF 拆行，只把 `2026-11-17` 交给解析器，于是误报 `E_DRY_RUN_OPEN`。换成 `\r` 结果也一样：`src/codist/drawing_inputs.py:40` 的默认文本读取会先把裸 CR 转成 LF。已用标准库在内存中核对两种输入。建议补齐这两种输入的等时与晚一秒用例；若决定禁止生产多行字段，应按守界规则提案，不在 T03 擅改生产端。

**行数、守界与收据均通过。**
- `src/codist/drawing_relations.py` 为 **385/400** 行，`tests/test_dry_run_timestamp_gate.py` 为 **200/200** 行。补丁仅含三份声明文件，`tests/change_support.py:118` 只调整夹具；三份点名禁改源码相对 `HEAD` 无差异。
- 补丁及三份文件的字节数、SHA-256、`diff_hash` 均匹配；8 份门禁输出的 SHA-256 全部匹配。四个正式门禁的命令、输出名及退出码与 `gate-results.json` 一致。
- 既有收据：C-01、BREAK-02 专项按预期红；C-02/C-03/C-04、新模块 6 项及回归 97 项均绿。架构检查退出 0，仅有预算未校准警告。本次未修改文件，未运行测试套件。