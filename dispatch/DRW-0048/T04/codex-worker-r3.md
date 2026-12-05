DRW-0048/T04 rev5 run3 已处理 7 个 P1、2 个 P2，并修复 `fake` 通道回归。逐条处置和原始证据已写入 `dispatch/DRW-0048/T04/draft.md:1`，状态为 `draft`；未写 `report.md`，待督导另派 Astra 复审。

- 预检专项 15/15、既有 worker 回归 27/27、适配器回归 11/11；C-02、C-03 单跑及 rev5 图纸检查均通过。
- 实仓预检退出 2：`wake-packet` 已绿，**仅 `write-set-margin` 仍红**，涉及 `doctor.py`、`worker.py` 和 `channel_adapter.py`。未改基线或绕过门禁。