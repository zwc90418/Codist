# DRW-0001 rev26 范围纠偏记录（REQ-06 移出本图）

> 结论：rev26 把 **REQ-06** 从 `scope.req_refs` 与 T01 的 `traces.req_refs` 移出。
> 这是把本图 scope 对齐到已确认的里程碑划分，**不缩 M1 的 scope**：M1 的 32 条 REQ 一条未减，
> REQ-06 在 `docs/plan.milestones.json` 里本来就属 M3。

## 1. 事实

| 项 | 事实 | 证据 |
|---|---|---|
| 归属 | `REQ-06 → M3` | `docs/plan.milestones.json` 的 `requirement_milestone`；`docs/MILESTONES.draft.md` 的 M3 `req_refs` 含 REQ-06 |
| 本图交付 | 无任何交付物兑现任务状态机 | rev25 的 46 个交付物逐条核对：T01 账本读取/切段、T02 恢复、T04 派生视图、T05 越界、T06 CLI 出口、T07 DSH、T03 e2e |
| 历史欠账 | 这一处早已被记录为缺口 F | `docs/M2-EXECUTABILITY-DESIGN.md`：“DRW-0001 的 scope 含 REQ-06（plan 属 M3）仍 pass” |
| M1 的 32 条 | 未变 | `closure check --milestone M1` 的 `counts.reqs = 32`（收口后复核） |

## 2. 处置

| 项 | 处置 |
|---|---|
| `scope.req_refs` | 11 → 10，只去掉 `REQ-06`；其余 10 条（REQ-01/03/04/20/47/48/50/51/54/55）原样保留 |
| T01 `traces.req_refs` | 8 → 7，只去掉 `REQ-06`；T01 的交付物不再被要求回指一条它没有交付的需求 |
| 承接方 | M3 的施工闭环图（尚未出图）；本图不代行、不预支 |
| 授权 | `operator@2026-11-04T21:14+08:00:authorize-round13-m1-close#milestone-override`（本轮 rev26 的 operator 授权） |
| 批准人 | supervisor（代签，capability_ref 同上） |
| at | 2026-11-04（本轮） |

## 3. 为什么不是“删需求”

- REQ-06 仍在 PRD 里、仍属 M3，`docs/plan.milestones.json` 未动。
- 本图只是不再**认领**一条它从未交付的需求；M1 收口的 L0 覆盖不涉及 REQ-06。
- 若 M3 出图时漏掉 REQ-06，`closure check --milestone M3` 会以 `L0` 缺口拒绝，不靠本记录兜底。
