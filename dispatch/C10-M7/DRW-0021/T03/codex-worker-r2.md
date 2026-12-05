DRW-0021/T03 r2 的 P1-1、P1-2 和 W-06 已修复。

- 代码派工的目标图号与 `drawing_id` 不一致时返回 `E_DRAWING_NOT_ACTIVE`，只写 `requested`，runner 调用 0 次。
- 新激活要求账本中已有同图号、同版本的 `drawing.validated`，并在同一把锁内检查和追加。
- `activate` 缺任一必填参数时向 stderr 输出 `E_FIELD_MISSING`，退出 2。

`Activation` 10 项、AC-175 c1–c5、W-14 和 298 项指定回归均通过。CLI smoke 使用含 `DRW-0021@2` 注册记录的账本副本，根账本的哈希核对一致。

r1 收据已保留，r2 的失败复现和验证日志已追加。Astra 独立复审因 Windows 拒绝初始化 app-server 未出结论。见 [r2 收据](/F:/codist/dispatch/DRW-0021/T03/receipt.md:43)。

STATUS: done