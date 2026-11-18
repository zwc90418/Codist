**C3A：`STATUS: partial`。** 文案和码表两项完成；两处测试豁免已撤，严格断言保留。

- `E_CREATED_COVERAGE` 现在明确说明：既有路径必须由本图声明且实际存在，仅存在不算覆盖。58 条测试通过。
- 已登记既有拒绝码 `E_FLOW_DEAD_END` 和 `E_BLOCK_CODE_INVALID`；`note` 无专用 `E_*` 码。11 条码表测试通过。
- 合并复跑 89 条，2 条失败，均因 `DRW-0001 rev30` 的 T05、T07 依赖 T01 却未声明对应产物消费，触发 `W_ORDER_DECLARED_ONLY`。下一步由督导核对这两条依赖是否确有产物消费。

图纸 list 检查和评审记录检查均退出 0；独立 Codex 评审因权限未能启动。未改图纸、未写 Git、未跑全量套件。

[报告](F:/codist/dispatch/C3A/report.md:1) · [逐文件回执](F:/codist/dispatch/C3A/receipt.md:1) · [合并复跑证据](F:/codist/dispatch/C3A/run/90-all-targeted.out:116)