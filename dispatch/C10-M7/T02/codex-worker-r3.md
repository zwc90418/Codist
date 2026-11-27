已修复 DRW-0020/T02 r3 的两条问题。

- P1：可信督导提交 `requirements` + `drawing` 时，`dispatch.once` 复用 T01 写权判定并返回 `E_WORKER_KIND_MISMATCH`。runner 调用 0 次，账本无 `dispatch.started`。
- P2：入口取得有效 `dispatch_id` 后先判角色。同一两制品夹具经 operator CLI 返回 `E_CAPABILITY` 并写入 `capability.denied`，经可信督导 API 返回 `E_DISPATCH_MULTI_ARTIFACT`。
- 指定验证全部通过：`Stage` 与派工事件测试 46 条，AC-166 逐条 8 条，回归 144 条。

证据见 [T02 收据](F:/codist/dispatch/C10-M7/T02/receipt.md:74)。独立复审因沙箱拒绝初始化 app-server，未产出结论。

STATUS: done