已解决 DRW-0021/T01 r2 的摘要冲突。收据按 `started` 的实际组校验，并用组 ID、提示词哈希和 worker 文档哈希重算摘要。缺少实际组时，继续校验 `requested.config_digest`。

- 离线派工实测：配置集摘要与实际组摘要不同，合法收据仍通过；换组后即使重算摘要也会被拒。
- `Channels` 6 项、`Receipt` 12 项、AC-170/c1–c4 和 AC-173/c1–c5 逐条、指定回归 227 项均退出 0。
- 日志见 [T01 回执](F:/codist/dispatch/DRW-0021/T01/receipt.md:41) 和 [T04 回执](F:/codist/dispatch/C10-M7/T04/receipt.md:102)。r1 的独立只读评审仍待补齐。

STATUS: done