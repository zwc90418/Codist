# DRW-0008 rev5 收据（阻塞）

| 迁移项 | 状态 | 可复核证据 |
|---|---|---|
| PRD / ARCH 及任务 pin | 未改 | `run/04-audit-probe.out` 确认正文仍是 rev4；`drawing_schema._check_arch_pin_shape` 确认新字段应为 `architecture.arch{arch_id,revision,hash}`。 |
| 各步 do / intent / expect | 未改 | `run/01-check-list.out` 仅是 `@5` 基线，不是 `@7` 校验。 |
| wiring 拒绝码和行为负例 | 未迁移、未跑 11 条 | `run/04-audit-probe.out` 是 AC 缺口探针，不是 wiring 负例。 |
| EP-01 可达覆盖 | 未改 | `run/04-audit-probe.out` 只核对现有入口数量。 |
| 交付物回指与 created | 未改 | 未新增测试和交付文件声明。 |
| AC 逐条走查 | 已走查，验收未通过 | `audit.md`、`blocked.md`、`run/02-target-tests.out`、`run/04-audit-probe.out`。 |

没有任何 `@7` 迁移项被标为已完成。未生成 red/green 对照、rev5 dry-run 或 wiring 汇总；诊断日志的退出 0 只表示诊断脚本执行完成，各坏输入的实际 gate 退出码见各行。
