# DRW-0008 rev5 第二轮收据（阻塞）

| 迁移项 | 状态 | 可复核证据 |
|---|---|---|
| PRD / ARCH 及任务 pin | 未改 | `report.md` 记录 rev4 基线摘要；`run/06-arch-rev20.out` 是拟钉 ARCH 的单独检查，不是图纸 pin 校验。 |
| 各步 `do` / `intent` / `expect` | 未改 | `run/01-check-list.out` 仅是 `@5` 基线；AC-104.4 的 `expect` 缺真实源码门，见 `run/05-layer-gate.out`。 |
| wiring 拒绝码和行为负例 | 未迁移、未跑 11 条 | `run/05-layer-gate.out` 是缺口探针，不是 rev5 wiring 证据。 |
| EP-01 可达覆盖 | 未改 | `run/06-arch-rev20.out` 只证明入口命令单独执行，未证明 rev5 可达覆盖。 |
| 交付物回指与 `created` | 未改 | 未新增验收测试或修改交付声明；隔离探针不计作图纸交付物。 |
| AC 分句映射 | 门与测试已对账，不是 rev5 验收 | `run/03-audit-matrix.out` 逐分句记录；AC-104.4 的放行反例与修复申请见 `blocked.md`。 |

**仍挂账：AC-104.3。** 当前由限期允许清单例外与 `G-3`（`supervisor` / `M3`）记账，不是机器通过；V5 原 M2 已逾期。AC-104.4 另有 `G-ARCH-LAYER-SCAN`，本轮未获延期豁免，故阻塞。

未生成 rev5 dry-run 或 wiring 汇总。探针外层退出 0 表示复现成功，不代表坏输入被拒；各真实门退出码见子命令。
