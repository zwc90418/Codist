六条 finding 已返工，针对性用例全绿。逐条修法、测试命令、退出码和行数对比见 `dispatch/DRW-0057/T01/report-r3.md:1`。

- **通过**：10 条仪式用例、22 条真实争锁与账本核心用例；图纸 `check --stage list` 返回 `pass`，ARCH check 退出 0。既有生产模块零增长。
- **未收口**：`tests.test_supervisor_budget` 有两条配置写入用例因 Windows 拒绝打开外置临时目录的祖先目录而失败。指定的 `tests.test_ledger_store`、`tests.test_next_model` 在仓库中不存在；实际存在的对应回归共 106 条通过，未计作指定套件通过。

未动 T02–T04、图纸或真实账本，未提交 Git。