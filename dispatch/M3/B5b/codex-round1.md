P0=1 P1=1 P2=0

P0_1: C-05 摘要将 `extraction_diff.items` 写为 2 条，实际日志只有 1 条。证据：[receipt.md:31](/F:/codist/dispatch/DRW-0013/T07/receipt.md:31)、[t07-c05.txt:140](/F:/codist/dispatch/M3/B5b/logs/t07-c05.txt:140)。建议：将 C-05 摘要改为“1 条”；§3 全根结果的 2 条保持不变。

P1_1: X-07 必需的独立评审收据尚不存在，§6 却声明已存在。证据：[receipt.md:140](/F:/codist/dispatch/DRW-0013/T07/receipt.md:140)、[图纸 X-07](/F:/codist/drawings/DRW-0013.md:1746)；`dispatch/DRW-0013/T07/codex-review.md` 的 `Test-Path=False`。建议：由施工方补齐独立评审收据并核实引用；此前将该项标为未完成。

其余核对结果：

- 14 条命令逐条同构，C-02 fixture 根未改；日志均有 `$ py …`、`EXIT=0`，与 actual 一致。
- strict check、audit、scan、153 tests、全根 evaluate 均与记录一致；全量日志确有 `Ran 1797 tests in 232.455s`、`OK`、`EXIT=0`。
- 8 条 AC 的 verify 与 PRD rev17 一致，正例均为 0；每条至少一个反例，命令、退出码 2 和错误码均匹配日志。
- 90 REQ、86 候选、90 verdict、3 能力、2 diff 及指定时间均相符；全根 machine 8/8、通过率 1.0、pending/warnings 空均成立。
- drawing hash、PRD/ARCH pin、M4 边界均符合；未发现把人工语义结论写成机器通过。

P2：无。