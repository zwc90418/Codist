# M4 收口：operator 授权代签记录

> 性质：**授权与留痕**，不是产品需求。本文件记录 operator 2026-11-06 的口头授权，
> 供 ARCH / 里程碑 / 图纸的 `confirmation` 与账本事件引用；不写账本、不改 PRD。
> 写入人：督导（本会话）；时间：2026-11-06T00:3x+08:00。

## 1 授权原话（转述）

> “这轮结束后你继续往下推，目标是将 M4 收口，架构、里程碑、图纸等你代我签。推进方式还是你做督导，派施工会话 + codex review。”

## 2 授权范围

| 可代签对象 | 动作 | 引用串 |
|---|---|---|
| ARCH（`arch/ARCH-0001.md` 及其后续 revision） | `confirmation` 代签（`by: supervisor`）、`arch register` | `operator@2026-11-06T00:35+08:00:authorize-M4-close#delegate-sign` |
| 里程碑计划（`docs/MILESTONES.draft.md` → `plan.milestones.json`） | `milestones confirm`（`milestones.confirmed`） | 同上 |
| 图纸（`drawings/DRW-001x.md`） | 注册确认（`drawing.validated` / 所需 `operator.override`） | 同上 |
| M4 收口 | `closure confirm --milestone M4`（`milestone.closed`） | 同上 |

## 3 不在授权范围（仍要单独请示）

- **改 PRD**（rev20 及以后）：本轮 M4 不预期改 PRD；若施工证明必须改，先报 operator，不自行升版。
- M5 及以后的范围变更（评审机器化、17 码、p0–p3、accepted 等）。
- `git push`（收口提交后由 operator 决定是否推送；仓库当前领先 origin，未推送）。
- 删除/重写已注册的历史事件或已注册产物。

## 4 代签的登记纪律

1. 每次代签在 `dispatch/M4/dispatch.md` 记一行：对象、revision、hash、事件 seq、能力引用。
2. `confirmation.by` 只能是 `operator` / `supervisor`；代签必须有非空 `capability_ref` 与 `reason`（REQ-95）。
3. 签字不进 `arch_hash`；代签不改变已注册内容。
4. 代签后由督导本人复核该对象的机器门与收据，不把“签了”当“过了”。
