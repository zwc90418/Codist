**r7 的盘符路径 P1 已修复。** 在 `DRW-xxxx/Txx` 和 `DRW-xxxx` 两种正常输入中，未发现可绕过激活门的 P1。

- `C:DRW-0022/T03`、`C:\DRW-0022/T03`、`file:DRW-0022/T03` 均在 legacy 分流前返回 `E_FIELD_OUT_OF_RANGE`。对应测试断言 runner 调用 0 次、账本无新增事件。[入口校验](F:/codist/src/codist/dispatch.py:620) · [拒派用例](F:/codist/tests/test_dispatch_events.py:119)
- `DRW-0022/T03` 或 `DRW-0022` 绑定已激活的 `DRW-0021@1`，均返回 `E_DRAWING_NOT_ACTIVE`，仅追加 `dispatch.requested`，runner 调用 0 次。同一绑定下，`DRW-0021/T03` 放行，runner 调用 1 次。[激活门](F:/codist/src/codist/dispatch.py:669) · [跨图与同图用例](F:/codist/tests/test_worker_contract.py:1288)
- `T01`、`offline` 均保留无三轴 legacy 派工行为，各调用 runner 1 次。[兼容用例](F:/codist/tests/test_dispatch_events.py:151)

本次为只读静态复审。r9 收据所列三组测试分别通过 39、24、302 项，与现有运行日志一致。[r9 收据](F:/codist/dispatch/DRW-0021/T03/receipt.md:151)

REVIEW: pass