DRW-0021/T01 r3 已完成。默认 `once` 按优先级探针，前两组不可用时实际用第三组 `local`，并在 `dispatch.started` 记录 `group_id` 和 `config_digest`。用例核对了子进程收到的实际通道组。

有 `worker_type` 但两份通道配置均缺失时，以 `E_FIELD_MISSING` 拒绝，不写 `started`、不调用 runner。缺少 `worker_type` 的旧调用继续跳过探针。AC-170/c3 已统一为 W-01 指定的 `E_FIELD_OUT_OF_RANGE`。

`Channels` 9 项、AC-170/c1–c4 逐条、`Receipt` 12 项及指定回归 227 项均退出 0。命令与证据见 [T01 收据](F:/codist/dispatch/DRW-0021/T01/receipt.md:55)。

STATUS: done