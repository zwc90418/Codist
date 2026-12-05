# 评审记录：里程碑 plan rev4

> 规则：REQ-72 / AC-91。机器校验在前，评审看得到结果；授权来自会话，不做机器校验。
> 授权形态：里程碑可一次性委派督导签收（PRD 每版仍要 operator 当版确认）。

## 1. 机器校验（2026-11-01，confirm 前）

| 检查 | 结果 |
|---|---|
| `{python} -m codist.milestones check docs/MILESTONES.draft.md` | exit 0 |
| `{python} -m codist.milestones confirm docs/MILESTONES.draft.md` | `milestones.confirmed` seq 69：6 个里程碑，75 条需求 |
| `{python} -m codist.plan --check` | exit 0（PROGRESS 与派生结果一致） |
| `{python} -m codist.ledger verify --full` | exit 0 |

## 2. 评审意见（督导自评，逐条）

1. **切分粒度**：仍是六个里程碑、串行依赖不变；本次只把 rev14 的三条需求放进 M2（18 → 21 条）。
   没有把 REQ-74（重开）挪到 M3：重开是“收口之后”的事，和收口器同一批交付才验得动。
2. **覆盖**：75 条需求全部有归属（M1 32 / M2 21 / M3 5 / M4 9 / M5 3 / M6 5）。
   没有需求同时出现在两个里程碑（`milestones check` 的映射唯一性已判）。
3. **目标态**：M2 的 `to_state` 补了“收口即移交、已收口的图可授权重开”两件事，与原目标同属“图能改、能收口”这一面，
   不是新开一面。
4. **依赖方向**：M2 的 `after` 仍是 M1；REQ-73 依赖收口器（REQ-56）先落地，图纸侧用 DRW-0003 内部的任务顺序表达，
   不改成里程碑级依赖。

## 3. 授权（会话原文）

> "确认需求正文，按你说的顺序：rev14 注册 → plan rev4（M2=21 条）→ DRW-0002 rev17 …"

时间：2026-11-01 23:45（Asia/Shanghai）。签发：督导（按已获委派的里程碑签收权）。
