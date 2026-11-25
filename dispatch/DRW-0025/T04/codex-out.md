**T04 已阻塞，提议 `repair`。** 已按停手规则写入 `dispatch/DRW-0025/T04/blocked.md:1`。

图纸 rev1 的 `W-05` 和 T04 第 3 步要求依赖倒置时报 `E_DEPENDS_CYCLE`，派工单硬规矩 6 则要求使用队列专用错误码。建议督导统一契约后重新派工：倒置或成环报 `E_SUPERVISOR_QUEUE_CYCLE`，未注册报 `E_SUPERVISOR_QUEUE_INVALID`，不新增错误码。

已确认 `codist.next` 的目标是 `DRW-0025/T04`。未修改代码、测试、Git 或账本；未运行红绿测试或评审，也未生成 `report.md`。