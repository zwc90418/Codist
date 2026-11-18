A2-1r5 已完成，`STATUS: done`。`_deliverable_path` 改用 `command.split()`，与正式执行器一致，模块名校验不变。带引号或反斜杠的模块参数只记入 `deliverable_gaps`，不为对应 AC 生成路径。

- 8 项定向测试通过；C-01 / C-02 / W-01 / W-02 退出码为 `0 / 0 / 2 / 0`。list 退出 `2`，唯一 finding 为 `E_PLACEHOLDER_MISSING`。
- 已重跑全部指定证据并更新 [报告](F:/codist/dispatch/A2-DRW-0009/report.md:1)、[收据](F:/codist/dispatch/A2-DRW-0009/receipt.md:16) 和 [rev3 干跑记录](F:/codist/dispatch/DRW-0009/dry-run.md:29)。rev1/rev2 的 867 字节原样保留。
- 图纸未改：`drawing_hash` 前缀仍为 `4324391c`，Markdown 为 `9468` 字节，完整哈希已记入报告。既有签字块未动；未重签、未注册仓库图纸、未操作 Git、未跑全量、未发起评审。