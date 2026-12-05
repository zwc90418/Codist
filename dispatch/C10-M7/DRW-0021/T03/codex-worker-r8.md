r8 已修复点路径前缀绕过派工校验的问题。`./DRW-0022/T03` 和 `.\DRW-0022/T03` 无三轴时返回 `E_DISPATCH_NO_STAGE`。绝对路径和路径穿越返回 `E_FIELD_OUT_OF_RANGE`。这些拒绝用例均未调用 runner，账本无新增事件。

`./DRW-0021/T03` 绑定已注册且激活的 `DRW-0021@1` 时放行。图号不匹配返回 `E_DRAWING_NOT_ACTIVE`。已完成的历史派工仍可精确匹配并只读重放。

`test_dispatch_events` 39 项、`Stage` + `Activation` 24 项、r1 指定回归 302 项全部通过。r8 已追加到收据，r1–r7 内容已保留，日志位于任务的 `run/`。 [receipt.md](F:/codist/dispatch/DRW-0021/T03/receipt.md:137)

STATUS: done