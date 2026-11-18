# DRW-0007 `@5 → @7` 迁移收据（阻塞）

seq 282 已授权图纸 rev4。本轮仅交付审计和取证；未产生 rev4，也未改变验收语义。

| 迁移项 | 状态 | 可复核证据 |
|---|---|---|
| 顶层 PRD/ARCH pin、任务 `traces.prd` | 未改，旧 PRD rev17，无 ARCH pin | `run/04-audit-probe.out` 中 rev3 哈希；`../../drawings/DRW-0007.md` 原块。 |
| 步骤 `do` / `intent` / `expect` | 未改，无 rev4 dry-run | `run/01-check-list.out` 是旧图 list；`../DRW-0007/dry-run.md` 未追加。 |
| Wiring 拒绝码与行为负例 | 未改，未运行迁移后的反例 | `run/04-audit-probe.out` 是 AC 只读探针，不是 wiring 回执。 |
| EP-01 入口覆盖 | 未改；旧 T07/C-02 `--help` 不算走查 | `run/01-check-list.out` 的 RUN-DEBT；现有 claims CLI e2e 实跑见 `run/02-target-tests.out`，不计为 rev4 接线。 |
| 交付物 `req_refs` / 生产索引 / `declarations.created` | 未改，未验证 `@7` 规则 | `run/04-audit-probe.out` 记录未改图纸的 SHA-256。 |
| AC-95 / AC-96 分句走查 | 已逐条对账；未把生产缺口写成图纸绿证据 | `audit.md`、`blocked.md`、`run/02-target-tests.out`、`run/04-audit-probe.out`。 |

没有「改了但没用机器判据证明」的迁移项，因为图纸、历史干跑、生产代码和测试均未修改。注册接线缺失用源码追踪确认，未声称实跑注册；没有新增回归测试，所以未生成 `run/03-audit-red.out`。
