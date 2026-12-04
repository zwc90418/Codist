# toolfix-b9 · 注册端生效点与收据门（外审 T03 的 P0 + P1-1 + P1-2）

这三条是**既有缺陷**（不是 T03 引入的）：`arch_register` 的 `--no-placeholder` 旁路自 `19925913`／2026-11-18 就在，
`prd.py` / `drawing_arch_pin.py` 的生效点条件自 2026-11-06 / 11-16 就在。外审（`dispatch/DRW-0056/T03/carbon-r1.md`）判为 P0 与 P1。
本班职责：把「文档评审生效点」做成**注册事务内的单一权威判据**，让绕过收据门的路全部关掉。

## 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```
`{python}` = `E:\python\python.exe -X utf8`。工作区**现在是干净的**（T03 已提交 `8a08c699` 并受理）。
**只改本班 §1–§3 点到的文件，不要 commit/stash/checkout。**

**按这里复用的既有实现**（别再造第二套）：T03 刚落的 `src/codist/review_inputs.py` 里已有
`_document_overrides` / `resolve_document_policy` / `EffectivePolicy` 的生效点解析（不变量：
「生效与否只看对象时点；绑定来源只看生效与否；时点不可判定即 stale」）。本班的「生效点」判定必须**复用**它们，
不要另写一份时间比较；若需要新入口，就把它做成同一模块里的一个函数并给 docstring。

## 1. P0：`arch register --no-placeholder` 可以整条跳过收据门

**现状**：`src/codist/arch.py:163` 的 `--no-placeholder` 直接令 `require_review_record=False`；
`src/codist/arch_register.py:87` 据此把 `review_snapshot` 置空；`:404` 跳过共享门，只要其余校验过了就 append `arch.registered`。
帮助文案说「夹具用」，但**生效事件对它没有任何约束**。

**要**：
1. 在注册事务内（拿锁之后）按**受信生效点**判定：账本里存在有效的 `doc_review_effective@1`（`operator.override`，督导角色、
   形状合法）且该生效点 ≤ 本次注册时点 → **无条件核收据**，`--no-placeholder` 不得关闭该判定。
2. 生效点之前：`--no-placeholder` 仍可用于离线夹具（保留既有兼容路径），但**必须在 findings/日志里标注“生效前夹具通道”**，
   不许静默。
3. 生效点之后用 `--no-placeholder` → 明确拒绝，错误码语义清楚（沿用既有 `E_REVIEW_RECORD_MISSING` 或同类，写进
   `codes.py` 与 `tests/fixtures/emitted-codes.json`），`fix` 文案写清“生效后不支持关闭收据门”。
4. `codist.doctor` 增一条检查：仓库内是否仍有**生效期内的 `--no-placeholder` 用法**（源码/脚本/文档命令）→ 报警并给 fix。

**反例（必须变成用例）**：造生效事件 → `arch register --no-placeholder` → 必须拒绝且不写 `arch.registered`；
再造生效点**之前**的同一调用 → 必须通过（合法夹具路径，反误杀）。

## 2. P1-1：PRD / 图纸的生效条件绑在 ARCH 上

**现状**：`src/codist/prd.py:403` 的 `_review_gate` 在账本有 `doc_review_effective@1`、但**还没有首条 `codist/arch@3`**
注册事件时直接返回空清单；`src/codist/drawing_arch_pin.py:500` 同样在调用 `_review_findings` 前返回。
于是新对象缺收据仍能过门。

**要**：文档生效策略（`doc_review_effective@1`）**独立决定**是否调用共享门；ARCH 的生效条件只留给原影响面检查
（`arch_impact.py:770` 那条）。两者不许互相短路。

**反例**：账本有 `doc_review_effective@1`、无 `codist/arch@3` 事件 → `prd register` / 图纸注册缺收据必须拒。

## 3. P1-2：判门用 `--now`、入账不复用同一时点

**现状**：`src/codist/prd.py:768` 把调用方 `--now` 传给共享门，但 append `prd.registered` 时没有绑定这个时点。
一份“符合生效前规则”的报告可以在生效后入账。

**要**：写路径在**锁内用同一受信时点**判门与入账（入账事件的 `at` 与判门用的 moment 一致）；`--now` 只保留给只读重放
（`prd_revision`/`ledger view` 之类），写路径要么忽略它要么在 `at` 上体现。
**反例**：`--now` 早于生效点、入账时点晚于生效点 → 必须拒绝（判门与入账时点不一致即拒）。

## 4. 预算（都在棘轮硬顶，净增 ≤0）

| 文件 | 当前行数 | 上限 |
|---|---|---|
| `src/codist/prd.py` | 816 | **816** |
| `src/codist/arch_register.py` | 489 | **489** |
| `src/codist/drawing_arch_pin.py` | 713 | **713** |
| `src/codist/arch_impact.py` | 1571 | **1571** |
| `src/codist/arch.py` | 182 | 400 |
| `src/codist/doctor.py` | 1380 | **1380** |

要腾行数就把可搬的判据搬进有余量的模块（`review_record_gate.py` 274/400、`review_inputs.py` 252/400），
**不许**压成一行多语句、不许删注释/文档串凑额度。额度确实不够就回来 `propose`，附行数测算。

## 5. 禁令

不碰 `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/PRD-*`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json`；不 commit/stash/checkout；不跑 `arch register`、`prd register`、`drawing register`、`drawing amend`
（需要注册的场景一律在 `tempfile` 临时根 + 临时账本里造）。

## 6. 验收（证据落 `run/toolfix-b9/`）

| # | 判据 |
|---|---|
| C-1 | P0 正反例：生效后 `--no-placeholder` 被拒且无 `arch.registered`；生效前同一调用通过 |
| C-2 | P1-1 反例：有生效事件、无 `codist/arch@3` → PRD 与图纸缺收据均被拒 |
| C-3 | P1-2 反例：`--now` 早于生效点、入账晚于生效点 → 拒 |
| C-4 | `-m unittest tests.test_arch_register tests.test_prd tests.test_drawing_arch_pin tests.test_m10_dispatch_wiring`（同名模块存在则跑，不存在就报哪几个不存在） |
| C-5 | `-m codist.arch check arch/ARCH-0001.md --root .` exit 0 |
| C-6 | `-m codist.drawing check drawings/DRW-0056.md --stage full --root .` pass |
| C-7 | `-m codist.doctor --preflight supervisor` exit 0（含 §1.4 新检查） |
| C-8 | `git diff --check -- src/codist tests` exit 0 |
| C-9 | 行数表满足 §4 |
| C-10 | `git status --porcelain` 不含 §5 禁写集 |

## 7. 报告（`dispatch/M10/toolfix-b9/report.md`，首行 `STATUS: done`）

逐条：改了什么（file:line）、为什么（引用 REQ-186/187 或外审原文片段）、正反例实跑结果、
**“临时放宽则变红”的实证**、行数表、C-1…C-10 结果、未做/待裁定项。
