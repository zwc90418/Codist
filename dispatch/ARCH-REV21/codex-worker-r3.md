ARCH rev21 已重钉 PRD rev34，写入督导代签，并保留 `G-ARCH-LAYER-SCAN` 条目以记录 C6 已接线的源码越层门及其静态扫描边界。[ARCH-0001.md](F:/codist/arch/ARCH-0001.md:735)

`E_ARCH_PRD_NOT_LATEST` 已消除。`arch check` 实测退出 **2**，共 **107 条阻塞**：46 条规模棘轮超期、12 条时钟例外超期、49 条越层例外超期。这些例外的期限均为 rev20。退出 0 需要另行授权处理这些存量。

6 条告警与 rev20 逐条一致。七个指定对象和机器块外正文均通过逐字节核对。完整 diff、验证方法和 `STATUS: blocked` 已写入[验收收据](F:/codist/dispatch/ARCH-REV21/report.md:3)。