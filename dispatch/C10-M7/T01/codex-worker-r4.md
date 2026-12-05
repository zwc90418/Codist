已关闭 DRW-0020/T01 r4 的 P1-2。`dispatch.request` 在追加事件前校验 `fields`，仅允许五个可选键。覆盖 `dispatch_id` 等字段会抛出 `DispatchError("invalid_input", ...)`。省略 `fields` 时，旧 payload 的字节、键序和指纹输入保持不变。见 [dispatch.py](F:/codist/src/codist/dispatch.py:205)。

两组指定测试分别通过 15 条和 129 条，退出码均为 0。新增回归覆盖十种非法键，确认每次拒绝后临时账本逐字节不变，且仍只有原始一条事件。命令与证据已写入 [T01 收据](F:/codist/dispatch/C10-M7/T01/receipt.md:113)。

STATUS: done