STATUS: done

AC-104.4 的真实源码门已接入 `@4` 的共享 `check_block`。候选未自报时，新增未登记越层导入仍会被拒。

- 真仓：`python -m codist.arch check arch/ARCH-0001.md` 退出 **0**，0 阻塞、0 条陈旧例外告警。
- 盘点：**49** 条越层边，基线 **49** 条，逐条清单与源码行号见 [收据](receipt.md#基线清单) 和 [原始盘点](run/01-inventory.out)。实测无 `arch_clock → drawing`。
- 隔离 CLI：合法 **0**；新增未登记 **2**；已逾期 **2**；有效例外 **0**；导入消失 **0**（仅 `W_ARCH_LAYER_IMPORT_STALE`）。
- 定向测试：**47** 项全部通过，退出 **0**。四个新码均已进入 `KNOWN_REJECT_CODES`：`E_ARCH_LAYER_IMPORT`、`E_ARCH_LAYER_IMPORT_OVERDUE`、`E_ARCH_LAYER_IMPORT_INPUT`、`W_ARCH_LAYER_IMPORT_STALE`。
- ARCH rev20 工作稿的 `gaps` 中，`G-ARCH-LAYER-SCAN` 写为「已接线，存量违反见 arch/layers-allowlist.json」；保留 `supervisor` / `M3` 负责存量收敛，已注册快照不变。

未注册、签字或重建 ARCH，未改 `DRW-0008`，未运行全量套件。
