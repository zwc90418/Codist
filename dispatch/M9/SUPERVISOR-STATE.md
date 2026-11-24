# M9 督导现场状态（SUPERVISOR-STATE）

> 每个阶段收尾追加一行；上下文吃紧时先写这里再换会话。授权：`operator@2026-11-25:supervisor-handover#...`
> 放行凭据：`dispatch/M9/HANDOVER-GO.md`（2026-11-25T01:47，理解确认通过，7 条质疑全部采纳，HANDOVER.md 已改「勘误 v2」，提交 `e6f72d5`）。

## 阶段流水

| 时间(+08:00) | 阶段 | HEAD | 在途/在跑 | 结论与下一步 |
|---|---|---|---|---|
| 2026-11-25 01:40 | ACK 完成 | `f350629` | — | 基线实测：3655 tests / **7 红**（2 根因，全来自 `929e09b`）；claims strict 365 红；4 条占位债 |
| 2026-11-25 01:55 | GO 放行 | `e6f72d5` | D1 agy worker | D1 = claims 机械迁移；分析已证 **残差 0**（1476/1476 digest 相同），只需补齐 117 条骨架字段 |

## D1（进行中）

- 派工书：`dispatch/M9/CLAIMS-MIGRATION/prompt.md`；日志：`dispatch/M9/CLAIMS-MIGRATION/agy-out.md`
- 关键分析（`analysis.py` 输出）：1476 条判定 ↔ 1476 条条款，id 一一对应；117 条骨架（缺 kind/text/full_digest/section_digest）= 103（m8-worker-review-channels）+ 14（m8c-convergence）；`digest` 漂移 0、缺条目 0、text 不同 0。
- 数学核对：117 SHAPE + 117×2 STALE = 234 + 14 REQ_NO_CLAIM（stale 的 prd 条款不计入 claimed）= **365**，与 `claims check --strict` 实测一致。
- 因此**不建 `claims-baseline.json`**（无残留可冻），改为加形状回归测试把债务钉死。此结论要记 OPS-LOG §36。
- 验收线：`claims check --strict` exit 0 + 非 strict exit 0 + `tests.test_claims_migrate` 绿 + 幂等。

## 已确认的待办队列（按序，不并行）

1. **D2 R06 绿基线**：7 红 → 0。根因 A：rev38 用 `--by agent` 签且无 waiver ⇒ `tests/test_artifact_review.py:244/270` 红（方向：**补 waiver 不重签**，`dispatch/M8/waivers/operator-signature-rev38.md`）。根因 B：当前态期望钉 rev37/28 条债、且 rev38 后无 `milestones.confirmed`（最后一条 seq 327 = prd_rev 37，`plan_digest=b9601e8844c7` ≠ 当前）⇒ `test_c4`、`test_review_debt:56`、`test_review_debt_retro:1099`、`test_scaffold_gate:137`、`test_t12fix2_write_isolation:460`（M6 收口 gap `AC-154/c4` 就是 `test_c4`，同一根因）。
2. **D3 PRD rev39**：13 锚点 → 10 条需求锚 → `REQ-172…REQ-180`（9 条）+ 原地细化 `REQ-08/11/169` + `#01` 的 5 条 out_of_scope；签名 `--by operator --authorized-by "operator@2026-11-25:supervisor-handover#PRD39"`。
3. `impact@1` → ARCH rev33（含 `supervisor.handover` 事件、`E_SUPERVISOR_ALREADY_RUNNING`、能力基线重冻、ratchet）→ M9 里程碑细化 → 出图（干跑→list→review→full）→ 派工 → 收口。

## 未决 / 需拍板

- 暂无命中四禁区的项。`rev38` 的 `by=agent` 走 waiver 补记（GO 已给方向性指令）。
- 观察：01:17 有人在 `dispatch/M9/` 落过 `fullsuite-m9base.log`（非本会话产物，01:20 后无写入），已按"不动别人文件"处理。
