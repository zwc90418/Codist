# arch check 收据说明（M9-CHANNEL-ROBUST）

- 本轮收口时的架构检查（2026-11-27 09:00）：`findings: []`，见 `arch-check2.json`。
- 2026-11-27 09:14:16，**另一个并行施工会话**（`run/workers/6ca3f2dc227342cc871aac78c7105caf`，`DRW-0028/T01`，phase=execution）
  把 `src/codist/ledger_view.py` 改到 **404 行**（该文件不在本轮 write 列表里）。
- 因此 09:17 重新跑 `codist.arch check arch/ARCH-0001.md --json` 会报
  `E_ARCH_RATCHET_NEW /ratchet/src/codist/ledger_view.py: 超过 400 行且不在基线`，
  原文存 `arch-check-concurrent-red.{out,json}`。
- 这条红与本轮四个改动文件无关：核验 `channel_adapter.py` / `channel_probe.py` / `review_channel.py` /
  `supervisor_watch.py` 均未触发 arch finding；`ledger_view.py` 归 `DRW-0028/T01` 会话处理。
- 处理方式：待该会话收口（压缩行数或登记 ratchet）后再重跑 arch check；本轮不越权改它的文件。
