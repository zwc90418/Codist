# PRE-M6：欠账清理与开工就绪（2026-11-12 夜班，督导记录）

> 目的：把「M6 开工前该清的账」一次清到位，清不完的**逐条登记**（owner + due + 为什么不在
> 今晚修），让 M6 可以随时开。本文是记录，不是判据；判据仍是 PRD/图纸/账本。

## 结论

- **M5C 已可收口**：`py -m codist.closure check --milestone M5C` → 3 REQ / 3 AC、14 条任务证据、
  缺口 0，只差 `closure confirm` 写事件。
- **今晚已清**：① 全量唯一失败测试（rev17 夹具）；② RUN6 暴露的 `REF_TOKEN` 位宽缺陷；
  ③ skill 里「`full` 会跑证据命令」的错误承诺；④ RUN6 实验本身（REQ-126 的收据）；
  ⑤ claims 条款级欠账（REQ-76，`strict` 171 → 0，verdict 0 变化）。
- **今晚没有留到明天的清理项**：上面五项都在本班做完；剩下的都是「按到期日登记在案」的账（§3）。
- **登记不在今晚修**：PRD rev30 的 6 条开放 P2、21 条制品评审债务、RUN6 暴露的 2 条合同缺口与
  4 类教程/能力缺口、`codist.next` 的结构性偏差。
- **M6 图纸静态检查过、但范围不够**：`drawing check drawings/DRW-0016.md` 的 `list` 与 `full` 均 `pass`，但 rev1 只认领 REQ-108…116、pin 在 PRD rev28/ARCH rev14；M6 需要 rev2（`@7` + REQ-127…139），见 §4.2；
  `plan --check` 与派生一致；`review_debt check` exit 0。

## 1 今晚的提交

| 项 | 提交 | 证据 |
|---|---|---|
| A1：rev17 评审记录夹具按图自身 pin 过滤，失败归零 | `e55671b` | `dispatch/PRE-M6/2026-11-12/T03-fixes/` |
| A2：`checklist` 编号位宽与 `prd_schema` 同口径（`AC-101` 不再误判悬空）；A3：skill 更正 `full` 语义 | `b1005ec` | 同上 |
| RUN6：@7 冷启动复跑通过，收据 + 暴露问题清单 | `29ce64d` | `dispatch/RUN6/`（`analysis.md`、`receipt.md`、`sandbox/`） |
| B：claims 条款级归零（`strict` 171 → 0，verdict 不变） | `59608f3` | `dispatch/PRE-M6/2026-11-12/T02-claims/` |

全量套件：`2494 → 2497` tests，**0 失败**（新增 3 条为 A2 的位宽 case）。

## 2 M5C 收口

```
py -m codist.closure check --milestone M5C
→ M5C 判据：L0 3 REQ / 3 AC；L1 14 任务证据 / 3 AC 证据；缺口 0；未收口
```

收口前应确认的两件事，本班都已成立：

1. `dispatch/DRW-0018/T03/` 的 r3 遗留两项 P2 已消解——① RUN6 已另派独立会话完成（`dispatch/RUN6/`）；
   ② `drawing_codes.py` 两行 fix 文案已由督导在 `bd9ebf8` 的提交说明里追认（docs 码表是常量的
   逐行投影，只改一处会新增 2 条失败）。
2. `REVIEW-DEBT.json` 里 `DRW-0018 rev3` 仍是 placeholder（评审债务，不是评审通过）——收口允许
   带账，但这条债在 M6 收口前必须处置。

收口事件本身**没有写**：`closure confirm --milestone M5C` 被 `E_IMPACT_HOLD` 挡住（PRD rev30 /
ARCH rev16 的 minor 影响面覆盖 M5C 与 M6，按 REQ-98 需要通道④ grant）。判据齐、证据齐、只差
操作员授权，见 §4.1。

## 3 登记在案的欠账

### 3.1 PRD rev30 的 6 条开放 P2（`reviews/PRD-0001.rev30.review.json`）

| id | 对象 | 一句话 | owner | due |
|---|---|---|---|---|
| RV-11 | REQ-127 | 同一条里既有 request/tick/argue/waive 又写「评审不得改账本」，受限主体要说清；AC-152 应补越权拒绝/授权写事件的成对断言 | supervisor | M6 施工前 |
| RV-12 | REQ-130 | 「逐字节可复现」的对象从 check 输出变成报告本身，需明确确定性只约束给定快照的校验与序列化 | supervisor | M6 施工前 |
| RV-13 | AC-151 | c1–c4 只验版本与字段，未验夹具迁移、skill 教学与 RUN6 收据；建议补「收据存在且可核验」的 case 与缺收据反例 | supervisor | M6 施工前 |
| RV-14 | AC-154 | 只变制品、不变上游 pin/rubric/材料哈希，证明不了后三种输入单独变化会失效 | review-contract | M6 输入包验收前 |
| RV-15 | AC-150 | 缺「文件已存在但方法不存在仍须拒绝」的负例（本次豁免最容易放宽过头的边界） | M5C worker | M5C 收口前 |
| RV-16 | AC-27 | 未证明按优先级串行选第一个成功组（乱序/并发/成功后继续调用都可能满足现文字） | review-channel | M6 通道验收前 |

处置建议：RV-13/RV-15 能在一次 PRD 修订（rev31）里补 AC case；RV-11/RV-12 是需求措辞澄清；
RV-14/RV-16 归 M6 各自的验收批次。**它们都不阻塞 M6 开工**（P2 不阻塞派工），但必须在 M6 收口前清零。

**已实质解决的两条**（AC 文字还没补，但判据已有）：RV-15 要求的「文件已存在但方法不存在仍须拒绝」
负例，T02 已写进 `tests/test_m5c_rules.py::CreatedCoverage.test_c1` 的反面证据段（m5c 17 tests 全绿）；
RV-13 要求的 RUN6 收据已落地（`dispatch/RUN6/`，strict 0 blocker）。剩下的只是把它们写进 AC 的 case
列表（PRD rev31 的一小段），不影响判据成立。

### 3.2 制品评审债务（`reviews/REVIEW-DEBT.json`，21 条未清）

- 分布：`unreviewed` 12 条（ARCH-0001 rev3、DRW-0001 rev28、DRW-0002 rev25、DRW-0003 rev16、
  DRW-0004/0005/0007/0008/0009/0010/0011/0012/0013、…）；`placeholder` 9 条（ARCH-0001 rev16、
  DRW-0014 rev1、DRW-0015 rev2、DRW-0016 rev1、DRW-0017 rev1、DRW-0018 rev3、PRD-0001 rev19、
  DRW-0014…）。
- 全部 owner=`supervisor`、due=`2026-12-31`、`target_milestone` 已是 M4–M6。**它们已被登记**，
  不影响 M6 开工；但按 REQ-18/REQ-57，M6 收口前必须逐条「做掉或带 owner/due 的书面豁免」。
- 优先级：`DRW-0018 rev3`、`DRW-0017 rev1`、`ARCH-0001 rev16`、`MILESTONES rev21` 这四条是
  最近三个里程碑的合同本体，先补它们最划算。

### 3.3 RUN6 暴露的合同与教程缺口（`dispatch/RUN6/analysis.md` §3）

| # | 问题 | 归属 |
|---|---|---|
| 3 | `@7` 的 red 必须点名并走到真实 EP/W 边，写不出「测试先失败」的单元级 red | M6 合同裁决 |
| 4 | wiring 负例只判退出码非 0，静态证明不了「失败发生在声明的那条边上」 | M6 合同裁决（与 #3 同一处） |
| 5 | 阶段 4 教程没讲 `resolution_by` 首次触达顺序、`tech` 子集、`triggers` 闭集 | M6 skill 修订 |
| 6 | task 级 `scope.modules/path_prefix` 不在 `@7` 字段闭集 | M6 能力裁决 |
| 8 | 插件入口不写 `run/gates.log`，门禁日志只能靠补录 | M6 门禁基础设施（R8/R14） |
| 10 | 个别 wiring 负例的命令与它声称的失败条件不对应 | M6 合同裁决（同 #4） |
| 11 | worker 自述的门禁计数与日志/评审材料对不上 | 流程：验收只认可复跑的 `drawing check` 与 `ledger` 事实 |

已修：#1 `REF_TOKEN` 位宽（`b1005ec`）、#2/#7 `full` 语义（`b1005ec`）。

### 3.4 已知结构缺口（不在 M6 前回填）

- 本仓自建过程**从未写 `task.*` 事件**（`ledger` 只有 prd/arch/milestones/drawing/milestone.closed/
  operator.override 七类），所以 `codist.next` 永远报「DRW-0018/T01 尚未受理」，里程碑靠
  `closure` 的**收据判据**（`dispatch/` 下的 receipt 与 evidence）而不是账本任务状态。
- 这是历史事实，不回填：回填 100+ 任务事件既无法证明当时的收据，也会让「状态只从事件派生」
  变成伪造历史。M6 若要恢复「任务走账本」，应在 M6 的运行时（REQ-11/REQ-06）里重新开始记录，
  不追认旧任务。

## 4 M6 开工清单

- [x] `drawing check drawings/DRW-0016.md --stage list` / `full` → `pass`（**但 rev1 范围不够，见 §4.2**）
- [x] `plan --check` 与派生一致；`review_debt check` exit 0；`claims check`（含 `--strict`）exit 0
- [x] 全量套件 0 失败（2497）
- [x] claims 条款级归零（`59608f3`）
- [ ] `closure confirm --milestone M5C` —— **被 `E_IMPACT_HOLD` 挡住**，需要一条 impact grant（见 §4.1）
- [ ] DRW-0016 rev2：`@7` 迁移 + 认领 REQ-127…139（见 §4.2）——**它也在 impact hold 之内**，
      所以要等 grant 先落地；本轮只交了切分建议与硬约束，没有动图纸
- [ ] M6 第一条任务书（`dispatch/DRW-0016/T01/prompt.md`）——按 rev2 的 `entry` 派工

### 4.1 唯一剩下的外部依赖：一条 impact grant（需要操作员授权）

`py -m codist.impact status` 的当前事实：

```
当前对 PRD-0001.rev30__ARCH-0001.rev16：等级 minor
  affected.milestones: ['M5C', 'M6']
  affected.modules: review, review_channel, review_checks, review_model, review_rubric, review_schema, review_store
hold=True
通道① 可用（只解除里程碑确认，不解除收口/派工）
通道②③ 不可用（要有新修订或回滚）
通道④ operator 授权的独立任务：0 条未过期授权
```

也就是说：**M5C 的 PRD rev30 自己改的就是 M5C/M6 的验收合同**，所以这两个里程碑天然落在受影响集合里；
按 REQ-98 的规则，`milestone_close` 与 `dispatch_request` 只有拿到通道④的 grant 才放行
（`arch_impact.py:1300`）。收口事件不是我能替操作员签的。

需要操作员（或操作员在会话里明确授权督导代写）落一个文件 `arch/grants/<grant_id>.json`：

```json
{
  "schema": "codist/impact-grant@1",
  "grant_id": "GRANT-M5C-CLOSE-2026-11-12",
  "task": "M5C 收口与 M6 首派",
  "scope": {"milestones": ["M5C", "M6"], "drawings": ["DRW-0016"]},
  "owner": "operator",
  "capability_ref": "operator@<时间>@<授权原话或来源>",
  "at": "<ISO8601 带时区>",
  "expires_at": "<ISO8601 带时区>",
  "reason": "PRD rev30/ARCH rev16 的 minor 影响面覆盖 M5C 与 M6；这两个里程碑就是该批改动的实施者，需按 REQ-98 通道④逐项放行收口与派工"
}
```

落盘后按顺序跑：

```bat
py -m codist.impact status            # 通道④应显示 1 条未过期授权
py -m codist.closure confirm --milestone M5C
py -m codist.plan --write             # PROGRESS.md 里 M5C 变「已收口」
```

**这不是「欠账没清」**：M5C 的判据、证据、收据都已齐（`closure check` 缺口 0），差的只是一条
只能由操作员给出的授权；授权到位后收口是一条命令的事。

### 4.2 M6 图纸的范围缺口（比 grant 更实质的一件事）

核 DRW-0016 rev1 的机器块时发现：它 pin 的是 **PRD rev28 / ARCH rev14**，scope 只认领
`REQ-108…116`（9 条）；而 `docs/plan.milestones.json`（rev21，seq225 已确认）把 **30 条 REQ**
划给 M6，其中 `REQ-127…139`（13 条，AC-152…164）是 PRD rev30 新写的**评审工具本体**
（`codist.review` 入口、报告 @2 契约与三轴、输入绑定与 stale、PRD/ARCH/里程碑/图纸四类评审、
P0–P3 门、argue 与争议三段、历史记录与债）。

| 事实 | 值 |
|---|---|
| DRW-0016 rev1 pin | PRD rev28 / ARCH rev14（当前 rev30 / rev16） |
| rev1 scope | 9 条 REQ（108–116） |
| plan rev21 给 M6 的 REQ | 30 条（含 127–139） |
| 缺口 | 13 条评审工具 REQ + 8 条横切 REQ（REQ-15/18/19/29/30/31/33/57） |
| 结论 | **rev1 不能直接派工**；需要 DRW-0016 rev2（`amend --reason scope --of 1`） |

rev2 的硬约束（不是可选项）：

1. **必须是 `@7`**：T03 之后，任何未注册的 `(id, rev)` 用 @6 首次注册都会被 `E_CHECK_MISSING /schema` 拒；
   rev2 属新 revision，所以要给 6 个既有任务的每一步补 `do`/`intent`/`expect`（约 30 步），
   并按 `@7` 写交付物的 `produces|infrastructure`。
2. **重钉 pin**：PRD rev30 / ARCH rev16（`E_ARCH_STALE` 只在首次注册时判，rev1 已注册才没红）。
3. **13 条 AC 各由一个任务整条认领**（AC-152…164）。

建议的任务切分（供操作员拍板，或授权督导按此起草 rev2）：

| 新任务 | 覆盖 | 交付物（要点） |
|---|---|---|
| T07 | REQ-127 / AC-152 | `codist.review` 唯一入口（run/check/status/request/tick/argue/waive）+ type 闭集 + 能力表 |
| T08 | REQ-128、REQ-130 / AC-153、AC-155 | 报告三轴（type/mode/stage 由机器算）+ `codist/review@2` 契约（≤64 KB、≤40 findings、≤600 字、稳定排序、逐字节可复现） |
| T09 | REQ-129 / AC-154 | 报告绑定制品字节/上游 pin/rubric/材料哈希 + coverage + 制品变动即 stale |
| T10 | REQ-132、REQ-133 / AC-157、AC-158 | PRD 评审：baseline 六问固定码 + delta 档位与合法出口 |
| T11 | REQ-134、REQ-135、REQ-136 / AC-159…161 | ARCH 双线（macro/micro）+ 里程碑四反模式 + 图纸四问（weak/unverifiable 要替代验证） |
| T12 | REQ-131、REQ-137、REQ-138、REQ-139 / AC-156、AC-162…164 | P0–P3 门与收口债 + argue 事件 + 争议三段（机械筛→督导判→仍反驳才问人）+ 历史记录只读 |

**需要操作员定的一件事**：`REQ-15/18/19/29/30/31/33/57` 这 8 条横切需求（P0–P3 语义、预算、能力表等）
是否也由 rev2 认领。认领 → 图纸更大但 M6 覆盖完整；不认领 → 需要在 `plan.milestones.json` 里说明它们
由其它里程碑承接，否则 M6 收口时 `closure` 会报覆盖缺口。

## 5 给操作员的三个选项（都可在 M6 开工前选）

| 选项 | 动作 | 代价 | 收益 |
|---|---|---|---|
| A | 先给 §4.1 的 grant，然后直接开 M6（`DRW-0016/T01`） | 6 条 RV 与 21 条评审债继续挂账，M6 收口前必须还 | 最快进入施工，风险已登记 |
| B | 先做 PRD rev31（RV-11…16 的措辞与 AC case） | 一轮 PRD 注册 + 一轮独立评审（多半天） | 把「验收合同」的洞先补齐，M6 少返工 |
| C | 先补四条关键评审债（DRW-0018 rev3 / DRW-0017 rev1 / ARCH rev16 / MILESTONES rev21） | 4 轮只读评审 | 最近三个里程碑的合同有了独立评审事实 |

## 6 rev3 注册后的实测缺口（2026-11-12 21:50，督导核验）

`py -m codist.closure check --milestone M6` → 189 条缺口（`E_MILESTONE_NOT_READY` 122 /
`E_AC_UNREACHABLE` 67）。按归属分成三桶，每条都可复跑（脚本 `dispatch/DRW-0016/rev3/summ_gaps.py`、
输出 `gaps-buckets.txt`）：

| 桶 | 缺口 | 内容 |
|---|---|---|
| 已认领未建 | 113 | AC-152…AC-164（T07–T12，12 条 AC）+ AC-132/c5；`src/codist/{review,review_checks,review_channel,rules}.py` 与 `tests/test_m6_review.py`、`tests/test_dispute_contract.py` 均不存在 |
| 计划给 M6 但无图认领 | 54 | 8 条横切 REQ（REQ-15/18/19/29/30/31/33/57）+ 13 条 AC（AC-22/26/27/28/40/41/42/43/46/47/48/73/141）；AC-41 要 `codist.rules`、AC-27/28 要 `tests/test_review_channel.py`、AC-73 要 `tests/test_review_closure.py`、AC-141 要 `tests.test_m5b_checks.ManualPolicy`，这四个目标**当前都不存在** |
| 图内步骤证据 | 22 | 见下三条 |

### 6.1 rev3 自带的两处缺陷（必须 rev4 修，否则 M6 永远收不了口）

1. **T01/C-01 自指**：这一步的命令是 `{python} -m codist.closure check --milestone M6`，
   而它正是 M6 收口本身。`closure check` 把它记为 `self_skipped` 并同时落一条缺口
   「该步命令（closure 不能把自己的收口当证据复跑）不得当作证据」→ **收口时永远缺一条**。
   rev4 应把它改成沙箱/已收口里程碑（例如在临时 root 里造一个已收口里程碑），保留「case 逐条执行」
   的语义而不自指。
2. **T06/C-02 夹具不全**：`codist.impact status --root tests/fixtures/audit/grant-channel` 退 2
   （`E_IMPACT_MISSING /level: 账本没有 (prd, arch) 对可判定`），而这一步期望 0。
   G1 轮只造了 grant 形状，没造被判定所需的 prd/arch 账本事实。

### 6.2 其余步骤证据缺口（rev2/rev3 把 CLI 负例改写成探针后的欠交付）

| 步骤 | 缺的东西 |
|---|---|
| T02/C-03 | `tests.prd.check_file.negative.probe`（PRD 署名为 operator 而无所依授权时拒绝） |
| T04/C-03、C-04 | `tests.drawing.check_file.no_src.probe`、`tests.drawing_selfproof.check_selfproof.ghost.probe` |
| T05/C-02 | `tests.milestones.check.stale_pin.probe`（上游 pin 过期必须拒绝） |
| T07…T12 的 16 条 | 全部属 §6 第一桶，随施工轮补齐 |

### 6.3 AC-132/c5 的上游冲突（codex r1 唯一 P2，非 rev3 引入）

`prd/PRD-0001.md:3064` 的 criterion 是「缺 type/mode/stage 三轴的 @1 报告不得放行」，
`3090` 行绑的命令却是 `tests.test_audit_fixes.ReviewRecord.test_c5_pass_with_notes_registrable`
——名字来自 rev25 的旧语义（pass-with-notes 可注册），而且**该方法当前不存在**（实测
`AttributeError: module 'tests.test_audit_fixes' has no attribute ...`）。
图纸 §5 已如实披露，但披露不能代替一致：照旧名补一个正向测试，等于用一条**测反面**的测试
把 AC-132/c5 标成已证明。处置只能是 PRD rev31（criterion 与 command 一致，保留 @1 拒绝与
@2 带债注册两类断言），再同步图纸 pin。

### 6.4 因此 M6 开工前的必做项（按顺序）

1. **PRD rev31**（worker 一轮 + 独立评审 + 注册）：§6.3 的 AC-132/c5，顺带 RV-13/RV-15 的 AC case
   与 RV-11/RV-12 的措辞（§3.1）。
2. **图纸 rev4**（worker 一轮 + 评审 + 注册）：§6.1 的两处，加 pin rev30 → rev31，
   加「13 条 AC 谁认领」的裁决结果。
3. 之后才是施工：T07–T12（12 条 AC 的新模块）+ §6.2 的四条探针 + T06 夹具。

## 7 后续状态

rev4 与 DRW-0019 注册后的就绪事实见 [M6-READY.md](M6-READY.md)（2026-11-12 23:55）；本文件的 §4/§5 是当时的选择题，已被实际路径替代。

