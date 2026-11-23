**T02 已停手，提交 `propose(repair)`。** 派工前置通过：`py -m codist.next --json` 退出 0，目标为 `DRW-0024/T02`；T01 已受理。

阻塞在 `drawings/DRW-0024.md:764`：rev1 的 T02/D-01 `consumes` 把域模块 `review_lenses` 声明为服务符号 `code_bundle#CodeBundle` 的消费者。直接依赖会越层；只传纯数据却保留声明，会让机器图与实现不符。

请督导移除 D-01 的这条消费边，把清单消费声明归到实际读取清单的 `review run` 调用层，登记修订后重新派工。仅写了 `dispatch/DRW-0024/T02/report.md:1`；未改代码、图纸、账本或 Git，未运行红测、验收或自评审。

STATUS: propose