DRW-0021/T02 已实现提交门、签署与注册状态转换，以及独立的代码验收流程。P2 放行同时核对债表和督导接收事件。`worker_config` 与 doctor 的架构接缝也已修复。

18 项验收、3 项接缝和 239 项指定回归全部通过。两组 red 均以真实 `AssertionError` 退出 1。命令、日志、哈希和 P2 落账证据见[施工收据](F:/codist/dispatch/DRW-0021/T02/receipt.md:1)。

独立只读评审因沙箱拒绝 Codex app-server 初始化而未生成结论，退出码和错误已记录。

STATUS: done