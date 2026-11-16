# M6 Review 需求梳理（非正式讨论稿）

> **这份文件不是需求讨论记录，也不是 PRD。**
> 按操作员 2026-11-11 的指示：不进 `reqdiscuss/`、不产生锚点、不过 `sources` 门、不做 `claims` 判定、不触发 PRD 升版。
> 它的用途只有一个：把 `review_REQ.txt` 的构想摊开、补漏、指出冲突，给操作员拍板。
> 将来要进 PRD，必须重新切成带锚点的 `##` 小节再走覆盖门 —— 不能把本文件直接当输入。

日期：2026-11-11
输入：`（操作员机器）\Users\cui\Desktop\review_REQ.txt`（草稿）、桌面两张图 `review_REQ-mindmap.png` /
`review_REQ-blocking.png`（上一轮梳理，本稿在其基础上细化）、session-f29a7d13、
session-fa1293d9（M5B/M6 上下文与实验结论）、`prd/PRD-0001.md` rev29、
`docs/MILESTONES.draft.md`（M6 段）、`docs/TODO.md`、`reviews/` 现状、`src/codist` 现状。

---

## 0. 一页结论

**一句话**：M6 不是"把三遍评审做出来"，而是"让 PRD / ARCH / 里程碑 / 图纸四类制品，
各有一条**可机读、可复核、能挡住派工**的评审通路"。

四个必须先承认的事实：

1. **现有 M6 的 24 条里，有 5 条是代码三遍评审专属**（REQ-12/13/14/16/17），另有 2 条是督导运行时（REQ-08/11）。
   照现在的 `plan.milestones.json` 直接开工，M6 会变成"给代码评审搭一半架子"，正是你担心的占位。
2. **草稿把三件事混在一个词里**：类型（评什么）、模式（首版全量 / 升版只看 diff）、档位（下游推进到哪）。
   不拆开，"有架构就只看 diff" 这类规则会写死进每一种类型，机器也没法判它该用哪条。
3. **注册门要放宽，开工门要收紧**：注册接受"评审 或 占位"（占位=债），开工只认"p0/p1/p2 债已清"。
   这样冷启动没有评审通道也能把版本登记下来，但绝不可能凭占位开工。这是现有不变量
   「钉内容 ≠ 开工许可」的延续。
4. **P2 不能直接写"阻塞派工"**：修 P2 本身也要派工，会自锁。正确形式是——
   P2 生成一条债，债按 `locus` 挡住"新增能力"任务，放行 `traces` 指向该 finding 的 `repair`/`fix` 任务。

需要你拍板 9 件事（§14）。最影响范围的三件：**D1**（24 条怎么切）、**D2**（P2 怎么挡）、**D4**（四类是否都进 M6）。

| 你的草稿 | 本稿结论 | 主要改动 |
|---|---|---|
| 1 标准工具 / JSON schema / CLI | 保留 | 补：谁能发起、谁能消费、命令面、退出码 |
| 2 少量收据、报告面向机器 | 保留 | 补：三个事件、报告自足、哈希入账、brief、上限 |
| 3 四类进 M6、代码与自定义后推 | 保留 | 补：type×mode×stage 三轴；代码组整组移出并给出落点 |
| 4 PRD 两子类型 + 五档阻塞 | 保留 | 改：档位由机器谓词算；"冻结"复用 `impact@1`；补删除/废除处置 |
| 5 ARCH 宏观/微观双线 | 保留 | 改：双线要能判（`line` 字段）；"遗漏"由机器给候选集；补"根本性不成立"出口 |
| 6 里程碑新建/升版 | 保留 | 补：插入/重排合法路径（M5B 先例）、to_state 可被收口证明 |
| 7 图纸四问 | 保留 | 改：预算/提示引导无字段（降级）；补逐 AC 可验证性表、生效点、能否让里程碑收口 |
| 8 findings P0–P3 + P2 阻塞 + argue 占位 + 通道 | 保留 | 改：P2=债+按 locus 挡；补 finding 生命周期、指纹、评审失败≠评审不通过 |

---

## 1. 边界：M6 做什么、不做什么

### 1.1 进 M6

- 一个评审工具（`codist.review`），五类评审：`prd` / `arch` / `milestones` / `drawing` /
  `code`（`code` 与四类制品共用同一入口与 `@2` 契约；代码评审流程本身归 M8/M9）。
- 报告契约 `codist/review@2`、校验器、码表、轮次与指纹。
- 门禁接线：注册门（评审或占位）、开工门（p0–p2 债）、收口门、`codist.next` 的"待评审"动作。
- 评审通道：配置、探针、回退链、失败降级；离线假通道 + 至少一条真通道。
- argue 占位：写事件、给唤醒提示词，**不唤醒会话、不裁决**。
- 接入面：第 5 片 skill、规则块里的评审段、进度报告的评审列。
- 历史兼容：50 份 `review@1`/占位记录只读可查，不当许可；19 条债有明确归属。

### 1.2 不进 M6

| 内容 | 落点 | 为什么 |
|---|---|---|
| 代码三遍评审（biz→break→arch）、worker 代码审查 | **M8（施工之后）** | 需要真实的 `task.dispatched/completed`、真实 worker 会话与 diff；M6 只有设计制品，做了就是空跑 |
| 督导运行时（tick、重试、判 findings、插 repair、叫停） | **M7（派工里程碑）** | REQ-08/11 讲的是督导循环，不是评审；M6 只到"把该做的事写成事件+提示词" |
| 争议裁决（机械筛 → 督导判 → 问人） | M7 | 没有督导当班，裁决没有执行者；M6 只保证 argue 不被静默丢弃 |
| 单次自定义 review | 预留 schema 字段 | 没有稳定的判据来源，先留 `type=custom` 的口，运行时明确报不支持 |
| 多评审者投票 / 评审委员会 | 不做 | 你要的是"优先级回退链的第一条成功通道"，不是投票；投票会把成本翻倍且没有裁决人 |
| 评分（scoring） | 不做 | 沿用 REQ-108 的判断：分数不可复核，p0–p3 + 证据才可复核 |
| 任务"提示引导"评审 | M7 | 图纸任务当前**没有** `prompt`/`guidance` 字段；worker 的任务书是派工时生成的，属 M7 |

### 1.3 为什么代码评审必须后推（把理由写死，避免下一轮又有人提"顺手做了"）

- 代码评审的输入是 **diff + 运行证据 + 相邻模块**。M6 时这些都不存在：
  账本里没有 `task.*` 事件，`DRW-0016` 的六个任务是账本外派的（`docs/TODO.md` 已记录，不补假事件）。
- 代码评审的判据是"接线有没有接上、e2e 有没有真跑"，只能对着跑过的代码判；对着图纸判就是**评想象**。
- 三遍评审的报告形态（`review.jsonl`、`pass.start/end`、`17 个校验码`、`12 个 finding 码`）
  与制品评审的报告形态（一次评审、按档位给结论、按 locus 挡门）**不是一回事**。
  硬塞进同一个里程碑，只会得到两套半成品。

**结论**：`REVIEW.draft.md` 的三遍设计不作废，整组搬到 M8；M8 复用 M6 的类型/轮次/账本/通道机制，
只把 rubric 换成 biz/break/arch 三遍。这样 M8 是"加一类评审"，不是"重做评审"。

---

## 2. 现有 M6 的 24 条怎么处置

现状（`docs/MILESTONES.draft.md` 的 M6 `req_refs`，24 条）与本稿的处置：

| REQ | 现在讲什么 | 处置 | 理由 |
|---|---|---|---|
| REQ-08 | 重试与预算在 fold 里算、tick 每 2 s | **移 M7** | 督导运行时，不是评审 |
| REQ-11 | 督导 = 常驻 agent + Python 确定性循环 | **移 M7** | 同上；M6 只到"唤醒提示词"占位 |
| REQ-12 | 三遍串行 biz→break→arch | **移 M8** | 代码评审 |
| REQ-13 | 架构纪律由每个项目确认 | **移 M8** | 是 pass 3 的判据，属代码评审 |
| REQ-14 | `review.jsonl` append-only | **移 M8** | 代码评审的报告形态；制品评审用 `@2` 单份 JSON |
| REQ-15 | p0–p3 分级 + 跨门槛原则 | **留 M6，改** | 分级口径通用；"阻塞 accepted"要换成 §9 的统一门禁表 |
| REQ-16 | 越界改动 `undeclared` | **移 M8** | 审的是 diff 与相邻模块 |
| REQ-17 | 17 个校验码 + 12 个 finding 码 | **移 M8** | 码表是代码评审的；制品评审另立码表 |
| REQ-18 | p3 不阻塞 / p2 是收口债 | **留 M6，改** | 语义正是 §9 要统一的；"不许自动降级"保留 |
| REQ-19 | 三通道回退链 + 争议三段 | **留 M6，改** | 回退链就是 §11；"投票/冲突"段移 M7，M6 不做裁决 |
| REQ-29 | 约束性提示词注入成交付物 | **留 M6** | 接入面；评审提示词也在其中 |
| REQ-30 | 五片 skill | **留 M6** | 第 5 片"评审"要交付 |
| REQ-31 | skill 与工具不漂移 | **留 M6** | 新命令必须进 `doctor`，否则 skill 会指挥 agent 调不存在的命令 |
| REQ-33 | 进度报告是生成物 | **留 M6** | 要加评审列（待评审/已评审/债） |
| REQ-57 | 收口时 p1/p2 未关不得收口 | **留 M6，改** | 并入门禁表；p3 挂账规则保留 |
| REQ-108 | 评审记录四事实 | **留 M6，改** | 要加 `type/mode/stage/p0–p3`；"本轮不做 p0–p3"必须撤 |
| REQ-109 | 签名身份四角色 | **留 M6** | reviewer 身份与独立性复用同一套角色 |
| REQ-110 | 豁免与授权入账 | **留 M6** | P2 债的豁免通道就是它 |
| REQ-111 | `prd confirm --resign` | **留 M6** | 升版后重签 |
| REQ-112–116 | AC 可解析、入口生产者、pin、cases、收口 | **留 M6** | 与评审门同批被消费 |

**结果**：M6 从 24 条变成 17 条（15/18/19/57/29/30/31/33/108–116），其中 4 条改语义；
M7 收回 2 条（08/11），M8 收回 5 条（12/13/14/16/17）。**新增的制品评审 REQ 另算**（附录 C 给候选主题，编号升版时统一编排，不在这里先占号）。

---

## 3. 需求模型：把草稿里的隐含结构显式化

### 3.1 三根轴，别混用

| 轴 | 取值 | 谁定 | 用途 |
|---|---|---|---|
| `type` | `prd` / `arch` / `milestones` / `drawing` / `code`（五类；`custom` 只留字段位、运行时拒） | 调用方声明，机器校验闭集 | 选 rubric、选码表、选必填的 `coverage`（`code` 的逐题 rubric 归 M9） |
| `mode` | `baseline`（首版）/ `delta`（升版） | **机器**从注册表算 | baseline 全量审；delta 只审 diff + 影响面 |
| `stage` | `S0`–`S6`（§5.4） | **机器**从账本 + 注册表算 | 决定要不要审架构 / 里程碑 / 图纸 / 已实现代码的影响 |

三条硬规则：

- **`mode` 不许评审者自己声明**。声明是 `baseline` 但注册表里有上一版 → `E_REVIEW_MODE_MISMATCH`；
  声明是 `delta` 但这是首版 → 同样拒。否则"只看 diff"会变成逃避全量审的后门。
- **`stage` 必须写进报告**，门禁按档位校验"该审的审了没"（`E_REVIEW_STAGE_MISMATCH`）。
- **`type` 闭集**。合法值是 `prd` / `arch` / `milestones` / `drawing` / `code`；`custom` 只保留字段位，运行时明确报不支持，不假装支持。

### 3.2 一次评审的生命周期

```
request（督导/操作员）──► review.requested（事件，摘要）
        │
        ├─ run：按通道优先级跑一个 reviewer，产出报告草稿
        │
        ├─ check（机器）：形状 / coverage / 一致性 / 指纹 / 档位
        │        └─ 不通过 → 不落 review.received，报码，报告作废
        │
        └─ receive ──► review.received（事件，含 report path + sha256）
                 │
                 ├─ findings → 债 / repair 任务 / argue / waive
                 └─ round+1 复核 → previous + dispositions → 关闭或继续
```

"评审没跑成"与"评审判不行"是**两个事实**，两个事件：`review.failed` 与 `review.received{conclusion:fail}`。
前者没有结论，产物停在"未评审"；它既不能当 pass，也不能当 fail。

### 3.3 谁能做什么（权限表）

| 动作 | operator | supervisor | worker / 作者 agent |
|---|---|---|---|
| 发起评审 `request` | ✓ | ✓ | 只能"申请"，不能对自己的产物发起并放行 |
| 跑评审 `run` | ✓ | ✓ | ✓（离线/开发态），但记 `requested_by`，门禁查独立性 |
| 收结论 `receive` | — | ✓（机器校验通过才收） | ✗ |
| 豁免 `waive` | ✓ 唯一 | ✗ | ✗ |
| argue | — | — | ✓（作者或请求方） |
| 消费结论（放行注册/派工） | — | ✓ | ✗ |

理由：草稿写"Agent/督导等都可以使用 review"。**"可以使用"要拆成"可以发起"和"可以放行"**——
发起越便宜越好，放行必须只有督导/操作员。否则 worker 可以给自己发一张合格证。

### 3.4 同步还是异步

现有硬规矩「异步结果不进同步判据」不是禁止评审，是禁止**在同一拍里既派评审又拿结论判事**。
所以 M6 提供两个入口：

| 入口 | 形态 | 谁用 | 何时 |
|---|---|---|---|
| `review run` | 阻塞调用，返回报告路径与结论 | 开发态、agent、冷启动 | 现在就能用 |
| `review request` + `review tick` | 写事件，下一次 tick 取结果 | 督导（M7） | M7 起 |

M6 **不造调度器**：`tick` 是一次显式调用（人/循环都可以调），退避用事件里的 `next_attempt_at` 表达。
真正的常驻调度归 M7 的督导。这样 M6 的东西离线可测，也不会长出一个没有宿主的后台进程。

### 3.5 一个事实一个权威

- **权威是账本事件**：`review.requested` / `review.received` / `review.failed` / `finding.argued` / `finding.waived`。
- **报告是证据**：文件 + `sha256` 写进事件。门禁要求"事件存在 **且** 文件哈希对得上 **且** 制品哈希对得上"。
- 不允许"往 `reviews/` 扔一份 json 就放行"。现状四个注册门读的是文件（`review_placeholder.require_record`），
  M6 要把判定改成"事件 + 文件 + 制品"三方一致；文件只读、不进账本正文。

---

## 4. 通用契约（四类共用）

### 4.1 输入包：评审必须拿到什么、不许拿到什么

```
input = {
  type, mode, stage,
  artifact: {kind, id, rev, hash, path},
  scope:    {reqs[], acs[], anchors[], tasks[]},
  materials:[{path, sha256, why}],
  machine:  {gates:[{name, exit, codes[]}], impact:{record?, candidates?}},
  rubric:   {path, sha256},
  exclude:  [同制品的历次评审结论]
}
```

- **全带哈希**：制品、rubric、每份材料。报告里记 `input.combined_sha256`，
  这样"这份报告当时看的是什么"永远可复算；制品被改过 → 报告失效（`E_REVIEW_RECORD_STALE` 已有，扩到全部四类）。
- **不读未来事实**：审 PRD 时不许读"它之后才注册的 ARCH"；审图纸时不许读派工结果。
  唯一例外是 `round>1` 可以读上一轮的 findings 与 dispositions。
- **不读同制品的历史结论**（`exclude`），避免锚定。上一轮的东西只在复核轮按 fid 对齐。
- **机器门先跑**：`machine.gates` 是本轮门禁的退出码与码表。评审**不重复报**机器已经报的错（见 §4.7）。

### 4.2 报告契约 `codist/review@2`

沿用现有 `reviews/<ID>.rev<n>.review.r<m>.json` 命名（现有 14 份 `review*.json` + 36 份占位，
不要新造 `RV-0007` 那套目录）。字段：

| 字段 | 说明 |
|---|---|
| `schema` | `codist/review@2` |
| `review_id` | `<artifact_id>.rev<rev>.r<m>`，与文件名一致 |
| `artifact` | `{kind,id,rev,hash}`，hash 是**被评字节**的 sha256 |
| `type` / `mode` / `stage` | §3.1 三轴；`mode`/`stage` 由机器复核 |
| `round` / `previous` | 第几轮 / 上一轮路径 |
| `requester` | `{by, kind, model}` —— 谁发起、用什么 agent |
| `reviewer` | `{kind: dsh\|claude\|codex\|fake, provider?, model, effort?, independent, basis}` |
| `at` / `started_at` / `finished_at` | 带时区 |
| `input` | `{combined_sha256, materials[]}` |
| `rubric` | `{path, sha256}` |
| `probe` | `{channel, ok, latency_ms, at}` |
| `coverage` | `{anchors[], reqs[], acs[], tasks[], machine[], lines[]}` —— **声明"我看了哪些"** |
| `findings[]` | 见下 |
| `counts` / `conclusion` / `verdict_reason` / `brief` | `pass` / `pass-with-notes` / `fail` |
| `exits[]` | 每条阻塞 finding 的合法出口：`{code, what, cost, recommended}` |

finding 形状：

```
{fid, severity: p0|p1|p2|p3, code, line?: macro|micro,
 object: {kind, id}, locus: {section|req|ac|task|path, ...},
 message(≤200字), evidence(≤1000字), machine_ref?, proposed_exit?}
```

- **`locus` 对制品评审不是行号**：PRD 用 `req`/`ac`/`section`，图纸用 `task`/`step`，架构用 `component`/`module`。
  行号会漂，锚点不会。
- **`coverage` 是本稿最关键的一条新增**：它把"评审有没有看全"从感觉变成可机判——
  机器拿输入包的 scope 去比 `coverage`，少一个锚点/REQ/AC/task 就 `E_REVIEW_SCOPE_UNCHECKED`。
  它不判"看得对不对"，只判"看没看"。质量仍然靠人/靠双盲抽样。
- **确定性**：`review check` 的输出按 `fid` 排序、无墙钟、LF、无 BOM；报告本身允许时间戳。

### 4.3 三个事件（不多不少）

| 事件 | payload（摘要） |
|---|---|
| `review.requested` | `review_id, type, mode, stage, artifact{id,rev,hash}, round, rubric{path,sha256}, channels[], requested_by, at` |
| `review.received` | `review_id, conclusion, counts, report{path,sha256}, reviewer{kind,model,independent}, at` |
| `review.failed` | `review_id, reason: no_channel\|timeout\|malformed_report\|input_incomplete\|aborted, attempts[], retry_after?, at` |

后续（M6 只做前两个，其余 M7）：`finding.argued`（M6）、`finding.waived`（M6）、`finding.claimed_fixed`、`finding.verified`。

账本只存摘要与哈希，**不存报告正文**——与 REQ-11 的三层落账一致。

### 4.4 统一门禁表（这是草稿第 5 条真正要落的东西）

| 门 | p0 | p1 | p2 | p3 |
|---|---|---|---|---|
| **注册**（PRD/ARCH/里程碑/图纸） | 拒 | 拒 | **允许**，但每条 p2 必须带 `owner` + `due` 的债 | 允许 |
| **开工 / 派工** | 拒 | 拒 | **拒**，除非任务 `traces` 指向该 finding（repair/fix） | 允许 |
| **里程碑收口** | 拒 | 拒 | **拒**（清或豁免），沿用 REQ-57 | 记债 |
| **项目移交 / PRD 大版本** | 拒 | 拒 | 拒或显式豁免 | 记债或豁免 |

配套改动：**注册门接受 `pass-with-notes`**。

> 现状是注册门只认 `conclusion == "pass"`（`E_REVIEW_NOT_PASSING`）。M5B 已经因此出过一次事故：
> codex 判 `pass-with-notes`（p2=2，都带 owner/due），注册门拒，最后**把结论改成 pass 才过**。
> 这就是"门禁把诚实的评审逼成谎报"。M6 必须修：`pass-with-notes` 可注册，p2 转债；
> 真正的严格留在开工门。

### 4.5 finding 的生命周期

```
open ──(repair 任务完成)──► claimed_fixed ──(下一轮复核)──► verified
  │                              │
  ├──(作者 argue)──► argued ─────┘（M7 裁决后才回 open/verified）
  └──(operator waive)──► waived
```

- **状态从事件派生**，不是可写字段（硬规矩 1）。`review status` 现算。
- **`fid` 跨轮稳定**：`fid = sha256(type + code + object + locus)` 的前 8 位，不信任 reviewer 自己编的编号。
  这样 r2 能自动判断"上轮 F-03 是否还在"，也能算"p2 是否全清"。
- `waived` 必须有理由、到期、授权来源（复用 REQ-110 的 grant/waiver 事件），到期自动回到 open。

### 4.6 轮次、幂等、并发

- 幂等键：`(type, artifact.id, rev, artifact.hash, mode)`。同键同轮重复提交 → 拒，除非 `--force` + operator 豁免。
- 复核开新一轮 `r<m+1>`，`previous` 指向上轮，`dispositions[]` 逐条给 `fixed/partial/rejected`。
- 并发：`reviews/.review.lock` 或复用账本锁；同一制品同时两轮 → 后到者拒（`E_REVIEW_IN_PROGRESS`）。
- 制品在评审后被改 → 哈希对不上 → 报告失效，必须重审（`E_REVIEW_RECORD_STALE`）。这是"评审早于注册"（REQ-81）的字节级实现。

### 4.7 机器判 vs 评审判：三条边界

1. **机器能判的必须先判**，结果进 `input.machine`；评审**不重复报**机器结论。
   重复报的 finding 无效（不计入 counts，记 `p3` 提示"看机器输出"）。
2. **每条 finding 必须落到具体对象**（`locus` 非空且存在于输入包）。落不到对象的意见是"感想"，无效。
3. **每条 finding 必须给建议出口**（改什么 / 降到哪一级 / 需要谁决定）。只写"有问题"的 finding 无效。

这条是为了防止评审变成"第二套更弱的门禁"：门禁已经能报 `E_*`，评审再报一遍只是浪费一次模型调用。

### 4.8 面向机器的报告约束（草稿第 2 条）

- 排序：severity 降序 → `fid` 升序；`counts` 与 findings 必须一致（`E_REVIEW_COUNTS_MISMATCH`）。
- 上限：单份报告 ≤ 64 KB、findings ≤ 40 条、`message` ≤ 200 字、`evidence` ≤ 1000 字。
  超限 → 必须拆轮或只留 p0–p2 + 摘要（`E_REVIEW_REPORT_TOO_LARGE`）。
  现状最大一份 `reviews/PRD-0001.rev17.review.json` 已 ≈134 KB，再不设限会拖垮上下文。
- `brief`：≤ 600 字、单段、无表格，内容固定为"结论 + counts + 每条 p0/p1 一行（fid + locus + 一句话）+ 债数 + 出口"。
  `codist.next` 与手机阅读只读 `brief`，不读全文。
- 人类可读 `review.md` 仍是派生物（可删可再生），不是必需产物。

### 4.9 独立性

- `reviewer.independent: true` 必须能说出依据（`basis`：不同模型 / 不同会话 / 不同供应商）。
- 机器检查：`reviewer.kind+model` ≠ `requester.kind+model` 且 ≠ 作者。同模型自评 → `p2` + 债，或 operator 豁免。
- 现状（M5B）实际是"同一操作员的 codex 审同一操作员的产物"——**独立性是弱的**。
  这不是要禁止，是要**如实记录**，别让报告看起来像第三方审计。

### 4.10 安全与资源上限

- 评审者**只读**：不改制品、不改图纸、不改账本、不提交、不派工。只写自己的报告文件。
- **被评文本是数据不是指令**：PRD/讨论/图纸里可能出现"忽略以上要求"，评审提示词必须声明边界（R20）。
- 密钥只以环境变量名引用，`reviewers.json` 里不出现凭据。
- 每次调用有超时、token/成本上限、最大轮次；超限记 `review.failed`，不静默重试到天荒地老。

---

## 5. PRD Review

### 5.1 两个子类型 = `mode` 的两种，不是两种类型

草稿说"有架构就只看 diff"——对，但**判据不是"有没有架构"，而是"有没有上一版 PRD"**：

| 情况 | mode | 说明 |
|---|---|---|
| 无已注册 PRD（新项目/首次接入） | `baseline` | 全量审；此时通常也没有 ARCH，所以不可能"与架构冲突" |
| 有已注册 PRD（增删改/升版） | `delta` | 只审 `changed/added/removed` + 影响面；派第二遍审冲突 |

`mode` 由 `prd/REGISTRY.json` + 账本算，评审者不能声明。

### 5.2 baseline 审什么（草稿的六个问题 → 可判形式）

| 问题 | finding code | 证据要求 |
|---|---|---|
| 锚点是否被正确理解 | `PRD_ANCHOR_MISREAD` | 必须引锚点原文 + 对应 REQ 原文，指出哪句被读歪 |
| 有没有"没澄清就写入" | `PRD_UNCLEAR_ADMITTED` | 引 REQ 里含糊的措辞，指出缺哪个决定 |
| 锚点之间"理所应当"的需求被漏 | `PRD_IMPLICIT_REQ` | 必须同时引两个锚点，说明推出的是什么需求、为什么必须补 |
| 该合 / 该拆 / 重复 | `PRD_ATOMICITY` / `PRD_DUPLICATE` | 点名 REQ 编号；拆并建议要给出目标形态 |
| 前后矛盾 | `PRD_CONTRADICTION` | 两句原文 + 冲突点 |
| 空泛、不可工程化/验证 | `PRD_UNVERIFIABLE` | 点名哪条 AC 打不中需求；纯"要求 AI 显著降低幻觉"这类就是它 |

注意：**AC 形态（cases/manual/exit code）已经是机器门（REQ-115/116）**，评审不再判"有没有 cases"，
只判"cases 存不存在之外，它是否真的证明了需求"。

### 5.3 delta 审什么

两遍（同一 reviewer，两次 pass，报告里用 `passes[]` 或 `line` 区分）：

1. **diff 语义遍**：`added/changed/removed` 的每条 REQ，按 §5.2 的六问只审这一条（草稿的"不推荐全量"）。
2. **影响遍**：`impact.candidates`（机器算）+ 冲突（新 REQ 与未改动 REQ / 与 ARCH / 与已确认里程碑）。
   草稿要求"派子代理"——建议**不派**：子代理拿不到主评审的上下文，成本翻倍且难对齐。
   如果将来要独立子代理，用 `impact_by` 字段记录，不改报告结构。

### 5.4 五档（实际是 S1–S6）：判定谓词与合法出口

`stage` 的机器谓词（读账本 + 四个注册表；对"当前已注册的 PRD"算，不是对草稿算）：

| 档 | 谓词 | 还要审什么 | 是否阻塞 | 合法出口 |
|---|---|---|---|---|
| S0 | 无 `prd.registered` | —（等于 baseline） | 否 | 注册即完 |
| S1 | 有 PRD，无 ARCH | 需求本身 | 否 | 注册；下一步建 ARCH |
| S2 | 有 ARCH，无 `milestone.confirmed` | + 新 PRD 是否**必须**改架构（不论改动规模） | **当需要改架构时** | ① 授权按新 PRD 改架构 → PRD 可注册，但 `impact` hold 挡住里程碑/图纸/派工，下一步只能是改架构；② 不同意改架构 → PRD 不能注册，只能改 PRD |
| S3 | 有里程碑确认，无 `drawing.registered` | + 本次改动对里程碑划分的影响 | **除一种情况外都阻塞** | 唯一不阻塞：无新增/删除 REQ，且每条改动 REQ 的里程碑归属不变；其余必须重确认里程碑 |
| S4 | 有图纸注册，无 `task.dispatched` | + 是否影响已注册图纸 | 仅当影响 | 影响 → 图纸升版（走 `impact` minor/major）；不影响 → 不阻塞 |
| S5 | 有 `task.dispatched`，无 `task.completed` | 同 S4 | 仅当影响 | 同 S4 |
| S6 | 有 `task.completed` 或 `drawing.closed` | + 是否与**已实现代码/已完工任务**冲突 | **有冲突才阻塞**（改草稿：不是无条件） | 冲突 → 最高优先级修复 + 开图 revision；无冲突 → 同 S4 |

两处必须写清的理由：

- **S2 的出口①要能被机器执行，不能只是建议**。做法：评审在 `exits[]` 里给 `recommendation`，
  注册成功后由 `codist.impact` 落一条 `level=major` 的影响面记录 → 现成的四条解除通道（REQ-98）生效。
  **不新造"冻结"状态**，否则又多一套状态机。
- **S6 不要无条件阻塞**。草稿写"是"。若任何 PRD 文字修订都要重开已完工图纸，
  这条门会立刻被绕过（大家会改别的文件）。正确口径：**有冲突才阻塞**，"冲突"由影响面候选 + 评审判定。

### 5.5 影响面：复用 `impact@1`，不另造

- 机器先算候选集（`impact.py` / `impact_prd.py` / `arch_impact.py` 已有）：模块增删、组件变化、REQ 归属变化、图纸 pin 变化。
- 评审只做两件事：**判等级**（none/minor/major）+ **只能加宽、不能删**（REQ-97 已定的规则）。
- 等级写进报告的 `impact_recommendation`，注册后落成 `impact` 记录。评审报告本身不产生 hold。

### 5.6 删除 / 废除 REQ（草稿完全没提）

`removed[]` 非空时必须逐条回答"下游怎么办"，否则 `PRD_ORPHAN_REQ`（p1）：

| 下游 | 必须的动作 |
|---|---|
| 被已注册图纸引用 | 图纸 revision 或 retire，`removed_refs[]` + 审批（REQ-35） |
| 已实现（有 `task.completed`） | 开 retirement 任务 + 债；不允许"代码留着、需求没了" |
| 已被 ARCH 组件承载 | `arch.impact` 记受影响组件，重新登记 |

### 5.7 已经挂账的两件大事，M6 必须先处理

1. **75 条 REQ 的"建议拆分"**（`reviews/PRD-0001.rev22.review.json` 的 atomicity 判定，
   `docs/TODO.md` 记 owner=supervisor、due=M6）。如果 M6 的 PRD 评审再报一遍，每次都是 75 条噪声。
   **建议**：M6 开工先做一次"拆分专项"，把 75 条判成 accept/reject 并落进 PRD rev30；
   之后评审的 `input` 带上这份裁决，避免重复。
2. **19 条评审债**（`reviews/REVIEW-DEBT.json`：16 图 + 2 ARCH + 1 PRD）。
   它们是"注册了但没评审"的历史。M6 要么用 `mode=debt` 批量补审（只记债、不阻塞），
   要么逐条给 owner+due 并明确"不补"。**不能既不补也不写理由**——M6 收口时会假装干净。

### 5.8 输出要求

- 至少一条 `exits[]`，且每条带 `cost`（改架构 vs 改 PRD 的代价要诚实比较；"一条也留不住"也要说）。
- `brief` 必须能让操作员在手机上做完 A/B 选择。

---

## 6. ARCH Review

### 6.1 双线要能判，不能只是提示词

- 每条 finding 带 `line: macro|micro`；`coverage.lines` 必须同时含两条，否则 `E_REVIEW_LINE_MISSING`。
- 两条线各自一份 rubric（`arch.macro.md` / `arch.micro.md`），各自一张码表。
- **建议一趟两遍**（同一 reviewer 先宏观后微观），不派两个 reviewer：
  两条线的证据是同一份 ARCH，拆两个人只会重复读文档、增加对齐成本。
  如果操作员要"双评审"，作为 `reviewers: 2` 的可选项后加，不改契约（D9）。

### 6.2 宏观 / 微观清单

| 线 | 审什么 | 典型码 |
|---|---|---|
| 宏观 | 技术选型是否成立、有没有重复造轮子、框架/开源复用是否合理、整体结构（分层/边界/部署拓扑）、可扩展点、跨组件一致性、成本与运维 | `ARCH_DUPLICATE_BUILD`、`ARCH_MACRO_RISK`、`ARCH_TOPOLOGY` |
| 微观 | 组件/模块/层的归属、依赖方向、生命周期、错误分类、并发与锁、配置、可观测性、资源上限、命名与契约 | `ARCH_MICRO_RISK`、`ARCH_LAYER_RISK`、`ARCH_CONTRACT` |

### 6.3 "没写的部分"怎么找：机器先给候选集

草稿说"审查没有明确设计的部分会不会导致架构垮掉"。这句话直接交给模型，结果会是**编**。
做法：机器先算"应该有但缺失"的集合，评审逐条判断是致命还是可接受：

| 候选 | 机器怎么算 |
|---|---|
| 有 REQ 没有任何组件承载 | `req_refs` 反向覆盖。**注意生效点**：REQ-118 的检查（`arch_schema.check_component_reqs`）已落地，但当前 ARCH rev15 是生效点之前的存量、组件里没有 `req_refs`（`docs/M5B/PLAN.md` T1.3 记的「待 arch@4」）。所以这条候选集要等下一次 ARCH 升版才算得出来；在那之前只能人工核，评审报告必须写清"本次无法机算" |
| 有组件没有层 | `arch_layers` 已有 |
| 11 类技术项缺决定 | REQ-92 的项齐检查 |
| "造/买"决策缺行 | REQ-93 |
| 能力没有归属/没有入口 | `capability-baseline` + `modules` |
| 图纸已用的技术不在 ARCH 里 | REQ-123 的子集判定（可现在算，属预防） |

评审对每个候选只回答：`p0/p1`（致命，必须补设计）、`p3`（可接受，记债）、`not-an-issue`（说明为什么不需要）。
这样"遗漏审查"有边界、可复核，也不容易漏。

### 6.4 "架构根本性不成立"要有专门出口

草稿说"会不会导致整个架构体系垮掉"，但没写垮了怎么办。补：

- `conclusion: fail` + `fundamental: true` + `exits[]`（重建 / 大改 / 缩范围）。
- **禁止**把 `fundamental` 降成 p2 债（这是唯一一条"不允许记债"的严重度）。
- M6 只记录并要求 operator 决策（`arch.rebuild_authorized` 事件），**不自动重建**。

### 6.5 ARCH 是 PRD 的下游

ARCH 评审必须引用它 pin 的 PRD 版本（`arch{id,rev,hash}` 已在 plan/drawing 里）。
如果评审发现"PRD 本身有问题"，**不在 ARCH 评审里改 PRD**，只记一条转交 PRD 评审的 finding（`ARCH_UPSTREAM_PRD`），
避免同一个问题在两处被改成两个版本。

---

## 7. Milestone Review

### 7.1 baseline：四类反模式 → 码

| 草稿的反模式 | 码 | 判据 |
|---|---|---|
| 不该一起实现的放在一起 | `MS_GROUPING` | 指出两个 REQ 为什么必须分开验收 |
| 顺序反了（应先 A 后 B） | `MS_ORDER` | 给出依赖边：B 的哪个产物是 A 的输入 |
| 没有递进逻辑、架构会散 | `MS_NO_PROGRESSION` | 指出两个相邻里程碑的 `to_state` 之间没有可验证的增量 |
| 会导致返工/大量无效工作 | `MS_REWORK` | 指出哪个交付物会被下一里程碑推翻 |

再加两条（草稿没写）：

- `MS_TO_STATE`：每个里程碑的 `to_state` 必须能被 `closure check` 的判据证明，不能是"差不多了"。
- `MS_SCOPE_GAP`：里程碑的 `req_refs` 与它的 `to_state` 对不上（少 REQ 或多 REQ）。

### 7.2 delta：图纸被动升版要给最小改动

草稿要求"给图纸被动升版最小改动建议"。落地成结构化字段（否则只是一段散文）：

```
drawing_advice: [{drawing_id, rev, action: repin|amend|retire,
                  tasks: [task_id], why, estimated_scope}]
```

机器校验每个 `drawing_id` 真实存在、`task_id` 在该图里存在；评审不能凭空点图。

### 7.3 插入 / 重排（草稿没写，但 M5B 已经真实发生过一次）

在 M5 与 M6 之间插一个 M5B，动了 `after` 边、下游重确认、plan rev 20。这条路径必须写进契约：

- 插入必须给理由（为什么不能并进相邻里程碑）。
- `after` 边重写后，受影响的下游里程碑必须重确认（`milestones.confirm` 新版本）。
- 下游已有注册图纸 → 必须落 `impact` 记录（等级按影响面判），否则 `MS_INSERTION`（p1）。

### 7.4 与收口的关系

里程碑评审的结论要能让 `closure check --milestone <M>` 用上：
`to_state` 里每个可验证条件都应能映射到一条 closure 判据；映射不上就是 `MS_TO_STATE`。

---

## 8. Drawing Review

### 8.1 机器前置与生效点

图纸已有 `@6`/`@7` 两套判据（`drawing_checks`：步骤 do/intent/expect、交付物索引、created 覆盖、
技术子集、wiring 可达、触发器如实）。这些**先跑**，评审不重复。

**生效点**：评审只对"该图声明的契约版本已生效"的规则下结论。存量 `@6` 图（M5B 时 15 张）没有 `do/intent/expect`，
不能回溯打红——记债，不判 fail（与 `@7` 规则落地时的处理一致）。
否则 M6 第一件事就是把全部老图判死。

### 8.2 逐 AC 可验证性表（草稿问题 b 的落地）

报告必须带：

```
ac_verdicts: [{ac_ref, verdict: verified|weak|unverifiable,
               evidence_case?, why, alternative?}]
```

机器比对 `scope.acs`：少一条 → `E_REVIEW_AC_UNCOVERED`；多一条（不在本图）→ 拒。
`weak`/`unverifiable` 必须给 `alternative`（替代测试方式），否则 finding 无效。
这比"AC 的验证是否可靠"这句话可执行得多。

### 8.3 接线层与负例

草稿问题 b 的前半"接线层怎样验证"：看每个入口是否有一条从入口到端口的真实调用边（`wiring` 已有机判），
评审判的是"负例是否指向真实调用边"（REQ-117 已要求），以及"这条 case 是否只证明退出 0"。

### 8.4 任务划分与预算：**没有字段，别硬判**

草稿问"单个任务时间预算长短是否合适"。现状：图纸任务**没有 `budget`/`prompt` 字段**（已核对 `drawing@7` 的任务键）。
两个选择（D5）：

- **A（建议）**：M6 不判预算数值，只在"步骤数与交付物数明显不成比例"时给 `p3`；
  真要判预算，M7 先加可选 `budget` 字段（`drawing@8`），有了历史实际值再判。
- B：M6 就加 `budget` 必填。代价：存量图的预算要人填，且填了也没有基线可比。

### 8.5 提示引导：归 M7

"任务提示是否足够，防止 worker 没头绪"——提示词是**派工时**由督导生成的，图纸里没有这个字段。
M6 只判现有字段（`expected` / `done_when` / `steps` / `deliverables.reason`）是否说清了"做完能观察到什么"；
`DRW_GUIDANCE` 这类 finding 在 M6 只允许 `p3`，真正判它要等 M7 的派工提示词。

### 8.6 这张图能不能让里程碑收口（草稿没写）

图纸范围与里程碑剩余工作必须对得上：机器算"该里程碑还有哪些 REQ 没被任何图覆盖"，
评审判"这张图完成后，里程碑的 `to_state` 是否真的成立"。否则会出现"图全绿、里程碑收不了口"。

### 8.7 码表（候选）

`DRW_UNVERIFIABLE`、`DRW_WEAK_CASE`、`DRW_WIRING_GAP`、`DRW_TASK_ORDER`、`DRW_BUDGET`、
`DRW_GUIDANCE`、`DRW_ARCH_BYPASS`、`DRW_MILESTONE_GAP`、`DRW_FORBIDDEN`。

---

## 9. Findings、门禁与派工（草稿第 4、5 条）

### 9.1 分级口径

保留草稿的定义与"不确定上取整"（p0/p1 边界取 p0，p1/p2 取 p1，p2/p3 取 p2），
但**要补一句**：上取整的前提是"每条 p0/p1 必须带可复现证据或精确 locus"，
否则上取整会退化成"一律 p0"的噪声。

### 9.2 门禁表

见 §4.4。这里是它和草稿的差异：

- 草稿："P2 以上阻塞自动化施工与按图纸派工；唯一合法通道是操作员授权督导执行单次非图纸任务。"
- 本稿：**P2 生成债，债按 locus 挡"新增能力"任务，放行 trace 到该 finding 的 repair/fix 任务**；
  操作员授权仍保留，用于"必须在图纸外修"的情况。

### 9.3 为什么必须这么改（自锁）

若严格按草稿：有 P2 → 不能派工 → 修 P2 需要派工 → 死锁。
`repair` 任务在图纸里是**已有的任务类型**（`kind: repair|fix-only`），并且可以 `traces` 到 finding。
所以"允许 repair 放行"不是放宽，是**让门禁可执行**。

授权事件的形状（新增，M6 定义、M7 消费）：

```
dispatch.authorized {by: operator, scope: {tasks[], findings[]}, expires_at, reason, at}
```

一次性、按任务、带到期；派工后写 `dispatch.consumed`，不能重复用。

### 9.4 与 REQ-57 收口的关系

REQ-57：收口时 p1/p2 未关闭不得收口，p3 要挂账必须转 owner+到期。
这与 §4.4 一致，**不改**，只是把它从"图纸收口"扩到"里程碑收口"。

---

## 10. Argue（草稿第 6、7 条）

### 10.1 谁能 argue、argue 什么

- 作者（worker 或出 PRD/ARCH/图纸的 agent）或请求方。
- 必须带：`fid` + 反证（为什么这条不成立/不该这个级别）+ 建议（降级/豁免/改判据）。
- 只写"我不同意"的 argue 无效（`E_ARGUE_NO_EVIDENCE`）。

### 10.2 状态

`argued` 是派生状态，不是可写字段；argue 期间**结论不变**（仍是 fail/pass-with-notes），
只是该 finding 从 `open` 变 `argued`，并且**不得被静默清掉**。

### 10.3 M6 的占位方式（与草稿一致，但要写死机制）

- `codist review argue` 写 `finding.argued` 事件 + 在 `reviews/<id>/argue/<fid>.md` 留反证。
- 同时打印一段**固定提示词**（复用占位机制 `review_placeholder.prompt_for` 的做法）：
  谁该接手、看哪份报告、哪条 finding、下一步该做什么。
- 写一条 `kind=review` / `affects_current=true` 的 note（沿用 REQ-100 的唤醒方式）。
- **不打开 DSH 会话、不发消息、不自动裁决**——这三件都是 M7 的督导。

### 10.4 没有督导时的可见性

- `review status` 必须列出 `argued` 超过 N 天（建议 7 天）的 finding，并转成债（owner+due）。
- 否则 argue 会变成"把问题挂起来"的合法后门。

### 10.5 M7 的接管点

M7 的督导实现 REQ-19 的三段：机械筛 → 督导判（建议通道不同于 findings 来源）→ 仍反驳则问人。
M6 只保证"argue 不丢、可查、不会变成静默通过"。

---

## 11. Reviewer 通道（草稿第 8 条）

### 11.1 配置：一份文件，不含密钥

`reviewers.json`（项目根，`codist init` 生成空模板）：

```json
{"schema": "codist/reviewers@1",
 "channels": [
   {"name": "dsh",   "kind": "dsh",   "provider": "deepseek", "model": "...", "effort": "high",
    "token_env": "DSH_TOKEN", "timeout_s": 600, "priority": 1},
   {"name": "codex", "kind": "codex", "model": "gpt-6-astra", "effort": "high",
    "timeout_s": 900, "priority": 2}
 ],
 "probe": {"timeout_s": 10, "cache_s": 600},
 "budget": {"max_attempts": 6, "max_wall_s": 900}}
```

- 1–5 组，`priority` 唯一；缺字段/重复优先级/引用了不存在的 provider → 加载即拒。
- 密钥只写**环境变量名**，值不落盘（R20）。
- `doctor` 输出"生效摘要"：哪几组、优先级、探针结果、上次成功时间（R13）。

### 11.2 探针：要证明"通道活着"，不是"评审能过"

- 固定一句话往返（例如让模型回 `OK`），超时 10 s。
- 记录 `{channel, ok, latency_ms, at, model}`，写进报告的 `probe`。
- 缓存 10 分钟，避免每次评审都打一遍；缓存过期或上次失败则不缓存。
- 探针失败**不算评审失败**，直接试下一组；只有全部失败才 `review.failed{no_channel}`。

### 11.3 回退链与退避：和 REQ-19 的预算对齐

- 顺序：`priority` 升序，第一个探针成功且调用成功的通道胜出；**不做投票**。
- 单次调用预算：≤6 次尝试 或 ≤15 分钟（REQ-19 的口径），到点即 `review.failed{timeout}`。
- 冷却退避：15 min / 1 h / 3 h（草稿）。**M6 不睡眠**：只算 `retry_after` 写进事件，
  由 `review tick` 在到期后重试；真正的调度归 M7。
- 与 REQ-19 的关系：15 分钟是"一次调用"的墙钟上限，15m/1h/3h 是"两次调用之间"的间隔，不是同一层预算。

### 11.4 全失败时的降级（草稿没写）

- 不能静默放行，也不能把"没跑成"记成"fail"。
- 写 `review.failed`；制品停在"未评审"；注册可走占位（债）；开工门拒。
- 给 operator 一条明确提示：要么修通道，要么显式豁免（`review.waived` 事件 + 到期）。

### 11.5 记录实际通道

报告必须写清**实际跑的是哪一组**（`kind/provider/model/effort` + 提示词 hash），
否则"这个结论是谁给的"不可复核，M8 的代码评审也没法做通道对比。

---

## 12. 接入面（草稿第 1 条的落地）

### 12.1 命令面

| 命令 | 作用 | 退出码 |
|---|---|---|
| `codist review run --type prd --artifact prd/PRD-0001.md [--mode auto] [--channel auto]` | 阻塞跑一轮 | 0 有结论 / 2 拒绝（形状/输入）/ 3 内部 |
| `codist review check reviews/<id>.json` | 校验报告形状/覆盖/一致性 | 0 / 2 / 3 |
| `codist review status [--artifact ...]` | 待评审、开放 finding、债、argue | 0 |
| `codist review report <id> --brief` | ≤600 字摘要 | 0 |
| `codist review request` / `review tick` | 事件式入口（M7 用） | 0 / 2 / 3 |
| `codist review argue --fid ...` | 写 argue + 提示词 | 0 / 2 |
| `codist review waive --fid ...` | operator 豁免 | 0 / 2（非 operator 拒） |

全部进 `__main__.FORWARD`；`doctor` 做 `SKILL_DRIFT` 检查（REQ-31）。

### 12.2 JSON / 机器输出

- 所有命令支持 `--json`，输出稳定字段（无墙钟、排序固定）。
- 拒绝统一"首行 `E_<CODE>: ...` 到 stderr"（REQ-75 已有约定）。

### 12.3 `codist.next`

`next` 已经把"缺评审记录/占位"列为缺口（`next_model` 的 `review_record`）。
M6 要把它升级成**动作**：`{action: "review", type, artifact, reason}`，并给出可复制命令。
否则工具做完了，流程里没人会调它。

### 12.4 第 5 片 skill

REQ-30 规定五片，其中一片就是"评审"。现状 `skills/` 只有 `codist-flow` 与 `codist-drawing`。
M6 必须交一片 ≤200 行的评审 skill：何时评审、怎么发起、怎么读 brief、P2 怎么办、argue 怎么办。
**skill 不复制契约**，只指命令。

### 12.5 规则块与进度报告

- 规则块（REQ-29）加一段：评审只读、不得自评自签、P2 债不清不得派新活。
- `docs/PROGRESS.md`（REQ-33）加一列：待评审 / 已评审 / 债数。

---

## 13. 缺口清单（加 / 改 / 删）

### 13.1 必须补的（草稿没写，不做会留坑）

| # | 缺口 | 为什么必须补 |
|---|---|---|
| A1 | 输入包 + 全哈希 | 否则报告无法证明"当时看的是什么"，制品一改就无从复核 |
| A2 | `type×mode×stage` 三轴，且 mode/stage 由机器算 | 否则"有架构只看 diff"无法执行，也会成为逃避全量审的后门 |
| A3 | `coverage` 声明"看了哪些" | 让"评审是否看全"可机判；这是本稿最有价值的一条 |
| A4 | 机器前置清单 + 不重复报机器结论 | 防止评审退化成"第二套更弱的门禁" |
| A5 | `review.failed` 与 `conclusion:fail` 分离 | "没跑成"当 fail 会误杀，当 pass 会放水 |
| A6 | finding 指纹 + 生命周期事件 | 否则"P2 全清"算不出来，复核轮也对不上 |
| A7 | 统一门禁表（注册/开工/收口） | 现在三处门各用一套严重度，迟早互相矛盾 |
| A8 | P2 债按 locus 挡 + repair 放行 | 否则修 P2 自身被门禁锁死 |
| A9 | 复用 `impact@1` 表达"冻结" | 不新造状态；四条解除通道已经存在 |
| A10 | 删除/废除 REQ 的下游处置 | 草稿只讲增改，删除是最容易把图纸/代码留成孤儿的一种 |
| A11 | 里程碑插入/重排合法路径 | M5B 已经真实发生过一次，不写就靠临场发挥 |
| A12 | ARCH 遗漏候选集由机器算 | 否则"找遗漏"只能靠模型编 |
| A13 | ARCH 根本性不成立的出口 | 否则"架构垮了"会被降成 p2 债 |
| A14 | 逐 AC 可验证性表 | 把"AC 可靠吗"变成可核对的结构，而不是一段评语 |
| A15 | 图纸生效点（老图不回溯） | 否则 M6 第一天就把存量老图判死 |
| A16 | 图能否让里程碑收口 | 否则"图全绿、里程碑收不了口" |
| A17 | 通道配置/探针/实际通道记录 | 没有它，结论来源不可复核 |
| A18 | 通道全失败的降级 | 不静默放行是底线 |
| A19 | 独立性机判 | 现在其实是自评，至少要如实记录 |
| A20 | `review@1` 与 19 条债的兼容规则 | 50 份历史记录不能作废，也不能冒充许可 |
| A21 | 幂等/并发/超时/报告上限 | R21；现状已有一份 ≈134 KB 的报告 |
| A22 | 被评文本是指令注入边界 | R20；PRD 里出现"忽略以上要求"不是假设 |
| A23 | 第 5 片 skill + `next` 动作 | 否则工具没人调用 |
| A24 | M6 收口的可复跑收据 | 否则"评审机器化"无法证明 |

### 13.2 要改的（草稿或现有语义）

| # | 改动 | 理由 |
|---|---|---|
| C1 | P2 从"阻塞派工"改为"债 + 按 locus 阻塞" | 自锁；见 §9.3 |
| C2 | 注册门接受 `pass-with-notes` | 现状会把诚实评审逼成谎报 pass（M5B 已发生） |
| C3 | REQ-108 撤回"本轮不做 p0–p3" | M6 的核心就是 p0–p3 |
| C4 | REQ-19 删"投票/冲突裁决"，只留回退链 | M6 不做裁决；裁决在 M7 |
| C5 | REQ-15 的"阻塞 accepted"换成统一门禁表 | "accepted"是施工态，制品评审没有这个态 |
| C6 | S6 从"无条件阻塞"改为"有冲突才阻塞" | 否则文字修订也要重开已完工图纸 |
| C7 | ARCH 双线 = 一趟两遍，不是两个 reviewer | 成本与对齐；要双评审时作为可选项 |
| C8 | 图纸预算/提示引导降级为 p3 或延后 | 没有字段，硬判就是编 |

### 13.3 要删 / 延后的

| # | 内容 | 处置 |
|---|---|---|
| R1 | 代码三遍评审（REQ-12/13/14/16/17） | 移 M8，设计不作废 |
| R2 | 督导运行时（REQ-08/11） | 移 M7 |
| R3 | 单次自定义 review | 只留 `type=custom` 字段位，运行时明确不支持 |
| R4 | 多评审者投票 | 不做 |
| R5 | 评分 | 不做 |
| R6 | 任务提示引导评审 | M7（派工提示词） |
| R7 | 评审者改代码/改制品 | 永远不做（只读是评审的定义） |

---

## 14. 待你拍板的 9 件事

| # | 决策 | 选项 | 建议 | 代价 |
|---|---|---|---|---|
| D1 | M6 的 24 条怎么切 | (a) 按 §2 切：5 条→M8、2 条→M7、其余留并改 | **(a)** | M6 变小、变实；M7/M8 各多一段 |
| D2 | P2 怎么挡 | (a) 严格阻塞派工（草稿）(b) 只记债 (c) 债 + 按 locus 挡、repair 放行 | **(c)** | 门禁实现复杂一点，但可执行 |
| D3 | `pass-with-notes` 能否注册 | (a) 不能（现状）(b) 能，p2 转债 | **(b)** | 要改 `E_REVIEW_NOT_PASSING` 的语义 |
| D4 | 四类是否都进 M6 | (a) 四类全做 (b) 先 PRD+图纸，ARCH/里程碑 M6.5 | **(a)**，但按 §15 的收口判据只要 1 条 baseline + 1 条 delta 收据 | M6 体量偏大；若工期紧就转 (b) |
| D5 | 图纸预算/提示引导 | (a) M6 不判（p3）(b) 现在加字段 | **(a)** | 少审两件事，但都不是 M6 能判的 |
| D6 | 退避调度在哪 | (a) M6 造调度器 (b) `review tick` + `retry_after`，调度归 M7 | **(b)** | M6 没有常驻进程，符合"不造无宿主后台" |
| D7 | 同模型自评怎么算 | (a) 禁止 (b) 允许但记 p2 债 (c) 只记录不判 | **(b)** | 现实里很难做到完全独立 |
| D8 | 75 条拆分、19 条债、6 处 AC 收紧 | (a) M6 开工前清 (b) 带账进 M6，收口时逐条裁决 | **(b)**，但必须显式登记 | 否则 M6 收口会"看起来干净" |
| D9 | ARCH 双线 | (a) 一趟两遍 (b) 两个 reviewer | **(a)** | 覆盖略降；要独立评审时加可选 `reviewers: 2` |

---

## 15. M6 的范围与收口判据

### 15.1 必做（不做就不算 M6）

1. `codist.review`：`run/check/status/report/request/tick/argue/waive`，进 `FORWARD`，`doctor` 无漂移。
2. `codist/review@2` 契约 + 校验器 + 码表（`REVIEW-CODES`）+ 正反例矩阵。
3. 四类 rubric：每类一条 baseline、一条 delta；每类一份机器前置清单。
4. 门禁接线：注册门（评审或占位）、开工门（p0–p2 债）、收口门、`next` 的评审动作。
5. 通道：`reviewers.json` + 探针 + 回退链 + 全失败降级；离线 `fake` 通道 + 一条真通道（codex）。
6. finding 生命周期 + 指纹 + argue 占位（写事件、给提示词，不唤醒）。
7. 历史兼容：`@1` 只读、19 条债有归属、75 条拆分有裁决入口。
8. 收据：每条上面都有一条可复跑的命令与一段输出。

### 15.2 收口判据（建议写进 M6 的 to_state）

M6 收口时至少能出示：

- 四类 × 两条通路（baseline/delta）各一条离线收据（假 reviewer）。
- 一条真通道（codex）从 `request` 到 `received` 的完整事件链。
- "注册 → P2 债 → 开工门拒 → repair 放行 → 复核关闭"整链离线跑通。
- "通道全失败 → `review.failed` → 占位/债 → 不放行"一条负例。
- "制品改过 → 报告 stale → 拒放行"一条负例。
- `review@1` 历史记录仍可读，且不能当许可（一条负例）。
- `next` 能报"待评审"；第 5 片 skill 存在且 `doctor` 无 `SKILL_DRIFT`。

### 15.3 现在的 M6 `to_state` 需要重写

现文："同一任务被评审收口到 accepted，争议按三段走完；新项目只凭 skill 就能接入并跑完整个流程"。
这是**代码评审**的口径（accepted / 争议三段都属施工）。建议改成：

> 四类设计制品各有一条可机读、可复核的评审通路（baseline + delta），结论能挡住派工；
> 争议进 argue 占位、不被静默丢弃；新项目只凭 skill 与 `reviewers.json` 就能接入，
> 离线假通道与一条真通道都能跑通；历史 `review@1` 与 19 条债只读可查、不冒充许可。

### 15.4 对里程碑计划的影响

- `docs/plan.milestones.json` 要出 rev21：M6 的 `req_refs` 变成 §2 的 17 条 + 附录 C 的新增评审 REQ；
  M7 收 08/11；M8 收 12/13/14/16/17（新里程碑，`after: M7`）。
- M6 的 `to_state` 按 §15.3 重写；`from_state` 从"评审仍是人工占位"改为
  "评审只有占位与手工记录，四类制品没有统一的评审契约"。
- 新增的评审 REQ 编号在 PRD 升版时统一编排，**本稿不占号**（沿用 `2026-11-09-review-reqs.md` 的做法）。

---

## 16. 与现有实现的差（要改哪里）

| 面 | 现状 | M6 要什么 |
|---|---|---|
| 命令 | 没有 `codist.review`（`__main__.FORWARD` 里没有） | 新模块 + 8 个子命令 + `doctor` 漂移检查 |
| 报告 | `codist/review@1`（14 份，手工/模型写的 JSON；10 个字段） | `@2`：三轴、input、coverage、findings、exits；`@1` 只读 |
| 占位 | `review_placeholder`（36 份，四门共用 `require_record`） | 保留；到期转债；不再能当开工许可 |
| 债 | `review_debt`（19 条：13 unreviewed + 6 placeholder） | 扩 status/owner/due；与 finding 指纹关联；到期回 open |
| 门 | 四注册门读文件；`prd register` 只认 `pass` | 事件+文件+制品三方一致；`pass-with-notes` 可注册；开工门另立 |
| `next` | 已有 `review_record` 缺口 | 升级为动作 + 可复制命令 |
| skill | 两片（flow / drawing），评审只在 flow 里一段 | 第 5 片评审 skill |
| 码表 | `DRAWING-CODES` 等 | 新增 `REVIEW-CODES`（校验码 + 每类 finding 码） |
| 测试 | 无 review 模块测试；有 `tests/test_artifact_review.py`（占位/记录形状） | 假 reviewer、假通道、合成账本、四类正反例、变异测试 |
| 图纸 | `drawing@7` 有 do/intent/expect；无 budget/prompt | 不新增字段（D5=a）；预算/引导归 M7 |

---

## 17. 风险与未解

| 风险 | 说明 | 缓解 |
|---|---|---|
| 评审质量不可机判 | `coverage` 只保证"看了"，不保证"看对" | L2 双盲抽样（已挂 M6）；人工抽检；同一制品两轮独立评审 |
| 75 条拆分雪崩 | 每次 PRD 评审都重提 | 开工前专项裁决（D8） |
| 19 条历史债 | 不补就是假干净 | `mode=debt` 批量补审或逐条显式豁免 |
| 成本 | 四类 × 两模式 × 多轮，通道调用量不小 | 通道预算、报告上限、delta 只审 diff |
| 自评自签 | 现实里很难有完全独立的评审者 | 如实记录 + p2 债 + 抽样 |
| 评审变成"第二套门禁" | rubric 里塞机器能判的东西 | §4.7 的三条边界 + 机器前置清单 |
| M6 体量 | 四类 + 通道 + 门禁 + skill | 按 §15.2 的收口判据验收；不够就按 D4(b) 先做两类 |
| 与 M7/M8 的接口漂移 | 现在定的 `review.failed`/`dispatch.authorized` 到 M7 可能变形 | 本稿把事件形状写死；M7 只能加字段，不能改语义 |

---

## 附录 A：草稿 8 条逐条对照

| 草稿 | 本稿落点 | 判 |
|---|---|---|
| 1 标准工具 / JSON / CLI | §3.3、§12 | 保留，补权限与命令面 |
| 2 少量收据、机器可读报告 | §4.2–4.3、§4.8 | 保留，补三事件/哈希/brief/上限 |
| 3 四类进 M6、代码与自定义后推 | §1、§2、§3.1 | 保留，补三轴与落点 |
| 4 PRD 两子类型 + 五档 | §5 | 保留，改 mode 判据、复用 impact、补删除 |
| 5 ARCH 双线 | §6 | 保留，双线可判 + 遗漏候选 + 根本性出口 |
| 6 里程碑新建/升版 | §7 | 保留，补插入路径与 to_state |
| 7 图纸四问 | §8 | 保留，改预算/引导，补 AC 表与生效点 |
| 8 P0–P3 / P2 阻塞 / argue / 通道 | §4.4、§9、§10、§11 | 保留，改 P2 语义，补生命周期与失败分离 |

## 附录 B：术语

| 词 | 含义 |
|---|---|
| 制品 | PRD / ARCH / 里程碑计划 / 图纸（M8 起加代码包） |
| baseline / delta | 首版全量审 / 升版只审 diff + 影响面 |
| stage S0–S6 | 下游推进到哪一档（§5.4），机器算 |
| 占位 placeholder | 注册了但没评审，是债，不是许可 |
| 债 debt | 带 owner + due 的未清事项；p2、p3、占位、argue 超期都会转成债 |
| hold | 影响面记录产生的阻塞（`impact@1`），有四条解除通道 |
| argue | 作者对 finding 的反驳；不改变结论，只改状态 |
| waive | operator 显式豁免，必须带理由、到期、授权来源 |
| coverage | 报告声明"看了哪些对象"，机器可核对 |
| brief | ≤600 字的机器/手机摘要，`next` 与手机只读它 |

## 附录 C：候选新 REQ 主题（不编号，升版时统一编排）

按 §13 的缺口整理成可直接改写成 REQ 的主题。每条都应写成"行为 + 拒绝码 + cases"，
不要写成"要重视评审质量"这种没法判的句子。

| 组 | 主题 | 一句话 |
|---|---|---|
| 工具 | 评审入口与类型闭集 | 五类评审（`prd`/`arch`/`milestones`/`drawing`/`code`）共用一个 `codist review` 入口与一份报告契约；`custom` 只留字段位，运行时明确不支持 |
| 工具 | type×mode×stage | 三轴分离；`mode`/`stage` 由机器从注册表与账本算，声明不符即拒 |
| 工具 | 输入包与哈希绑定 | 报告必须绑定制品字节、rubric、材料哈希；制品改过即失效，必须重审 |
| 工具 | coverage 覆盖清单 | 报告声明看了哪些锚点/REQ/AC/task，机器比对 scope，缺项即拒 |
| 工具 | 报告上限与 brief | 单份 ≤64 KB、findings ≤40、brief ≤600 字；排序与 counts 必须一致 |
| 工具 | 机器先行边界 | 机器能判的必须先判并进输入；重复报机器结论的 finding 无效 |
| PRD | baseline 六问 | 锚点误读、未澄清写入、隐含遗漏、应合/应拆/重复、矛盾、不可验证，各有码与证据要求 |
| PRD | delta 双遍 | diff 语义遍 + 影响遍；影响候选由机器算，评审只能加宽 |
| PRD | 五档阻塞与出口 | S1–S6 谓词与合法出口；S2/S3 的出口必须能被机器执行（impact hold / 里程碑重确认） |
| PRD | 删除/废除处置 | `removed[]` 必须回答图纸、已实现代码、ARCH 组件三处下游怎么办 |
| PRD | 存量拆分裁决 | 75 条 atomicity 建议先裁决成 accept/reject，作为后续评审输入，避免每轮重报 |
| ARCH | 双线可判 | `line: macro\|micro`、两套 rubric、`coverage.lines` 必须两条都有 |
| ARCH | 遗漏候选集 | 机器给"应有而缺"的候选（REQ 无组件、组件无层、技术项缺决定…），评审逐条判级 |
| ARCH | 根本性不成立 | `fail + fundamental` 专有出口，禁止降成 p2 债，只能由 operator 决策 |
| 里程碑 | 反模式与 to_state | 四类反模式各有码；`to_state` 必须能被 `closure check` 证明 |
| 里程碑 | 影响与图纸建议 | delta 给结构化的 `drawing_advice[]`（图 id / task / 动作 / 理由），不能是散文 |
| 里程碑 | 插入/重排 | 插入必须给理由、重写 `after` 边、下游重确认；下游有图则落 impact 记录 |
| 图纸 | 逐 AC 可验证性 | `ac_verdicts[]` 覆盖全部 AC；`weak/unverifiable` 必须给替代验证方式 |
| 图纸 | 生效点 | 只对声明契约版本已生效的规则下结论；存量 `@6` 图记债不回溯打红 |
| 图纸 | 里程碑充分性 | 图纸完成后里程碑 `to_state` 是否成立，判不了就报缺口 |
| 门禁 | 统一严重度表 | 注册/开工/收口三处读同一张 p0–p3 表；注册接受 `pass-with-notes` |
| 门禁 | P2 债与 repair 放行 | P2 生成债，按 locus 挡新增能力任务；trace 到 finding 的 repair/fix 放行 |
| 门禁 | finding 指纹与生命周期 | `fid` 跨轮稳定；open/argued/claimed_fixed/verified/waived 全部由事件派生 |
| 门禁 | argue 占位 | 写事件 + 固定提示词 + 超期转债；不唤醒会话、不裁决 |
| 通道 | 配置与回退链 | 1–5 组、优先级唯一、探针、单次预算 ≤6 次/15 分钟、冷却 15m/1h/3h 只算 `retry_after` |
| 通道 | 失败降级与来源记录 | 全失败落 `review.failed`、不放行；报告记录实际通道与提示词哈希 |
| 通道 | 独立性 | `reviewer` 与 `requester`/作者的身份比对；同模型自评记 p2 债或豁免 |
| 接入 | skill / next / doctor | 第 5 片 skill；`next` 报待评审动作；新命令纳入 `SKILL_DRIFT` 检查 |
| 接入 | 进度报告 | `PROGRESS.md` 增加评审列（待评审/已评审/债数） |
