# A5b 施工派工：DRW-0014 收据补记 + 债务/待办对账

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`。
> 开工先实测：`git rev-parse --short HEAD`（应为 `16d479b`）、账本 **174**、全量 **2104**、
> `git status --porcelain` 为空。
> 背景：M4 收口时 A6 直接产出了 `docs/closure/M4.json`（59 条证据），原 A5（任务收据）没派；
> 但 `drawings/DRW-0014.md` 的 8 个任务都声明了 `created: dispatch/DRW-0014/T0x/receipt.md`，
> 这些文件**至今不存在**。本轮补记收据（post-hoc，如实标注），并做三处债务/待办对账。
> 评审：codex 只读（`gpt-6-astra` / `high`），到 `P0=0 / P1=0`。

## 0 硬边界

1. **不写真实账本**（保持 174）、**不提交 Git**、**不改已注册产物**（`drawings/**`、`prd/**`、
   `arch/**`、`docs/plan.milestones.json`、`reviews/*.placeholder.json`）。
2. 允许新增/改：`dispatch/DRW-0014/T0x/receipt.md`（8 份，新建）、`dispatch/M4/A5/**`、
   `reviews/REVIEW-DEBT.json`（+1 条）、`docs/TODO.md`（仅 §1 指定的三处）、必要时
   `dispatch/M4/dispatch.md`（不要动，督导写）。
3. 收据只写**实测事实**：命令、退出码、输出摘要、时间、`closure` 证据 id。不得回填“当时通过”的假话；
   统一写“A5 补记（post-hoc，2026-11-06）”。
4. 复跑命令若改变工作树（注册/写文件），**立即停**并写 `blocked.md`（M4 收口后这些命令应全部只读）。
5. `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；`py -3`；全量
   `py -3 -m unittest discover -s tests -t .`。

## 1 三处对账（只改这三处，别扩）

### 1.1 `docs/TODO.md` 第 107 行「校验器缺两条码」

- 前半（`E_RED_EXPECT_ZERO` / `E_RED_NO_EXPECT`）早已落地；后半（`#39` machine run 断言面）本轮 A3 已落地。
- 改成 `- [x]`，补证据：`src/codist/drawing_task.py::machine_cmd_verdict`、`run_debt.py`、
  `tests/test_machine_run_assert.py`、`tests/test_run_debt.py`、`drawings/RUN-DEBT.json`、
  `docs/DRAWING-CODES.md` §8.20、提交 `16d479b`。

### 1.2 `docs/TODO.md` 第 189 行「`arch_register` 无内容快照/索引（A4 G-1）」

- A2 已交付：`src/codist/arch_snapshot.py`、`arch/ARCH-0001.rev3.md` / `rev4.md` 快照、
  `arch rebuild` 离线重建、`tests/test_arch_snapshot.py`、账本 seq171。
- 改成 `- [x]`，写清“已由 A2 关闭（2026-11-06）”与上述证据；同步 §pre-M4 表第 227 行改“已关闭”。

### 1.3 `docs/TODO.md` 第 190 行「`arch check` 未接线 drivers/layers/ADR/棘轮（A4 G-2）」

- 现在的口径：layers 已接线（`arch_layers.check`）、技术选型/造买已接线（A2），但 `drivers`/ADR/棘轮
  在 `arch@3` 里没有对应对象。
- **不改完成状态**；把到期从“M4 首图注册前评估”改为“M5 / ARCH rev5 评估”，写清已接线的部分与仍未接的部分；
  同步表第 228 行。

## 2 收据补记（8 份）

事实源：`docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`、`task`、`id`、`cmd`、
`expect_exit`、`actual_exit`、`output_sha256`）。8 个任务都要有收据：

| 文件 | 任务 |
|---|---|
| `dispatch/DRW-0014/T01/receipt.md` | ARCH 契约：签字、回滚、内容快照 |
| `dispatch/DRW-0014/T02/receipt.md` | 技术选型/造买/层声明 |
| `dispatch/DRW-0014/T03/receipt.md` | 里程碑 ARCH 门与规模 |
| `dispatch/DRW-0014/T04/receipt.md` | 影响面记录与 diff |
| `dispatch/DRW-0014/T05/receipt.md` | 三档/四通道/四阻塞点 |
| `dispatch/DRW-0014/T06/receipt.md` | 占位与债务 |
| `dispatch/DRW-0014/T07/receipt.md` | 契约版本化与 3×4×4 矩阵 |
| `dispatch/DRW-0014/T08/receipt.md` | 集成与整轮离线复跑 |

每份至少：

1. 标题 + “A5 补记（post-hoc，2026-11-06）”；图纸 rev1、注册 seq173、收口 seq174；**声明**：
   本收据由 M4 收口后的复跑生成，不是施工当时写的。
2. 表格：`evidence id`（C-xx）｜命令原文｜`expect_exit`｜`closure.actual_exit`｜**本次复跑 exit**｜
   输出 sha256（或首行/尾行摘要）｜判定的 AC。
3. 一节“复跑方式”：可直接粘贴的命令。
4. 一节“差异/未验”：若本次 exit 与 closure 记录不一致，**停下报 blocked**，不得改收据掩盖。
5. T08 另附整轮门禁：`arch check`、`milestones check`、`plan --check`、`prd_revision scan`、
   `claims check --strict`、`sources check`、`sources check --prd`、`ledger verify --full`、
   13 张图 `--stage list` 的本次输出摘要。

原始日志放 `dispatch/M4/A5/logs/`（每任务一个 `.log`，含命令与退出码）；报告里给“42 条 task evidence
全部复跑、exit 全 0”的汇总表。

## 3 `reviews/REVIEW-DEBT.json`

- 追加 1 条：`ARCH-0001` rev4（`artifact.hash` 用 `arch/ARCH-0001.rev4.md` 的真实 hash，
  可从 `arch/REGISTRY.json` 或账本 seq171 读）、`status: "placeholder"`、`owner: "supervisor"`、
  `due: "2026-12-31"`、`target_milestone: "M5"`、`reason` 写“rev4 只有占位，正式评审归 M5”。
- 保持既有 15 条一行不动；`updated_at` 改成当天。
- `py -3 -m codist.review_debt check` 必须 0；条数变 16。

## 4 验证

- `py -3 -m codist.review_debt check` → 0，16 条；
- `py -3 -m codist.drawing check --stage full drawings/DRW-0014.md` → 0；
- 13 张图 `--stage list` → 全 0；
- 全量测试全绿（基线 2104）；
- 账本 174、`git status --porcelain` 只剩本轮允许的文件；`drawings/**`/`prd/**`/`arch/**` 无 diff。

## 5 codex 评审

`dispatch/M4/A5/codex-task.md`（自包含），重点判：

- 8 份收据是否逐条对应 `docs/closure/M4.json` 的 task evidence（42 条），有没有漏条/凑数/复制粘贴；
- 复跑 exit 是否与收据一致，是否真的跑了（日志时间/内容）；
- REVIEW-DEBT 新增条目的 hash 是否等于 rev4 真实 hash、status/owner/due 是否合规；
- TODO 三处改动是否只动了指定条目，G-2 是否被误标完成。

命令：

```text
Get-Content dispatch/M4/A5/codex-task.md -Raw -Encoding UTF8 |
  codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A5/codex.md -
```

每轮存档 `codex-round<N>.md`；**codex 输出没出来前不得写 DONE.md**；到 `P0=0 / P1=0`。

## 6 交付物

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `dispatch/DRW-0014/T01…T08/receipt.md` | 8 份，42 条 evidence 全覆盖，复跑 exit 全 0 |
| 2 | `dispatch/M4/A5/logs/*.log` | 每任务原始输出 |
| 3 | `reviews/REVIEW-DEBT.json` | 16 条，check 0 |
| 4 | `docs/TODO.md` | 仅 §1 三处 |
| 5 | `dispatch/M4/A5/report.md` / `DONE.md` | 督导可逐条复跑 |
| 6 | `dispatch/M4/A5/codex-task.md` / `codex.md`（+轮次） | P0=0/P1=0 |

## 7 明确不做

- 不改图纸、不重收口、不写 `milestone.closed`、不补正式评审（M5）。
- 不动 A3 的 `drawings/RUN-DEBT.json` 与 `src/codist/**`（除非复跑暴露真 bug，先 blocked）。
- 不顺带清 TODO 里其它 M4 到期条目（下一轮单独做）。
