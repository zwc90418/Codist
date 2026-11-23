**`propose(repair)`：T02 已停手，AC-18 / AC-19 未签收。** 证据已写入 `dispatch/DRW-0024/T02/report.md:1`。

- **只读组无法配置。** `src/codist/agents_config.py:33` 拒绝裁定十二允许的两种声明；实测声明后 `review run` 退出 2、Adapter 调用 0 次，反而不声明会调用 1 次。请授权修复解析器并明确 legacy 迁移口径。
- **作答收据与现有契约冲突。** `src/codist/review_schema.py:602` 拒绝 `input.materials` 里的结构化收据；改成纯哈希仍会被 `src/codist/code_bundle.py:166` 拒绝。建议批准独立的 `input.lens_answer`，由 `review check` 复验，不改变束哈希口径。

已有 6 条用例、44 条回归和架构检查均通过，但分别篡改两个 delta 哈希后，`review check` 仍退出 0。未发起下一轮自评审；本轮只更新回执，未改源码、夹具、账本或 Git。

STATUS: propose