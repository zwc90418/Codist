**C7 已修复。** 评审范围四面全空时，注册门只在报告提供了非空 `input.pins`，且每条 pin 的版本与内容哈希都和账本中该制品的最新注册记录一致时放行。门禁结论会注明 `pin-only`。非空范围继续逐项核对 coverage。

五格验收通过，定向测试共 **43 项通过**。临时根上的纯重钉注册返回 `0`，并新增一条 `arch.registered`。旧 pin、空 pins 和缺失的 REQ 覆盖均返回 `2`。现有图纸评审夹具在改动前后均通过。退出码和变更清单见 [C7 收据](F:/codist/dispatch/C7/report.md:3)。

实际工作区的 `E_ARCH_PRD_NOT_LATEST` 仍待 ARCH rev21 重钉处理。