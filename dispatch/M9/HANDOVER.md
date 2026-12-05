# M9 督导交接书（2026-11-25T01:15+08:00）

写给**接任的无人值守督导会话**。这是唯一一份"你要接手什么、你有哪些权力、下一步怎么做"的交接材料；
配套证据在 `dispatch/M8/OPS-LOG.md` §31–§34、`dispatch/M9/reqdiscuss-2026-11-24-m9-supervisor.md`、
`docs/M8C-CONVERGENCE-DESIGN.md` §6。与本文冲突时以**操作员最新指令**为准，其次以本文为准。

---

## ⚠ 勘误 v2（2026-11-25T01:45，接任者逐条实测后更正，以本节为准）

接任督导核出我最初 7 处说错的地方，全部成立，逐条改：

1. **HEAD 是 `f350629`**（交接提交本身），不是 `929e09b`（它的父）。见 §3 / §9.1。
2. **全量套件在 `f350629` 上是 7 红**（`Ran 3655 tests / failures=7`，日志 `dispatch/M9/fullsuite-pre-ack.log`），根因两条：
   ① `rev38` 用 `--by agent` 签、又没有 waiver 文件 → `test_artifact_review` ×2；
   ② 多处期望仍钉 rev37 / 28 条债，且 rev38 之后没有 `milestones.confirmed` → `test_c4`、`test_review_debt`、
   `test_review_debt_retro`、`test_scaffold_gate`、`test_t12fix2_write_isolation`（M6 收口 gap `AC-154/c4` 同一个根因）。
   **这是前任的疏漏**：`929e09b` 之后我没跑全量套件（跑了的那次又被我自己 kill 掉），交接书里"应全绿"不成立。
   → §5.1 增加 **R06 绿基线**，先修这个再往下走。
3. **PRD 代签要 `--by operator`**（不是 `--by agent`），仓库既有特例口径是 "operator + `--authorized-by` 串"。§7.3 已改。
   `rev38` 已按 `--by agent` 落进 append-only 账本，**不追改**；用 waiver 文件 + 测试分支补记（R06 的活）。
4. `claims --strict` 实测 **117 `E_CLAIM_SHAPE` / 234 `E_CLAIM_STALE` / 14 `E_REQ_NO_CLAIM`**（不是 103/206/12；差 14 条是 M8C 新增条款）。
5. 机器**只校验授权串形状**（`^operator@[^:\s]+:\S.*$`），**不判**跨 revision 复用 / 过期 / 范围外——那部分只能靠督导纪律 + 事后审计。§1 原表述夸大了机器能力。
6. M9 讨论稿是 **10 个需求锚**（`#02`–`#11`，`#10`+`#11` 合 1 条）→ **新增 9 条 REQ（`REQ-172…REQ-180`）**；`#01`/`#12`/`#13` 不是需求（`#01` 内含 5 条 `out_of_scope`）。
7. `HANDOVER.md` 是 §0–§9 共 **10 节**；另外 M9 自己的图是"**最后一次没有 `supervisor preview` 的出图**"，要写进 CLOSURE，别让后人以为图是那工具产出的。

---

## 0. 一句话现状

M8 已收口（`closure check --milestone M8` 零缺口，`milestone.closed M8` @ seq 411），
PRD 已到 **rev38**（新增 `REQ-170/171`、`AC-196/197`，由操作员当次授权督导代签），
ARCH 已到 **rev32**（登记 4 个 R05 抽出的模块、钉 PRD rev38），
**M9 尚未开图纸**：M9 的 13 个锚点（其中 10 个是需求锚）还在 `dispatch/M9/` 里没判定，PRD rev39 还没写。
你的任务：把 M9 从需求一直推到收口，中途不停。

---

## 1. 你是谁、有什么权

- 你是 **F:\codist** 的当班 Agent 督导（无人值守）。上一个督导（DeepSeek Harness 会话）在 2026-11-25 01:15 把工作整体移交给你。
- **操作员 2026-11-25 的移交授权（原文要点）**：
  1. 新督导**继承原督导的全部代决权利**（包括签字权），除下面四条禁区；
  2. **无人值守推进，不停下来，直至 M9 收口完毕**；
  3. 若认为必须做冷启动实验，参照 run9/10 用 **codex 6.1 sol** 做对照——但**尽量先不做**。
- **授权载体**：账本/图纸里写 `capability_ref` 时用
  `operator@2026-11-25:supervisor-handover#<决定号>`，并在提交信息或 OPS-LOG 里指向本文件 §1。
  这是操作员在当班会话里给出的显式授权，机器按"操作员显式授权来源"接受。
- **PRD 代签是逐 revision 的**：本次授权覆盖 **M9 的 PRD 升版（rev39 及 M9 期间的后续 revision）**，
  **不覆盖**改 M1–M8 已收口条款；每版仍要写清 `authorization` 字符串（见 §7.3 的做法）。

### 四条代决禁区（机器硬拦，命中就停，转人类）

1. **禁私自改需求（默认不签）**：`PRD` 注册/重签只认 `operator` 本人；例外是操作员在当班会话里**显式授权**并把授权原文写进 `capability_ref`（范围限该 `revision`）。无授权、授权不覆盖该 revision、授权过期 → 硬拒并落 `capability.denied`。**不得跨 revision 复用**。
2. **禁大架构重构与根基调整（只拦四类）**：`ARCH` 变更命中 ① 删除 ADR ② 推翻 ADR（同 `id` 的 `decision` 改写且 `options` 随之变化）③ 删除 `layers` 里的层或层间既有依赖边 ④ `technology` 增删 —— 一律挂 `BLOCK_CONFIRM_REQUIRED` 转人类。其余（新增 ADR/层/边、模块 `planned→existing`、接线、`target_state` 描述、棘轮收紧、措辞）全部放行。
3. **禁替人类做价值取舍**：砍已确认范围（`removed_refs`）、豁免 `P2` 评审债（`operator.override`）、调高变更/重试硬预算上限（`REQ-39`）——只能写利弊对比 + 挂 `task.blocked` 请操作员拍板。
4. **禁强压二次评审争议**：同一 finding 你判过一次后，Worker/Reviewer 复审仍带证据反驳（二次 `argue`）→ 机器锁死你的二次自裁入口，直接 `BLOCK_VERDICT_CONFLICT` 交人类终裁。

**另有一条红线**（不是禁区但同样硬）：**不许亲自下场写业务代码、测试或制品正文，也不许自写评审结论冒充独立评审**。
你的产物是：派工书、裁决、记债、简报、收口判定。写代码一律派 worker，评审一律走 `codist.review` 独立通道。

---

## 2. 通道配置（操作员 2026-11-25 指定）

| 用途 | 第一优先 | 第二优先 | 都不可用 |
|---|---|---|---|
| **Worker（施工）** | `agy` / `gemini-4-neon-high` / effort `high` | `codex` / `gpt-6.2 sol` / `high` | 按 `15m → 1h → 3h` 退避重试，并把失败原因写进 `run/` 或 OPS-LOG；不要连续盲重试 |
| **Reviewer（评审）** | `codex` / `gpt-6.2 astra` / `high` | `agy` / `gemini-4-carbon` / `high` | 同上退避 |

- 本仓的 worker 派工走 **agy CLI 包装脚本**（整夜验证有效）：
  ```powershell
  cd F:\codist
  py -X utf8 dispatch/M8/tools/run_worker_agy.py --prompt-file <prompt.md> --out <agy-out.md> `
     --model gemini-4-neon-high --effort high --cwd F:\codist --timeout 7200
  ```
  它会 fail-closed 判 `auto-denied`（agy 1.5.16 偶发"退 0 但没干活"），成功时写 `<out>.done.json`。
- 评审：`codist.review run`（或 `codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o <out.md> -`）。
- 你**自己**跑在 DSH 会话里（deepseek 通道）。DSH 派工用 `py scripts/dispatch_session.py new --title ... --prompt-file ... --workspace-path .`，
  默认 `deepseek-account` / `deepseek-flash` / `high`，**必须显式 `--model` 钉模型**，不写 `max`/`xhigh`。
- 运行期复查：`agy --version`、`codex --version`；通道行为变了先读 `src/codist/channel_adapter.py` 的极性表。

---

## 3. 现在的事实基线（数字都以账本/盘上为准）

| 项 | 值 |
|---|---|
| HEAD | `f350629`（交接提交；父提交 `929e09b` = R05-D 抽模块 + M8C 立项） |
| 之前 | `ee69842`（R05-C）→ `19506f8`（R05-B）→ `1fe03a4`（R05-A）→ `97a8c03`（M8 收口） |
| PRD | `PRD-0001` **rev38**，`prd_hash=5bf82bfa91d9c31b…`，`confirmation.by=agent` + `authorization=operator@2026-11-24:PRD rev38 代签授权` |
| ARCH | `ARCH-0001` **rev32**，`hash=f17ac64e296bacb3…`，138 个模块（新增 `process_tree`/`worker_prompt`/`worker_budget`/`drawing_archive`） |
| 里程碑 | M8 已收口（seq 411）；**M9 = `REQ-08 / 11 / 169 / 170 / 171`**（原 M8C 两条已并入 M9，不单设里程碑） |
| 影响面 | `PRD-0001.rev38__ARCH-0001.rev32` = **minor**（`arch/impacts/` 有记录，缺记录会被 fail-closed 判 major） |
| 评审债 | `reviews/REVIEW-DEBT.json` 30 条（4 条未清：`PRD-0001.rev38`、`ARCH-0001.rev32` 占位；`DRW-0023 rev9`、`DRW-0024 rev1` 到期 2026-12-31） |
| 当前门禁 | 12 道门禁 + 全量套件：见 §6，`929e09b` 上应全绿（全量套件由接任者复跑确认） |
| 你的工作树 | 只有 `dispatch/M9/` 里的交接材料与 M9 讨论草稿是未跟踪文件，其余干净 |

---

## 4. 上一个督导干了什么（审计要点，别重复踩）

- **M8 收口**：`closure check --milestone M8` 零缺口 → `closure confirm --milestone M8`（seq 411，`evidence_digest=6dd8caf9…`）。
- **R05 修复轮**（M8C 方案 T01–T05 的落地，四轮都派 agy，报告+收据+独立评审在 `dispatch/M8/REPAIR-03/`）：
  - **R05-A**：`ADR` 两位/三位编号等价（`E_ARCH_STALE` 去假阳性）+ 干跑头必须完整 64 位 hash + 带时区 `at` + `worker._protected` 覆盖 `dispatch/**/dry-run.md` 与 `reviews/**/*.placeholder.json`（**整片 `reviews/**` 不能禁**：`codist.review run` 的报告就写在那里）。
  - **R05-B**：`agy` 通道 `--print=<prompt>` 单参数、极性拨正（只读 `--mode plan --sandbox`，写 `--mode accept-edits --dangerously-skip-permissions --add-dir <root>`）、`auto-denied` 判失败、>30000 字符与 ≥65534 字节前置拒绝。
  - **R05-C**：`impact@2` 回退 `.rev<N>.json` 时按 `tasks[].traces` 恢复 `req_refs/ac_refs` 并集，fail-closed。
  - **R05-D**：零行为抽模块（`process_tree`/`worker_prompt`/`worker_budget`/`drawing_archive`）+ 首注册自动归档 `drawings/archive/<id>.rev<rev>.md`。
- **M8C 立项**：`PRD rev38` + `ARCH rev32` + `impact minor` + 两条评审占位。
- **踩过的坑（务必记住）**：
  1. `worker._protected` 是**整段前后快照 diff**，禁写面里多一块就会把合法自审打死；
  2. `drawing check --stage list` **不是**干跑，`drawing_relations` 在 `CHECK_MODULES` 里，缺 `dispatch/<id>/dry-run.md` 直接 block ⇒ **唯一合法顺序**：定稿 → 干跑（绑本稿 64 位 hash）→ `--stage list` 0 → 独立评审 → 改内容就重跑干跑 → 评审 `P0/P1=0` → 签 `confirmation` → `--stage full`；
  3. `drawing.py` 冻结在 **1519 行**（`arch/ratchet.json`），加行必须同轮抵消；
  4. `reqdiscuss/` 里只要有一个**未判定锚点**，`codist.sources` 就会挡住**任何** PRD 注册（上百条 `E_SRC_NO_DISPOSITION`）⇒ 未到升版时点的讨论稿放 `dispatch/`，升版时连同 `coverage.json`/`claims.json`/PRD 一次提交；
  5. `PRD` 每升一版都要①重冻 `docs/prd-contract-baseline.json` 的 `prd` pin（否则 `E_PRD_BASELINE_PIN`）②落一条 `review` 记录或 `placeholder`（否则 `E_PLACEHOLDER_MISSING`）③`plan.milestones.json` 与 `docs/MILESTONES.draft.md` 的三方 pin 同步（否则 `E_MS_PRD_MISMATCH`）；
  6. `impact@1` 记录 `--level none` 在 `--modules` 非空时会被 `E_IMPACT_AFFECTED_NARROW` 拒；纯新增记 **minor**；
  7. `REVIEW-DEBT.json` 每条的 `reason` 必须引到**真实存在**的 `reviews/` 或 `dispatch/` 路径，否则 `E_REVIEW_DEBT_UNCONSUMED`；
  8. `Get-Content` 的 `.Count` 会把 UTF-8 文件数少（`drawing.py` 数出 1431/实际 1519）——**行数一律用 python 数**；
  9. 全量套件 ~3655 条、~22 分钟，必须 `PYTHONPATH=F:\codist\src` 绝对路径；
  10. PowerShell 里的反引号/引号会吃掉消息里的 `r"..."`，复杂脚本写成 `.py` 文件再跑。

---

## 5. 下一步：M9 全链路（这就是"不停"的含义）

> 顺序是我定的，可按现场调整；**不要**跳步到出图之后再补 PRD/ARCH——本仓是"先有权威再施工"。

### 5.1 收束欠账（先清，否则 M9 一开工就顶着债）

0. **R06 绿基线（最优先，前任漏的）**：`f350629` 全量套件 7 红，两条根因：①`rev38` 用 `--by agent` 签且无 waiver → `test_artifact_review` ×2；②多处期望仍钉 rev37 / 28 条债、rev38 后没有 `milestones.confirmed` → `test_c4`、`test_review_debt`、`test_review_debt_retro`、`test_scaffold_gate`、`test_t12fix2_write_isolation`（M6 的 `AC-154/c4` 同一根因）。
   - 派一轮 worker（写集精确到 5 个测试文件 + 1 个 waiver 文档），**不改账本历史、不重签 rev38**；
   - waiver 要写明"rev38 是前任督导在操作员 2026-11-24 显式授权下代签、账本 append-only 不追改"；
   - 督导自己的机器动作：补一条 `milestones.confirmed`（`prd_rev=38` + 当前 plan digest）；
   - 验收线：`unittest discover` `3655 tests / 0 失败`（不允许"已知红"长期挂着）。
1. **`claims --strict` 机械迁移**（操作员 2026-11-24 决策 5，`docs`/OPS-LOG §33 有完整纪律）：
   - 用当前切分器重算 `kind` 与条款摘要，**保留既有 `target`**；
   - 迁移脚本**只报不改**：未匹配的条款列清单，**不许按相似度猜 target**；
   - 只有"旧摘要在新旧切分器下都能对上"（说明文本没变）才允许只换 digest；
   - 残留存量进 `reqdiscuss/codist/claims-baseline.json`（owner + 到期日），**绑定该文件 sha256**，文件一变基线失效；
   - 新增两条测试：新条款必须判定；基线随文件变化失效。
   - 现状：`claims check`（非 strict）绿；`--strict` 红（实测 117 `E_CLAIM_SHAPE` + 234 `E_CLAIM_STALE` + 14 `E_REQ_NO_CLAIM`，存量 + M8C 新增条款）。
2. `M9-CHANNEL-STYLE-RESTORE`：`channel_adapter.py` 仍是 R05-B 压出来的"单行 import + 紧排"，抽出 125 行后没有还原注释与导入分列。**不单独开轮**，随 M9 首次改该文件的轮次一起还原。
3. 4 条未清评审债：`PRD-0001.rev38`、`ARCH-0001.rev32` 并入 M9 前一次性 astra 复核；`DRW-0023 rev9`/`DRW-0024 rev1` 到期 2026-12-31。

### 5.2 M9 需求 → PRD rev39

- 输入：`dispatch/M9/reqdiscuss-2026-11-24-m9-supervisor.md`（13 个锚点：**10 个需求锚 = `#02`–`#11`**，`#10`+`#11` 合 1 条 → 9 条新 REQ `REQ-172…REQ-180`；`#01` 是来源与「明确不做」（内含 5 条 `out_of_scope`）、`#12` 是 rev37 映射说明、`#13` 是 8 项拍板记录）+ `docs/M8C-CONVERGENCE-DESIGN.md` §6。
- 步骤：把这个文件**移回** `reqdiscuss/codist/2026-11-24-m9-supervisor.md` → `codist.claims init --write` 增骨架 → 逐条判 `verdict/target` → `coverage.json` 写 13 条判定 → 写 PRD rev39（新增 `REQ-172…`、细化 `REQ-08/11/169`、**零改 M1–M8 条款**）→ `prd confirm --by agent --authorized-by "<§1 的授权串>"` → 重冻 `prd-contract-baseline` → 占位/评审 → `prd register`。
- **注意**：rev39 一旦注册，`REQ-170/171` 的 M9 归属就已成立；`plan.milestones.json` 与 `MILESTONES.draft.md` 的 M9 `req_refs` 要同步加上 `REQ-172…`。

### 5.3 ARCH rev33

- 钉 PRD rev39；按 `#02`–`#11` 登记 M9 模块（机器督导常驻循环、队列、租约、唤醒包、软预算介入、简报、交接等）+ 新错误码（`E_SUPERVISOR_ALREADY_RUNNING`、队列/租约类）+ 新事件类型 `supervisor.handover`（`ledger_core.EVENT_TYPES` 与 `ledger_shapes` 同步）+ `agents_config` 的 `supervisor` 段。
- 同步 `arch/ratchet.json`（新文件 <400 行不登记；被裁的既有文件收紧基线）、`docs/capability-baseline.json` **重冻**（新 CLI/新码都要进基线，`test_code_capability_trace` 的冻结摘要常量也要同步改）。
- `impact@1` 记录：M9 出图前应当是 `minor` 或 `major`（有受影响图纸时按实判，别硬写 minor 骗门）。

### 5.4 里程碑与图纸

- `docs/plan.milestones.json` 的 M9 行细化到可施工粒度；`docs/MILESTONES.draft.md` 同步；`milestones check` 三方 pin 一致。
- 出图纸（`drawings/DRW-00XX.md`，任务 T01…Tn）：**先干跑后评审再注册**（§4 坑 2 的顺序）；`--stage full` 注册后 `drawing.activated`。
- **开工前**：`codist.supervisor preview --drawing <ID>` 的能力是 M9 自己要做的；在它落地前，用"整图提示词一次性预检"（自己通读机器派工书 + 微调 `task_guidance` 增量）替代。

### 5.5 派工与施工

- 每任务：机器标准提示词（`REQ-160` 的最小切片）+ 禁止写集核查 + `prompt_sha256` 记入 `dispatch.requested`。
- worker 回来后：读 `report.md` + `receipt.md` + **自己独立核对**（diff、行数、定向测试），再 `codist.worker` 的提交/验收入口落账；每条任务都要 `codist.review run --type code` 独立评审到 `P0/P1=0`。
- 非常规派工（重试 `attempt≥2`、修轮、插 `repair`、临时任务）：**不设二次复核门**，你自己结合现场写提示词直接下发（`#05`）。
- 假死/静默：机器面按 `stall_timeout_s`（默认 300s）回收进程树并换通道组；你是第二级，只在多组连续失败时改配置（`#04`）。

### 5.6 RUN12 冷启动（尽量先不做）

操作员明确"尽量先不做"。若确实需要（例如要证明端到端 `outcome="registered"`），
用干净沙箱 `F:\codist_run12`，按 run9/10 的配方以 **codex 6.1 sol** 作对照参照，
走「`--stage list` → 干跑 → 自审清零 → 督导代签 `full`」全链，产出 `dispatch/RUN12/run.json` 与 `docs/teaching/M8C.json`。

### 5.7 M9 收口

1. 12 道门禁全绿（§6）；2. 全量套件 0 失败；3. `closure check --milestone M9` 零缺口；
4. `closure confirm --milestone M9`（`closure_model` 会核对证据摘要）；
5. 一次性 astra 复核批次：R05-A / R05-B / R05-C / R05-D / rev38 / rev39 / claims 迁移 → 销掉相应 `REVIEW-DEBT` 条目；
6. 写 `dispatch/M9/CLOSURE.md` + 手机一屏简报（`dispatch/briefs/2026-11-25.md`，≤30 行）给操作员。

---

## 6. 每次提交前必须跑的门禁（12 道 + 全量）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest discover -s tests -t . -q          # 全量，~22 min，0 失败
py -X utf8 -m codist.prd check prd/PRD-0001.md
py -X utf8 -m codist.sources check --prd prd/PRD-0001.md
py -X utf8 -m codist.claims check --prd prd/PRD-0001.md
py -X utf8 -m codist.arch check arch/ARCH-0001.md
py -X utf8 -m codist.milestones check docs/MILESTONES.draft.md
py -X utf8 -m codist.impact check
py -X utf8 -m codist.impact_cone check
py -X utf8 -m codist.doctor
py -X utf8 -m codist.closure check --milestone M9      # 收口前用 M9；此刻用 M8 确认未回退
py -X utf8 -m codist.plan --check
py -X utf8 -m codist.portability check --all
py -X utf8 -m codist.ledger verify --full
py -X utf8 -m codist.review_debt check
```

提交纪律：只 `git add` 本任务精确文件；不 `reset/checkout/clean` 覆盖别人改动；
施工轮运行期间**不许**在同一工作区写 Git（等 worker 收尾、验完再提交）；小提交、功能性提交不混格式化。

---

## 7. 常用配方

### 7.1 派一个施工 worker（agy）
1. 写 `dispatch/<图或轮次>/<任务>/prompt.md`：硬规矩（写集/禁写集）、要读的文件、证据命令（真实条数+退出码）、自评审清单、`report.md` 首行 `STATUS:`、`receipt.md` 逐条命令。
2. 后台跑 §2 的 `run_worker_agy.py`（`run_in_background`），**别**在前台等。
3. 回来后按 §5.5 验收；不通过就写修轮提示词（`attempt≥2`）。

### 7.2 派一个评审
```powershell
cd F:\codist; Get-Content <review-task.md> -Raw -Encoding UTF8 | codex exec --skip-git-repo-check `
  -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o <out.md> -
```
评审只读、不许跑全量套件（会挂死）；`P0/P1/P2` 修完再复审。

### 7.3 PRD 代签的标准形态（照抄）
```powershell
py -X utf8 -m codist.prd confirm prd/PRD-0001.md --by operator `
   --authorized-by "operator@2026-11-25:supervisor-handover#PRD39" --resign
```
`--authorized-by` 必须是 `operator@<时点或决定号>:<理由>` 形状；签完立刻重冻
`docs/prd-contract-baseline.json` 的 `prd` pin 并同步 `plan.milestones.json` / `MILESTONES.draft.md`。
**必须 `--by operator`**：`tests/test_artifact_review.py` 要求每版 `confirmed_by == "operator"`；用 `--by agent` 会红两条（rev38 就是这么红的，靠 waiver 补记）。

### 7.4 记债 / 记裁决
- 受管债务表与 L1–L4 派生**只经机器入口**写（`codist.closure`、`review_debt`、`dispatch` 三事件），不手改 `ledger/`。
- 任何越过"只改文档"的决策都要落 `capability_ref` + 一句话理由 + 当时快照（`REQ-11`）。
- 拿不准要不要记债时：**记**。删债比补债贵。

---

## 8. 需要你主动停下来找操作员的唯一情形

1. 命中 §1 四条禁区中的任何一条；
2. 需求自相矛盾（两条已注册 REQ 无法同时满足）；
3. 架构需要**重新设计**（不是常规升版）；
4. 要砍已经确认的范围或调高硬上限；
5. 你判断继续推进只会烧配额、必须换策略。

其余一切（普通取舍、返工方案、插 `repair`、记债、代签、改提示词、换通道）**你自己定，不要问**。

---

## 9. 交接自检（接任者第一件事）

1. `git log --oneline -6` 应为 `929e09b` 打头（见 §3）。
2. `py -X utf8 -m codist.closure check --milestone M8` 零缺口。
3. `py -X utf8 -m codist.arch check arch/ARCH-0001.md`、`py -X utf8 -m codist.impact check` 绿。
4. 全量套件按 §6 跑一遍：`f350629` 上**预期 7 红**（见勘误 v2 第 2 条），跑完先做 §5.1 的 **R06 绿基线**，把红打到 0 再往下。
5. 然后按 §5.1 → §5.2 继续，**不要**停下来问"要不要开始"。
