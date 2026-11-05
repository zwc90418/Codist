# PRE-M4 派工：债务清理（文档事实校正 + M4 前置决定）

## 你的位置与边界

- 仓库根 `F:\codist`；Windows；Python 3.12；每个新 pwsh 都要 `$env:PYTHONPATH='F:\codist\src'`。
- 你是被派工的施工会话：**不写 Git、不写真账本、不注册、不跑 closure**。
- 只允许改：
  - `docs/TODO.md`
  - `docs/HANDOFF_TWO_MACHINES.md`
  - `docs/M2-EXECUTABILITY-DESIGN.md`（只允许在 §8「待办（按执行顺序）」列表**末尾追加**条目与在已有条目末尾补状态，别重排、别改其他章节）
  - 新目录 `dispatch/PRE-M4/**`
- **禁止改**：`src/**`、`tests/**`（含夹具）、`drawings/**`、`prd/**`、`arch/**`、`reqdiscuss/**`、`ledger/**`、`docs/closure/**`、`docs/capability-baseline.json`、`docs/MILESTONES.draft.md`、`docs/plan.milestones.json`、`dispatch/M1/**`、`dispatch/M2/**`、`dispatch/M3/**`、`dispatch/DRW-*/**`、`reviews/**`。历史报告不改，历史事实不改写。
- **禁止跑**：`unittest discover`（全量）、`codist.closure check/confirm`、任何会写 `tests/fixtures/**` 或 `dispatch/**` 的命令。需要测试数就用静态计数并注明计数方式。

## 已核实事实（督导 2026-11-05，直接用，不要重新推断）

| 事实 | 值 |
|---|---|
| 账本 | **165** 条；seq165 = `milestone.closed M3`；`closure check --milestone M3` → `ok:true` / `gaps:[]` / `event_digest_matches:true` |
| 测试 | 静态计数 `def test_` = **1808**（文档写 1797，是 B6 报告时的旧数） |
| TODO | `- [ ]` **56** 条、`- [x]` 44 条 |
| 里程碑确认 | 最新 `milestones.confirmed` = plan rev6 / prd_rev16（seq85）；PRD rev17 未确认（**由督导本轮之后补，不归你**） |
| 计划一致性 | `plan --check` 0；`milestones check` 0 |
| M1/M2 摘要 | `event_digest_matches:false`（seq159/160 之后又追加了 M3 事件）；`ok:true` / `gaps:[]` |

**夹具一次性的根因（别写成“测试没隔离”）**：测试代码已经复制临时根（`tests/test_change_dependency_e2e.py` 的 `self.copy`），真正写静态夹具的是**图纸步骤命令**——`docs/closure/M3.json` 里有多条 `--root tests/fixtures/close-cycle` / `amend-cycle` / `scope-change` 的 `drawing close/reopen/amend`。因此修法只能是（a）改图纸步骤为“先复制再跑”（要 DRW-0004/DRW-0012 升版，+override/validated 事件），或（b）改 `closure.py` 的 `_needs_isolation`，把写夹具的命令也隔离（工具行为变更，需判是否改变证据语义）。这是 M4 工单，**本轮不实现**。

## 任务 1：TODO 逐条 triage（产出 `dispatch/PRE-M4/todo-triage.md`）

对 `docs/TODO.md` 里每一条 `- [ ]` 给一个结论：`已关闭` / `仍开` / `M4+` / `不做`。

**只有同时满足三条才允许把 `- [ ]` 改成 `- [x]`**：

1. 仓库里存在可复核的关闭证据：已注册图的 revision + 校验命令、测试模块与用例名、或已落地的 CLI 子命令；
2. 该证据能在本工作树里**只读**复核（读文件、`--help`、读已存在的日志），不许跑全量测试、不许跑 closure；
3. 在 `todo-triage.md` 里写了 `条目 → 结论 → 证据（路径 / 命令 / 结果）`。

其余一律保持 `- [ ]`，并在表格里写 `需督导判定` 或目标里程碑。已关闭的条目保留原文（不删历史正文），勾选后可在句末补 `（已关闭：<证据>）`。`仍开` 的条目必须有 owner 与到期（M4/M5/M6/数据量/不做），缺了就补。

下面是我认为**可能**已关闭的候选，逐条验证，不成立就留开：

- `codist.drawing amend`（B4；`tests/test_drawing_amend.py`）
- 跨图依赖 REQ-36（B4；`tests/test_change_dependency_e2e.py`）
- 图纸码表 46→51、`BLOCK_AMEND_BUDGET`（`docs/DRAWING-CODES.md` §8.16 + 码闭集）
- REQ-74 三条实现缺口与 `--help` 弱证据（M3 A3；`DRW-0004` rev5；**注：`reviews/DRW-0004.rev5.md` 实际不存在，记录在 `dispatch/M3/A3/report.md`**）
- `E_ENTRY_RELABELED` 扩到“同 CLI 不同子命令”（M3 A6a）
- 任务跳过与复活 REQ-40（B4；`tests/` 里的 skip/resume 用例）
- PRD 版本回溯 REQ-37（M2；`codist.prd_revision scan`）
- claims 条款级 REQ-76（M3 A2；`reqdiscuss/codist/claims.json` + `claims check --strict`）
- 启动器 `bin/codist`（REQ-49 已定“不搞启动器，用 `pip install -e .`”）→ 结论应为 `不做`，不是“已关闭”
- 事件闭集计数 31/30/32、PRD rev2 要写清切段透明 → 需要 PRD 升版，结论应为 `M4+` 或 `不做（并说明为什么不改）`

## 任务 2：数字与矛盾校正

1. `docs/TODO.md`
   - 「M3 状态」段：1797 → **1808**，注明“静态计数 `def test_`，末次全量实跑同值”。
   - 新增一行「pre-M4 清账轮（2026-11-05）」，写清本轮做了什么、账本事件数（≤2）、证据路径。
   - 「仍开着的 M3 欠账」表：
     - `milestones.confirmed` rev17 行 → 改为“pre-M4 由督导补记（本轮之后）”，写明补记后应出现 plan rev7 / `prd_rev=17`。
     - 夹具一次性行 → 换成新根因结论（见上），指向 `dispatch/PRE-M4/design-notes.md`，到期 M4 首轮。
     - M1/M2 摘要行（若表里没有就新增）→ 写明“只对最新一轮有效，不重收口；重收口 +N 事件且下一轮仍会漂”。
2. `docs/HANDOFF_TWO_MACHINES.md`
   - §0「一分钟接续」的预期测试数 1270 → 1808；§1 表里的“149 条 / 1270 tests”与顶部 M3 段（165 / 1808）统一；旧数字要保留就标“历史快照（2026-11-04）”。
   - 顶部「M3 收口」段补两条口径：
     - `event_digest_matches` 只对**最新**一轮收口有效；历史里程碑漂移是 append-only 的预期行为，不重收口。
     - 一次性夹具：给出复位命令（`git checkout -- tests/fixtures/close-cycle tests/fixtures/amend-cycle tests/fixtures/scope-change` + 删 `*.rev2.json`），并写明根因与 M4 工单路径。
3. `docs/M2-EXECUTABILITY-DESIGN.md` §8：第 7 条（REQ-72 细化）末尾补“M4 首轮前置（设计件），已完成/未完成如实写”。

## 任务 3：M4 前置决定（`dispatch/PRE-M4/design-notes.md`，并摘要进设计 §8 末尾）

每条只写「结论 + 理由 + 到期 + 验收」，**不写实现、不写代码**：

1. **夹具隔离**：M4 首轮从 (a) 图纸步骤改成“复制到临时根再跑”（DRW-0004/DRW-0012 升版，+4 事件）与 (b) 扩 `closure.py::_needs_isolation`（+测试）中选一；建议优先 (a)（图纸自证、不改工具语义），(b) 作为备选并注明需 codex 判证据语义是否变化。验收：连续两次 `closure check --milestone M3` 不脏树、不改 `tests/fixtures/**`。
2. **`arch check` G-2（drivers/layers/ADR/棘轮未接线）**：督导决定 **不接**。理由：这四类属 ARCH 语义层，接进机器门要新的 ARCH 契约与 REQ 授权；现有 `arch check` 的 schema/映射/证据三项已覆盖 M3/M4 的 pin 需求。到期点从“下一张引用 ARCH 的图注册前”改为“M4 首图注册前评估一次；仍不做则转 M5 议题”。
3. **`arch_register` 无内容快照 G-1**：**留 M4+**。理由：事件加 `arch.content` 或 sidecar 是契约变更（`arch@3`）；当前 pin 门按“读当前 ARCH 正文 + 对事件 hash”已可复核。到期：M4 设计轮；若 M4 图纸要求“离线重建 ARCH 正文”，再升契约。

## 任务 4：验收（只读）

```
$env:PYTHONPATH='F:\codist\src'
py -m codist.plan --check
py -m codist.claims check --strict
py -m codist.sources check
git diff --stat
git status --porcelain
```

期望：前三条 exit 0；`git status` 只出现 `docs/TODO.md`、`docs/HANDOFF_TWO_MACHINES.md`、`docs/M2-EXECUTABILITY-DESIGN.md` 与 `dispatch/PRE-M4/**`。

## codex

写 `dispatch/PRE-M4/codex-task.md`，只判这五件事：

1. 每个新勾选的条目是否真有证据、证据路径/命令是否存在、是否把“仍开”写成“已关闭”；
2. 数字（1808、165、plan rev6/prd_rev16）是否与仓库一致；
3. 三条 M4 前置决定有没有越权（写成已实现、或暗示改了契约）；
4. 有没有改到禁止路径、有没有删历史正文；
5. 链接/路径是否存在（`dispatch/PRE-M4/design-notes.md`、`docs/closure/M3.json` 等）。

跑：

```
Get-Content dispatch/PRE-M4/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M4/codex.md -
```

改到 **P0=0 / P1=0**（P2 写进报告说明），再跑任务 4。

## 交付

- `dispatch/PRE-M4/report.md`：做了什么、勾了哪些（逐条）、留下哪些、命令与 exit、`git diff --stat`、P0/P1/P2、遗留风险。
- `dispatch/PRE-M4/todo-triage.md`：逐条表（含 `需督导判定`）。
- `dispatch/PRE-M4/design-notes.md`：三条 M4 前置决定 + 夹具工单 + 督导后续动作清单（补 `milestones.confirmed` rev17、跑 `closure check M3`、必要时 re-close、提交）。
- `dispatch/PRE-M4/DONE.md`：一行 `P0=0 P1=0 P2=n`。
- 不注册、不写账本、不提交 Git。
