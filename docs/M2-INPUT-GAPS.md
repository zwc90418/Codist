# M1 之后：M2 的输入缺口清单（2026-11-01）

> 来源：M1 三通道收口复查（`dispatch/M1-CLOSE/closure-review-2026-11-01.md`）+ 两轮修复轮 + 对 reqdiscuss / PRD / 图纸 / 工具链的逐项核对。
> 用法：这是 **M2 的输入**，不是 M2 的图纸。M2 的合同（DRW-0003/0004/0005）应由督导按本清单挑 REQ、写正文、注册。
> 追加（operator 2026-11-01）：评审面缺口见 §3.5（制品评审，REQ-72，挂 M4）；授权方式不变。
> 数字基线：账本 **64** 事件（seq 64 = `milestones.confirmed` rev2）、PRD **rev12**（`1eb25598…`）、全量 **850 tests OK / 0 skip**、九道门禁全 0。

## 0. 一句话

M1 的**交付面**已完成（32 条 M1 REQ、41 条 M1 AC 都有任务认领，验收可复跑）；M1 的**收口动作**目前只能做到文档级（`milestone.closed` 事件类型属 M2）。M2 要补的不是“再写一遍 M1”，而是四类结构性缺口：收口能力、图纸治理、属主/自检、以及 M3 之前的任务事件。

## 1. 需求讨论（reqdiscuss）

**现状**：236 个锚点**全部有判定**（`prd` 144、`out_of_scope` 53、`merged` 39），0 pending、0 undecided；`sources check --prd` 退 0；锚点基线 236 条。

**缺口**：

| # | 缺口 | 说明 |
|---|---|---|
| D-1 | 术语表广度不足 | PRD rev12 的 `glossary[]` 只定义 6 个词（HEAD / snapshot / archive / segment / ledger / drawing）；`dispatch`、`receipt`、`verdict`、`finding`、`pass` 等仍在用但未定义 |
| D-2 | “新决定必须补记录”没有机器判据 | REQ-60 只防删除/降级（锚点基线）；新决定漏记（比如 2026-11-01 的 glossary）只能靠督导自觉。本轮已补 `reqdiscuss/codist/2026-11-01-glossary.md`，但机制仍缺 |
| D-3 | 决策与图纸/PRD 的引用是人工的 | 没有“这条决定被哪张图、哪条 REQ 消费”的派生视图 |

**M2 建议**：把 D-2 接进收口检查（与 REQ-56 同批）；D-1 作为 PRD rev13 的候选（operator 确认）；D-3 归 M4 评审闭环的引用面。

## 2. PRD

**现状**：61 REQ / 80 AC；`undecided[]` 空、`open_questions[]` 空；16 条 `E_AC_UNREACHABLE`（warning）。

**16 条不可达 AC（全部落在 M2–M6，M1 的 41 条 AC 无一条）**：

| AC | REQ | 里程碑 | 缺的东西 |
|---|---|---|---|
| AC-72 | REQ-56 | **M2** | `tests/test_milestone_close.py`（收口判据 L0/L1/L2） |
| AC-74 | REQ-58 | **M2** | `tests/test_entrypoint_owner.py`（入口跨 authority 的判定） |
| AC-75 | REQ-59 | **M2** | `tests/test_host_selfcheck.py`（宿主只读自检） |
| AC-10 | REQ-06 | M3 | `codist.flow check --dead-ends`（`src/codist/flow.py`） |
| AC-12 | REQ-07 | M3 | `codist.flow check --ladder` |
| AC-13 | REQ-08 | M5 | `codist.supervisor dry-run --ticks 1` |
| AC-16 | REQ-11 | M5 | `tests/test_supervisor_judge.py` |
| AC-18 | REQ-12 | M4 | `codist.review check reviews/RV-0007` |
| AC-21 | REQ-14 | M4 | `codist.review render … --check` |
| AC-23 | REQ-16 | M4 | `codist.review check … --blast` |
| AC-24 | REQ-17 | M4 | `tests/test_review_codes_have_fix.py` |
| AC-26 | REQ-18 | M4 | `codist.findings --severity p2 --open` |
| AC-28 | REQ-19 | M5 | `codist.review adjudicate --fixture …` |
| AC-41 | REQ-29 | M6 | `codist.rules check` |
| AC-49 | REQ-32 | M6 | `codist.next` |
| AC-73 | REQ-57 | M4 | `tests/test_review_closure.py` |

**缺口**：

| # | 缺口 | 说明 |
|---|---|---|
| P-1 | 里程碑收口机制未实现 | `milestone.closed` 不在 31 类事件闭集；`prd_revision` 已在读它（已收口集合恒空）；L0/L1/L2、`ac_deferred[]` 消费、冻结都没有实现。AC-72 因此不可达 |
| P-2 | AC-02 / AC-61 显式延期 | AC-02→M5（督导 tick）、AC-61→M3（任务状态机）；延期不是已验证 |
| P-3 | plan 与 PRD 的钉版 | 修复轮 2 已把 `plan.milestones.json` 钉到 rev12，并写出 `object.rev = 2`（seq 64）；历史 12 条仍 rev1 |
| P-4 | `milestones check` 只校验草稿 | 落盘 plan 的漂移没有门禁看着；漂移根因只补了一半 |
| P-5 | 术语表广度 | 同 D-1 |

**M2 建议**：P-1 是 M2 的 entry（REQ-56）；P-3/P-4 已在修复轮 2 处理一半，剩下“`check` 也校验落盘 plan”归 M2 的收口检查；P-2 按到期里程碑实现后再验。

## 3. 图纸

**现状**：只有 M1 两张——`DRW-0001` rev24（旧合同）、`DRW-0002` rev15（现行，十个任务全部收口）。M2–M6 的 29 条 REQ **没有图**。

**缺口**：

| # | 缺口 | 说明 |
|---|---|---|
| G-1 | M2–M6 无图纸 | M2 8 条（REQ-34/35/36/38/39/56/58/59）、M3 5、M4 8、M5 3、M6 5 |
| G-2 | 两张 M1 图重叠 | **11 条 M1 AC、8 条 M1 REQ 只由 DRW-0001 认领**（AC-01/05/06/07/29/63/64/66/67/70/71、REQ-03/04/47/48/50/51/54/55）；三路复跑这些 AC 的 verify 全 0，但归属是旧合同。`docs/PROGRESS.md` 也是按 DRW-0001 派生，写着“7 个任务全部未开工”，与 DRW-0002 的十个收口任务矛盾 |
| G-3 | 没有收口器图纸 | DEC-10 指定的 `DRW-0003`（M2 首图、REQ-56 为 entry）尚不存在 |
| G-4 | 账本没有一条 `task.*` 事件 | 64 条事件只有 `drawing.validated` / `milestones.confirmed` / `prd.registered`；“T01–T10 收口”是文档事实，不是账本事实。任务状态机属 M3/REQ-40，但 M2 的 repair/预算会先用到 |
| G-5 | 属主缺口 | `docs/closure/**` 无属主（`E_OWNER_UNKNOWN`）；`dispatch/**` 收据无属主（G-52）；`docs/plan.milestones.json` 等校验器产物也固定被判无属主 |
| G-6 | 测试文件的属主空洞（2026-11-01 rev17 暴露） | `tests/test_milestones_propose_prd.py` 这类“不对应任何模块”的收据必须进 `OWNERS.json`，否则改它没有合法任务；rev17/T11 改它时只能登记为缺口。修法：给这类收据在图纸里补 `owners` 条目，或在 M4 把“收据文件必须可派生属主”写成机器门 |
| G-7 | 移交生效条件还不是 REQ-73 说的那个 | 现行 `handover` 以“承接图已注册”为生效条件（迁移任务需要这个窗口）；REQ-73 要的是“声明图的收口任务完成后才生效”。DRW-0003 落地收口器后必须改，否则“收口即移交”还是纸上条文 |
| G-8 | `docs/DRAWING-CODES.md` 由已收口任务拥有 | 任何新图要加错误码，都得同时改码表、文档与收据三处，而文档的属主是 DRW-0002/T01。DRW-0003 因此选择**不新增码**（见 `dispatch/DRW-0003/codes.md`）；M2 后续若确实需要新码，先解决这份文档的属主 |
| G-9 | M2 的三条新需求还没全部落图 | REQ-74（重开）与 REQ-75（`expect_code`）不在 DRW-0003 的范围里，归 DRW-0004/0005；M2 收口前必须有图认领 AC-93/AC-94，否则 L0 会判未覆盖 |

| G-10 | M1 夹具的“完全自足 root”顺延 | 自带 PRD 会随 PRD 升版漂（等于第二个真相源）。rev18 采取最小机制（夹具 milestone 改指 M6）；M5 收口那一刻仍会反转，届时按“收口时判定、不再重跑”处理。真要做自足 root，得先有“夹具 PRD 冻结”的机制（DRW-0005 的产物闭包可以顺带做） |
| G-11 | 属主派生的“已注册”仍以 drawings/REGISTRY.json 为索引 | 账本是权威（drawing.validated 事件），注册表只是索引。现在 _latest_blocks 用“注册表图号 + 哈希钉版”兜住工作树漂移；注册表与账本若漂移（G-4 的同类风险），属主派生会跟着漂。修法：改成从账本 fold 出已注册集合 |
**M2 建议**：G-3 是 M2 首图；G-2 在 M2 里把 DRW-0001 标 `superseded` 或把 traces 归并（REQ-34/35）；G-4 至少先补 `task.accepted` 的收口事件（REQ-06 在 M3，但 M2 的 repair 需要它）；G-5 用 G-3 的图纸声明补齐 `docs/closure/**` 与收据属主。

### 3.1 2026-11-02 复核新增（M2-2 督导）

| # | 缺口 | 说明 |
|---|---|---|
| G-12 | `plan_model` 只认裸任务号 | 它从事件里取 `payload.task_id` 再与图纸里的 `T01` 比；跨图唯一形式是 `DRW-xxxx/T01`，真账本写下第一条 `task.*` 后 `PROGRESS.md` 不会显示任务状态。属主是已收口的 `DRW-0001/T04`，新图无权改。修法：在真实写入第一条 `task.*` 之前，把 `plan_model` 改为按 `drawing_id + task_id` 读（需 DRW-0001 升版移交或由新图接管） |
| G-13 | ~~M2 的门禁把「第二张 M2 图」挡死~~ **已解（2026-11-02）** | `DRW-0003` T01–T07 已施工，`codist.closure confirm --milestone M1` 写入 seq 75；M2 的前置 M1 已是事件级收口，`DRW-0004` 可以注册。DEC-10 的引导期豁免可随 `DRW-0003` 收口删除 |
| G-14 | PRD 没有 L1/L2 校验 | `sources` 只判 `##` 节（L0）；一节里八个决定并成一条 REQ、正文丢句都检不出（`2026-10-21-decisions#04` 的 L2 就是这样丢的）。2026-11-02 沟通定 REQ-76（条款级，M2）与 REQ-81（独立抽取，M3）；rev15 注册前 `sources check` 仍是绿的，不能把绿当覆盖 |
| G-15 | 制品评审没有机器可读记录 | 只有 `reviews/*.md`；REQ-77…81 需要「待处置清单 + 结论」可校验，定 `reviews/<ARTIFACT>-rev<n>.json` sidecar（M2 起用）；REQ-72（M4）升级时必须保留字段 |
| G-16 | M1 冻结模块的写权没有移交 | **已解（2026-11-02，解冻包已注册）**：`DRW-0001` rev25 交出 `plan_model/milestones/plan`（→0004）与 `ledger_store`（→0010）；`DRW-0002` rev20 交出 `prd`（→0004/T04）并释放 `docs/DRAWING-CODES.md` 属主；`DRW-0003` rev10 交出 `ledger_core/drawing_codes`（→0008/T03）、`drawing`（→0008/T05）、`closure/closure_model`（→0010）。两处 override 记在 seq 86–87/91。剩余：`ownership` 的属主仍是 0002（0003 未声明该模块），`DRW-0004/T03` 注册前需在 `DRW-0002` rev21 或 `DRW-0003` rev11 再补一条移交 |
| G-17 | 系统级架构缺位 | 没有 ARCH/ADR 产物；`architecture` 只在每张图里，同一模块在 `DRW-0002` 标 domain、在 `DRW-0003` 标 io，图纸级架构可以互相矛盾。operator 2026-11-02 定：M2 以架构为重点；PRD rev16 已登记 REQ-82…89（82–88 归 M2、89 归 M3），试点稿 `arch/ARCH-0001.md` rev2；`DRW-0008` rev2（T01–T05，REQ-82…85）与 `DRW-0010` rev1（T01–T04，REQ-86…88）已注册，施工从 0008 开始 |
| G-18 | 架构样例只读文档导致现状过期 | `ARCH-0001` 原稿把注册产物标成可派生、把锁机制写错；`ARCH-0002-df` 把已落地的 derived output/unified_workflow 当成 NEW，`df_app` 是最可能错的决策。2026-11-02 已按评审核实修 `ARCH-0001` rev2；DF 样例只归档为反例、不再重写；教训落成 REQ-83（现状证据）、REQ-85（42/42 与层）、REQ-88（评审先验事实），评审未核对证据即驳回 |

## 3.5 评审面（operator 2026-11-01 追加，不在 M2 实现）

**现状**：`reviews/<id>/review.jsonl` 只评审**代码施工**（REQ-12…19）；PRD、`docs/plan.milestones.json`、图纸的注册只有机器校验 + `confirmation` 块，**没有 agent review**，也没有"机器结果交给评审者"这道工序。机器判不了的三类事——两条 REQ 该合、两条 REQ 互相矛盾、按已确认架构这条需求要调整——现在无人接。

**缺口**：

| # | 缺口 | 说明 |
|---|---|---|
| R-1 | 制品注册缺 agent review | 机器校验与授权都有（PRD 的 `confirmation`、图纸的 `confirmation`、`milestones confirm`），缺的是"机器校验之后由评审者再看一遍"这道工序 |
| R-2 | 评审看不到机器结果 | 没有"机器校验 → 交给评审者 → 评审"的顺序约定 |
| R-3 | 分制品评审清单不存在 | PRD（原子性/矛盾/架构冲突）、里程碑（切分/覆盖/顺序）、图纸（边界/顺序/交付可行性）各有侧重，现在一份都没有 |
| R-4 | 评审结论无归宿 | 代码评审有 p0–p3 与"关闭或立欠账"（REQ-57）；制品评审没有等价规则 |
| R-5 | 评估器没接评审 | REQ-68 只设想出机器报告，没预设"待评审清单"与 agent review 段 |

**处理**：需求面登记 **REQ-72（制品评审）**，挂 M4；设计见 `docs/M2-EXECUTABILITY-DESIGN.md` §3.7。**授权模型不变**：PRD 每版都要 operator 确认；里程碑/图纸可一次性授权督导签收。M2 内只做两件事：把本清单留作 M4 的实现输入；从 PRD rev13 起，每次注册前写 `reviews/<ARTIFACT>-rev<n>.md`（机器结果 + 逐条意见 + 结论 + 授权来源），**不设机器强制校验**。

**M4 实现前必须定稿的细化项（不得留给施工时自由发挥）**：评审者通道与模型、每类制品的检查清单、评审结论的归宿（复用 REQ-57 的关闭/欠账）、与 `confirmation` 块的关系、驳回后的处置（改产物 / operator.override / 立欠账）。

## 4. M2 自己的 8 条 REQ（合同面）

| REQ | 内容 | 当前状态 |
|---|---|---|
| REQ-34 | 已受理任务永久冻结 | 未实现（`E_TRACE_*`/冻结事件） |
| REQ-35 | scope 可增可减 | 部分：`scope` 校验存在，减范围流程未实现 |
| REQ-36 | 同一里程碑可有多张图 | 未实现（跨图任务依赖） |
| REQ-38 | repair 机器入口（`drawing amend`） | 未实现 |
| REQ-39 | 预算表（任务数 / repair 轮数上限） | 未实现 |
| REQ-56 | 里程碑收口唯一权威（`milestone.closed`） | 未实现（`prd_revision` 已在读） |
| REQ-58 | 入口调用链不得穿过别人的 authority | 未实现（AC-74） |
| REQ-59 | 对接外部宿主必须有只读自检 | 未实现（AC-75） |

## 5. 建议的 M2 优先级

**P0（收口能力，先做）**
1. REQ-56：`milestone.closed` 事件（31→32）+ `close check --milestone M1` + L0/L1/L2 + `ac_deferred[]` 消费 + 冻结；用它对 M1 正式收口（补写事件，文档级记录随之变成有事件的事实）。
2. G-5：在 DRW-0003 里声明 `docs/closure/**`、`dispatch/**/receipt.md` 的属主。
3. P-4：`milestones check` 增加落盘 plan 的校验；`check_manual` 接进收口检查（到期即拒）。

**P1（图纸治理）**
4. REQ-34/35/36：冻结、scope 增减、一里程碑多图 → 解决 G-2（DRW-0001/0002 重叠）。
5. REQ-38：repair 入口 → 后续修轮不再靠“督导口头授权”。
6. REQ-58/59：AC-74（入口属主）、AC-75（宿主自检）。

**P2（预算与前置）**
7. REQ-39：预算表。
8. G-4：`task.accepted` 事件先行（M3 前的过渡）。

## 6. 验收建议

- M2 首图 `DRW-0003` 以 **REQ-56 为 entry**，验收钉 AC-72；REQ-58/59 可同图或下一张（AC-74/75）。
- 沿用本轮的施工方式：DSH 子代理施工、codex 只读评审（`稳定` / `gpt-6-astra` / high），每轮九道门禁 + 全量 + 干净 clone。
- M2 收口时，用 REQ-56 的收口器对 M1 补写 `milestone.closed`，让 M1 从“文档级 closed”变成“有事件的事实”。
- 每次 PRD/里程碑/图纸注册（含升版）前写一份 `reviews/<ARTIFACT>-rev<n>.md`：机器校验跑了什么、评审意见是什么、授权来自哪句会话（§3.5）。PRD 每版都要 operator 当版确认。
