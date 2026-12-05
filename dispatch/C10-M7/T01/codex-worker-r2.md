已解除 doctor 兼容阻塞。`skill_drift` 在缺少 `worker/` 或 PRD skill 时返回 `[]`，仍报告不可读、格式错误和三方类型不一致。仓库已补齐四类 worker 说明。

合同测试 12 条、旧回归 129 条、八条逐项 AC 全部通过。按 r1 合同，原红探针在隔离的未实现基线退出 `1`，在当前工作区退出 `0`。探针源码未改。

SHA-256、命令、退出码和输出索引见 [r2 收据](F:/codist/dispatch/C10-M7/T01/receipt.md:65)。

STATUS: done