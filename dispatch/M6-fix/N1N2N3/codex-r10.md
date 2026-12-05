**代码最终形状通过；P0=0、P1=0、P2=1。修正证据对应关系后可收口。**

1. **covers 出口符合 steer-4。** [实现](/F:/codist/src/codist/drawing_selfproof.py:332)仅检查 target 字符形状、`cmd.strip()` 与规范 unittest 命令相等、covers 命中模块边界。该分支无命令解析；引号、方括号、`::`、`@文件`、选项、第二目标及 pytest 均无法通过。

2. **放宽关系成立。** N1 保留原码表并扩大允许集合；N2 保留既有同签名路径，只新增这一种 covers 形状。普通入口、引用入口共用判据，多跳引用比较最终 invoke。旧路径中的解析仍在，不属于 covers 分支残留。

3. **9 条红灯收口仍成立。** 未发现为转绿放宽断言；债务新增项与注册记录匹配。[最终全量日志](/F:/codist/.m6fix-full-final4.log:101)确为 **2560 tests，OK**。

4. **P2：定向证据仍串用旧日志。** [report](/F:/codist/dispatch/M6-fix/N1N2N3/report.md:102)与 [receipt](/F:/codist/dispatch/M6-fix/N1N2N3/receipt.md:61)写 **105 tests**，引用的[日志](/F:/codist/.m6fix-targeted.log:240)却是 **107 tests**，且包含已删除的 pytest 正例，属于旧实现。两份记录中的命令也与本轮提供的定向命令不同。应同步实际命令、对应日志和计数，不能只改数字。

运行时执行、全跳过及真实模块覆盖的已知边界，已写入[文档](/F:/codist/docs/DRAWING-CODES.md:175)和 [report 残留项](/F:/codist/dispatch/M6-fix/N1N2N3/report.md:144)，无需再扩展静态判据。本轮只读，未运行测试套件。