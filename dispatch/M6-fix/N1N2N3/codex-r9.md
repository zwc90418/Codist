**可收口。P0×0、P1×0、P2×0；另有一处非阻塞的日志引用未同步。** 本轮只读核查，未运行测试套件。

1. **r8 的 P1 已修复，P2 所列计数已校正。** [共享判据](/F:/codist/src/codist/drawing_selfproof.py:333)拒绝 `@` 目标、引号/反引号、选项和第二个 token；方括号不再预先剥离。执行器直接传 argv，反斜杠不会经 shell 去转义成选项。未发现上述范围内新的静态空证据绕过。普通目标、类/方法目标及嵌套方括号的 pytest 参数化节点仍被接受；带引号或含空白的目标属于明确不支持的形状。

2. **9 条红灯的收口仍成立，未发现为转绿放宽断言。** PROGRESS 对应 6 条，另三条分别是历史记录、派工目标、债务覆盖。历史记录仍作完整字典精确比较，债务覆盖作集合精确相等；派工测试保留 M6、dispatch、可派工任务和阻塞条件断言。

3. **最终计数与日志一致：** [定向日志](/F:/codist/.m6fix-targeted.log:240)为 **107 tests，OK**；[最终全量日志](/F:/codist/.m6fix-full-final3.log:101)为 **2560 tests，OK**；r7 的 **P2×2**、PROGRESS 的 **6 条失败**均已写准。小遗漏是 [report.md:114](/F:/codist/dispatch/M6-fix/N1N2N3/report.md:114)仍指向 `final2`，receipt 已指向 `final3`。两份日志计数相同，不影响结论，但 report 应同步最终日志名。

4. **运行时执行及真实模块覆盖仍须人工验收。** 配置、插件、加载逻辑、全跳过及实际覆盖关系的边界，已明确写入 [DRAWING-CODES.md:175](/F:/codist/docs/DRAWING-CODES.md:175)和 [report.md 残留项](/F:/codist/dispatch/M6-fix/N1N2N3/report.md:139)，不再要求增加静态判据。