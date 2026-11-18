**C4-r5：`STATUS: done`。** 六项修复已完成，逐条判据、代码位置和实跑证据见 [收据](F:/codist/dispatch/C4/receipt.md:1) 与 [交接报告](F:/codist/dispatch/C4/report-r5.md:1)。

- 24 个定向模块、228 项测试全部通过。原 49 个 ARCH 双入口负例仍通过；新增三个推进负例在里程碑 `confirm` 和图纸 `check` 均返回指定拒绝码，未写事件或产物。真实 rev20 `standard` 和合法 `minimal` 均放行。
- 时钟闭包覆盖 70 个模块，包含 `drawing_task` 两处限期例外。`ownership.py` 基线为 1207 行，无增长审批；5 条增长告警均对应实际增长。
- `arch check` 退出 `0`；`--placeholder` 退出 `2`，唯一阻塞是 `E_PLACEHOLDER_MISSING`。新 `arch_hash`：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`。

真实仓库未签字、未注册、未重建，未启动外部评审或全量套件。下一步由督导按新哈希独立复核。