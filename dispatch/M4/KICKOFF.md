# M4 开工前交接（给下一棒督导）

> **你是 codist 的下一棒督导（agent）。仓库根就是本会话的工作区。** 每个新开的 pwsh 先跑
> `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`（或 `pip install -e .`），再跑 `{python} -m codist.*`。
> 本文用 `<仓库根>` 指代工作区，不写死机器路径。

> 写于 2026-11-05 22:0x（+08:00）；交接 HEAD 以 `git rev-parse HEAD` 为准（本文写入时为 `5152e16` 之后的那次提交）。
> 上一棒督导（我）在此收尾：M3 已收口、M3 前债务已清、pre-M4 文档清账已完成，**剩余全部转入 M4 工作范畴**。
> 本文是下一棒的**第一份读物**；读完后先做"了解现状"（§0），**不要直接动工**。

## 0 你的第一步：只读了解，不写任何东西（除了这份笔记）

1. 读：`docs/HANDOFF_TWO_MACHINES.md`（机器交接）→ `docs/TODO.md`（欠账与 owner/到期）→
   `docs/plan.milestones.json`（M4 范围与 9 条 M4 REQ）→ `dispatch/PRE-M4/{report,todo-triage,design-notes,supervisor-verify}.md`
   → `dispatch/M3/ROADMAP-2026-11-04.md` §6（M3 收口判据与最终结果）。
2. 跑（全部只读）：
   ```text
   $env:PYTHONPATH=(Resolve-Path .).Path + '\src'
   {python} -m codist.closure check --milestone M3 --json     # 期望 ok/gaps[]/matches true；会写脏夹具，见 §6
   {python} -m codist.plan --check
   {python} -m codist.milestones check
   {python} -m codist.claims check --strict
   {python} -m codist.sources check
   {python} -m codist.ledger verify --full
   git status --porcelain
   ```
   > `closure check` 会改写 `tests/fixtures/{close-cycle,amend-cycle,scope-change}`（已知债，M4 首轮修）。
   > 跑完按 §6 复位再继续；若你不想动夹具，跳过它，直接看 `dispatch/PRE-M4/closure-check-m3.txt`。
3. 写 `dispatch/M4/onboarding.md`（≤1 页）：现状确认（数字与账本）、你对 M4 第一轮切法的建议、
   你发现的任何与本文不符的事实。**不写账本、不改代码/图纸/PRD、不提交 Git、不派工。**
4. 把 onboarding 与你的问题报给 operator；确认后再开 M4 第一轮。

## 1 现在的事实（2026-11-05，全部实测）

| 对象 | 值 |
|---|---|
| PRD | `PRD-0001` **rev17**（`fbf19548…`），90 REQ / 109 AC |
| 账本 | **166 条**；`ledger/current.jsonl` 是唯一真值 |
| 图 | **12 张**已注册：`0001` r28、`0002` r25、`0003` r16（`@6`）；`0004` r5、`0005` r5、`0007` r3、`0008` r4、`0009` r2、`0010` r3（`@4/@5` 历史）；`0011`/`0012`/`0013` r1（`@6`，M3 三图） |
| M1 / M2 | `milestone.closed` **seq159 / seq160**；`ok:true` / `gaps:[]`；`event_digest_matches:false`（其后又有 M3 事件） |
| M3 | `milestone.closed` **seq164（首次）/ seq165（重收口）**；`ok:true` / `gaps:[]` / **`event_digest_matches:true`**，digest `eb628d84…` |
| 里程碑确认 | `milestones.confirmed` **18 条**，最新 **seq166 / plan rev7 / prd_rev17** |
| 测试 | **1808 tests OK**（2026-11-05 全量实跑：`Ran 1808 tests in 195.4s`，exit 0） |
| 门禁 | `plan --check` / `milestones check` / `claims --strict` / `sources check` / `ledger verify --full` 全 0 |
| 工作树 | 干净；分支 `main` **领先 `origin/main`（以 `git rev-list --count origin/main..HEAD` 为准），尚未 push**（换机前先 push） |
| 已知缺口 | review 机器化（M4）、夹具隔离（M4 首轮）、B3 四档语义（M4）、`#39` 后半（M4）、arch G-1（M4+）/G-2（M4 首图前评估） |

### 账本 seq150–166 是什么（本轮全部事件）

| seq | 事件 | 说明 |
|---|---|---|
| 150/151 | override / validated | `DRW-0004` rev5（REQ-74 三条 + `--help` 换真命令） |
| 152 | `arch.registered` | `ARCH-0001` rev3（`arch@2`，67 现状 + 5 计划模块） |
| 153/154 | override / validated | `DRW-0001` rev28（`@6` + ARCH pin + T03 收据 + `expected` 收紧） |
| 155/156 | override | `DRW-0002` rev25 / `DRW-0003` rev16（`@6` + ref 到 rev28） |
| 157/158 | validated | 同上两图 |
| 159/160 | `milestone.closed` | M1 / M2 重收口（A6b 后） |
| 161/162/163 | `drawing.validated` | M3 三图 `DRW-0011`/`0012`/`0013` rev1（`@6`） |
| 164/165 | `milestone.closed` | M3 首次 / 重收口（修 `flow note post` 随机输出后） |
| 166 | `milestones.confirmed` | plan rev7 / prd_rev17（pre-M4 补记） |

> 预算：seq150–165 = **16 条**（M3 计划 15，+1 是重收口）；seq166 = 1 条（pre-M4）。
> 超出计划的部分已在 `dispatch/M3/B6/report.md` 与 ROADMAP §8 记明。

## 2 我接手时的状态（2026-11-04 傍晚）

- M1 收口 seq148、M2 收口 seq149；PRD rev17；**9 张图** audit 全 0；**1270 tests**；账本 **149**。
- 待办是 `dispatch/M3/ROADMAP-2026-11-04.md` §3 的 **16 条 pre-M3 债务**，其中真正会挡 M3 的 6 条：
  1. claims 条款级（REQ-76）未做；
  2. `E_ENTRY_RELABELED` 只到"逐字签名"，CLI 家族边界待 operator 决定；
  3. `DRW-0002/0003` 仍 ref `DRW-0001` rev25；
  4. `DRW-0001` T03 收据只覆盖到 rev27；
  5. REQ-74 三条实现缺口 + `DRW-0004` EP-01 的 `--help` 弱证据；
  6. `check_registration` 候选稿可能假报 `E_OWNER_DUPLICATE`；另加 ARCH-0001 rev2 只覆盖 42 模块、
   `drawing@6` 的 ARCH pin 门未做、plan 钉 rev17 但没有 rev17 的 `milestones.confirmed`。
- operator 当时的四个决定（已执行）：ARCH 走 **A（`drawing@6` pin）**；review 机制**留 M4**；
  CLI 家族**扩**；A6b（三图升 `@6` + 重收口 M1/M2）**现在做**；P2 债务一次性批。

## 3 我安排并完成的（按轮次）

| 轮次 | 内容 | 证据 | 账本 |
|---|---|---|---|
| A1 | 决策与清账（16 条债务对照表、HANDOFF/TODO/ROADMAP 同步） | `dispatch/M3/ROADMAP-2026-11-04.md` | 0 |
| A2 | claims 条款级：`source-claims@2`（1129 条，738 `basis=clause`）+ `claims check --strict` | `dispatch/M3/A2/report.md` | 0 |
| A3 | `DRW-0004` rev5：REQ-74 三条检查器 + EP-01 真命令 | `dispatch/M3/A3/report.md` | 2 |
| A4 | `ARCH-0001` rev3（`arch@2`，67+5 模块）+ `arch.registered` | `dispatch/M3/A4/report.md` | 1 |
| A5 | `drawing@6` 的 ARCH pin 门 + `check_registration`/OWNERS 修复 | `dispatch/M3/A5/report.md` | 0 |
| A6a | `E_ENTRY_RELABELED` 扩到"同 CLI 不同子命令"（A6a + fix） | `dispatch/M3/A6a*/report.md` | 0 |
| A6b | 三图升 `@6` + ARCH pin + ref rev28 + T03 收据 + M1/M2 重收口 | `dispatch/M3/A6b/report.md` | 8 |
| B1 | 三张 M3 图（`DRW-0011/0012/0013`，`@6`，17 条 M3 REQ 全覆盖） | `dispatch/M3/B1*/report.md`、`drawings/DRW-001{1,2,3}.md` | 3 |
| B2–B5 | 施工：dispatch/note（B3）、amend/冻结/scope/跨图/skip-resume（B4）、evaluate + 评审收据（B5a/B5b）、B1c-fix 十轮 codex | `dispatch/M3/B*/report.md`、`dispatch/DRW-001*/T0*/receipt.md` | 0 |
| B6 | M3 收口：9 条人工 AC 记录、AC-61 补验、codex 两轮 P0/P1=0、seq164/165 | `dispatch/M3/B6/report.md`、`dispatch/M3/manual.jsonl` | 2 |
| PRE-M4 | TODO 56 条 triage（25 关 / 29 开 / 2 不做）、HANDOFF/TODO 数字校正、三条 M4 前置决定、rev17 confirm | `dispatch/PRE-M4/**` | 1 |

一句话账：**M3 的 17 条 REQ 全部有图有证据并收口；接手时的 16 条 pre-M3 债务，14 条关闭，
1 条（review 机器化）按计划留给 M4，1 条（工作区未跟踪文件）随 A1 提交清掉。**

## 4 我留下的口径（下一棒直接继承，不必重新讨论）

1. **`event_digest_matches` 只对最新一轮收口有效**。M1/M2 现在是 `false`，这是 append-only 的预期
   行为，**不要重收口**（重收口 +N 事件，下一轮注册仍会漂）。要根治只能改判据语义 = 新 REQ + 契约变更。
2. **账本只有督导能写**。worker 只写 `report.md` / `DONE.md` / 收据；注册、收口、提交由督导做。
3. **worker 必须自己跑 codex 到 P0=0 / P1=0**（`gpt-6-astra` / `reasoning_effort=high` / `-s read-only` /
   `-C <仓库根>` / `-o <回执>`，从 stdin 喂任务书）。配额 403 时停下报 operator，不要换模型硬跑。
4. **一次性夹具**：`tests/fixtures/{close-cycle,amend-cycle,scope-change}` 会被**图纸步骤**写脏
   （不是测试）。跑 `closure check` 前后按 §6 复位；根因与 M4 工单见 `dispatch/PRE-M4/design-notes.md` §1。
5. **数字口径**：测试数以全量实跑为准（当前 1808）；账本以 `ledger/current.jsonl` 行数为准（166）；
   文档里出现过期数字时以实测为准并顺手改。
6. **升版纪律**：PRD/图纸只在 operator 授权下升版；worker 不碰 `prd/**`、`drawings/**`、`arch/**`、`ledger/**`。
7. **派工方式**：新会话用 `py -m codist.dsh_bridge new`（workspace `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`，
   base `http://127.0.0.1:52956`），一轮一个会话，完成后复核再接下一轮。

## 5 遗留：全部转入 M4（按类型）

M4 的既定范围（`docs/plan.milestones.json`）：**评审闭环（任务与制品）**，9 条 REQ
（12/13/14/15/16/17/18/57/72），to_state = "同一任务被评审收口到 accepted，且 PRD、里程碑、图纸
注册前过一次制品评审，整轮离线跑通"。

| # | 遗留 | 类型 | 为什么是 M4 | 验收 | 参考 |
|---|---|---|---|---|---|
| 1 | review 机器化：`review.jsonl`、评审通道/模型、分制品清单、结论归宿、驳回处置 | 需求+代码+图 | 就是 M4 的 to_state；M3 用临时收据顶过 | M4 图 + 正/反例 + 整轮离线 | TODO「review 机器化」行；设计 §8 第 7 条 |
| 2 | B3 四档语义：默认推进条件、认证失败 vs 施工授权失败 | 代码+测试 | 随 dispatch 第二轮 | 三面各有正/反例 | `dispatch/DRW-0011/T05/codex-review.md` |
| 3 | 夹具隔离：图纸步骤改"先复制到临时根再跑" | 图纸（`DRW-0004`/`DRW-0012` 升版） | 修法要动图纸，pre-M4 不动 | 连续两次 closure 不脏树 | `dispatch/PRE-M4/design-notes.md` §1 |
| 4 | `#39` 后半：`expected[].kind=machine` 的 run 必须断言内容 | 口径+检查器 | 需先定"断言内容"判据 | 变异测试能抓只比 exit 0 | TODO「校验器缺两条码」 |
| 5 | `arch` G-1（内容快照）| 契约（`arch@3`） | 需 REQ/AC 授权 | M4 设计轮结论 | design-notes §3 |
| 6 | `arch` G-2（drivers/layers/ADR/棘轮） | 评估 | 已定"不接"，M4 首图前评估一次 | 首图注册记录里有结论 | design-notes §2 |
| 7 | 其余 31 条 open | 各自 owner | M4/M5/M6/数据量/不做 | 见 TODO 的 pre-M4 表 | `docs/TODO.md` |

**没有"pre-M4 债务"这个类别了**：要么已关闭（25 条），要么在这张表里。

## 6 红线与常见坑

- **不要**跑全量测试后不复位工作树；**不要**在施工轮写 Git。
- **不要**给 M1/M2 重收口；**不要**为了"摘要好看"改历史事件。
- **不要**用裸 `py -m codist.*`：先 `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`（或 `pip install -e .`）。
- **不要**把 `tests/fixtures/**` 的改动当业务改动提交；跑 closure 后用：
  ```text
  git checkout -- tests/fixtures/close-cycle tests/fixtures/amend-cycle tests/fixtures/scope-change
  Remove-Item tests/fixtures/*/drawings/*.rev2.json -ErrorAction SilentlyContinue
  ```
- **不要**在没有 operator 授权时升 PRD/图纸；`milestones confirm` 只是补记录，不改映射。
- 换机前记得 `git push`（当前本地领先 `origin/main`，用 `git rev-list --count origin/main..HEAD` 查准确数）。

## 7 建议的 M4 第一轮（**未确认**，仅供你与 operator 讨论）

1. **M4.0 设计轮**（不派工或派一个设计会话）：细化 REQ-72（评审通道与模型、分制品检查清单、
   结论归宿、驳回处置）、定 `review.jsonl` schema 与事件类型/能力表、定夹具隔离并入哪张图。
2. **M4.1 图纸轮**：按设计出 2–3 张 `@7`（或 `@6` + 新契约）图，覆盖 9 条 M4 REQ；
   先把夹具隔离随 `DRW-0004`/`DRW-0012` 升版做掉，避免 M4 每轮都被脏夹具打断。
3. 之后再进入施工与收口；M4 收口判据参考 `docs/plan.milestones.json` 的 to_state 与
   `dispatch/M3/ROADMAP-2026-11-04.md` §6 的写法（换里程碑号与对象）。

## 8 关键文件索引

- 机器交接：`docs/HANDOFF_TWO_MACHINES.md`；欠账：`docs/TODO.md`；计划：`docs/plan.milestones.json`
- M3 计划与结果：`dispatch/M3/ROADMAP-2026-11-04.md`（§3 债务表、§6 判据、§8 实际）
- M3 收口与人工记录：`dispatch/M3/B6/report.md`、`dispatch/M3/manual.jsonl`
- pre-M4：`dispatch/PRE-M4/{report,todo-triage,design-notes,supervisor-verify,closure-check-m3}.md|txt`
- 派工与评审：`docs/HANDOFF-SUPERVISOR.md`；DSH：`docs/DSH-BRIDGE.md`
