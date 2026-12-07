# 里程碑划分提案

十三个里程碑，182 条需求全部有归属（rev31 口径；较早的 T0 草稿是十二个里程碑 / 157 条需求，来历见下面的「M7B」「rev23」与「rev31」三节）。M1 覆盖的是"能让整条流程跑通"的那一批；图纸侧的
产品级校验（L1 关系层、干跑门禁、字段互指）也在 M1，但 M1 的图纸会分多张出，
第一张只覆盖跑通所必需的部分。

下表是 rev20 时的六里程碑快照，原样保留作为历史；**现行草稿口径是 13 个里程碑**
（M1…M6、M5B、M5C、M7、M7B、M8、M9、M10），REQ 归属与 from_state / to_state 以「M7B」「rev23」「rev31」三节与
文末机器块为准。

> ⚠ **rev29 起，M8 / M9 的现行范围只取文末机器块的 `M8` / `M9` 两行**
> （需求归属见两行的 `req_refs`，起止状态见 `from_state` / `to_state`）；下面「M7B」「rev23」
> 两节里凡谈到 M8/M9 归属的散文都退为历史。
> 一句话口径：**M8 = 代码评审 `REQ-12/13/14/16/17` + worker 工具化 `REQ-158..168`**（含完工通知接缝，
> 不自动唤醒 tick）；**M9 = 督导消费信封与自动 tick、下一棒派工、`L3`/`L4` 投影（`REQ-169`）**。
> 排图纸按这行排，不要按下面两节的散文排。

| 里程碑 | 名称 | 起点 | 目标 | 需求数 |
|---|---|---|---|---|
| M1 | 地基与契约 | 空仓库，只有工具骨架 | 讨论、PRD、里程碑、图纸四段跑通，账本读取面与消费者出口可用 | 32 |
| M2 | 可执行性与收口 | 图能出，但全检过了也可能执行不了，一动工就改不了 | 图纸的每条判定都有事实支撑，且图能改、能插 repair、预算到顶会跳闸、里程碑能收口、收口即移交；系统架构已注册并钉住 PRD，图纸模块/层是 ARCH 子集 | 24 |
| M3 | 施工闭环 | 任务都还停在 pending | 一个任务能走到 completed（假 worker）；PRD 评审的语义结论可复核 | 17 |
| M4 | 设计链闭环与评审占位 | 任务到 completed 就停住，架构与里程碑还没有门 | PRD、架构、里程碑与图纸四段在架构约束下闭环；注册前有可枚举的评审占位；整轮离线可复跑 | 12 |
| M5 | 冷启动缺口修复 | 有工具链，但从空目录开不了工，下一步只能撞门禁去试 | 空目录 → PRD → 架构 → 里程碑 → 第一张图全程不撞门禁跑通；`next`/`init`/统一入口/`prd confirm`/`claims` 增量合并/PRD 侧影响候选可用 | 7 |
| M6 | 评审机器化与接入汇报（含 2026-11-08 审查的 7 条 P0） | 评审仍是人工占位，只有源码没有交付形态 | 同一任务被评审收口到 accepted，争议按三段走完；新项目只凭 skill 就能接入并跑完整个流程 | 15 |

划分是图纸的输入：确认之后由校验器写 `docs/plan.milestones.json`，图纸的 `milestone`
只能是这里面已确认的一个。

## M7B（2026-11-21，T0 草稿）：插入需求变更冲击锥与无自锁对齐流

**为什么插 M7B。** PRD rev35 新增 REQ-153…REQ-157（5 条）与 AC-179…AC-183（5 条），并同步修订
REQ-66 / REQ-126 / REQ-129，解决四个在 M7 之后暴露的变更门禁痛点：无关变动全链传染、静态门拦住收敛动作本身、
ARCH 例外与老图修订搭便车连坐、二阶波及靠人工填 `affected`。M7 已收口（ledger seq296），M8 督导运行时
与 M9 代码三遍评审尚未出图；沿用 M5B/M5C 先例，在已收口的 M7 与未出图的 M8 之间插入 `M7B`。

**拓扑与归属。** 新增 `M7B`（`after: ["M7"]`），`requirement_milestone` 显式写入 `REQ-153..157 → M7B`；
`M8` 改为 `after: ["M7B"]`；`M9` 保持 `after: ["M8"]` 不变；M1…M7 既有 REQ 归属与起止状态一字未动。
`prd` 钉 `PRD-0001 rev35`（`5cdc9d62…`），`arch` 钉 `ARCH-0001 rev26`（`631fe301…`）。

**规模口径。** `scale_hint.mode = "target_count"`、`target = 12`、`derived_count = 12`，反映
157 条 REQ / 183 条 AC 与 12 个里程碑（M1…M6、M5B、M5C、M7、M7B、M8、M9）的边界划分。

## rev23（2026-11-16）：插入 M7 worker、顺延 M8 督导与 M9 代码评审

**为什么插 M7。** PRD rev32 新增 REQ-140…REQ-152（13 条），讲的是 worker 运行时：
四类 worker 的类型映射、三轴派发、提交合同与提交门、干跑与激活、按类型的 agent 通道、
三层预算、收据契约、worker 的申请边界、自评审边界与里程碑收口的教学门。既有十个里程
碑没有一条装得下它们：M6 收的是四类**制品评审**（工具、契约、门禁与通道）；原 M7 收的是
**督导运行时**（tick、重试预算、findings 裁决、repair 插入）；原 M8 收的是**代码三遍评审**
（真实 diff 与运行证据）。把 worker 的派发/提交/收据塞进任何一个，都会让那个里程碑的
from_state / to_state 变成两件事，也不符合「一个里程碑一个可收口的交付物」。

**顺延。** 操作员 2026-11-16 决定按 3 个里程碑拆：新增 **M7 worker 运行时**；原 M7
（督导运行时：tick、预算、裁决与 repair）顺延为 **M8**；原 M8（代码三遍评审：复用制品
评审骨架）顺延为 **M9**。M1…M6、M5B、M5C 的 req_refs、after 与 from_state / to_state
一字未动；只把 after 的引用跟着改名同步（原指向 M7 的写 M8、原指向 M8 的写 M9），
M7 用 `after:["M6"]` 接在原链条尾部。里程碑个数因此从 10 变 11。

**三个里程碑的边界：**

- **M7 只做 worker 运行时**：四类 worker 与类型映射表（REQ-140）、类型 md 注入
  （REQ-147）、三轴派发且 stage 一律由工具给（REQ-141）、各类 worker 的阶段序列与提交
  进 reviewing（REQ-142）、提交合同与只关制品类的提交门（REQ-143）、干跑（REQ-144）、
  按类型的 agent 通道与探针/`dispatch.deferred`（REQ-145）、三层互不抵扣的预算
  （REQ-146）、收据契约 `codist/worker-receipt@1`（REQ-148）、worker 只申请不自裁
  （REQ-149）、`drawing.activated` 的激活前置与 (drawing id, revision) 幂等
  （REQ-150）、自评审的通道/模型/rubric 由配置决定（REQ-151）、里程碑收口的教学增量门
  （REQ-152）。**不含**督导 tick 调度与重试预算的裁决（M8），也**不含**代码三遍评审
  （M9）。
- **M8（原 M7）只做督导运行时**：REQ-08（tick 与重试预算）、REQ-11（findings 裁决与
  repair 插入）。M7 只定义「派发、提交、收据长什么样」；什么时候 tick、发不发、退回给
  谁，是 M8 的事。
- **M9（原 M8）只做代码三遍评审**：REQ-12/13/14/16/17。M7 的提交门明说只关制品类
  （代码 worker 不走提交门，只要在 reviewing 结束前补 `code` 报告，REQ-143），所以代码
  评审的真实 diff 与运行证据不在 M7。

**明确不在 M7 的 REQ**：REQ-12/13/14/16/17 归 M9；REQ-08/11 归 M8。M6 已收的
REQ-15/18/19/57（评审契约与通道骨架）也不在 M7——M7 的 REQ-145/151 是**复用**那套
机制，不新建第二套。

**规模口径。** 机器块的 `scale_hint` 从 `percent=10` 改成 `target_count=11`：152 REQ /
178 AC 的规模，加上操作员把 M7/M8/M9 按 3 个拆分的决定，使「平均每个里程碑 10%」不再
是可推导的口径（`ceil(100/10)=10`，实际 11 个）。不为迁就 percent 而合并里程碑——合并
会把督导运行时或代码评审重新塞回 M7，正是这次拆分要去掉的耦合。

PRD rev13（2026-11-01）把两批需求补进 M2 与 M4：M2 收 REQ-62…REQ-71（交付物追溯、能力反向追溯、严格门、覆盖闭包、升版影响面、骨架生成器、评估器、图纸自证、锚点哈希、产物闭包），M4 收 REQ-72（制品评审）。划分本身不变，还是六个里程碑与串行依赖。

PRD rev14（2026-11-01）再把 M2 从 18 条补到 21 条：REQ-73（收口即移交，写权移交变成图纸注册产物里的数据，不再由源码常量决定）、REQ-74（已收口的图可授权重开，只能加 repair，重开计入预算）、REQ-75（证据可声明 `expect_code`，且凡以内置码拒绝的入口必须把码写到 stderr 首行）。三条都是在修「M1 收口时发现的两个根因」：单点移交自锁、收口后无法补修。

PRD rev15（2026-11-02）把 PRD 校验的机器门（REQ-76/77）放进 M2，把语义评审门（REQ-78…81）放进 M3；同时按「M2 以架构为重点」重排，把治理类 REQ-34/35/36/38/63/66/68 从 M2 顺延到 M3。M2 16 条、M3 16 条。

PRD rev16（2026-11-02）把系统架构阶段（REQ-82…88）放进 M2，把非专家默认与 minimal（REQ-89）放进 M3。M2 23 条、M3 17 条；图纸侧 0008 与 0010 拆分见 `docs/M2-DRAWING-PLAN.md`。

PRD rev17（2026-11-04）按 operator 的 A 决定新增 REQ-90（多跳解析链）进 M2：M2 24 条、全表 90 条。契约同时升 `codist/drawing@5`（`resolution_by` 有序数组），`@1–@4` 只读兼容。

PRD rev18→rev19（2026-11-05）按 operator 的 M4 重定义重排：REQ-12/13/14/15/16/17/18/57（评审机器化）从 M4 移到 M5，REQ-72（制品评审）留在 M4 由可枚举的人工占位满足；M4 收 REQ-91…101（架构门、技术选型、造/买、层集合、签字、回滚与快照、影响面判定与处置、里程碑规模提示、评审占位、契约版本化）。M4 的目标从“评审收口到 accepted”改成“设计链闭环 + 评审占位”，M5 改为“评审闭环与裁决”。rev19 撤回 rev18 新增的 3 条 `out_of_scope`（REQ-66 会把“不做清单”变化判成 PRD 级全量影响、强制作废 12 张图），其余不变。来源与取舍记在 `reqdiscuss/codist/2026-11-05-architecture-milestones.md`。

M1 收口时 `docs/closure/M1.json` 要记两条 AC 级延后（`ac_deferred[]`，PRD rev11 / AC-72）：
**AC-02 → M5**（删快照后启动要督导 tick）、**AC-61 → M3**（baseline 任务走完整状态链）。
有记录才计入覆盖，仍不算已验证；到期里程碑必须补上人工判定，deferred 不是永久豁免。

PRD rev20（2026-11-07）按 operator 的决定重排 M5：原 M5 的“评审闭环与裁决”整段（REQ-08/11/12–19/57）按 D4 顺延到 M6，新 M5 换成冷启动实验暴露的缺口修复（REQ-102…107），REQ-32（`codist.next`）从 M6 提前到 M5——它是同一件事实，与 REQ-102 共用一次实现，分在两个里程碑会让同一条命令被两张图分别认领。M5 的验收方式是重跑冷启动实验：同样的 27 份讨论、不给设计意见，从空目录走完 PRD → 架构 → 里程碑 → 第一张图，撞门禁次数显著低于 26 次。M5 7 条、M6 15 条、全表 107 条；六个里程碑与串行依赖不变。

PRD rev19 之后的第一版 `plan-milestones@2`（M4.2）：机器块新增 **ARCH 引用块**
（`arch{id,rev,hash}`，指向已注册且已签字的 `ARCH-0001` rev4）与 **规模提示** `scale_hint`。
规模提示给的是「平均每个里程碑完成 17%」：`ceil(100/17)=6`，推导出 6 个里程碑并记录推导依据；
17% **不是每个里程碑的硬指标**——实际按组件边界与交付顺序切成 32 / 24 / 17 / 12 / 7 / 15 条 REQ。
切分理由（组件边界、交付顺序、工程管理）沿用 rev9 的正文，不再重排。

## rev31（2026-11-29）：上游 pin 升到 PRD rev47 / ARCH rev48，REQ-182 归 M10

**为什么改。** 计划上一版 rev30 钉的是 `PRD-0001 rev40` 与 `ARCH-0001 rev34`，而账本此后已注册
PRD rev47（seq 1134）与 ARCH rev48（seq 1138），且 ARCH rev48 的注册事件钉的正是 PRD rev47——
三方 pin 里只有计划这一侧停在旧版，`codist.milestones check` 报 `E_MS_PRD_MISMATCH`。同一次修里补上
`REQ-182` 的归属（PRD rev44 新增，此前没有里程碑认领，报 `E_MS_REQ_ORPHAN`）。

**REQ-182 为什么进 M10 而不回填 M9。** REQ-182（评审执行位置：worker 触发、宿主执行）的实现已由
M9 的 `DRW-0045/T01` 交付并在 seq 1170 验收；但 M9 的 plan 钉的是 rev40，从未声明这条 REQ，收口判据
（seq 1280/1281）是按 15 条 REQ / 17 条 AC 成立的。把 REQ-182 塞回 M9 等于事后改写一个已收口里程碑的
范围并迫使它再收口一次；按「已收口的收口事实不改写」的口径，改由 M10 承接它的正式验收（AC-208 的
四个用例在 M10 收口时重跑），并把「M9 交付了未声明的 REQ」如实记账（`docs/M10-BACKLOG.md` A0c）。

**规模口径。** `scale_hint` 由 `target_count=12` 改为 `target_count=13`：REQ 仍是 182 条（REQ-182 自
rev44 起已在册），里程碑由 12 变 13 只因为新增 M10。M1…M9 的 `req_refs`、`after` 与起止状态一字未动。


## rev32（2026-11-29）：M10 拆成 M10A / M10B / M10C，上游 pin 升到 PRD rev48 / ARCH rev49

**为什么拆。** PRD rev48 一次新增 19 条 REQ（`REQ-183`…`REQ-201`）与 19 组验收（`AC-209`…`AC-227`），
一次收口会把「止血」和「新能力」混在同一个里程碑里：A 段的每一项都是后面每一轮都要过的关卡
（棘轮行限、仓外临时目录、重派路由、收口摘要可复跑、到期债、Git），不先修它们，B/C 的每一轮
都会多花时间等阻塞。拆分沿用 M5B/M5C/M7B 的既有先例。

**拓扑与归属。** `M10` 由三段取代：`M10A after ["M9"]`、`M10B after ["M10A"]`、`M10C after ["M10B"]`；
REQ 归属按依赖切：A 段 10 条（含 `REQ-182` 的正式验收）、B 段 4 条、C 段 6 条，合计 201 条。
M1…M9 的 `req_refs`、`after` 与起止状态一字未动；`prd` 钉 `PRD-0001 rev48`（`7c555eac…`），
`arch` 钉 `ARCH-0001 rev49`（`df32f246…`）。

**规模口径。** `scale_hint` 由 `target_count=13` 改为 `15`，与 15 个里程碑对齐；REQ 由 182 增到 201、
AC 由 208 增到 227，全部来自 README 已判定的 M10 需求文档二十二个锚点。

**A 段为什么含 `REQ-201`（统一授权命令）与 `REQ-193`（仪式命令化）。** A 段的棘轮额度、历史关图与到期债
顺延都需要「操作员授权一次」这个动作；现在 16 条 `grant.recorded` 全是一次性脚本写的，没有统一入口，
五类授权会各自发明一种写法。仪式命令化里的「拒未来 `--at`」与「`wait` 有界」正是 A 段白等的两个成因。

## rev33（2026-11-29）：仅跟 PRD rev49 / ARCH rev50 pin

M10A/B/C 及历史里程碑的 REQ 分配、依赖、起止状态和规模提示均沿用 rev32，仍为 15 个里程碑。旧机器块逐字留在 `run/m10/MILESTONES.rev32.md`；本草案只保留一个有效机器块。

## rev34（2026-11-29）：仅跟 PRD rev50 / ARCH rev51 pin

M10A/B/C 及历史里程碑的 REQ 分配、依赖、起止状态和规模提示均沿用 rev33，仍为 15 个里程碑。旧机器块逐字留在 `run/m10/MILESTONES.rev33.md`；本草案只保留一个有效机器块。

## rev35（2026-11-29）：钉 PRD rev51 / ARCH rev52；REQ-202 仅归 M10B

保持 15 个里程碑及既有依赖；M10A 10 条、M10B 5 条、M10C 6 条。REQ-187 的一般注册门在 M10B 实现任务落地并注册后切换，REQ-202 不进 M10A 或首图。旧机器块逐字留在 `run/m10/MILESTONES.rev33.md`；本草案只保留一个有效机器块。

## rev36（2026-12-01）：钉 PRD rev52 / ARCH rev56；REQ-203…REQ-209 归 M10B

保持 15 个里程碑与既有依赖；M10A 10 条、M10B 12 条、M10C 6 条，合计 209 条 REQ。PRD rev52 新增七条全部归 M10B：REQ-203/204/205/206 是 2026-11-30 与 2026-12-01T00:10 授权的四条，REQ-207/208/209 是 2026-12-01T08:15 授权认领 backlog Q（文档类评审执行面）的三条。上游 pin 改为 PRD rev52 与 ARCH rev56；里程碑划分本身不变。旧机器块逐字留在 `run/m11/MILESTONES.rev35.md`；本草案只保留一个有效机器块。

## rev37（2026-12-01）：REQ-185 / REQ-188 前移进 M10A；ARCH pin 重钉 rev59

操作员授权把「性质豁免契约」与「gate 裁决契约」提前到 M10A：AC-223 要求逐笔核「清偿 / REQ-185 性质豁免 / REQ-188 裁决」，而 rev36 把承载这两条契约的 REQ 排在 M10B，导致 M10A 的收口工具只能拒绝、无法正向判定。前移后 M10A 12 条、M10B 10 条，A/B/C 合计仍 28 条、209 条 REQ 全覆盖不变。ARCH pin 同步重钉到 rev59（棘轮结算与新模块预登记之后的现行版本）。

## rev38（2026-12-02）：ARCH pin 重钉 rev66

rev37 把 REQ-185 / REQ-188 前移进 M10A 时把 ARCH 钉在 rev59；此后 AC-211（`waiver_snapshot` 快照身份）与
AC-214（`gate_adjudication` 纯函数裁决）各自落地并把新模块转正，ARCH 已到 rev66。
本版只做机械重钉：`arch.rev 59→66`、`arch.hash` 同步为 rev66 正文摘要；PRD pin（rev52）、
15 个里程碑拓扑、M10A/B/C 的 12/10/6 划分与 209 条 REQ 覆盖一律不动。

## rev39（2026-12-05）：钉 PRD rev53 / ARCH rev74；REQ-210/211 归 M10C 收敛地基

操作员 2026-12-05T11:59-05:00 选择提前 M10C 收敛地基，范围仅限手动调查草稿 §05/§06。本版把 REQ-210（锁内单调有效时间与单一可见账本）和 REQ-211（任务谱系不收敛计数、@3 阻塞与收件箱）归入 M10C，并将 M10C 的标题、起点与目标补上这两项地基；其它章节不自动采纳。15 个里程碑拓扑、M10A/M10B 归属与既有需求正文不变。上游 pin 同步到 PRD rev53 与 ARCH rev74。

## rev41（2026-12-05）：M10C 地基前置解耦，允许先于 M10B 余项施工

操作员 2026-12-05T11:59-05:00 选择「A：提前 M10C 收敛地基」。rev40 虽已把 REQ-210/211 归入 M10C，但 M10C 仍 after M10B，导致 DRW-0063 挂起时 M10B 无法收口、M10C 地基图又无法注册的死锁。本版把 M10C 的 after 从 M10B 改为已收口的 M10A，使 M10C 与 M10B 成为可串行选择的两条后续线；本轮先施工 M10C 地基，再回 M10B 余项。15 个里程碑、PRD rev53、ARCH rev74、M10A/M10B 归属与全部需求正文不变。

## rev42（2026-12-05）：调整 M10C/M10B 展示顺序，匹配先地基后余项的实际施工线

rev41 已把 M10C 的前置改为 M10A，但里程碑数组仍把 M10B 放在 M10C 前。`next.collect_facts` 以数组顺序选首个未收口里程碑，因此把 M10B 的 DRW-0063 当作当前图，与账本已激活的 DRW-0064 冲突，督导派工被 `E_SUPERVISOR_WAKE_INVALID` 拒绝。本版只交换 M10B/M10C 的数组顺序，不改变 after、需求归属、PRD/ARCH pin 或任何需求正文；操作顺序明确为 M10C 地基 → M10B 余项。

```codist-milestones
{
  "schema": "codist/milestones@2",
  "prd": {
    "id": "PRD-0001",
    "rev": 54,
    "hash": "a40bd13d9e848253c05faa8359abec3637f43c69fc088f1064b6c14a2b06dccf"
  },
  "milestones": [
    {
      "id": "M1",
      "title": "地基与契约",
      "after": [],
      "from_state": "空仓库，只有工具骨架",
      "to_state": "讨论、PRD、里程碑、图纸四段跑通，账本读取面与消费者出口可用",
      "req_refs": [
        "REQ-01",
        "REQ-02",
        "REQ-03",
        "REQ-04",
        "REQ-05",
        "REQ-20",
        "REQ-21",
        "REQ-22",
        "REQ-23",
        "REQ-24",
        "REQ-25",
        "REQ-26",
        "REQ-27",
        "REQ-28",
        "REQ-37",
        "REQ-41",
        "REQ-42",
        "REQ-43",
        "REQ-44",
        "REQ-45",
        "REQ-46",
        "REQ-47",
        "REQ-48",
        "REQ-49",
        "REQ-50",
        "REQ-51",
        "REQ-52",
        "REQ-53",
        "REQ-54",
        "REQ-55",
        "REQ-60",
        "REQ-61"
      ]
    },
    {
      "id": "M2",
      "title": "可执行性与收口",
      "after": [
        "M1"
      ],
      "from_state": "图能出，但全检过了也可能执行不了，一动工就改不了",
      "to_state": "图纸的每条判定都有事实支撑：交付物真跑、能力反向追溯、覆盖闭包、自证与产物闭包、锚点哈希全部生效；图能改、能插 repair、预算到顶会跳闸、里程碑能收口、收口即移交、已收口的图可授权重开",
      "req_refs": [
        "REQ-39",
        "REQ-56",
        "REQ-58",
        "REQ-59",
        "REQ-62",
        "REQ-64",
        "REQ-65",
        "REQ-67",
        "REQ-69",
        "REQ-70",
        "REQ-71",
        "REQ-73",
        "REQ-74",
        "REQ-75",
        "REQ-76",
        "REQ-77",
        "REQ-82",
        "REQ-83",
        "REQ-84",
        "REQ-85",
        "REQ-86",
        "REQ-87",
        "REQ-88",
        "REQ-90"
      ]
    },
    {
      "id": "M3",
      "title": "施工闭环",
      "after": [
        "M2"
      ],
      "from_state": "任务都还停在 pending",
      "to_state": "一个任务能走到 completed（假 worker）",
      "req_refs": [
        "REQ-06",
        "REQ-07",
        "REQ-09",
        "REQ-10",
        "REQ-34",
        "REQ-35",
        "REQ-36",
        "REQ-38",
        "REQ-40",
        "REQ-63",
        "REQ-66",
        "REQ-68",
        "REQ-78",
        "REQ-79",
        "REQ-80",
        "REQ-81",
        "REQ-89"
      ]
    },
    {
      "id": "M4",
      "title": "设计链闭环与评审占位",
      "after": [
        "M3"
      ],
      "from_state": "任务到 completed 就停住，架构与里程碑还没有门",
      "to_state": "PRD、架构、里程碑与图纸四段在架构约束下闭环；注册前有可枚举的评审占位；整轮离线可复跑",
      "req_refs": [
        "REQ-72",
        "REQ-91",
        "REQ-92",
        "REQ-93",
        "REQ-94",
        "REQ-95",
        "REQ-96",
        "REQ-97",
        "REQ-98",
        "REQ-99",
        "REQ-100",
        "REQ-101"
      ]
    },
    {
      "id": "M5",
      "title": "冷启动缺口修复",
      "after": [
        "M4"
      ],
      "from_state": "有工具链，但从空目录开不了工，下一步只能撞门禁去试",
      "to_state": "空目录 → PRD → 架构 → 里程碑 → 第一张图全程不撞门禁跑通；next/init/统一入口/prd confirm/claims 增量合并/PRD 侧影响候选可用",
      "req_refs": [
        "REQ-32",
        "REQ-102",
        "REQ-103",
        "REQ-104",
        "REQ-105",
        "REQ-106",
        "REQ-107"
      ]
    },
    {
      "id": "M5B",
      "title": "修复轮：图纸静态检查与契约格式",
      "after": [
        "M5"
      ],
      "from_state": "图纸静态判据薄弱：8 条评审发现本该机器挡，却要靠人抓",
      "to_state": "7 条图纸/架构判据落地；存量图按生效点只读兼容，不被回溯打红",
      "req_refs": [
        "REQ-117",
        "REQ-118",
        "REQ-119",
        "REQ-120",
        "REQ-121",
        "REQ-122",
        "REQ-123"
      ]
    },
    {
      "id": "M5C",
      "title": "图纸契约提升：两条误报规则与 @7 生效点",
      "after": [
        "M5B"
      ],
      "from_state": "@7 可注册但两条静态规则误报（RUN5 实测 143+79 条），冷启动图纸被判死",
      "to_state": "技术选型只认显式声明、created 文件免方法级 AST；首次注册强制 @7 且存量不回溯；RUN6 收据证明规则可用",
      "req_refs": [
        "REQ-124",
        "REQ-125",
        "REQ-126"
      ]
    },
    {
      "id": "M6",
      "title": "四类制品评审：工具、契约、门禁与通道",
      "after": [
        "M5C"
      ],
      "from_state": "评审仍是人工占位与手工 codex 会话，四类制品没有统一评审契约",
      "to_state": "PRD/ARCH/里程碑/图纸各有 baseline+delta 通路；P0/P1 挡派工、P2 记收口债；argue 只占位；全局通道与探针可用",
      "req_refs": [
        "REQ-15",
        "REQ-18",
        "REQ-19",
        "REQ-29",
        "REQ-30",
        "REQ-31",
        "REQ-33",
        "REQ-57",
        "REQ-108",
        "REQ-109",
        "REQ-110",
        "REQ-111",
        "REQ-112",
        "REQ-113",
        "REQ-114",
        "REQ-115",
        "REQ-116",
        "REQ-127",
        "REQ-128",
        "REQ-129",
        "REQ-130",
        "REQ-131",
        "REQ-132",
        "REQ-133",
        "REQ-134",
        "REQ-135",
        "REQ-136",
        "REQ-137",
        "REQ-138",
        "REQ-139"
      ]
    },
    {
      "id": "M7",
      "title": "worker 运行时：四类 worker、三轴派发、提交门与收据",
      "after": [
        "M6"
      ],
      "from_state": "M6 已有全局评审通道与探针，codist.next 也能判阶段；缺的是派发合同的强制约束：没有类型映射、没有提交门、没有机器收据 schema",
      "to_state": "REQ-140…152 落地：四类 worker 与类型 md 注入、三轴派发且 stage 由工具给、提交合同与提交门（只关制品类）、只读干跑成功路径、激活前置与幂等、按类型 agent 通道与优先级探针及 dispatch.deferred、三层预算、收据契约与配置决定的自评审边界、worker 只申请不自裁、教学门，全部离线可跑通",
      "req_refs": [
        "REQ-140",
        "REQ-141",
        "REQ-142",
        "REQ-143",
        "REQ-144",
        "REQ-145",
        "REQ-146",
        "REQ-147",
        "REQ-148",
        "REQ-149",
        "REQ-150",
        "REQ-151",
        "REQ-152"
      ]
    },
    {
      "id": "M7B",
      "title": "需求变更冲击锥与无自锁对齐流",
      "after": [
        "M7"
      ],
      "from_state": "M7 已收口，但需求变动仍触发无关全链重钉、ARCH 例外绑版本号连坐、老图 amend 被迫整图重写，且影响面二阶传导靠人工且静态门可能自锁收敛动作",
      "to_state": "REQ-153…157 落地：三张 ARCH 例外表双锚到期与 RUN-DEBT 收口门、老图 amend 显式 legacy_schema、arch check 在建模块 warning；slice_digest.verify_upstream_pin 唯一入口与真实历史回填；impact@2 钉死 inputs[] 冲击锥；alignment 与 kind:align 无自锁对齐流；全仓 AST 码扫描三分类、8 场景族零 override 跃迁证明与六处 AC 收紧实证，ARCH rev27 六模块转 existing",
      "req_refs": [
        "REQ-153",
        "REQ-154",
        "REQ-155",
        "REQ-156",
        "REQ-157"
      ]
    },
    {
      "id": "M8",
      "title": "Worker 标准工具化与评审收口：worker 入口、薄通道适配器、统一 agent 配置、账本 L1/L2 投影、教学三件套与评审三段改造",
      "after": [
        "M7B"
      ],
      "from_state": "M7B 已收口：评审能挡、对齐流不自锁；但 worker 没有标准入口（督导手写一次性派发脚本）、通道各写各的配方、配置分裂在 reviewers.json 与 worker/*.json、代码评审三遍串行成本高且无增量锁焦、账本只有整本读取面",
      "to_state": "REQ-12/13/14/16/17 改写与 REQ-158…168 落地：codist.worker 标准入口与四阶段最小上下文切片、只守禁止写集不设允许写集、status.json + status/watch 廉价进度监听、七种终态信封原子落盘与已配置回调交付同一信封一次（未配置不调用，自动唤醒归 M9）、账本 L1/L2 只读投影与 deferred.resume_after、.skeleton 与 ≤60 行作战卡及防带偏安全阀、agents.json 统一配置（CODIST_HOME 与项目覆盖）、agy/codex/dsh/custom-cli/fake 五通道薄适配器与串行探针退避、代码评审本地零 Token 预筛 + 单次三透镜必答 + delta 锁焦复审与 code-bundle 报告契约，全部离线可跑通",
      "req_refs": [
        "REQ-12",
        "REQ-13",
        "REQ-14",
        "REQ-16",
        "REQ-17",
        "REQ-158",
        "REQ-159",
        "REQ-160",
        "REQ-161",
        "REQ-162",
        "REQ-163",
        "REQ-164",
        "REQ-165",
        "REQ-166",
        "REQ-167",
        "REQ-168"
      ]
    },
    {
      "id": "M9",
      "title": "机器督导常驻运行时：单实例守护、有序图纸队列、终态分流与双栈唤醒、软预算与熔断、交接班租约与临时任务",
      "after": [
        "M8"
      ],
      "from_state": "M8 已收口：worker 与评审都有标准入口与完工通知接缝，但督导仍靠人工值守——没有自动 tick、没有消费完工信箱唤醒下一棒、历史检索与收口清债仍靠人工翻账本",
      "to_state": "REQ-08/11/169 与 REQ-170…REQ-181 落地：2s tick 与 15m/1h/3h 退避、findings 裁决与 repair 插入、单实例守护锁与孤儿在途对账、1 激活 + 有序 pending 图纸队列与 repair 压栈、.done.json 终态分流与 Pull/Push 双栈唤醒及 stall_timeout_s 自愈、开工前 preview 与非常规直写、agents.json supervisor 段（task_budget_s 软水位 kill/extend 与 max_duty_dispatches/on_breaker）、按日期归档的一屏简报、代决权与四禁区硬拦、K 次不收敛阶梯熔断、仓外租约 epoch 与温/冷双模交接、临时单独任务读写排他；ledger query 历史检索与 stage=close 的 L4 清债台账，全部离线可跑通",
      "req_refs": [
        "REQ-08",
        "REQ-11",
        "REQ-169",
        "REQ-170",
        "REQ-171",
        "REQ-172",
        "REQ-173",
        "REQ-174",
        "REQ-175",
        "REQ-176",
        "REQ-177",
        "REQ-178",
        "REQ-179",
        "REQ-180",
        "REQ-181"
      ]
    },
    {
      "id": "M10A",
      "title": "止血与解锁：发布卫生、到期债、运行期缺陷、重派路由、预检、棘轮额度、图纸终态与仪式命令化",
      "after": [
        "M9"
      ],
      "from_state": "M9 已收口：REQ-182 的实现已由 DRW-0045/T01 交付但 M9 的 plan 未声明它；棘轮每修一次门禁都要先升 ARCH；仓内临时目录与缺少超时的 `supervisor wait` 会让 worker 轮白等；已收口里程碑里的未受理任务没有重派入口；21 张前账本图与 DRW-0044 关不了图；148 条账本事件不在 Git 里；11-30 有 4 条契约债到期",
      "to_state": "REQ-182 的 AC-208 四例在 M9 之上重跑通过；棘轮额度可常设授权（50%/100%）、单文件行限进 `.codist/agents.json` 且改配置不追溯基线；`doctor --preflight` 与派工器把仓外 TEMP、超时、pin 漂移挡在通道之前；`worker run --dispatch-target` 可重派已收口里程碑的激活任务并新增 `BLOCK_NO_ROUTE`；46 张图全部有终态（三种 `basis`）；收口摘要同树两次逐字相等；11-30 的 4 条契约债按授权顺延到 M10 收口；M9 收口成果分四个提交入 Git；`codist grant record/list/revoke` 可用；REQ-185 的性质评审与 `evidence.waived` 永久豁免契约、REQ-188 的 `finding.adjudicated@2` gate 裁决契约前移进本里程碑（操作员 2026-12-01 授权，用于让 AC-223 的三类合规凭证可判），连同其 AC-211 / AC-214 用例",
      "req_refs": [
        "REQ-182",
        "REQ-184",
        "REQ-186",
        "REQ-190",
        "REQ-192",
        "REQ-193",
        "REQ-196",
        "REQ-197",
        "REQ-198",
        "REQ-201",
        "REQ-185",
        "REQ-188"
      ]
    },
    {
      "id": "M10C",
      "title": "收敛地基、通道与教学：单一可见账本、谱系止损、简易修订、设计派工、错误封套、教学遥测与决策收件箱",
      "after": [
        "M10A"
      ],
      "from_state": "A 段已收口，B 段仍在施工；恢复投影混用语义绑定因果与提交时点因果，谱系失败缺少累计止损。操作员选择先交付 M10C 收敛地基，再续 M10B 余项",
      "to_state": "先交付 REQ-210/211 收敛地基：生产写者在同一次持锁内单次读钟并计算单调 effective_at，历史事件不改写，九类消费者共用唯一可见账本；任务谱系沿 superseded_by/repair/显式继承累计，仅同谱系 accepted 清零，第六次正式评审失败或第三轮修复先到即触发 BLOCK_LINEAGE_NONCONVERGENT 与一条收件箱记录。地基完成后再交付操作员授权 fastlane@1 后 ≤3 条 REQ 批量注册并插队、设计阶段 adhoc 派工、所有 CLI 拒绝输出带可执行 fix、teaching stats 与提示包、codist inbox 五类待决事项一屏汇总，以及能产出过 sources check 讨论记录的访谈 skill",
      "req_refs": [
        "REQ-183",
        "REQ-189",
        "REQ-191",
        "REQ-194",
        "REQ-199",
        "REQ-200",
        "REQ-210",
        "REQ-211",
        "REQ-212",
        "REQ-213",
        "REQ-214"
      ]
    },
    {
      "id": "M10B",
      "title": "门禁说真话：受理版钉 basis、收口两栏、红绿配对、负例阻断、证据豁免、文档评审桥与裁决扩展",
      "after": [
        "M10A"
      ],
      "from_state": "A1–A4/A6 未落地：验收门与收口回放对同一红项给出相反结论；文档类评审仍是占位（不调模型、`independent=false`），46 条占位只是记账；门禁码与评审 finding 冲突时没有出口",
      "to_state": "受理时把规则版本钉进 `task.accepted.basis`，收口按 `policy_id` 输出历史与当前两栏，红绿配对改为同任务同断言的一次修前红加一次修后绿，负例在编写期阻断，replay-basis 删除；四类文档经宿主桥产出真评审且注册门按 findings 判（生效点后不接受占位）；REQ-187 的 M10B 实现任务落地并注册后切换一般注册门；仅本段交付跨派发 delta 前报；M10B 另交付宿主侧清单生产者、暂停后裁决恢复、督导消费既有重派与预检入口、验收缺陷重开闭环，以及文档类评审的执行面（REQ-207～209）",
      "req_refs": [
        "REQ-187",
        "REQ-195",
        "REQ-202",
        "REQ-203",
        "REQ-204",
        "REQ-205",
        "REQ-206",
        "REQ-207",
        "REQ-208",
        "REQ-209"
      ]
    }
  ],
  "arch": {
    "id": "ARCH-0001",
    "rev": 76,
    "hash": "d9b1f1610fa924505f04c5ce7d40a230ba0efc78ce6a429e6038ae6e502bc1f1"
  },
  "scale_hint": {
    "mode": "target_count",
    "target": 15,
    "derived_count": 15,
    "rationale": "214 条 REQ / 240 条 AC / 15 个里程碑。M10A 十二条、M10B 十条、M10C 十一条（原六条加 REQ-210/211 收敛地基与 REQ-212/213/214 修复 V3）；A/B/C 合计 33 条，214 条 REQ 全覆盖。rev41 按操作员 11:59 授权把 M10C 前置从 M10B 改为 M10A；rev42 仅把 M10C 排到 M10B 前；rev43 仅把 REQ-212..214 加入 M10C，并重钉 PRD rev54 与 ARCH rev76。依赖、既有归属与需求正文不变。"
  }
}
```
