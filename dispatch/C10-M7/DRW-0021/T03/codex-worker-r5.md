已修复 `target` 前导空白旁路。三轴门现在与图号校验一样先做 `strip()`，`parse_spec` 保留原值以兼容既有账本重放。

新增断言确认，`" DRW-0022/T03"` 缺少图纸绑定和三轴时返回 `E_DISPATCH_NO_STAGE`，runner 调用 0 次，账本无新增事件。绑定 `DRW-0021` 的跨图目标仍返回 `E_DRAWING_NOT_ACTIVE`。

两组定向测试分别通过 37 和 21 项，r1 指定回归通过 300 项。`py` 未找到解释器，验证使用本机 Python 3.12.9。r5 已追加到 `dispatch/DRW-0021/T03/receipt.md:89`，r1–r4 均保留，日志已存入同目录下的 `run/`。

STATUS: done