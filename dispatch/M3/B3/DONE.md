P0=0 P1=0 P2=1

- 报告：`dispatch/M3/B3/report.md`
- codex round 1：`dispatch/M3/B3/codex.md`（P0=0 P1=3 P2=2）
- codex round 3 确认：`dispatch/M3/B3/codex.r3.md`（P0=0 P1=0 P2=2；P2-2 已补断言，最终 P2=1）
- T05 收据：`dispatch/DRW-0011/T05/receipt.md`
- codex 复审指向：`dispatch/DRW-0011/T05/codex-review.md`
- 全量测试：1697 tests，4 failures；全部是 `tests.test_code_capability_trace` 的
  REQ-63 能力基线（`docs/capability-baseline.json` 在 B3 边界外，督导补丁见报告 §5）。
