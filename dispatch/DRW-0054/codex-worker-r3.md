已原地修订 `dispatch/DRW-0054/draft/DRAW-0054.md:1` 和 `dispatch/DRW-0054/draft/DRW-0054.rev1.json:1`，仍是未注册的 rev1。三项 P1 与 P2 的逐条回执已写入 `dispatch/DRW-0054/report.md:1`，首行为 `STATUS: done`。

新 `drawing_hash`：`e325587ffdaf230d1faea67658044bd95fcd7ff4bf7b911d32be4a609ebcb81d`。独立复算一致；两份 pin 和八个原用例命令未变。

**结构门未通过。** `py` 启动器退出 112；用 Python 3.12.9 直跑后，文本和 JSON 两项均退出 2，仅剩两处阻塞：
- `W-08` 保留真实扫描拒绝码 `BLOCK_WORKER_DENYLIST`，但图纸负例闭集不收该码；未用预检码替换。
- 现有 rev1 占位仍指向旧哈希，留给你更新。

未跑评审、未改占位、未注册或 amend。新增行为用例仍待施工验证。