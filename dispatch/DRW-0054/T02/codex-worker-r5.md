T02 r5 已修复 r4 剩余 P2：适配器只接受活动表中登记的同一对象，核对创建时快照，并用快照里的固定前缀创建 spool。适配器仍为 **475 / 475 行**，所有禁写项未改动。

- 双字段篡改实测：`(False, 'rejected', 'E_FIELD_OUT_OF_RANGE', 0, 0)`，父目录为空。
- 仅换回当前字段互证，新增用例单独失败：`(True, 'succeeded', '', 1, 1)`。
- C-01 至 C-08、四个回归套件及 `drawing check` 均退出 0；`worker_contract` 跳过 1 例。

回执：`dispatch/DRW-0054/T02/report-r5.md:1`。待督导独立评审。