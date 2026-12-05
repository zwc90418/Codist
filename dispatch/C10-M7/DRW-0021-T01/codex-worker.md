**T01 `blocked`。** 通道组与串行探针已接入派工和评审。前两组失败时使用第三组并记录实际组、配置摘要和提示词哈希。全失败时，`requested` 后只追加 `dispatch.deferred`，单轮预算为 0。

C-01 按预期退出 1，`Channels`、AC-170/c1–c4 和 238 项指定回归全部通过。

收口卡在 `worker_receipt` 的摘要校验。它要求探针前写入的 `requested.config_digest` 包含探针后才能确定的实际 `group_id`。用真实事件验证提交时返回 `E_RECEIPT_CONFIG_MISMATCH`。该合同超出本轮允许修改范围。独立只读评审也因本地权限错误未能启动。

实际组、摘要、全失败探针顺序和复现命令已收录在 [T01 收据](/F:/codist/dispatch/DRW-0021/T01/receipt.md:1)。