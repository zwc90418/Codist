# DRW-0048 rev1 开图前检测（2026-11-29T23:58 +08:00）

对象：`drawings/DRW-0048.md` rev1（`drawing.validated` seq 1308，`drawing_hash c9b98655…`），钉 PRD rev51 / ARCH rev52 / plan rev35，里程碑 M10A，任务 T01–T04。

## 检测结果（全部 exit 0）

| 项 | 命令 | 结果 |
|---|---|---|
| 账本 | `codist ledger verify --full` | 0，head 1308 |
| PRD | `codist prd check prd/PRD-0001.md` | 0 阻断（109 条冻结契约债 + 90 条计划用例 warning） |
| ARCH | `codist arch check arch/ARCH-0001.md` | 0（仅既有 `W_ARCH_BUDGET_UNCALIBRATED`） |
| 计划 | `codist milestones check --now …` + `codist plan --check` | 0 / 0 |
| 来源与条款 | `codist sources check` + `codist claims check --strict` | 0 / 0 |
| 影响面 | `codist.impact_cone check --pair PRD-0001.rev51__ARCH-0001.rev52` | 通过 |
| 图纸 | `codist drawing check --stage list drawings/DRW-0048.md --json` | `[]` |
| 图纸体检 | `codist drawing audit drawings/DRW-0048.md` | 0 |
| 评审债务 | `codist review_debt check` | 77 条、未清 47 条、0 finding |
| 首图放行记录 | `codist review check reviews/PRD-0001.rev51.review.json --type prd` | `records: ok`（pass-with-notes，202/228 全覆盖） |

## 收据时序

| 时刻 | 事实 |
|---|---|
| 23:53:55 | 干跑收据 `drawing_hash c9b98655…`（= 注册哈希） |
| 23:56:36 | 图纸 `confirmation`（supervisor，`operator@2026-11-29:fix-1-6#DRW48`） |
| 23:56:40 | `drawing.validated` seq 1308 |

顺序成立：干跑 → 签署 → 注册，均为真实墙钟，无倒填。

## 未清项（不阻断开工，已挂账）

- `AC-167/c7–c10` 四条旧测试目标：owner=督导，due=M10 收口；销债需分别证明历史 pending 回放、argue/propose 停止自审、默认自审两轮清零。
- `AC-167/c11` 持久化接缝：owner=督导，due=M10 收口。
- `DRW-0048` 图纸侧独立评审：随 T01–T04 施工轮按 code 评审落盘，`reviews/REVIEW-DEBT.json` 已登记覆盖条目。

## 开工第一步（尚未执行）

`codist.next` → `激活候选 DRW-0048/T01`（blocked_by：T01 尚未激活为 current_task）。开工需写 `drawing.activated` + `task.activated`（真实时刻）并 `supervisor queue add DRW-0048`，然后起 `scripts/supervisor_watch.py`。
