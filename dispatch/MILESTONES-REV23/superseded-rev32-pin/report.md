STATUS: done

# MILESTONES rev23 回执（M7 worker / M8 督导 / M9 代码评审）

结论：`docs/MILESTONES.draft.md` 已升到 11 个里程碑并重钉 PRD rev32 / ARCH rev18；
`py -m codist.milestones check` 退出码 **0**（无 findings）；三轮只读评审归零
（P0=0、P1=0、P2=0、P3=1 记录不改）；`reviews/MILESTONES.rev23.review.json` 已落盘，
自检注册门 **`pass-with-notes`**（findings 为空）。`confirm` 没跑（按合同归督导）。

## 1. 11 个里程碑（顺序即 id 顺序）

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

合计 152 条 req 引用、去重后 152 条；`after` 单链无悬空/自指/环。
M1…M6、M5B、M5C 的 `req_refs`/`after`/`from_state`/`to_state` 与 `docs/plan.milestones.json`
（rev22 已确认投影）逐字一致——只把原指向旧 M7/M8 的 `after` 同步成 M8/M9。
证据：`dispatch/MILESTONES-REV23/work/summary.txt`。

## 2. M7 的 13 条 REQ 与 from/to 断言

`from_state`＝「M6 已有全局评审通道与探针，`codist.next` 也能判阶段；缺的是派发合同的强制
约束：没有类型映射、没有提交门、没有机器收据 schema」
`to_state`＝「REQ-140…152 落地：四类 worker 与类型 md 注入、三轴派发且 stage 由工具给、
提交合同与提交门（只关制品类）、只读干跑成功路径、激活前置与幂等、按类型 agent 通道与
优先级探针及 `dispatch.deferred`、三层预算、收据契约与配置决定的自评审边界、worker 只申请
不自裁、教学门，全部离线可跑通」

| REQ | 需求要点 | `from_state` 里的对应（原句） | `to_state` 里的对应（原句） |
|---|---|---|---|
| 140 | 四类 worker 闭集、类型→制品/写权唯一映射 | 没有类型映射 | 四类 worker 与类型 md 注入 |
| 141 | 三轴独立、stage 由工具给、只督导可派发 | `codist.next` 也能判阶段（尚未成为派发合同强制字段） | 三轴派发且 stage 由工具给 |
| 142 | 各类型阶段序列、提交进 reviewing | 缺的是派发合同的强制约束 | 提交合同 |
| 143 | 提交门只关制品类、findings 条件 | 没有提交门 | 提交门（只关制品类） |
| 144 | 干跑前置：只读 runner、不提交、不进提交门 | 缺的是派发合同的强制约束 | 只读干跑成功路径 |
| 145 | 按类型通道组、探针、`dispatch.deferred` | 没有类型映射（没有按类型的通道组） | 按类型 agent 通道与优先级探针及 `dispatch.deferred` |
| 146 | 三层预算互不抵扣、三事件口径 | 缺的是派发合同的强制约束 | 三层预算 |
| 147 | 类型 md 内联注入、sha256 回指 | 缺的是派发合同的强制约束 | 类型 md 注入 |
| 148 | 收据契约 `codist/worker-receipt@1` | 没有机器收据 schema | 收据契约 |
| 149 | worker 只申请不自裁、不 waive | 缺的是派发合同的强制约束 | worker 只申请不自裁 |
| 150 | `drawing.activated` 前置、(id,revision) 幂等 | 缺的是派发合同的强制约束 | 激活前置与幂等 |
| 151 | 通道/模型/rubric 由配置决定、报告只读 | 缺的是派发合同的强制约束 | 配置决定的自评审边界 |
| 152 | 里程碑收口附教学增量与复跑证据 | 缺的是派发合同的强制约束 | 教学门 |

**没有一条 REQ 在 to_state 里缺席**（评审 r3 逐条核过），也**没有写超**：M8 的督导 tick
调度、重试预算裁决与 M9 的代码三遍评审都没进 M7；REQ-12/13/14/16/17 在 M9，REQ-08/11 在 M8。

## 3. 上游 pin 与来源条目

| pin | 值 | 来源 |
|---|---|---|
| `prd` | `PRD-0001` rev `32` / `ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a` | 账本 `prd.registered`（`ledger/current.jsonl` 第 242 行），不是工作稿 |
| `arch` | `ARCH-0001` rev `18` / `fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a` | 账本 `arch.registered`（同文件第 243 行）；**没有**用 `arch/REGISTRY.json` 的 rev3/rev4 |

复核命令逐字一致（`review_store.registered_content_hash`）：
PRD=`ce1a577a…0076a`、ARCH=`fed7b623…bd5a`，与机器块逐字相同；ARCH rev18 是账本里
ARCH-0001 的最新已注册版本，其事件内钉的 `prd` 同为 PRD-0001 rev32 / 同一 hash。

## 4. 机器门（都真跑，`dispatch/MILESTONES-REV23/run/gates.log` 逐条追加）

| 命令 | 输出 | 退出码 |
|---|---|---|
| `py -m codist.milestones check docs/MILESTONES.draft.md` | `run/01-ms-check.out`（0 字节＝无 findings） | **0** |
| `py -m codist.milestones propose docs/MILESTONES.draft.md` | `run/02-ms-propose.out`（PRD rev32、152 条需求清单） | **0** |
| `py -m codist.arch check arch/ARCH-0001.md` | `run/03-arch-check.out`（0 字节） | **0** |
| `py -m codist.doctor --skills` | `run/04-doctor.out`（五片 skill+路由、32 条命令核对通过） | **0** |

负向对照（证明门真的会咬）：把 M7 的 REQ-147 删掉的副本
`dispatch/MILESTONES-REV23/work/neg-orphan.md` 报 `E_MS_REQ_ORPHAN`、退出码 **2**。

最终复核（另一路并发在改 `src/`，所以收尾时又跑了一遍）：`check` 仍 **exit 0**、注册门自检仍
`pass-with-notes`，`docs/MILESTONES.draft.md` 的 sha256 未变
（`a2c0e895b72583d86aa318ff20c4215b675c7a1fd3765b019dd83c334ecbe546`）。中文证据的
U+FFFD 复核见 `run/09-encoding-check.txt`（全为 0）。

**ARCH 确认门不在 `check` 里**（`check` 只跑 `validate` + `upstream_pin_findings`）。独立只读
证据 `run/05-arch-gate.json|.txt`（脚本 `work/arch_gate_probe.py`，UTF-8 直写、U+FFFD=0）：

- 不注入 `now`：两条 `E_MS_ARCH_HOLD`（rev32/rev18 影响面 `major`；授权未命中，未注入时钟
  无法判到期）→ `gate=null`。
- 注入示例时点 `now=2026-11-16T02:30:00+08:00`：findings 为空，`gate.kind=grant`，
  `grant_id=GRANT-M5C-M6-2026-11-12`，来源
  `operator@2026-11-12T18:12+08:00（选 A，REQ-98 通道④，放行 M5C 收口与 DRW-0016 rev2 注册、M6 派工）`，
  范围 `["M5C","M6"]`，到期 `2026-11-30T23:59:59+08:00`。

因此：**major hold 未清**，M7/M8/M9 没有单独派工授权；`confirm` 必须由督导用**真实确认时点**
重判（且须在 2026-11-30 前），不能沿用上面的示例时点。这条更正已追加到
`dispatch/MILESTONES-REV23/prompt.md` 末尾的「更正（worker 补记 / ANNOTATION）」一节。

## 5. 评审：3 轮，归零

| 轮次 | 记录 | 结论 | findings |
|---|---|---|---|
| r1 | `codex-r1.md` | FAIL | 1×P1（M7 的 `to_state` 漏 REQ-144/145/149）+6×P2（`from_state` 说错现状、`codex` 窄化 REQ-151、「九个里程碑」应为十个、开头六行表过时、题面证据路径错、`check` exit 0 被当确认门） |
| r2 | `codex-r2.md` | PASS-WITH-NOTES | 2×P2（合同更正缺失、ARCH 证据含 117 个 U+FFFD 且命令与输出不符） |
| r3 | `codex-r3.md` | PASS-WITH-NOTES | **P0=0、P1=0、P2=0**；1×P3（probe 措辞「未改任何仓库文件」不准确，按合同只记录不改） |

题面分别是 `review-task-r1.md`、`-r2.md`、`-r3.md`（r1/r2 的题面原文保留，不复改，
r3 题目里说明了证据路径的更正）。r1 的 P1 与全部 P2 都**改了文本**（不是豁免）：
M7 补只读干跑/按类型通道探针/`dispatch.deferred`/worker 只申请不自裁，`from_state` 改成
承认已有 `codist.next` 与通道、缺机器合同，自评审写成「配置决定」，开头表格加 rev20 快照说明；
r2 的两条 P2 用「合同补记 + 入库脚本重采证据」修掉。

**偏差声明（必读）**：M7 的 `title`/`after`/`req_refs` 与操作员给定的逐字一致；`from_state`/
`to_state` 在给定字面量的基础上做了**加法与两处措辞更正**（补 REQ-144/145/149 的对应说法、
`codex 自评审边界`→`配置决定的自评审边界`、`stage 由 worker 自报`→承认 `codist.next` 已能判
阶段），原因是 codex r1 的 P1/P2：不补则 13 条 REQ 里有 3 条在目标状态无对应说法。其余 10 个
里程碑一字未动。

## 6. 评审记录与注册门自检

`reviews/MILESTONES.rev23.review.json`（`codist/review@2`，`mode=delta`、`stage=已完工`，
`conclusion=pass-with-notes`，`at=2026-11-16T02:34:06+08:00`）：

- `input.artifact`：`kind=milestones` / `id=MILESTONES` / `rev=23`（由 `milestones.next_rev` 从账本
  推出，不是硬编码）/ `path=docs/MILESTONES.draft.md` /
  `sha256=a2c0e895b72583d86aa318ff20c4215b675c7a1fd3765b019dd83c334ecbe546` /
  `bytes_len=17833`。**sha256 与文件当前字节一致 = True**，bytes_len 也一致（`run/06-review-record-check.txt`）。
- `coverage`：152 条 `req_refs` + 178 条 `ac_refs` 全量、`tasks=[]`、
  `anchors=codist/2026-11-15-m7-worker#01…#15`。
- `input.pins`：PRD rev32 + ARCH rev18（照抄账本注册事件）。
- 自检：`work/selfcheck_registration.py` 走 `review_record_gate.gate` 的同一判定 →
  `review_gate_findings=[]`，**`registration.verdict=pass-with-notes`**（`findings=[]`；
  `debt` 是共享 P2 债表里的 5 条存量：RUN9-P2-04…07、HIST-P2-01，均带 owner/到期，
  `table={count:5,state:"items"}`，不挡注册）。

## 7. 写过的与没碰的

写过：`docs/MILESTONES.draft.md`、`dispatch/MILESTONES-REV23/**`（题面、codex 记录、`work/`
脚本与取证、`run/` 输出与 `gates.log`、`prompt.md` 末尾补记）、
`reviews/MILESTONES.rev23.review.json`，以及合同要求的四条命令输出 `run/01…04-*.out`。

**没碰**：`prd/`、`arch/`、`drawings/`、`ledger/`、`src/`、`tests/`、`docs/plan.milestones.json`
（它仍是 PRD rev31 / 10 个里程碑，证明 `confirm` 没跑）、`skills/`、`docs/` 下其它文件。
没有跑全量测试套件（另一路在改 `src/`）。**没 Git**：没有 commit / add / checkout /
reset / stash，也没有用 git 读历史（既有里程碑的一致性是对 `docs/plan.milestones.json`
投影与账本做的比对，不是对 git 做的）。
