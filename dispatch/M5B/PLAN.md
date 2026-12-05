# M5B 修复轮 / rev29 路线（按轮次，2026-11-09 修订）

> 依据：`docs/TODO.md` 末三节、`reqdiscuss/codist/2026-11-09-review-reqs.md`、`dispatch/RUN3/findings-triage.md`、
> `dispatch/DRW-0016/notes.md`。
> 操作员 2026-11-09 两次裁决：
> ① **M6 收口按 B**——等新派工里程碑落地后重派 DRW-0016 六任务、产生真事件再收口；
> ② **M5–M6 之间新增一个独立里程碑 M5B（修复轮）**，只装 run3 实验发现的**非 review** 机器判据。
> **M6 = review 端**，范围由操作员另行构思，本计划不替它定内容。
> 本文件是派工用的轮次计划，不是图纸、不写账本；每轮开工前另出任务书。

## 0 现状基线（2026-11-09 13:20，实读）

| 项 | 值 |
|---|---|
| PRD | rev28，`codist/prd@2`，116 REQ / 140 AC（cases 9 / command 97 / manual 31 / file 3） |
| ARCH | rev14，`codist/arch@3`，13 组件（机器块只有 `id`） |
| 里程碑 | plan rev19，`plan-milestones@2`；M6 = 24 REQ（08 / 11–19 / 29–31 / 33 / 57 / 108–116） |
| 图纸 | 15 张已注册；DRW-0016 rev1（`drawing@6`）覆盖 REQ-108…116 |
| 账本 | 208 条；全量 2418 tests OK；十道门全 0；评审债 18 条 |
| 已知缺口 | DRW-0016 六任务**没有任务事件**（账本外派工，不补） |

## 1 里程碑切分（本次修订的核心）

| 里程碑 | 内容 | 谁定 | 状态 |
|---|---|---|---|
| M1–M5 | 已收口 | — | 历史 |
| **M5B（新）** | **修复轮**：run3 的 5 条机器判据 + 2 条格式契约（#03/#04，非 review）；#02 规范随 rev29 注册、实现归 M6；#09 常量权威延 M6 | 本计划 | 待建 |
| **M6** | **review 端**：评审机器化、接入、评审时序、签名权威 + 您构思的新 REQ | 操作员构思中 | 范围待定稿 |
| M7（暂名） | 新派工里程碑（开工门、终审、机器/agent 督导） | 操作员 | 未建 |
| M6 收口 | B：用 M7 重派 DRW-0016 六任务后收口 | 已定 | 排在最后 |

**归属调整**（2026-11-09 操作员裁定后）：
- **移出 rev29**：候选 `#06`（评审必须早于注册）→ **M6**；A3（签名权威）→ **M6**。这两条是 review 侧语义。
- **留在 M5B（9 项）**：`#02` cases/manual 契约、`#03` 步骤红绿意图、`#04` 组件 `req_refs`、`#05` 生产索引、
  `#07` 不引用后建文件、`#08` 技术选型子集、`#10` 被引用测试有生产者、`#11` wiring 可达、`#12` 触发器闭集。
  **`#09` 常量单一权威移 M6**（需要 arch@4 常量表）。
- **落法**：`#02` 走 **A（扩 REQ-115 + 新 AC-141）**；其余并成 **REQ-117…123 / AC-142…148**（9 并 7：
  `#10` 并入 `#07`→REQ-120，`#05`→119，`#11`→122，`#12`→123）。
  **实现分工**：AC-141 的校验归 **M6**（REQ-115 属 M6，M5B 的图不能认领它），随 DRW-0016 重建一并落；
  M5B 施工只做 REQ-117…123 的 7 条判据。
  代价：REQ-115 变更使 **DRW-0016 判 stale**；按操作员「M6 的图会大改、现阶段不施工」，
  **不现在重钉**，落授权特例等到 M6 重建（见 §3 R1-T1.6）。
- **6 处 AC 收紧（AC-08/48/69/70/81/111）不进 M5B**：它们不是 run3 发现，且要先有行为证据；
  随 M6 前的契约批次（rev30）做，AC-48 再等 skill 落地。

## 2 轮次总览

| 轮 | 名称 | 形态 | 出口 | 依赖 |
|---|---|---|---|---|
| R0 | 备料 | 督导独做，不派工 | rev29 输入清单 + 违规面数字 + 债定性 | 无 |
| R1 | rev29 升版（建 M5B） | 督导 + 独立评审，不派工 | rev29 / ARCH rev15 / plan rev20 注册；**不重钉任何图** | R0 |
| R2 | M5B 施工 | 1 张图（DRW-0017）+ 1 个施工会话（操作员允许开发阶段简化流程） | 7 条 REQ 的 cases 全绿；15 张 @6 图复跑不变；codex 评审 pass | R1 |
| R3 | M5B 收口 | 督导 | `closure check --milestone M5B` gaps 0 | R2 |

**R3 实际结果（2026-11-10）**：`closure check` gaps 0（7 REQ / 7 AC / 9 任务证据 / 35 条 case 全
`ok=true`），`milestone.closed` **seq218**，投影 `docs/closure/M5B.json`。M5B 已收口。

**R2 实际结果（2026-11-10）**：DRW-0017 rev1（seq217）、单任务 T01；七条 `@7` 规则 + ARCH 组件
`req_refs` 落地；独立评审 **7 轮**（r1 fail 6p0 → … → r7 pass 0/0/0）；全量 **2472 tests OK**；
两次提交 `7e9d443`（实现）/ `add39e5`（评审记录）。

**R2 的一处诚实更正**：下面的“真事件链”在本轮**无法执行**——账本事件闭集里没有
`task.*` / `dispatch.*`（历史只有 6 类注册事件），任务状态机属 M7。R2 的证据因此是
**收据 + 七轮评审 + 全量测试**，没有伪造任务事件；M7 落地后再补真事件链，不追溯补造。

| R4 | M6（review 端） | **等您的 review 需求** | 占位轮次，见 §6 | R3 + 您的设计 |
| R5 | 派工里程碑 M7 | rev31 + 施工 | M7 收口；空项目端到端 | R4 |
| R6 | M6 收口（B） | 用 M7 重派 DRW-0016 六任务 | M6 `closed:true` / `gaps:[]` | R5 |

**硬规则（R2 起生效）**：每个施工任务走 `task.activated → task.completed → review.requested →
review.received → task.accepted` 真事件链；督导写事件、worker 不自裁；同一工作树一次只跑一个施工会话；
`git commit` 由督导按任务切分。不再产生账本外任务。

**施工与评审协议（2026-11-09 操作员定）**：
- 凡施工：**督导派工**；worker = 一个**新的 DSH 会话**；每次施工必须有 **reviewer = codex，模型 `gpt-6-astra`，思考强度 high**。
- 本轮是开发阶段：**不要求完全走重型的图纸流程**（不拆 7 个会话、不写长干跑），但**证据与收据尽量留**；
  留不下来的，由操作员显式授权特例并落 `dispatch/M5B/waivers/`，不许沉默跳过。
- 收据最低要求：命令 + 退出码 + 原始输出（`dispatch/M5B/<task>/receipt.md`）；代码改动附测试名与全量结果。
- **worker 必须等 review 结果**：每轮结束前不得自行宣布完成；reviewer 回来前任务保持
  `task.completed` 之前的在途状态。**P2 及以上问题必须在本轮修完**，未修完不得进下一轮。
- reviewer 记录写 `reviews/<图>.<rev>.review.r<n>.json`，结论 pass / pass-with-notes / fail；
  有 open p0/p1 即 fail，p2 必须带 owner/due 或修掉。

## 3 各轮细目

### R0 备料（1–2 天，督导独做）

| 任务 | 做什么 | 产出 |
|---|---|---|
| T0.1 | 候选裁定：7 条新 REQ + 1 条扩写（REQ-115），逐条写「与现有 REQ 的分工」与去重；给出编号建议（REQ-117 起 / AC-141 起） | `dispatch/M5B/rev29-inputs.md` |
| T0.2 | 存量违规面探针：拿 8 条机器判据量 15 张已注册图，只读、不进测试套件 | 命中矩阵（判据 × 图 × 步数） |
| T0.3 | TODO/评审债对账：`prd confirm` 实测已存在（含 `--resign`）→ 核对后勾掉；18 条债按「已注册版本不能被补审放行」定性 | TODO 勾改 + 债定性表 |
| T0.4 | 两个判据漏水定级：`drawing_relations._command_signature` 只取「模块+首个非旗标 token」；`authority_of` 指向未声明模块不报码 | 裁定：bug 修 / 进 M5B 判据 / 留 M6 |
| T0.5 | 契约版本与生效点草案：`prd@3`、`drawing@7`、`arch@4`，各写清「从哪个 revision 起生效、存量怎么只读兼容」 | 契约版本表 |

出口：rev29 输入清单、违规面数字、债定性、判据漏水裁定。
不写 PRD、不动账本、不派工。

### R1 rev29 升版（建 M5B）

| 任务 | 做什么 | 证据 |
|---|---|---|
| T1.1 | 写 7 条新 REQ（117–123）+ 扩写 REQ-115 + AC-141…148，AC 全部 `cases`；每条写清生效点 | PRD rev29 机器块 |
| T1.2 | 契约版本：本轮**不动 schema 版本**（`prd@2` / `arch@3` / `drawing@6`）；`prd@3`/`drawing@7`/`arch@4` 要等 R2 的校验器实现后再升 | 版本决策记录 |
| T1.3 | ARCH rev15 只重钉 PRD rev29（不动组件）；组件 `req_refs` 待 `arch@4`（R2） | arch 机器块 |
| T1.4 | plan rev20：**新增 M5B**（REQ-117…123，`after:["M5"]`），**M6 的 `after` 改为 `["M5B"]`**，全序不变 | plan 机器块 |
| T1.5 | 独立评审记录（`at` 早于注册）→ `prd register` rev29 → `arch register` rev15 → `milestones confirm` rev20 | 评审记录 + 注册事件 |
| T1.6 | **除 DRW-0016 的 stale 特例外不重钉任何图**：REQ-115 变更命中 DRW-0016 的 scope，按操作员授权登记 `dispatch/M5B/waivers/DRW-0016-stale.md`，M6 重建时重钉；`prd_revision scan` 这 1 条 finding 如实报告 | 复跑记录 + 特例文件 |

出口：rev29 / ARCH rev15 / plan rev20 注册；十道门 + 全量绿；评审债不新增（本轮无新图）。
**红线**：不为凑里程碑让图纸声称未证明的验收；旧图一张都不碰。

### R2 M5B 施工（第一批、也是本轮唯一一批派工）

> 薄图 **DRW-0017**（`drawing@7`），2 个任务、2 个 DSH 会话串行；不拆 7 会话、不写长干跑（开发阶段特例见 §2）。

| 任务 | 覆盖 | 契约 |
|---|---|---|
| T01 图纸静态检查 | `#03` 步骤红绿意图、`#05` 生产索引、`#07` 后建文件、`#10` 被引用测试有生产者、`#12` 触发器如实 + `E_STEP_USES_LATER_ENTRYPOINT` 签名粒度 | `drawing@7` |
| T02 架构与接线 | `#04` 组件 `req_refs` 的校验侧、`#08` 技术选型子集、`#09` 常量单一权威、`#11` wiring 入口到端口 + 判据漏水（T0.4 判为 bug 的部分） | `arch@4` / `drawing@7` |

每任务：真事件链 + 收据（`dispatch/M5B/<task>/receipt.md`）+ codex `gpt-6-astra`/high 评审记录。
出口：REQ-117…123 的 cases 全绿；全量测试；十道门；15 张 `@6` 图复跑无新增 finding（生效点实证）。

### R3 M5B 收口

- `closure check --milestone M5B` → `gaps:[]` → `closure confirm`；复跑全量与十道门。
- 出口：M5B `closed:true`、`event_digest_matches:true`、评审债仍 18 条（R5 才动 M6 的账）。

### R4 M6（review 端，等您）

- 触发：您给出 review 端 REQ 清单。
- 内容：现有 24 条 + `#06` 评审时序 + A3 签名权威 + 您构思的新 REQ + 6 处 AC 收紧（rev30）。
- 本计划不预设 M6 的图和任务；等设计到位再出 R4 任务书。

### R5 派工里程碑 M7

- rev31：开工四条件（图纸已注册、pin 是账本当前版本、终审 pass 钉 `drawing_hash`、前置任务 accepted）、
  终审机器化、机器/agent 督导口径。
- 施工：`codist.supervisor`（tick 2 s / 心跳 ≥5 s 节流）、派工开工门、`task.*` 事件自动化。
- 出口：M7 收口；空项目端到端不撞门禁。

### R6 M6 收口（B）

- 用 M7 重派 DRW-0016/T01–T06：**重执行**各任务步骤与验收、出新收据（不是补录），走完整事件链。
- `closure check --milestone M6` → gaps 0 → `closure confirm`；复跑全量与十道门。

## 4 rev29 需求清单草稿（R0 定稿）

| # | 候选 | 处置建议 | 契约 |
|---|---|---|---|
| 02 | cases 成对判据 / manual 三要素 | **已定 A**：扩 REQ-115 + AC-141（DRW-0016 判 stale，按特例等到 M6 重钉） | `prd@3` |
| 03 | 每一步 `do/intent/expect` | 新 REQ | `drawing@7` |
| 04 | 组件 `req_refs` | 新 REQ；「REQ 无组件承载」= **warning**（2026-11-09 裁） | `arch@4` |
| 05 | 中间能力生产索引 | 新 REQ；与 REQ-113（入口生产者）分工写清 | `drawing@7` |
| 07 | 不引用后建文件 | 新 REQ；扩现有 `E_STEP_USES_LATER_ENTRYPOINT` 范围 | `drawing@7` |
| 08 | 技术选型子集 | 新 REQ；依赖 ARCH `technology`/`build_buy` | `drawing@7` |
| 09 | 常量单一权威 | 新 REQ；判据要能点名「哪两处、各取何值」 | `drawing@7` |
| 10 | 被引用测试/夹具生产者 | 新 REQ；与 REQ-113 同一套「两向都判」 | `drawing@7` |
| 11 | wiring 入口到端口 | 新 REQ；与 REQ-58/59 去重 | `drawing@7` |
| 12 | 触发器如实 | 新 REQ；现有 `touches` 只判闭集，不判与改动面一致 | `drawing@7` |
| — | **`#06` 评审时序** | **移 M6**，不在 rev29 | 评审契约 |
| — | **A3 签名权威** | **移 M6**，不在 rev29 | 评审/开工契约 |

### 4.1 `#02` 的两条路

现状（REQ-115/116 + AC-139/140，PRD rev28）：
- 已有：`cases` 形态（setup + cN + expect_exit）、判据必须点名全部编号、一条 AC 整条认领、收口逐 case 执行、
  manual 只用于机器判不了且写「谁判、何时判」；REQ-115 也已写「不得用单条命令的退出码冒充正例过 + 反例拒」。
- 缺的只有两处：`command` 的使用边界（只承载单条只读判据）；manual 缺「为什么判不了」与「到期」。
- 现状分布：140 条 AC = cases 9 / command 97 / manual 31 / file 3。

| 方案 | 做法 | 代价 |
|---|---|---|
| **A 扩 REQ-115（已选）** | REQ-115 正文追加两句；新增 **AC-141**（2 条 case），AC-139 不动 | REQ-115 的 acceptance 变 → **DRW-0016 判 stale**；按特例等到 M6 重建时重钉 |
| B 新立 REQ-117 | REQ-115 只当「形态」，新 REQ 管「何时必须 cases / command 边界 / manual 三要素」 | 不动旧图，但两条 REQ 相邻，评审可能问「为何不合并」 |

**已定 A**（2026-11-09）：M6 的 PRD 与图纸本来就要大改，DRW-0016 的 stale 属于预料之中；
不现在重钉，登记 `dispatch/M5B/waivers/DRW-0016-stale.md`，M6 重建时一并处理。
**AC-141 的实现也随 DRW-0016 重建落在 M6**（REQ-115 属 M6，M5B 不认领它）；rev29 只注册规范。

## 5 契约版本与生效点

| 制品 | 现在 | rev29 后 | 生效点 |
|---|---|---|---|
| PRD | `prd@2` | `prd@3` | rev29 起的版本；rev28 及以前仍按 @2 校验 |
| 图纸 | `drawing@6` | `drawing@7` | 新注册/新 revision 才要求；15 张 @6 图不动 |
| ARCH | `arch@3` | `arch@4` | ARCH rev15 起；rev14 及以前不动 |
| 计划 | `plan-milestones@2` | 不变 | 只升 revision（rev20，新增 M5B） |

## 6 M6 的边界（不替操作员设计）

- M6 仍是「评审机器化 + 接入汇报」；但**具体 REQ 以操作员构思为准**，本计划只保留 R4 占位。
- M6 现在这 24 条里，REQ-108…116 已由 DRW-0016 实现但未入账；这是 M6 的历史缺口，R6 用 M7 重派收掉。
- M6 不会在 rev29 里被改动：rev29 不碰 M6 的 REQ 归属与 REQ 文本。

## 7 不做

- 现在不补派工/开工门（归 M7）；不对玩具派工上螺丝。
- 不重钉旧图、不补审、不补历史事件。
- 不把 `#06`、A3、6 处 AC 收紧塞进 M5B。
- 分段轮转、L1/L2、75 条 REQ 拆分：M6 之后或 M6 内另评估。

## 8 派工卡模板（每轮开工前复制）

```
轮次：R<n> / 里程碑：M5B / 图：DRW-xxxx rev<n> / 任务：Txx
入口条件：<前置任务 accepted、pin 已注册>
只做这些：<该任务 deliverables 与 steps>
不许做：改图纸、改账本以外的事实、commit、自行判断停不停；遇缺口只 propose(repair|fix-only|continue)
出口证据：<cases 编号 + 命令 + 收据路径>
回报格式：结论 / 证据 / 偏离与理由 / 未决
```

## 9 裁定记录（R0 前）

1. ~~新里程碑 id~~ **已定：M5B**（2026-11-09）。
2. ~~`#02`~~ **已定 A**：扩 REQ-115 + AC-141；DRW-0016 按特例等到 M6 重钉（§4.1）。
3. ~~`#04` 承载缺口级别~~ **已定：warning**（2026-11-09）。
4. 6 处 AC 收紧随 M6（rev30），不回到 M5B。
5. ~~探针~~ **已跑**：`dispatch/M5B/probe/report.md`（15 图 × 8 判据，只读）。
6. 施工协议：督导派工 / worker = 新 DSH 会话 / reviewer = codex `gpt-6-astra` high（§2）。
7. **R1 已完成（2026-11-09）**：seq214/215/216；四轮评审 v4 pass；全量 2418 OK；
   详见 `dispatch/M5B/R1/report.md`。下一步 R2：出 DRW-0017（`drawing@7`）并派工。
