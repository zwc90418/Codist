STATUS: blocked
PROPOSE: repair

阻塞：`DRW-0025` rev1 的 `W-05`（`drawings/DRW-0025.md:416`）要求跨图依赖倒置或未注册图入队报 `E_DEPENDS_CYCLE`，并把它写为负例的 `error_code`；`T04` 第 3 步 `expect`（`drawings/DRW-0025.md:1214`）再次要求倒置报该码。派工单硬规矩 6（`dispatch/DRW-0025/T04/prompt.md:18`）要求使用 `E_SUPERVISOR_QUEUE_INVALID` / `E_SUPERVISOR_QUEUE_CYCLE`。两份契约对同一个 CLI 负例的错误码要求不一致，不能自行选择或用测试掩盖差异。

请督导统一契约后重新派工：建议把 `W-05`、第 3 步 `expect` 和 T04 的 c2 断言一起对齐为「倒置/环报 `E_SUPERVISOR_QUEUE_CYCLE`，未注册报 `E_SUPERVISOR_QUEUE_INVALID`」，不登记新码；若保留 rev1，则请明确授权 `W-05` 使用已有的 `E_DEPENDS_CYCLE` 作为派工单的例外。

预检已确认 `codist.next` 的目标为 `DRW-0025/T04`，事件 429/432/435 为 `task.completed`，436 为 `task.activated`。按停手规则未改代码或测试、未写 Git 或仓库账本，未运行红绿证据或评审，未生成 `report.md`。
