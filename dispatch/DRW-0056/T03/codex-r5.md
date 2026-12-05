已修复 DRW-0056/T03 r5 的放行漏洞。`applies` 现在直接取 `ledger_required`。账本策略要求收据时，若对象时点不可判定，执行摘要和作者绑定均为空，注册门返回 stale。[实现](F:/codist/src/codist/review_inputs.py:121)

- F1–F4 均返回 `E_REVIEW_RECORD_STALE /input/doc_receipt/exec`。四条生产代码变异均为 `expected_red=True`，三项指定回归通过。
- C-1 至 C-9 全部通过，三套测试分别通过 82、69、93 项。架构检查退出码为 0，仍有预算未校准警告。
- 禁写集 Git 状态为空，真实账本前后 SHA-256 一致。Git 仅用于只读核对，独立复审与任务受理待督导推进。

[修复回执](F:/codist/dispatch/DRW-0056/T03/report-r5.md) · [本地证据清单](F:/codist/run/t03-r5/SHA256SUMS)