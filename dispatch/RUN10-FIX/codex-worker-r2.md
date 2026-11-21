RUN10-FIX r2 已完成，待督导复审。

- **P1**：教学门从唯一绑定的 `gates.log` 复算计数，复用已通过 SHA-256 校验的字节。夹具独立复核为 10 次调用、3 次非零。
- **P3**：已补根外符号链接反例；当前 Windows 无法创建符号链接，仅该子用例跳过。
- **验证**：Teaching 8 项、worker contract 178 项，均退出 0，各含同一个跳过子用例。

报告：`dispatch/RUN10-FIX/report-r2.md:1`；命令、输出与哈希：`dispatch/RUN10-FIX/receipt-r2.md:1`。未改正式材料、未写 Git、未跑实验或全量测试。