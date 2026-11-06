结论：P0=0 P1=2 P2=2 REVISE

## P0

- 无。

## P1

- [dispatch/DRW-0014/T08/receipt.md:113](/F:/codist/dispatch/DRW-0014/T08/receipt.md:113)：C-14 的 hash 差异解释不成立。新增 69 条测试属实，但所举 `E_REVISION_NOT_MONOTONIC` 已存在于 M4 收口日志 `dispatch/M4/A6/full-suite-post-register.txt:22`，不能证明是新增反例输出导致变化。建议对比两次 stdout/stderr 的归一化结果，给出实际差异；同步修正 `report.md:102`、`build_receipts.py:234`。现有证据不足以认定造假，但不足以关闭该差异。
- [dispatch/M4/A5/rerun_evidence.py:117](/F:/codist/dispatch/M4/A5/rerun_evidence.py:117)：42 个日志记录块均未输出逐条 `started_at`。各日志头统一使用整轮开始时间 `20:09:04`，例如 T08/C-14 实际开始时间在 summary 中是 `20:09:25`。未满足 §2.2.1 的日志字段要求；建议从现有 summary 补入每条真实时间，并修正格式化函数。

## P2

- [dispatch/M4/A5/report.md:99](/F:/codist/dispatch/M4/A5/report.md:99)：同表混用了两次全量复跑的数据：`a6d7f5e0…` 来自 C-14 首轮，日志记录 duration=166.53s、测试耗时165.830s；177.9s 来自最终复跑。建议分行注明运行批次。
- [dispatch/M4/A5/logs/gates.log:28](/F:/codist/dispatch/M4/A5/logs/gates.log:28)：债务 advisory 的中文已损坏，文件含116个替换字符 `�`。命令和退出码仍可读；建议统一 UTF-8 捕获输出，保留可读的理由。

## 逐项核对

| 检查项 | 结果 | 依据 |
|---|---|---|
| 42 条覆盖 | ✓ | 分布为5/4/4/3/4/5/2/15；无漏、多、重复；命令逐字对应，仅替换解释器占位符。 |
| exit 一致 | ✓ | closure expect、actual、summary 和收据均为0。 |
| hash 一致 | ✗ | 收据与 summary 42/42一致，比较标签正确；与 closure 41/42一致，C-14差异解释未获证实。 |
| 真跑证据 | ✗ | 命令、argv、原始hash、字节数、耗时、head/tail及状态一致，mutated均为false；缺逐条日志时间。实际20条unittest的原始组合hash均不同，未发现异常跨族复用。 |
| 抽跑验证 | ✓ | 使用日志所指Python 3.12.9直调：债务检查、账本完整验证、ARCH检查均exit 0；状态未变。rebuild采用内存dry-run，序列化字节与注册表完全一致。 |
| 全量测试记录 | ✓ | C-14日志明确记录 `Ran 2104 tests in 165.830s`、`OK`；未重跑全量。 |
| REVIEW-DEBT | ✓ | 15→16，旧15条未变；新增字段、日期正确；arch_hash四处一致，文件sha256正确写入reason。 |
| TODO 三处 | ✓ | 恰好5行替换；所列文件、符号、§8.20及提交均存在。221行保持原文，后续同步需要督导授权。 |
| G-2 未误标 | ✓ | 仍为 `[ ]`，延期至M5 / ARCH rev5，已接与未接范围明确。 |
| 图纸门禁日志 | ✓ | 13次list及本图full均记录exit 0；中文可读性问题见P2。 |
| 边界 | ✓ | main / `8b05603`；修改均在允许范围，受保护路径无diff；账本174条且完整验证通过。本评审未修改文件或提交Git。 |