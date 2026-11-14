# DRW-9902：通道夹具里的被评审制品

这是一份**离线夹具**，只用来给 `codist.review run` 提供被评字节与
`artifact_sha256`。它不解析任何机器块，也不参与真正的图纸注册。

- 目的：AC-27 / AC-28 的 run 正例
- 网络：无
- 时钟：由 `review-clock.json` 或 `--at` 注入
