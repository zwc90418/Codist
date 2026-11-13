督导定调（这一轮把 covers 出口削到最小，之后不再迭代）：

r8 的 P1 是 `{python} -m pytest @args.txt`——说明 **pytest 分支还在**。按 steer-4，covers 出口
**只支持 unittest**，实现应该是这三行语义，别再多：

1. `target` 必须匹配 `^tests\.[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)*$`（只此一种形状）。
2. `e2e.cmd.strip()` 必须逐字节等于 `"{python} -m unittest " + target`。
3. 两条都成立 → 放行 + `W_E2E_COVERS_DECLARED`；否则 → `E_E2E_MISMATCH`。

**必须删掉**：pytest 分支、`@` 开头目标、`-` 开头目标、引号/方括号/token 计数等一切解析代码
（`grep -n "pytest" src/codist/drawing_selfproof.py` 在 covers 相关函数里应是 0 命中；
非 covers 的旧逻辑不许动）。目标字符集本身就把 `@args.txt`、`--help`、`-V` 挡在外面，
不需要认识任何 runner 语义。

测试补：`@args.txt`、`--help`、`-V`、`tests.x -v`、`tests.x::case`、带引号目标 → 全拒；
合法 `tests.test_ledger_rotate` → 通过。普通入口与引用入口都要有。

r8 的第 2 条 P2（report/receipt 计数与日志不一致：105 vs 104、P2×2 写成 P2×1、6 条写成 5 条）
一并改准：**按日志原文写，不改日志**。

然后跑 r9 复审。如果 r9 只剩"运行时不保证"的已知边界或纯文档措辞 → 直接收口，写最终 report
（含 P0/P1/P2 终值与残留清单），不要为措辞再开一轮。
