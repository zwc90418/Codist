# M9 督导现场状态（SUPERVISOR-STATE）

> 每个阶段收尾追加一行；上下文吃紧时先写这里再换会话。授权：`operator@2026-11-25:supervisor-handover#<决定号>`
> 放行凭据：`dispatch/M9/HANDOVER-GO.md`（01:47）。勘误 v2 在 `dispatch/M9/HANDOVER.md` 开头。

## 阶段流水

| 时间(+08:00) | 阶段 | HEAD | 结论与下一步 |
|---|---|---|---|
| 01:40 | ACK | `f350629` | 实测基线：3655 tests / **7 红**（2 根因）、claims strict 365 红、4 条占位债 |
| 01:47 | GO | `99c7b23` | 放行；7 条质疑全部采纳 |
| 02:20 | **D1 claims 迁移** | `ce2c919` | strict **365→0**；117 条骨架按 `digest` 相等机械补齐（+468 字段行、0 判定改动）；不建基线（残差 0） |
| 02:20 | **D2/R06 绿基线** | `ce2c919` | 7 红→0：rev38 waiver + `milestones.confirmed` seq 416（arch pin 29→32）；**全量 3660 tests OK** |
| 02:45 | **D3 PRD rev39** | 未提交 | 讨论稿移回 `reqdiscuss/codist/`、13 锚点判完（10 prd→REQ-172…181 / 3 out_of_scope）、113 条款判完；PRD rev39 写入并 `--by operator` 签（`prd_hash=35fdee14…`）；baseline 重冻 rev39；占位 + 债务表 31 条；`prd register` 已落账 |

## 当前在途（本轮）

- **ARCH rev33**：`dispatch/M9/ARCH33/prompt.md` 已写，待派 agy。内容：钉 PRD rev39、新增 `supervisor` 组件 + 12 个 planned 模块、
  `target_state` M9 行细化、`## rev33 变更说明`、`supervisor.handover` 进 `ledger_core.EVENT_TYPES`+`ledger_shapes`+一条测试。
- 派工命令：
  ```
  py -X utf8 dispatch/M8/tools/run_worker_agy.py --prompt-file dispatch/M9/ARCH33/prompt.md `
    --out dispatch/M9/ARCH33/agy-out.md --model gemini-4-neon-high --effort high --cwd F:\codist --timeout 5400
  ```

## 已知"暂时红"，原因与解法（别慌）

1. `codist.milestones check docs/MILESTONES.draft.md` → `E_MS_PRD_MISMATCH`：
   draft 已钉 PRD rev39，但 ARCH **注册事件**还钉 rev38。**解**：ARCH rev33 注册后自动解。
2. `tests/test_review_debt.py`（30 vs 31）与 `tests/test_review_debt_retro.py`（未清 4→5）：
   我新增了 `reviews/PRD-0001.rev39.placeholder.json` + 债务表第 31 条；ARCH rev33 还会再 +1（→32）。
   **解**：等 ARCH33 与 M9 里程碑 rev29 确认都落完，派**一轮** worker 一次性把这两个测试的期望改到最终值（不要每加一条改一次）。
3. 记债纪律：新占位**必须**进 `reviews/REVIEW-DEBT.json`（`E_REVIEW_DEBT_UNKNOWN` 要求制品已注册；注册后再加即可）。

## 待办队列（按序）

1. 派 ARCH33 worker → 验收 `arch check` / `ledger verify --full` / 新测试 / `milestones check` 转绿。
2. ARCH rev33 的评审占位（`reviews/ARCH-0001.rev33.placeholder.json` + 债务表 32 条）→ `arch register`。
3. `milestones confirm`（plan rev29，prd rev39 / arch rev33）→ 占位 + 债务 33。
4. **一轮**测试期望合并批：`test_review_debt` 30→33、`test_review_debt_retro` 未清列表按实测。
5. 12 门禁 + 全量套件 → 提交（PRD rev39 + ARCH rev33 + milestones + 债务批）。
6. `impact@1` 记 `PRD-0001.rev39__ARCH-0001.rev33`（按实判 minor/major）。
7. 出 M9 图纸（先干跑后评审再 `--stage full`），任务 T01…Tn 对齐 REQ-172…181。
8. 派工施工（每个任务评审 P0/P1=0）→ 收口。

## 未决 / 需拍板

- 无四禁区项。
- 观察：01:17 有人落过 `dispatch/M9/fullsuite-m9base.log`（非本会话产物，已停写），未动。
- `REQ-08/11/169` 的指回句**未加**：三者正文各 300/294/294 字，追加任何 `REQ-17x` 就超 300 上限；已由 REQ-172…181 的 `source_refs` 承担衔接，记入 OPS-LOG。
