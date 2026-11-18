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

## DRW-0008 rev5 第三轮收据（2026-11-19）

| 判据 | 代码位置 | 证据与处置 |
|---|---|---|
| AC-101.5 确定性 | `tests/test_arch_cli_json.py:103`、`tests/test_arch_v4_gates.py:178` | `run/08-r3-targets.out:2`，closed。 |
| AC-102.1 / AC-102.3 现状证据、差距、退役期限与计划 | `src/codist/arch_evidence.py:36`、`src/codist/arch_contract.py:92`、`src/codist/arch_contract.py:98` | `run/08-r3-targets.out:11`，closed。 |
| AC-103.2–4 驱动、预算与墙钟 | `src/codist/arch_register.py:228`、`src/codist/arch_drivers.py:47`、`src/codist/arch_clock.py:77` | `run/08-r3-targets.out:11`、`run/08-r3-targets.out:19`、`run/08-r3-targets.out:27`，closed。 |
| AC-104.1 / AC-104.5 模块映射与组件反例 | `src/codist/arch_model.py:58`、`src/codist/arch_contract.py:65` | `run/08-r3-targets.out:36`、`run/08-r3-targets.out:11`，closed。 |
| AC-104.4 清单外越层 | `src/codist/arch_layers.py:367`、`arch/layers-allowlist.json:1` | `run/08-r3-targets.out:45`，closed。 |
| AC-104.3 检查器注入 | `src/codist/arch_register.py:225`、`src/codist/arch_evidence.py:85`、`arch/ARCH-0001.md:2430` | `run/08-r3-targets.out:188`，open。按既有 G-3（supervisor/M3）延期。 |
| @7 草稿与收口命令 | `drawings/DRW-0008.md:5`、`drawings/DRW-0008.md:497` | `run/09-r3-contract.out:1`。定向命令和实际拒绝已复跑。整模块 ARCH 注册回归因含 rebuild 与注册步骤交督导。 |
| 正式干跑、major hold 与评审占位 | `src/codist/drawing_relations.py:377`、`src/codist/drawing_arch_pin.py:528`、`src/codist/review_placeholder.py:431` | `run/10-r3-check-list.out:1`，list 退出 2。门槛均留待督导在授权范围处理。 |
