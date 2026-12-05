r4 已完成。无三轴的新派工仅在带 `drawing_id` 或 `target` 以 `DRW-` 开头时返回 `E_DISPATCH_NO_STAGE`，runner 调用 0 次。普通 legacy 派工恢复，历史两事件仍可只读回放，账本字节不变。

三个通用评审门用例的夹具改用普通 `T01` 目标，保留原有断言。`test_dispatch_events` 36 项、`Stage` + `Activation` 21 项、r1 指定回归 299 项全部通过。

已追加 [r4 收据](F:/codist/dispatch/DRW-0021/T03/receipt.md:74)，验证日志在同目录的 `run/` 下。

STATUS: done