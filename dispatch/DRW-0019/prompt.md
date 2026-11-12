# DRW-0019 出图轮：M6 的 12 条横切 AC 单独成图（`codist/drawing@7`）

你是本仓的施工 worker。这一轮只做**一张新图纸**：`drawings/DRW-0019.md`（M6 的第二张图），
并在它能过门禁的前提下注册（`drawing check --stage full`）。**不写实现代码、不写测试、不派工**。

## 背景（已注册事实，可直接引用，不要重算）

- PRD-0001 **rev31**（`prd_hash f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`），
  164 条 AC / 139 条 REQ；ARCH-0001 **rev17**（`arch_hash aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c`）。
- MILESTONES rev22 把 M6 划成 30 条 REQ / 35 条 AC。其中 23 条已被 DRW-0016 认领
  （REQ-108…116 + REQ-127…139 及其 AC，含 AC-141），**剩下 12 条横切 AC 没有图认领**：
  **AC-22 / AC-26 / AC-27 / AC-28 / AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48 / AC-73**，
  归属 REQ-15 / 18 / 19 / 29 / 30 / 31 / 33 / 57。
  这 12 条就是本图 `scope.acceptance` 的**全部**内容，不许扩也不许漏。
- 这 12 条目前**一条都没实现**：`codist.review`、`codist.rules`、`tests/test_review_channel.py`、
  `tests/test_review_closure.py` 都不存在。所以本图是**真施工图**（有 red 步骤），不是"补收据图"。

## 硬规矩（违反任何一条本轮作废）

1. 只写 `drawings/DRW-0019.md` 与它的占位 `reviews/DRW-0019.placeholder.json`，
   必要时写 `dispatch/DRW-0019/**` 的证据文件。**不碰** `prd/`、`arch/`、`src/`、`tests/`、
   `ledger/`（注册时由工具写）、`drawings/DRW-0016.md`、其它已注册图纸、Git。
2. **不伪造证据**：不编造命令输出、不改账本、不为过门禁删 AC/case/步骤、不把 red 改 green。
   工具报错就按错误码改表达；改不动就停，写清卡在哪条判据。
3. 不认领别人的 AC：只认领上面 12 条；DRW-0016 已认领的 AC 一条都不能再出现。
4. 注册若被 `E_IMPACT_HOLD` 挡住（可能发生：本图声明的模块落在 PRD rev31 的影响面里，
   而 operator 授权 `arch/grants/GRANT-M5C-M6-2026-11-12.json` 的 `scope.drawings` 只写了
   `["DRW-0016"]`）：**不要绕过、不要改 grant、不要改影响面记录**。停在那里，
   写清 finding 原文，并按下方"要交的东西"出一份 grant 草稿和一条 `propose(repair)`。

## 必须先读

- `AGENTS.md`（四条硬规矩与"worker 只申请"）
- `skills/codist-flow/SKILL.md` 里 `@7` 的教学（四件套 `producer/consumer/wiring/entrypoint`、
  `do`/`intent`/`expect`、red 步骤必须点名测试、wiring 负例必须绑错误码、每条 AC 的 case 要走到）
- `docs/DRAWING-CODES.md` §8.21 起的 `@7` 判据与错误码（尤其 `E_STEP_RED_NOT_TEST`、
  `E_WIRING_NO_NEGATIVE_CODE`、`E_WIRING_NEGATIVE_CODE_UNKNOWN`、`E_AC_CASE_UNPROVEN`、
  `E_STEP_CASE_UNKNOWN`、`E_CREATED_COVERAGE`）
- **`drawings/DRW-0016.md`（rev4，刚注册的同里程碑图）当作模板**：它的任务切分、`do/intent/expect`
  写法、交付物 `produces|infrastructure` 声明、`architecture.wiring/entrypoints`、
  `prerequisites` 与 `checklist` 的形状照抄，只换内容。
- 12 条 AC 的原文与它们的 REQ：`prd/PRD-0001.md`（别凭记忆复述判据）
- `docs/plan.milestones.json` 里 M6 的 scope 事实

## 产出要求

1. `drawings/DRW-0019.md`：`codist/drawing@7`，`drawing_id: DRW-0019`，`revision: 1`，
   `milestone: M6`，pin 到 PRD rev31 / ARCH rev17（revision + hash 都要对）。
   任务切分建议 2–3 个任务（例如"评审通道与策略一组 / 规则与串行选择一组 / 收口与证据一组"），
   每个任务：`do` 写清做什么，步骤 red→green 成对，`expect` 点名到 case，
   每条 AC 至少一个 case 被真实步骤认领，负例绑**已登记**的错误码（不要造新码）。
2. `reviews/DRW-0019.placeholder.json`：按既有占位样例（`reviews/DRW-0016.rev4.placeholder.json`
   或其它 `*.placeholder.json`）造，`drawing_id/revision` 对齐。
3. `dispatch/DRW-0019/`：`report.md`（见下）、`receipt.md`（命令+退出码）、`gates.log`
   （每次 `drawing check` 的命令/退出码/前几条错误码）、`codex-r1.md`/`codex-r2.md`（自评审）、
   以及**若被 hold 挡住**：`grant-draft.json`（`codist/impact-grant@1`，`scope.drawings` 加
   `DRW-0019`、`milestones` 保留 `["M5C","M6"]`、`owner: "operator"`、`capability_ref` 留
   `<operator 授权原话>` 占位、`expires_at` 给一个 2026-12-31 前的值、`task` 写
   "M6 第二张图（12 条横切 AC）首派"）。

## 门禁（按顺序，逐条追加到 `gates.log`）

```bat
set PYTHONPATH=src
py -m codist.drawing check drawings/DRW-0019.md --stage list
py -m codist.drawing check drawings/DRW-0019.md --stage full
```

`--stage list` 必须 0 条阻塞；`full` 通过即注册（写 `drawing.validated`，`revision=1`）。
注册后用 `py -m codist.drawing registry` 复核 `drawings/REGISTRY.json` 里有 DRW-0019 rev1，
并用只读方式确认事件：读 `ledger/HEAD.json` 的 `last_seq`/`last_hash`，
再从 `ledger/current.jsonl` 末行取 `type`/`object`（`type` 应为 `drawing.validated`，
`object.rev` 应为 1）。`codist.ledger` 只有 `rotate/verify/recover`，不要用不存在的子命令。

## 自评审（必须做，两轮）

题目写进 `dispatch/DRW-0019/review-task.md`，只读、**不许跑测试套件**：

```bat
Get-Content dispatch/DRW-0019/review-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0019/codex-r1.md -
```

题目：① 12 条 AC 是否每条都有真实步骤认领、case 指名到测试方法，且没有把未实现的测试
写成已通过；② red 步骤是否真的指向测试、负例是否绑真实错误码；③ 有没有为过门禁删东西或
把判据改弱；④ 任务切分与 `scope.modules` 是否与 12 条 AC 的实现面一致（可以引用尚不存在的
模块，但要在报告里列清"本图要新建哪些模块/测试"）。P0/P1/P2 修完再复审一轮（`codex-r2.md`）。

## 完工回执

`dispatch/DRW-0019/report.md`，第一行 `STATUS: done`（或 `STATUS: blocked` + 卡点），≤1 屏：

- 任务数 / 步骤数 / AC 数 / case 数；`--stage list`、`full` 的退出码与 finding 条数；
- 是否注册成功（是则给 ledger seq 与 rev；否则给 finding 原文与 grant 草稿路径）；
- 本图要新建的模块与测试文件清单（供后续派工）；
- 自评审轮次与最终 P0/P1/P2 计数；明确"没碰 prd/arch/src/tests/ledger/Git"。

`receipt.md`：逐条命令 + 退出码 + 摘要 + 未证明事项。完工后不用等我。
