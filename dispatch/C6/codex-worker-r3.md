C6-r3 的 P1 已修复。包属性与子模块同名、包定义 `__getattr__` 或初始化器解析失败时，门禁不猜目标，直接报 `E_ARCH_LAYER_IMPORT_INPUT`。

- 四个 CLI 回归场景均退出 `2`：仅有包属性时报 `arch_schema → pkg`；仅有子模块时报 `arch_schema → pkg.store`；同名和动态导出均在 `pkg.store` 报输入错误。原 11 行证据保留，新增 4 行见 `dispatch/C6/run/03-negatives.out:12`。
- 指定 7 个测试模块共 55 项通过。真仓 `arch check` 退出 `0`，阻塞 `0`、陈旧例外告警 `0`。49 条基线逐条一致，ARCH 正文与允许清单未改。

收据：`dispatch/C6/report-r3.md:1`。