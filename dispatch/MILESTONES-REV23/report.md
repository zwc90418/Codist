STATUS: done

# MILESTONES rev23 回执（定稿 pin：PRD rev33 / ARCH rev19）

结论：`docs/MILESTONES.draft.md` 是 11 个里程碑，pin 定稿为 **PRD-0001 rev33 / ARCH-0001 rev19**
（都是「运行时最新已注册版本」）；四条验收命令在定稿字节上全绿（`check`/`propose`/`arch check`/
`doctor` 全 exit 0，01/03 输出为空＝无 findings）；ARCH 确认门现为 `none`（无 hold、不需要 grant）；
按定稿字节重评三轮归零（P0=0、P1=0、P2=0、P3=1 记录不改）；`reviews/MILESTONES.rev23.review.json`
已按定稿字节重写，自检注册门 `pass-with-notes`（`findings=[]`）。**`confirm` 没跑**（归督导）。

## 1. 现场变更与 pin（以打印为准）

| 事件 | 事实 |
|---|---|
| PRD 升版 | PRD-0001 **rev33**，账本 `prd.registered` **seq244**，内容与 rev32 逐字相同，只改 `revision` 与 `confirmation`（operator 夜间授权代签） |
| ARCH 升版 | ARCH-0001 **rev19**，账本 `arch.registered` **seq245**，只把 PRD pin 从 rev32 换到 rev33（组件/模块/层/ADR 与 rev18 相同） |
| 影响面 | `arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json` 已注册，`level=none`（diff 为空集、`verified_content=true`） |

| pin | 值（与打印逐字一致） | 来源 |
|---|---|---|
| `prd` | `PRD-0001` rev `33` / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` | 账本 seq244 |
| `arch` | `ARCH-0001` rev `19` / `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` | 账本 seq245 |

复核命令打印：`registered_content_hash(...,'prd','PRD-0001',33)`=`133accf16225…`、
`(...,'arch','ARCH-0001',19)`=`9377c816663a…`；`arch.rev=18` 现会报 `E_MS_ARCH_STALE`，已不钉。
（交接来的第一条指令写的是 `arch rev18`，当时最新确实还是 18；第二条指令把 rev19 定死，与这里一致。
**没有**用 `arch/REGISTRY.json` 的旧投影。）

## 2. 11 个里程碑（内容与上一版逐字相同，只换了 pin）

| id | title | after | req 数 |
|---|---|---|---|
| M1 | 地基与契约 | `[]` | 32 |
| M2 | 可执行性与收口 | `["M1"]` | 24 |
| M3 | 施工闭环 | `["M2"]` | 17 |
| M4 | 设计链闭环与评审占位 | `["M3"]` | 12 |
| M5 | 冷启动缺口修复 | `["M4"]` | 7 |
| M5B | 修复轮：图纸静态检查与契约格式 | `["M5"]` | 7 |
| M5C | 图纸契约提升：两条误报规则与 @7 生效点 | `["M5B"]` | 3 |
| M6 | 四类制品评审：工具、契约、门禁与通道 | `["M5C"]` | 30 |
| **M7** | **worker 运行时：四类 worker、三轴派发、提交门与收据** | `["M6"]` | **13** |
| M8（原 M7） | 督导运行时：tick、预算、裁决与 repair | `["M7"]` | 2 |
| M9（原 M8） | 代码三遍评审：复用制品评审骨架 | `["M8"]` | 5 |

合计 152 条引用、去重 152 条；单链无悬空/自指/环。M1…M6、M5B、M5C 的 `req_refs`/`after`/
`from_state`/`to_state` 与 `docs/plan.milestones.json`（rev22 投影）逐字一致，只把原指向旧
M7/M8 的 `after` 同步成 M8/M9（证据：`work/summary.txt`）。

## 3. M7 的 13 条 REQ 与 from/to 断言

`from_state`＝「M6 已有全局评审通道与探针，`codist.next` 也能判阶段；缺的是派发合同的强制
约束：没有类型映射、没有提交门、没有机器收据 schema」
`to_state`＝「REQ-140…152 落地：四类 worker 与类型 md 注入、三轴派发且 stage 由工具给、
提交合同与提交门（只关制品类）、只读干跑成功路径、激活前置与幂等、按类型 agent 通道与
优先级探针及 `dispatch.deferred`、三层预算、收据契约与配置决定的自评审边界、worker 只申请
不自裁、教学门，全部离线可跑通」

| REQ | 需求要点 | `from_state` 对应（原句） | `to_state` 对应（原句） |
|---|---|---|---|
| 140 | 四类 worker 闭集、类型→制品/写权唯一映射 | 没有类型映射 | 四类 worker 与类型 md 注入 |
| 141 | 三轴独立、stage 由工具给、只督导可派发 | `codist.next` 也能判阶段（尚未成强制字段） | 三轴派发且 stage 由工具给 |
| 142 | 各类型阶段序列、提交进 reviewing | 缺的是派发合同的强制约束 | 提交合同 |
| 143 | 提交门只关制品类、findings 条件 | 没有提交门 | 提交门（只关制品类） |
| 144 | 干跑前置：只读 runner、不提交 | 缺的是派发合同的强制约束 | 只读干跑成功路径 |
| 145 | 按类型通道组、探针、`dispatch.deferred` | 没有类型映射（无按类型通道组） | 按类型 agent 通道与优先级探针及 `dispatch.deferred` |
| 146 | 三层预算互不抵扣、三事件口径 | 缺的是派发合同的强制约束 | 三层预算 |
| 147 | 类型 md 内联注入、sha256 回指 | 缺的是派发合同的强制约束 | 类型 md 注入 |
| 148 | 收据契约 `codist/worker-receipt@1` | 没有机器收据 schema | 收据契约 |
| 149 | worker 只申请不自裁、不 waive | 缺的是派发合同的强制约束 | worker 只申请不自裁 |
| 150 | 激活前置、(id,revision) 幂等 | 缺的是派发合同的强制约束 | 激活前置与幂等 |
| 151 | 通道/模型/rubric 由配置决定、报告只读 | 缺的是派发合同的强制约束 | 配置决定的自评审边界 |
| 152 | 收口附教学增量与复跑证据 | 缺的是派发合同的强制约束 | 教学门 |

13 条在 `to_state` 里**都有对应说法、无写超**（评审 r3 逐条核过）；M8 的 tick/重试裁决、
M9 的代码三遍评审都没进 M7（REQ-12/13/14/16/17 在 M9，REQ-08/11 在 M8）。

## 4. 机器门（定稿字节上重跑；`run/gates.log` 逐条追加）

| 命令 | 输出 | 退出码 |
|---|---|---|
| `py -m codist.milestones check docs/MILESTONES.draft.md` | `run/01-ms-check.out`（0 字节＝无 findings） | **0** |
| `py -m codist.milestones propose docs/MILESTONES.draft.md` | `run/02-ms-propose.out`（PRD rev33、152 条） | **0** |
| `py -m codist.arch check arch/ARCH-0001.md` | `run/03-arch-check.out`（0 字节） | **0** |
| `py -m codist.doctor --skills` | `run/04-doctor.out`（五片 skill + 一片路由、32 条命令核对通过） | **0** |

换 pin 过程中确实红过，也记在流水里：只把 `prd` 改成 rev33 而 `arch` 还钉 rev18 时，
`check` 报 `E_MS_PRD_MISMATCH /arch`（三方 pin 不一致，ARCH 事件仍钉 rev32）、`arch check` 报
`E_ARCH_PRD_NOT_LATEST`；把 pin 退回 rev32 也不成立（`E_MS_PRD_MISMATCH /prd`，PRD 工作稿已是
rev33，对照见 `work/check-with-rev32-pin.md` 与流水）。ARCH rev19 注册后两条路都通。
负向对照（删 M7 的 REQ-147）仍报 `E_MS_REQ_ORPHAN`、exit 2。

**ARCH 确认门**（`check` 不跑它；独立只读证据 `run/05-arch-gate.json|.txt`，脚本
`work/arch_gate_probe.py`，UTF-8 直写、U+FFFD=0）：两种 `now` 情形都是 `findings=[]`、
`gate={"kind":"none","impact":"none"}`——33/19 影响面记录 `level=none`，所以**没有 major hold，
也不需要 M5C/M6 的 grant**（GRANT-M5C-M6 与「hold 未清」只属于中间的 rev32/rev18 状态，已写进
`prompt.md` 定稿补记作历史）。`confirm` 仍须督导按**真实时点**跑。

## 5. 评审：pin 定稿版 3 轮（旧 rev32/rev18 三轮作废归档）

| 轮次 | 记录 | 结论 | findings |
|---|---|---|---|
| r1 | `codex-r1.md` | PASS-WITH-NOTES | 1×P2（活跃合同仍写 pin 32/18，证据描述还是旧版本对）＋1×P3（probe 措辞） |
| r2 | `codex-r2.md` | PASS-WITH-NOTES | 1×P2（ARCH 门证据仍称 major/grant，而 33/19 影响面已是 `level=none`）＋同一 P3 |
| r3 | `codex-r3.md` | PASS-WITH-NOTES | **P0=0、P1=0、P2=0**；1×P3（probe 措辞，按合同只记录不改） |

两条 P2 都是**改文本**修掉：`prompt.md` 加「定稿补记」（pin 33/19、32/18 失效、`arch.rev=18`
会 stale、证据对应关系、旧 major/grant 作废），并按最新证据重采 `05-arch-gate.*`。
题面：`review-task-r1..r3.md`。旧三轮（rev32/rev18 版，含当时的 `report.md` 与题面）归档在
`superseded-rev32-pin/`，且有 `README.md` 逐项标注「历史、不是当前结论」；当时修掉的文本
（M7 补 REQ-144/145/149 的对应、`from_state` 承认 `codist.next`、自评审写成配置决定、
开头表标 rev20 快照）都保留在定稿版本里。

**偏差声明（仍然有效）**：M7 的 `title`/`after`/`req_refs` 与操作员给定逐字一致；`from_state`/
`to_state` 在给定字面量上做了加法与两处措辞更正（补 REQ-144/145/149、`codex 自评审边界`→
`配置决定的自评审边界`、`stage 由 worker 自报`→承认 `codist.next` 已能判阶段），原因是第一轮
评审的 P1/P2。其余 10 个里程碑一字未动。

## 6. 评审记录与注册门自检

`reviews/MILESTONES.rev23.review.json`（`codist/review@2`，`mode=delta`、`stage=已完工`、
`conclusion=pass-with-notes`、`at=2026-11-16T03:02:37+08:00`）：

- `input.artifact`：`kind=milestones`/`id=MILESTONES`/`rev=23`（`milestones.next_rev` 从账本推出）/
  `sha256=2580a737570149d76508b384236705693200bd7d023b9a91200786a1131182bb`/`bytes_len=17833`。
  **sha256 与文件当前字节一致=True**，bytes_len 一致（`run/06-review-record-check.txt`）。
- `input.pins`：PRD rev33 + ARCH rev19（照抄 seq244/245）。
- `coverage`：152 `req_refs` + 178 `ac_refs` 全量、`tasks=[]`、
  `anchors=codist/2026-11-15-m7-worker#01…#15`。
- 自检（`work/selfcheck_registration.py`，走 `review_record_gate.gate` 同一判定）：
  `review_gate_findings=[]`、**`registration.verdict=pass-with-notes`**、`findings=[]`；
  `debt` 是共享 P2 债表里的 5 条存量（RUN9-P2-04…07、HIST-P2-01，均带 owner/到期），不挡注册。

## 7. 写过的与没碰的

写过：`docs/MILESTONES.draft.md`、`dispatch/MILESTONES-REV23/**`（题面、codex 记录、归档、
`work/` 脚本与取证、`run/` 输出与 `gates.log`、`prompt.md` 的两段 worker 补记）、
`reviews/MILESTONES.rev23.review.json`，以及合同要求的四条命令输出 `run/01…04-*.out`。
（`prompt.md` 是督导的合同：合同原文一字未改，只在末尾追加/改写**自己写的**补记段。）

**没碰**：`prd/`、`arch/`、`drawings/`、`ledger/`、`src/`、`tests/`、`docs/plan.milestones.json`
（它仍是 PRD rev31 / 10 个里程碑，证明 `confirm` 没跑）、`skills/`、`docs/` 下其它文件。
没有跑全量测试套件（另一路在并发改 `src/`，本任务只读它）。**没 Git**：没有 commit / add /
checkout / reset / stash，也没用 git 读历史——既有里程碑的一致性是拿 `docs/plan.milestones.json`
投影与账本比对的。
