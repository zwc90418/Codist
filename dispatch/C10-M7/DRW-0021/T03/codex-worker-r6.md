已修复 `target` 图号前缀的大小写旁路。`drw-0022/T03` 和 `DrW-0022/T03` 缺少图号绑定和三轴时返回 `E_DISPATCH_NO_STAGE`，runner 调用 0 次，账本无新增事件。小写目标绑定到 `DRW-0021` 时返回 `E_DRAWING_NOT_ACTIVE`。`T01` 和 `offline` 仍可无三轴派工。

`py` 未找到解释器，改用 Python 3.12.9。派工事件 38 项、`Stage` + `Activation` 21 项、r1 指定回归 301 项全部通过。

[r6 收据](F:/codist/dispatch/DRW-0021/T03/receipt.md:104) 已追加，保留 r1–r5，日志已写入同目录下的 `run/`。

STATUS: done