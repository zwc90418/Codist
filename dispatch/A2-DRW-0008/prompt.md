# A2-2：DRW-0008 迁 `codist/drawing@7`（rev5）+ 真证据

你是施工 worker，走 codex 通道。仓库根 `<repo>`（当前工作目录），Python 用 `python`，`PYTHONPATH=src`。
stderr 噪音可忽略；判断以退出码与证据文件为准。

## 背景与授权

- `drawings/DRW-0008.md` 是 `codist/drawing@5` **rev4**（M2，pin PRD **rev17**，**无 ARCH pin**），已注册。
- 账本 **seq281** 已写 `operator.override`（`scope={drawing_id:"DRW-0008", revision:5}`，
  `capability_ref=operator@2026-11-18T17:25+08:00:A2-old-drawings#milestone-override`），授权出 **rev5** 并迁 `@7`。
- 这是 A② 的第二张。**不改验收语义**：`scope.req_refs=[REQ-82,REQ-83,REQ-84,REQ-85]`、
  `scope.ac_refs=[AC-101,AC-102,AC-103,AC-104]`、5 个任务的划分与 `must_not` 保持不变；
  只补 `@7` 要求的判据、证据与新 pin。
- 旧图没有 `codist/review@2` 评审记录，评审由督导另起 `codex exec -m gpt-6.2-astra` 跑，**你不要起 codex**。

## 本图范围（REQ-82/83/84/85，AC-101/102/103/104）

- AC-101：无 ARCH/无 minimal 不得确认里程碑/出图；ARCH 钉版本；变更使图纸失效；minimal 无豁免理由或组件数超限被拒；同一输入两次校验逐字节相同。
- AC-102：缺证据/假路径/无差距/无退役日期各自拒；引用可复算；只读计划写出的现状被拒；证据指向不存在文件或行号越界被拒。
- AC-103：同一输入（含固定时钟）双跑字节一致；无优先级/冲突规则拒；预算只告警；检查器调用系统时钟被拒。
- AC-104：42/42 映射；层闭集；检查器拿 ctx；allowlist 外新增违反拒；缺反例拒。

## A② 的重点是需求审计，不是换 tag

现行 rev4 的 7 条步骤每条只有一行 `-m unittest tests.test_arch_*`，`expect` 与 AC 条款没有逐条对账。
你要做的第二件事（和迁 `@7` 同等重要）：

1. **逐条对账**：把 AC-101/102/103/104 的每个分句（用「；」和「，」切）对应到具体测试用例或断言；
   写清 `AC-xxx 分句 N → tests/test_arch_*.py::Class.test_name`。
2. **查漏**：如果某个分句在测试里根本没有对应断言（例如 AC-101 的「变更使图纸失效」、
   AC-103 的「检查器调用系统时钟被拒」、AC-104 的「缺反例拒」），先确认生产代码是否真的实现了；
   已实现就**补测试**把它钉住，未实现就写 `dispatch/A2-DRW-0008/blocked.md` 逐条列「哪条 REQ/AC 的哪个分句没有实现」，
   不许用散文声称已覆盖。
3. 补上的测试要能真红：先证明它在改动前失败（记录命令与输出），再证明改动后通过。

对账表落 `dispatch/A2-DRW-0008/audit.md`。

## 目标

把 `drawings/DRW-0008.md` 改写为 **rev5**：

1. `schema` → `codist/drawing@7`，`revision` → `5`；
2. 顶层 `prd` → `{id:"PRD-0001", rev:33, hash:"133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}`；
   新增 `arch` pin → `{id:"ARCH-0001", rev:19, hash:"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}`
   （字段名以 `@7` 校验器为准，先读 `src/codist/drawing_schema.py` 与 `drawing_checks.py`）；
   **每个任务**的 `traces.prd` 同步到 rev33/hash，`traces.req_refs` / `traces.ac_refs` 不变；
3. `@7` 的每条静态规则都要真满足（用校验器逐条收敛，别凭记忆）：
   - 每步有非空 `do` / `intent` / `expect`，`intent=green` 时 `run.expect_exit` 必须是 0，
     且 `expect` 要落到可观察产物（命令输出/断言/路径/退出码），不许写「退出 0」了事；
     `intent=red` 只允许是真 unittest（`E_STEP_RED_NOT_TEST`），CLI 反例放到 `wiring[].negative`；
   - `wiring` 每条都要有 `negative.error_code`，且码在 `codist.code_registry.KNOWN_REJECT_CODES` 闭集内；
     负例要**真的会走到**那条边（现有 11 条多为参数阶段就返回的写法，属「没走到」类，必须改成行为负例：
     临时根 + 坏夹具，命中声明的拒绝码）；
   - `architecture.entrypoints` 的 EP-01 必须被某步 `invoke` 或 `e2e` 覆盖（`E_WIRING_UNWALKED`）；
   - 每个 `deliverables` 的 `req_refs` 齐全（REQ-62 口径），`declarations.created` 与真实新增文件一致；
   - AC-101/102/103/104 都要由本图某步点名（`expect` 里写明 AC 号与其分句）；
4. 顶部 prose 同步：rev5 的一句话（引 seq281 授权）、`@5 → @7` 改了什么、本轮「没有改验收语义」、
   以及审计结论（哪几条分句是原来就有的、哪几条是本轮补的）；
5. `dispatch/DRW-0008/dry-run.md` **追加** rev5 小节（现有 rev3/rev4 前缀逐字保留），
   内容 = 每步命令、真实输出摘要、退出码、实测 `drawing_hash`（`E_DRY_RUN_OPEN` 会读它）。

## 证据（必须真跑，落盘到 `dispatch/A2-DRW-0008/run/`）

- `run/dryrun/<step-id>.out`：首行 `[cmd] <命令>`，真实输出，末行 `[exit N]`；
  `run/dryrun/summary.json`：`{step_id: {cmd, exit, expect_exit, ok}}`；
- `run/negatives/<W-xx>.out` + `run/negatives/summary.json`：含 `declared_code`、`observed_code`、`exit`、`ok`；
  **声明码必须真的出现在输出里**（单测型负例则绑定测试内对该码的断言），观测不到就改负例或改判据；
- `run/01-check-list.out`：`python -m codist.drawing check --stage list drawings/DRW-0008.md`，
  目标 exit 0（唯一允许的拒绝是 `E_PLACEHOLDER_MISSING`；出现别的码就是没修完）；
- `run/02-target-tests.out`：`python -m unittest tests.test_arch_schema tests.test_arch_register tests.test_arch_evidence tests.test_arch_drivers tests.test_arch_layers`
  以及你新增/改动的测试模块；
- `run/03-audit-red.out`：补测试前失败、补后通过的对照（命令 + 两次输出）。

## 收据

- `dispatch/A2-DRW-0008/receipt.md`：一张表覆盖 `@5→@7` 的每一类改动（pin / do-intent-expect / wiring 码 /
  入口覆盖 / 交付物回指 / AC 走查），每条给证据路径；再列「改了但没用机器判据证明」的项（如果有）。
- `dispatch/A2-DRW-0008/report.md`：`STATUS: done` 或 `blocked`，列各命令退出码、`drawing_hash`（按
  `codist.drawing_schema.drawing_hash` 排除 `confirmation` 重算）、md 字节数与 sha256、步数/接线数/入口数。

## 硬规矩

- 只许写：`drawings/DRW-0008.md`、`dispatch/DRW-0008/dry-run.md`（只追加 rev5 小节）、
  `tests/` 里为兑现判据所需的新增/改动（**只补不删既有断言**）、`dispatch/A2-DRW-0008/**`。
  **不要**写 `confirmation` 字段（签字由督导做）。
- 不许写：`ledger/`、`prd/`、`arch/`、`reviews/`、其它 `drawings/`、`docs/PROGRESS.md`、`docs/TODO.md`。
- 不许改 `src/` 生产代码：如果你认定某条 REQ/AC 的分句需要改生产代码才能兑现，停下写 `blocked.md`。
- 不许 Git 写；不许跑全量套件；不许注册（`--stage full`）；不许自己起 codex 评审。
- 不许为了变绿删判据、放宽断言、把未验写成已验。
