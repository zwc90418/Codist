**`propose(repair)`：T02 停在 AC-18/c1 的通道正文合同，AC-18 / AC-19 未交付。** 回执已写入 `dispatch/DRW-0024/T02/report.md:1`，末行为 `STATUS: propose`。

- 离线复现：原生 Codex 的 `stdout` 首个 JSON 是 `thread.started` 事件，不是三栏作答；把末条消息改成裸三栏 JSON 又会触发 `receipt_unverifiable`。现有 `ExecResult` 不暴露 `output_file`，裁定七也禁止修改适配器。
- C-01 真红：真实 `review run` 退出 0，但 `Adapter.execute` 调用次数是 0，预期 1。红测保留在 `tests/test_review_lenses.py:51`；既有回归 44 例通过，架构检查退出 0。
- **请督导裁定**：授权 Adapter 显式交付经校验的作答正文，或明确 T02 仅支持裸 JSON stdout 通道，并规定其它通道的拒绝行为。

未改生产代码、Git 或账本；未运行 C-02 至 C-07 或自评审。