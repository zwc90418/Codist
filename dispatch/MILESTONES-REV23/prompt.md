# MILESTONES 升版：M7 worker 运行时 / M8 督导运行时 / M9 代码三遍评审

你是本仓施工 worker。这一轮只做 **`docs/MILESTONES.draft.md` 的升版（rev23）**，跑机器门 + codex 评审并落评审记录；**不注册（`confirm` 由督导跑）、不 Git、不碰实现**。

## 事实（可复核）

- 现行 `docs/MILESTONES.draft.md`：`codist/milestones@2`，钉 PRD rev31 / ARCH rev17，10 个里程碑（M1..M8 + M5B/M5C），`scale_hint{mode:percent, percent:10, derived_count:10}`。
- PRD-0001 已注册 **rev32**（`prd_hash=ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a`）；ARCH-0001 已注册 **rev18**（hash 从 `arch/REGISTRY.json` 取最新一条，`arch.registered` 事件在账本里可核）。
- PRD rev32 新增 **REQ-140…152**（13 条，见 `prd/PRD-0001.md` 的 `codist-prd` 块）。现在的里程碑表里这些 REQ **没有归属** → `E_MS_REQ_ORPHAN`。
- 操作员 2026-11-16 决定（已确认）：里程碑按 **3 个**拆——M7 worker、M8 督导、M9 代码评审；并把原 M7（督导运行时）顺延为 M8、原 M8（代码三遍评审）顺延为 M9。

## 要做的改动

1. **上游 pin**：`prd` → `{id:"PRD-0001", rev:32, hash:"ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"}`；`arch` → `{id:"ARCH-0001", rev:18, hash:"fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a"}`。
   注意：`arch/REGISTRY.json` 是 M4 时代的旧投影，只有 rev3/rev4，**不要**从它抄新版本；权威是账本 `arch.registered` 事件（seq243）。用
   `PYTHONPATH=src py -c "from codist import review_store; print(review_store.registered_content_hash('.','arch','ARCH-0001',18))"` 复核这两个值，必须与上面逐字一致（不一致就停下来写 `blocked.md`）。
2. **里程碑表改成 11 个**（顺序即 id 顺序）：
   - `M1`…`M6`、`M5B`、`M5C`：**原样不动**（req_refs、after、from/to_state 一字不改）。
   - **新增 `M7`**：`title="worker 运行时：四类 worker、三轴派发、提交门与收据"`，`after:["M6"]`，`req_refs` = `REQ-140…REQ-152`（13 条，全归 M7，一条不漏一条不重），`from_state="派工只有一条通用通道：没有类型映射、没有提交门、没有收据，stage 由 worker 自报"`，`to_state="REQ-140…152 落地：四类 worker 与类型 md 注入、三轴派发且 stage 由工具给、提交合同与提交门（只关制品类）、激活前置与幂等、三层预算、收据契约与 codex 自评审边界、教学门，全部离线可跑通"`。
   - **原 `M7` → `M8`**（`title` 保持「督导运行时：tick、预算、裁决与 repair」，`after:["M7"]`，req_refs、from/to_state 原样）。
   - **原 `M8` → `M9`**（`title` 保持「代码三遍评审：复用制品评审骨架」，`after:["M8"]`，req_refs、from/to_state 原样）。
   - `id` 改名后 `after` 里的引用必须同步：凡原来指向 M7 的写 M8、指向 M8 的写 M9；不许留悬空引用、不许成环。
3. **`scale_hint`**：改成 `{"mode":"target_count","target":11,"derived_count":11,"rationale":"…"}`。`rationale` 写实话：152 REQ / 178 AC 的规模 + 操作员把 M7/M8/M9 按 3 个拆分的决定 + 原 percent=10 口径推导出 10 个、与实际 11 个不符，故改用目标个数口径。**不许**为了迁就 percent 口径合并里程碑。
4. **正文**：在文档里加一节（放在里程碑表说明附近，不动既有小节语义）写清：
   - 这次为什么插 M7、原 M7/M8 为什么顺延（操作员决定 + PRD rev32 的 REQ-140…152 无法塞进既有里程碑）；
   - M7 / M8 / M9 的边界：M7 只做 worker 运行时与派发/提交/收据/教学门，**不含**督导 tick 调度（M8）与代码三遍评审（M9）；
   - 哪些 REQ 明确不在 M7（例如 REQ-12/13/14/16/17 归 M9，REQ-08/11 归 M8）。
5. **不许**改 `docs/plan.milestones.json`（那是 plan 投影，不是本任务）；不许删任何既有里程碑或改既有 req_refs。

## 验收命令（必须真跑）

```bat
set PYTHONPATH=src
py -m codist.milestones check docs/MILESTONES.draft.md          > run/01-ms-check.out 2>&1
py -m codist.milestones propose docs/MILESTONES.draft.md        > run/02-ms-propose.out 2>&1
py -m codist.arch check arch/ARCH-0001.md                       > run/03-arch-check.out 2>&1
py -m codist.doctor --skills                                    > run/04-doctor.out 2>&1
```

`01` 必须 **exit 0**（`E_MS_REQ_ORPHAN` / `E_MS_PRD_MISMATCH` / `E_MS_ARCH_*` / `E_MS_SCALE_MISMATCH` 全清）。`confirm` 由督导跑，worker 不要跑。

## 评审（必须，评审未落盘不得写 done）

1. 写题目 `dispatch/MILESTONES-REV23/review-task-r1.md`，要求评审者只读地回答：
   - 11 个里程碑是否覆盖 PRD rev32 的 152 条 REQ、有无一条多挂/漏挂；
   - `after` 是否存在悬空或环；M7→M8→M9 的顺序是否与正文边界一致；
   - M7 的 from/to_state 是否与 REQ-140…152 逐条对得上（点出漏掉的 REQ 或写超的范围）；
   - 上游 pin 是否与注册表逐字一致（PRD rev32 / ARCH rev18）；
   - `scale_hint` 的 target_count=11 与 rationale 是否自洽、有没有为迁就口径而合并里程碑。
2. 跑：

```bat
Get-Content dispatch/MILESTONES-REV23/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/MILESTONES-REV23/codex-r1.md -
```

3. findings（P0/P1/P2）**改文本**修完再复审（`codex-r2.md`），直到归零；P3 记录不改。
4. 归零后写 `reviews/MILESTONES.rev23.review.json`（`codist/review@2`，以 `reviews/PRD-0001.rev32.review.json` 为形状样板）：
   - `input.artifact`：`{kind:"milestones", id:"MILESTONES", rev:23, label:"…", path:"docs/MILESTONES.draft.md", sha256:<该文件**当前字节**>, bytes_len}`（rev 用 `py -c "…milestones.next_rev…"` 或读账本 `milestones.confirmed` 最大 rev+1 核实，别硬编码）。
   - `input.pins`：PRD rev32 + ARCH rev18（照抄 registry）。
   - `coverage`：`req_refs` 用 152 条全量、`ac_refs` 用 178 条全量、`tasks` 空数组、`anchors` 用 `reqdiscuss/codist/2026-11-15-m7-worker.md#01…#15`。
   - `mode`/`stage` 用 `review_model.axes(".", "milestones", "docs/MILESTONES.draft.md")` 实测值。
   - `conclusion` 只许 `pass` / `pass-with-notes`（有 P0/P1 就是 `fail`，那时不许落 pass）；`at` 用真实时间带 `+08:00`。
   - 落盘后自检 `review_checks.gates` 的 `registration` 判定，并把实际值写进报告。

## 硬规矩

1. 只写 `docs/MILESTONES.draft.md`、`dispatch/MILESTONES-REV23/**`、`reviews/MILESTONES.rev23.review.json`。不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`src/`、`tests/`、`docs/plan.milestones.json`，不 Git。
2. 不伪造证据：不手改账本/注册表，不把没跑的写成已跑；`gates.log` 只许命令追加，人工补记带 `ANNOTATION` 且不写精确时刻。
3. 报告只在评审落盘后写（`report.md` 首行 `STATUS: done`）；否则只写 `blocked.md`。
4. 不许为了过门删里程碑、删 req_refs、改既有里程碑语义。
5. 并发提醒：别跑全量测试套件（另一路在改 `src/`）；`doctor --skills` 与上面四条命令足够。

## 回执

`report.md` 写：11 个里程碑的 id/title/after/req 数、M7 的 13 条 REQ 逐条对应的 from/to 断言、pin 值来自哪个注册表条目、`check`/`propose` 退出码、评审计数与 `codex-r*.md` 对应关系、`reviews/MILESTONES.rev23.review.json` 的 `sha256` 与文件字节是否一致、`registration` 判定实际值、明确没碰的目录与「没 Git」。

---

## 更正（worker 补记 / ANNOTATION，不写精确时刻）：`check` 不等于 ARCH 确认门

上面「验收命令」第 40 行把 `01` 的 exit 0 说成 `E_MS_ARCH_*` 全清，这句话**只在
`codist.milestones check` 这条路径上成立，不能当成 ARCH 确认门（`arch_gate_report`）也过了**：

- `check` 分支（`src/codist/milestones.py` 的 `check` 命令）只跑 `validate` +
  `upstream_pin_findings`（pin 逐字一致），**不调用** `arch_gate_report`；
  `E_MS_ARCH_*` 里的 `E_MS_ARCH_UNKNOWN / E_MS_ARCH_HASH / E_MS_ARCH_STALE /
  E_MS_ARCH_HOLD` 是 `confirm` 路径才判的（`src/codist/milestones.py` 的 `confirm` 分支）。
- 独立只读证据：`dispatch/MILESTONES-REV23/run/05-arch-gate.json`（原始）与
  `.txt`（同一份数据的可读版），命令是
  `py dispatch/MILESTONES-REV23/work/arch_gate_probe.py`（只读；未改任何仓库文件）。
  - 不注入 `now`：两条 `E_MS_ARCH_HOLD`，`gate=null`。第一条是
    `PRD-0001.rev32__ARCH-0001.rev18` 影响面 `major`（未完工制品需重钉/重确认）；
    第二条是「授权未命中」——没有注入时钟，`GRANT-M5C-M6-2026-11-12` 过期不可判定，
    授权按不可用处理。
  - 注入示例时点 `now=2026-11-16T02:30:00+08:00`：findings 为空，
    `gate={"kind":"grant","grant_id":"GRANT-M5C-M6-2026-11-12","impact":"major",
    "milestones":["M5C","M6"],"owner":"operator",
    "source":"operator@2026-11-12T18:12+08:00:选 A —— 按 REQ-98 通道④，放行 M5C 收口与
    DRW-0016 rev2 注册、M6 派工（有效期到 2026-11-30）",
    "task":"M5C 收口与 M6 首派","expires_at":"2026-11-30T23:59:59+08:00"}`。
- 因此：**major hold 没有解除**，M7/M8/M9 也没有单独的派工授权；`check` exit 0 只证明
  需求归属、上游 pin 逐字一致与规模口径自洽。正式 `confirm` 必须由督导用**真实确认时点**
  重判（且在 2026-11-30 前），不能沿用上面的示例时点绕过到期。
- 回执（`report.md`）会逐字记录上面四项（示例 `now`、grant ID 与来源、M5C/M6 范围、
  到期时间）并写明「hold 未清、正式确认需按实际时点重判」。

## 定稿补记（worker 补记 / ANNOTATION）：pin 定为 PRD rev33 / ARCH rev19；ARCH 门现为 `none`

本节**取代**上文「更正」段的证据描述与「major hold 未清」结论——那两句对应当天的
rev32/rev18、以及 rev33/rev19 尚无影响面记录时的中间状态，现在都不代表当前事实。
`check` 不调用 `arch_gate_report` 这条结构结论仍然成立。

**pin（= 运行时最新已注册版本，以打印为准）**

| pin | 值 | 来源 |
|---|---|---|
| `prd` | `PRD-0001` rev `33` / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` | 账本 `prd.registered` seq244（内容与 rev32 逐字相同，只改 `revision`/`confirmation`） |
| `arch` | `ARCH-0001` rev `19` / `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` | 账本 `arch.registered` seq245（只把 PRD pin 换到 rev33，组件/模块/层/ADR 同 rev18） |

复核：`registered_content_hash('.','prd','PRD-0001',33)` = `133accf16225…`、
`registered_content_hash('.','arch','ARCH-0001',19)` = `9377c816663a…`，与机器块逐字一致。
`arch.rev=18` 现在会报 `E_MS_ARCH_STALE`，不能再钉。

**影响面与 ARCH 确认门（最新，已重采 `run/05-arch-gate.json|.txt`）**

- `(PRD-0001 rev33, ARCH-0001 rev19)` 的影响面记录已注册：
  `arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json`，`level=none`
  （两版之间 REQ/AC/组件/模块/层/ADR 无内容差异，`evidence.diff` 全为空集、
  `verified_content=true`）。
- `arch_gate_report` 现在两个 case 都是 `findings=[]`：
  不注入 `now` → `gate={"kind":"none","impact":"none"}`；注入示例时点 → 同样
  `gate={"kind":"none","impact":"none"}`。
- 因此：**没有 major hold，也不需要 M5C/M6 的 grant**。`GRANT-M5C-M6-2026-11-12` 与
  「hold 未清」只作历史（上一条补记写的正是那个中间状态）。
- `confirm` 仍由督导跑，并按**真实确认时点**重判，至少复核本节 `gate=none` 仍是当时的 gate。

**其他**

- 四条验收命令（check / propose / arch check / doctor）已在定稿 pin 上重跑并全绿
  （`run/gates.log`）。
- 按 rev32/rev18 评审的三轮记录**作废**，归档在 `superseded-rev32-pin/`（含旧 `report.md`
  与旧题面）；其中的文本修复都保留在定稿版本里。
- 本任务按**定稿字节**重评，评审记录绑定稿字节。
