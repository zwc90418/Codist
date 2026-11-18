C6-r8 已完成。四格 CLI 回归确认，命名空间包的 `__cached__` 和 `__builtins__` 都按子模块报 `E_ARCH_LAYER_IMPORT`，普通包仍报父包边。`OPAQUE` 与 `DELETED` 已拆分，r1–r7 用例结论一致。实现 399 行。

74 项定向测试通过。真仓 `arch check` 退出 0，阻塞 0、stale 0。49 条基线逐条核对一致，ARCH 与 rev20 快照逐字节相同。

已重生成 `01/02/04`，并确认 `03-negatives.out` 的前 78 行逐字节保留，只追加四格。详见 [report-r8.md](F:/codist/dispatch/C6/report-r8.md:1)。当前 `.git` 为只读，改动留在工作区。