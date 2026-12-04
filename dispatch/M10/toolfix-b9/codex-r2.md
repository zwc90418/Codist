toolfix-b9 r2 已完成，C-1 至 C-10 全部通过。ARCH CLI 与督导代签共用一个锁内入口。图纸注册、升版和代签在锁内用同一时点判门并入账，幂等重放保留原事件时点。

两组指定回归共 307 个测试通过，7 条生产代码变异均触发预期失败，所有文件满足行数预算。补充测试中复现的既有 waiver、align 和 ARCH ratchet 失败已记入报告。

[施工报告](F:/codist/dispatch/M10/toolfix-b9/report-r2.md) · [验收证据](F:/codist/run/toolfix-b9-r2/sha256.txt)

新增测试文件已列入交付清单。真实账本零写入，Git 未暂存、未提交。