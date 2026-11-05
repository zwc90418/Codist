# PRE-M4 清账轮报告（2026-11-05）

## 0. 结论

**可交付。** 本轮只动文档与 `dispatch/PRE-M4/**`：`docs/TODO.md` 的 56 条 `- [ ]` 逐条 triage，
**25 条**有只读证据、勾选并保留原文，**29 条仍开**（含 owner/到期），**2 条不做**；
数字按监督口径校正为 **1808 tests**、**165 条账本**、plan **rev6 / prd_rev16**；
三条 M4 前置决定写成 `design-notes.md`，并摘要进设计 §8 末尾。

- 本轮施工**未写 Git、未写账本、未注册、未跑 closure、未跑全量测试**。
- 账本事件：本轮 **0 条**；督导后续预计 **≤2 条**（`milestones.confirmed` rev17 1 条；必要时 M3 重收口 1 条）。
- codex：round1 `P0=0 P1=1 P2=3` → round2 `P0=0 P1=0 P2=2` → round3（只核修正）
  **`P0=0 P1=0 P2=0`**。P1 已修（`校验器缺两条码` 改回 `- [ ]`），P2 全部修正。

## 1. 做了什么

| 文件 | 改动 |
|---|---|
| `docs/TODO.md` | M3 段 1797 → **1808**（注明静态计数口径）；新增「pre-M4 清账轮」行；M3 欠账表 3 行改写/新增（rev17 补记、夹具根因+复位、M1/M2 摘要“不重收口”）；25 条旧账勾选并附证据；2 条标“不做”；末尾新增「pre-M4 triage 的 owner 与到期」表 |
| `docs/HANDOFF_TWO_MACHINES.md` | 顶部 M3 段补两条口径（digest 只对最新一轮有效、夹具根因/复位/M4 工单）；§0 测试数 1270 → **1808**；§1 表 149 → **165**、1270 → **1808**、图版本更新到 A6b 后（0001 rev28 / 0002 rev25 / 0003 rev16 / 0004 rev5 `@5`）、M1/M2 摘要改 seq159/160 并标 `event_digest_matches:false`；旧数字保留为「历史快照（2026-11-04）」 |
| `docs/M2-EXECUTABILITY-DESIGN.md` | 仅在 §8 第 7 条末尾补“M4 首轮前置（设计件）：未完成”，并在 §8 末尾追加第 13 条（三条 M4 前置决定摘要 + 指向 design-notes）；未重排、未改其他章节 |
| `dispatch/PRE-M4/todo-triage.md` | 56 条逐条表：结论 / owner / 到期 / 证据；含 1 条 `需督导判定`（M1 图纸缺口范围） |
| `dispatch/PRE-M4/design-notes.md` | 夹具隔离（选 a，M4 首轮）、`arch check` G-2（不接）、`arch_register` G-1（留 M4+）三条决定 + 夹具工单 + 督导后续动作 |
| `dispatch/PRE-M4/codex-task.md` / `codex-task-r3.md` / `codex.md` / `codex.round1.md` / `codex.round2.md` | 只读评审输入与三轮收据 |
| `dispatch/PRE-M4/prompt.md` | 仅补注：`reviews/DRW-0004.rev5.md` 实际不存在，记录在 `dispatch/M3/A3/report.md` |
| `dispatch/PRE-M4/tools/apply-todo.py` | 本次 TODO 变换的可复跑脚本（含断言；仅作留痕，不要求再跑） |

## 2. 勾了哪些（25 条，均保留原文）

`dispatch/PRE-M4/todo-triage.md` 的 #1、#2、#3、#4、#5、#7、#8、#9、#10、#11、#16、#32、
#35、#36、#37、#38、#40、#41、#44、#48、#49、#51、#52、#53、#54。

按主题：

- **REQ 缺口已由后续需求认领**：REQ-37（PRD 版本回溯）、REQ-36（跨图依赖）、REQ-40（跳过/复活）、
  REQ-47/48/49/50/51（历史读取面、`system.recovered`、`package_installed`、空段轮转、`import_only`）；
- **已落地 CLI/检查器**：`codist.drawing amend`、码表 5 码 + `BLOCK_AMEND_BUDGET`、
  `E_ENTRY_RELABELED` 同 CLI 家族、REQ-74 三条重开边界、`--help` 换真命令；
- **图纸/里程碑事实**：`DRW-0001` rev28 重出、M1–M6 划分已确认、`plan` 已被图纸认领；
- **claims 条款级**：A2 的 `source-claims@2`（1129 条 / 738 `basis=clause`），`claims check --strict` 0。

未勾但接近的 **`校验器缺两条码`** 保持 `- [ ]`：前半（`E_RED_*`）已落地，后半
（`machine` 的 run 必须断言内容）未落地——codex round1 P1 抓出，已在 `docs/TODO.md` 与
`todo-triage.md` #39 写明，owner=supervisor、到期 M4。

## 3. 留下哪些

- **29 条仍开**：owner 与到期逐条见 `docs/TODO.md` 末尾表 / `todo-triage.md`；其中
  `M1 图纸的缺口` 标 `需督导判定`（M4 定范围）。
- **2 条不做**：启动器（REQ-49 已定 `pip install -e .` + `package_installed`）、
  事件闭集计数（REQ-52 规定不写数字字面量；当前 `EVENT_TYPES=36`）。
- **M4 首轮**：夹具隔离按 (a) 做（`DRW-0004` / `DRW-0012` 升版，+4 事件；验收=连续两次
  `closure check --milestone M3` 不脏树、不改 `tests/fixtures/**`）。
- **督导后续**：补 `milestones.confirmed` rev17（预期 plan rev7 / `prd_rev=17`，+1 条）；
  跑 `closure check --milestone M3 --json`，仅在 `event_digest_matches:false` 时重收口（≤1 条）；
  需要时按 design-notes §1 复位夹具；提交本轮文档与 `dispatch/PRE-M4/**`。

## 4. 命令与出口（本轮实测，只读）

```text
$env:PYTHONPATH='F:\codist\src'
py -m codist.plan --check        # messages: docs\PROGRESS.md 与派生结果一致；exit 0
py -m codist.claims check --strict   # 输出 []；exit 0
py -m codist.sources check       # codist：全部章节都有判定；exit 0
py -m codist.milestones check    # 无输出；exit 0
py -m codist.drawing amend --help    # exit 0
py -m codist.prd_revision scan --help # exit 0
```

静态计数（本轮口径，未跑全量）：

```text
tests/**/*.py 中 ^\s*def test_ 匹配数 = 1808
docs/TODO.md  ^- \[ \] = 31；^- \[x\] = 69（开工时 56 / 44；新增勾选 25）
ledger/current.jsonl = 165 行；seq165 = milestone.closed M3
```

## 5. `git diff --stat` / `git status`

```text
 docs/HANDOFF_TWO_MACHINES.md    |  46 ++++++++++-------
 docs/M2-EXECUTABILITY-DESIGN.md |   4 +-
 docs/TODO.md                    | 109 ++++++++++++++++++++++++++++------------
 3 files changed, 107 insertions(+), 52 deletions(-)
```

```text
 M docs/HANDOFF_TWO_MACHINES.md
 M docs/M2-EXECUTABILITY-DESIGN.md
 M docs/TODO.md
?? dispatch/PRE-M4/
```

`git status --porcelain -- tests/fixtures` 为空；未出现 `src/**`、`tests/**`、`drawings/**`、`prd/**`、
`arch/**`、`reqdiscuss/**`、`ledger/**`、`docs/closure/**`、历史 `dispatch/M1|M2|M3|DRW-*`、`reviews/**`
的改动。

## 6. codex 评审

| 轮 | 输入 | 结论 | 处置 |
|---|---|---|---|
| round1 | `codex-task.md` | `P0=0 P1=1 P2=3` | P1：#39 只有前半证据 → 改回 `- [ ]`；P2：用例数 8/20、DRW-0004 rev5 `@5`、prompt 的 rev5 review 路径 |
| round2 | `codex-task.md`（加入上轮修正） | `P0=0 P1=0 P2=2` | 仅剩两处文字：末表“26 条”、不做条目编号 → 已改 |
| round3 | `codex-task-r3.md`（只核修正） | **`P0=0 P1=0 P2=0`** | 可交付 |

收据：`dispatch/PRE-M4/codex.md`（round3）、`codex.round1.md`、`codex.round2.md`。

## 7. 遗留风险

1. **测试数 1808 是静态计数**：本轮按派工要求未跑全量；`dispatch/M3/*` 的历史日志最高只到
   1697/1797（B6 报告），"末次全量实跑同值"采用督导 2026-11-05 口径，本轮无法独立复跑。
2. **`plan --check` 在 codex 只读沙箱里无法复现**：其只读环境打不开 `ledger/.lock`（exit 1）；
   施工工作树实测 exit 0，且 codex 用只读 `render(derive(root))` 对 `docs/PROGRESS.md` 比对为 True。
3. **夹具仍是一次性**：M4 首轮改图纸步骤前，重跑 `closure check` 仍可能写脏
   `tests/fixtures/**`；复位命令已写进 HANDOFF/TODO/design-notes。
4. **`milestones.confirmed` rev17 未补**：不在本轮边界内；补记后 plan 应为 rev7 / `prd_rev=17`。
5. **`reviews/DRW-0004.rev5.md` 不存在**：派工文的路径已加注，证据改指 `dispatch/M3/A3/report.md`；
   未伪造任何收据。
6. **仍开条目 #39 的后半**是口径 + 检查器问题（不是纯实现），M4 需先定“断言内容”的判据。
