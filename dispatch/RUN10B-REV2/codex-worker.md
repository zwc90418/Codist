阶段：`DRW-0001` rev2 已注册；写入、结构读取与验链已分开，负例和 T08 消费关系已修正。  
门禁：`list` 退出码 `2 → 0`；`full` 首次退出 `0`。注册表最新为 rev2，账本新增 `drawing.validated` seq 6。  
完整性：8 个任务、36 个交付物、13 个 AC、26 个原始 case 全部保留，case 命令与 `expect_exit` 逐条一致；仅新增 `C-08-20`，步数从 57 增至 58。  
`drawing_hash`: `c118e67759fe7f074c967d742e8ea7880cb2b3994c10fd613d8374ad0e552675`  
交付：`F:\codist\dispatch\RUN10B-REV2\worker-report.md:1`、`F:\codist\dispatch\RUN10B-REV2\receipt.md:1`；门禁日志和候选图纸副本已校验。  
下一步：已停止，等待 astra 复审。未运行实现测试，注册通过不代表开工许可。