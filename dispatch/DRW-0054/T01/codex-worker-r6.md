**r6 的 A–E 已实现并通过离线回归，尚未验收。** 详见 `dispatch/DRW-0054/T01/report-r6.md:1`。

- 完成归属和派工生命周期由 `judge` 判定；`wake` 据此处理信号、消费和结算。排空期间，既有派工仍可收口，不重复计费。
- 两条预算接线分别删掉后，对应测试均变红。`test_m10_dispatch_wiring` 30 项、`test_supervisor_judge` 5 项全绿；`test_supervisor_wake` 仅剩两条已知失败。
- 行数复核：`wake` 396（净增 3）、`judge` 705、接线测试 881。ARCH 仍只有两条已知增长错误；未改额度、图纸、账本或 `_stray`。
- 独立只读评审两次均因 `os error 5` 未能启动，没有有效评审输出。需在评审客户端可启动的环境复评。