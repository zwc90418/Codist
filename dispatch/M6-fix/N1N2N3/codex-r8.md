**暂不可收口：P0＝0，P1＝1，P2＝1。** 本轮只读核查，未运行测试套件。

1. **P1：pytest 的 `@参数文件` 仍可绕过 minimal 形状。**  
   [drawing_selfproof.py:348](/F:/codist/src/codist/drawing_selfproof.py:348) 会接受：
   ```text
   {python} -m pytest @args.txt
   ```
   它恰好四个 token，无引号、不以 `-` 开头。但 pytest ≥8.2 支持从 `@文件` 读取参数；文件仅含 `--help` 时，会显示帮助并退出 0，不执行测试。普通入口与引用入口共用此漏洞。这是显式参数间接展开，可静态拒绝，不属于配置、插件或真实覆盖的已知边界。应拒绝 `@` 开头目标，并补两入口反例。

2. **P2：report/receipt 已重写，但证据及计数仍不一致。**  
   [receipt.md:64](/F:/codist/dispatch/M6-fix/N1N2N3/receipt.md:64) 声称 `.m6fix-targeted.log` 为 **105 tests**，实际[日志:232](/F:/codist/.m6fix-targeted.log:232) 是 **104 tests**，所列模块也不同于本轮提供的定向命令。另两份文件均把 r7 的 **P2×2** 写成 **P2×1**，把 PROGRESS 引起的 **6 条失败**写成 **5 条**。应按实际日志、原评审逐项校正。

其余结论：

- **r7 前两项已修**：引号目标被拒；不再剥方括号；附加 token 被拒；嵌套方括号参数化节点保留。支持范围内未发现新的正常目标误拒。当前执行器采用直接 argv，反斜杠不会像 shell 那样去转义成选项。
- **九条红灯的收口仍成立**：未发现为过关放宽断言；历史记录仍整字典精确比较，债务覆盖仍集合精确相等，派工测试保留 M6、dispatch、可派工及阻塞断言。[全量日志:101](/F:/codist/.m6fix-full-final2.log:101) 确实记录 **2560 tests，OK**。
- 执行与真实模块覆盖边界已写入 [DRAWING-CODES.md:175](/F:/codist/docs/DRAWING-CODES.md:175) 和 [report.md:137](/F:/codist/dispatch/M6-fix/N1N2N3/report.md:137)。但当前还剩上述可修复问题，不能仅按已知边界宣布「可收口」。