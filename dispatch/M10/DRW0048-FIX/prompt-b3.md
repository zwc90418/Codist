# M10 首图修复 B3：`DRW-0048` **rev1 定稿**（不升版）+ 写权裁决 + 干跑重签

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。只改图纸机器块与干跑收据，不写实现、不注册、不 Git、不自评审。

## 事实

- `DRW-0048` **从未注册**，所以只能是 **rev1**：不要改成 rev2（`E_REVISION_NOT_MONOTONIC` / `E_ALIGNMENT_REQUIRED`）。直接改 rev1 的机器块内容。
- 已注册：PRD **rev51**（seq 1304）、ARCH **rev52**（1306）、plan **rev35**（1307），`prd`/`arch`/`milestones` check 均 0。先自己跑一遍确认，**若不是 51/52/35 就写 blocked 停下**。
- 前两轮 B/B2 的阻塞报告：`dispatch/DRW-0048/repair-blocked.md`。写权冲突已由督导裁决（见下）。

## 督导裁决（照此落）

1. `src/codist/ledger_shapes.py` 唯一属主 = **T01**（一次登记 `grant.recorded.scope`、`drawing.closed.basis`、`block_code_table` 三处可选字段 + 深验）；T02/T03 只读消费并断言。
2. `src/codist/worker.py` 唯一属主 = **T04**（预检调用点 + 配置读侧 + 消费 T03 的数据产物 `dispatch/M9/redispatch-list.json`）。T03 写集只留 `flow_model.py` + `supervisor_judge.py`。
3. `forbidden` 里的 `src/codist/supervisor*.py` 换成逐个点名，只放行 `supervisor_judge.py`；其余督导文件仍禁。
4. T02 写集 = `drawing.py` + `closure.py`，新增数据交付物 `dispatch/M9/historical-close/manifest.json`（21 图 + 依据）。
5. **`AC-227/c2` 的 REQ-184 联动验收保留**（PRD 明文要求撤销后未结算分配重新变红）；T01 的对应 case 指向 `tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid`，不得用 `list` 显示"过期"代替。

## 要做的事

1. **跟 pin**：`prd.revision` → **51**，`prerequisite` `prd_registered(PRD-0001,51)`；plan → rev35、ARCH → rev52（按机器块现有字段写）。
2. 按上面 5 条裁决改 `architecture.modules`、各任务 `declarations.authority_of`、`deliverables`、`wiring`、`forbidden`；确保同一模块只有一个属主、`wiring.to` 指向真实声明符号、`entry` 被步骤走到。
3. 码名统一 `BLOCK_NO_ROUTE`；`W-05.negative` 只验 `E_FIELD_OUT_OF_RANGE`，正例另立。
4. 重算 `drawing_hash` 并重写 `dispatch/DRW-0048/dry-run.md`：`drawing_hash` 与校验器对**改后机器块**算出的值逐字相同（读 `src/codist/dry_run.py` 的口径），`at` 取当前真实时刻（早于注册），保留 `# 干跑结论：有缺口` / `## 缺口清单` 编号项 / `## 处置` 逐行对应、无 未处置/待定/TODO/open。
5. 用 `review_placeholder.make_placeholder` **重写** `reviews/DRW-0048.rev1.placeholder.json`（同一个 rev1，不是 rev2）。
6. 自检：`py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md`，允许只剩 `E_DECISION_MISSING /prd`；其它必须 0。`git status --porcelain` 只出现 4 个路径：`drawings/DRW-0048.md`、`dispatch/DRW-0048/dry-run.md`、`dispatch/DRW-0048/repair-report.md`、`reviews/DRW-0048.rev1.placeholder.json`。

## 收尾

写 `dispatch/DRW-0048/repair-report.md`：5 条裁决 + 3 条评审项逐条落点、`drawing check` 命令与 exit code、`drawing_hash`、`git status` 摘要。做不到写 `repair-blocked.md`（`STATUS: blocked` + 卡点）并停。
