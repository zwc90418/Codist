**DRW-0024/T01 已完成，AC-185/c1、c2 均通过。** 回执已写入 `dispatch/DRW-0024/T01/report.md:1`，末行为 `STATUS: done`。

- **c1**：两次构建的清单逐字节一致；`--artifact` 与 `--task` 定位到同一清单、文件集和 diff 哈希。
- **c2**：代码或任务 diff 任改一个字节，`review run` 与 `accept_code` 都通过同一函数判定 `E_REVIEW_RECORD_STALE`，旧清单和旧报告字节不变。
- C-01 按预期真红；C-02、C-03 和 110 个回归测试通过。架构检查 0 错误；第二轮自评审 P0/P1/P2 均为 0。

未写 Git 或真实账本，未改 T02–T05。