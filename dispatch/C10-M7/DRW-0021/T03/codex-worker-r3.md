r3 已修复两条 P1。既有激活缺同图同版本的注册时，激活读取、同键重放和代码派工均拒绝。无三轴的新派工返回 `E_DISPATCH_NO_STAGE`，runner 调用 0 次。已有同 ID 的 legacy 两事件记录仍可只读重放。

`Activation`、c1–c5、`Stage` 和 W-14 均通过。W-14 直接验证 `require_active` 读取损坏账本时返回 `E_LEDGER_SCHEMA`，账本字节不变。

`Stage` 与 `test_dispatch_events` 合跑通过 25/46 项，r1 指定回归通过 275/299 项。未通过的用例仍用无三轴夹具发起新派工，涉及两个超出本轮改动范围的测试文件。明细见 [r3 收据](F:/codist/dispatch/DRW-0021/T03/receipt.md:59)。

STATUS: done