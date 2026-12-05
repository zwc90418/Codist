DRW-0054 第四轮出图完成，仍是未注册的 rev1。已同步[图纸](`dispatch/DRW-0054/draft/DRAW-0054.md:19`)与 JSON 镜像，并在 `dispatch/DRW-0054/report.md:21` 追加更正；旧回执保留，首行仍为 `STATUS: done`。

- **P1**：清理前最多读 1 MiB + 1 字节，通过 `ExecResult` 交付原答案。超限报 `output_file_too_large`，不截断、不回退。W-05 要求答案只写 `{output_file}`、stdout 无答案、spool 已删后，真实评审消费者仍拿到原答案。T02 新增 `tests/test_channel_adapter.py` 写权，预检测试仍只读。
- **P3**：仍只有七条接线，扫描证据归 T02/C-06；旧门禁结果未沿用。
- **结构门**：`py` 两次退出 112；用 Python 3.12.9 复跑，文本和 JSON 均只报 `E_PLACEHOLDER_SHAPE`。未改 `reviews/`；占位待按新哈希更新，行为用例待施工验证。

新 `drawing_hash`：`7c2e2a19bb23460f5fb523ae225da51c90502e43c6c84564069c0f776abb01bc`（独立复算一致）。