VERDICT: changes-requested; P0=0 P1=0 P2=1 P3=1

- **P2** — [tests/test_contract_e2e.py:273](/F:/codist/tests/test_contract_e2e.py:273)：文件白名单仍用 `label in line` 子串匹配。新增 `reviews/DRW-0001.rev29.review.json.bak` 的 `E_PORT_PATH` 也会放行，未满足“新增文件一律失败”。应解析输出中的完整文件路径，再与三个允许路径精确比较。
- **P3** — [dispatch/DRW-0002/dry-run.md:606](/F:/codist/dispatch/DRW-0002/dry-run.md:606)：完整哈希正确，但括号内“前 8 位”仍是 `12053f6a`，应改为 `89c02af6`。

第 1、3 条已闭合：签署时间顺序正确，哈希复算一致，86 步命令及退出码与机器块一致；docstring 与 D-09 已同步。第 2 条部分闭合：错误码集合已收紧，文件匹配仍有上述缺口。

全程只读，未运行测试、未写盘。