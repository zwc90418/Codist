督导定调（最后一轮形状，按这个改，不再做任何命令解析）：

r7 的 P1/P2 都还是"解析命令字符串"带来的（引号、方括号、token 计数）。**covers 出口改成字符串相等，
不做任何 tokenize / 正则 / 选项识别**：

1. `e2e` 对象在 covers 出口下必须有 `target` 字段：非空、形如 `tests.test_x` /
   `tests.test_x.Case` / `tests.test_x.Case.method`（只允许字母、数字、下划线、点；**不许**空白、
   引号、方括号、`-` 开头、`::`）。
2. `e2e.cmd` 必须**逐字节等于**用它拼出来的规范命令：
   `"{python} -m unittest " + target`（去掉两端空白后比较）。
   不相等 → 不满足 covers 出口，仍报 `E_E2E_MISMATCH`。
   这样 `--help`、`-V`、引号、`[--help]`、多一个 `-v` 全部**因不相等**被拒，不需要认识任何选项。
3. **删掉** covers 分支里所有解析逻辑：`split()`、`_OPTIONAL_SEGMENT.sub()`、方括号处理、
   引号处理、pytest 分支与选项/别名表（r5/r6/r7 的洞全部来自这些）。
4. 测试（两向）：`target="tests.test_ledger_rotate"` +
   `cmd="{python} -m unittest tests.test_ledger_rotate"` → 通过并给 `W_E2E_COVERS_DECLARED`；
   `cmd="{python} -m unittest tests.test_ledger_rotate -v"`、`cmd="{python} -m unittest tests.test_ledger_rotate [--help]"`、
   `cmd="{python} -m pytest tests/test_x.py"`、`target` 里带空格/引号/`::` → 全部拒。
   旧的同签名路径行为不变（不带 covers 时不做这些检查）。
5. 文档同步（`E_E2E_MISMATCH` / `W_E2E_COVERS_DECLARED`）：covers 出口 = `target` + 逐字节规范
   `cmd`；门禁只校验形状，**不保证运行时真的执行了用例**，收口须核对执行记录（保留这条边界）。
6. 顺手把 r7 的第 3 条 P2 修掉：`report.md` / `receipt.md` 同步最终形状（删掉已删除的选项分表叙述、
   写清 9 条红灯已收口、r6/r7 的真实结论、残留边界清单）。**不要**把 r6 写成"零问题"。
7. 然后跑 r8 复审；只剩"运行时不保证"的已知边界 → 收口，写最终 report（含 P0/P1/P2 终值）。
