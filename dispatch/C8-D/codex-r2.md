**P1-1 已关闭，未发现新的 P0/P1。** 实跑 `scan_imports` 看到了 `drawing_audit` 的六条检查器依赖，包括首轮指出的全部四个 service 模块。`drawing_inputs` 无动态加载、无 service 依赖，仍装载里程碑直接边、引用图和已注册入口。空白名单下 `arch check` 为 0 error、6 warning，确认当前 `Import`/`ImportFrom` 扫描范围内没有越层边。[检查器绑定](F:/codist/src/codist/drawing_audit.py:74) · [输入装载](F:/codist/src/codist/drawing_inputs.py:19)

- **P2-3 判定已修，诊断仍有一处未分开。** 旁支并行时，可证的传递前置通过。直接目标和链尾仍须分别满足同里程碑或前置关系。计划不可读、未知前置、环（含自环）均报 `E_ENTRY_REF_NO_DEPENDENCY`；不可读有独立文案，未知前置与环共用同一句。建议保留错误码，拆分后两种文案。[判定与文案](F:/codist/src/codist/drawing_selfproof.py:1295)
- **P2-1 已按存量债登记。** ARCH 点名五个仍直接读盘的 service 模块，逐个可找到读取调用，责任人为 `supervisor`，到期为 M4 收口前。§3 准确限定了静态门范围，但“例如检查器绑定”已是旧例。[债务与扫描边界](F:/codist/arch/ARCH-0001.rev21.md:406)
- **P2-2/P2-4 已关闭。** 白名单实数为 `49 → 42 → 0`，三段去向为补层图 32、改归层 10、搬代码 7。增长判据已写明超过登记基线且无覆盖审批才拒。[rev21 注记](F:/codist/arch/ARCH-0001.rev21.md:18)
- **P3-1 已关闭。** §2.1 区分 rev18 的 67 行快照与 rev21 的 103 个 `existing` 模块。`confirmation` 已列全四个新增模块，但同句仍留有“clock 与两个 IO 入口模块”的旧措辞。[范围](F:/codist/arch/ARCH-0001.rev21.md:242) · [确认理由](F:/codist/arch/ARCH-0001.rev21.md:2598)

REVIEW: pass