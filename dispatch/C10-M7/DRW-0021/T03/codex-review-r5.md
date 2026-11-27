**r4 的大小写 P1 已修复，但跨图绑定仍有一处 P1，阻塞验收。**

- **P1**　代码派工只按 `/` 提取目标图号，而且只在图号正则匹配成功时才核对 `drawing_id`。使用 Windows 反斜杠，或在图号与 `/` 之间留空格时，`DRW-` 前缀仍被识别，跨图比较却被跳过。此时只要声明的 `DRW-0021` 已激活，指向另一张图的请求就能进入 runner。应让已识别为 `DRW-` 的代码目标在图号解析失败时直接拒绝。[激活门](F:/codist/src/codist/dispatch.py:649)
- 指定用例符合预期。`drw-0022/T03`、`DrW-0022/T03` 无图号、无三轴时返回 `E_DISPATCH_NO_STAGE`，runner 调用 0 次，账本新增 0 条。小写目标绑定已激活的 `DRW-0021` 时返回 `E_DRAWING_NOT_ACTIVE`，只追加 `dispatch.requested`。整个目标的尾随空格和无斜杠的 `DRW-0022` 均不能绕过。`T01`、`offline` 仍可走 legacy。[分流与兼容测试](F:/codist/tests/test_dispatch_events.py:106) · [跨图断言](F:/codist/tests/test_worker_contract.py:1268)
- 本次为只读静态复审。r6 收据与现有日志一致，日志记录 301 项回归通过。跨图测试未覆盖上述两种图号边界。[r6 收据](F:/codist/dispatch/DRW-0021/T03/receipt.md:104) · [回归日志](F:/codist/dispatch/DRW-0021/T03/run/r6-regression.out:4)

REVIEW: block