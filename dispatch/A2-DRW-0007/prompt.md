# A2-3：DRW-0007 迁 `codist/drawing@7`（rev4）+ 真证据

你是施工 worker，走 codex 通道。仓库根 `<repo>`（当前工作目录），Python 用 `python`，`PYTHONPATH=src`。
stderr 噪音可忽略；判断以退出码与证据文件为准。

## 背景与授权

- `drawings/DRW-0007.md` 是 `codist/drawing@5` **rev3**（M2，pin PRD **rev17**，**无 ARCH pin**），已注册。
- 账本已写 `operator.override`（`scope={drawing_id:"DRW-0007", revision:4}`，
  `capability_ref=operator@2026-11-18T17:25+08:00:A2-old-drawings#milestone-override`，seq 见 `ledger/current.jsonl` 末条），
  授权出 **rev4** 并迁 `@7`。
- 这是 A② 的第三张。**不改验收语义**：`scope.req_refs=[REQ-76,REQ-77]`、`scope.ac_refs=[AC-95,AC-96]`、
  7 个任务的划分与 `must_not` 保持不变；只补 `@7` 要求的判据、证据与新 pin。
- 旧图没有 `codist/review@2` 评审记录，评审由督导另起 `codex exec -m gpt-6.2-astra` 跑，**你不要起 codex**。

## 本图范围（REQ-76/77，AC-95/96）

- AC-95 分句：① 漏判一条列表项被拒 ② 只判节不判条被拒 ③ REQ 既没有条款认领、其 `source_refs` 也不落在原子节上被拒
  ④ 正文改动而标题不变被拒 ⑤ 原子节豁免缺 owner 或到期里程碑被拒 ⑥ 同一输入两次切分与判定输出逐字节相同
  ⑦ 存量回填清单可由当前 PRD 与讨论记录复算。
- AC-96 分句：① 结构重复被拒 ② 近似重复只进待处置清单、不拒 ③ 待处置项没有结论时注册被拒
  ④ 不同锚点、不同验收的相似 REQ 不被误拒 ⑤ 同一输入两次判定逐字节相同。

## A② 的重点是需求审计，不是换 tag

现行 rev3 的 16 条步骤几乎都是整模块 `-m unittest tests.test_arch_*` 式的「跑一个文件」，
`expect` 与 AC 条款没有逐条对账。你要做的第二件事（和迁 `@7` 同等重要）：

1. **逐条对账**：把上面 AC-95 的 7 个分句、AC-96 的 5 个分句各自对应到具体测试用例或断言，
   写清 `AC-xx 分句 N → tests/test_*.py::Class.test_name`。
2. **查漏**：如果某个分句在测试里根本没有对应断言（示例：AC-95④「正文改动而标题不变」、
   AC-95⑤「原子节豁免缺 owner/到期」、AC-96③「待处置项无结论拒绝注册」、AC-95⑥/AC-96⑤ 的双跑字节一致），
   先确认生产代码是否真的实现了；已实现就**补测试**钉住它，未实现就写
   `dispatch/A2-DRW-0007/blocked.md` 逐条列「哪条 REQ/AC 的哪个分句没实现」，不许用散文声称已覆盖。
3. 补上的测试要能真红：先证明它在改动前失败（记录命令与输出），再证明改动后通过。

对账表落 `dispatch/A2-DRW-0007/audit.md`。

## 目标

把 `drawings/DRW-0007.md` 改写为 **rev4**：

1. `schema` → `codist/drawing@7`，`revision` → `4`；
2. 顶层 `prd` → `{id:"PRD-0001", rev:33, hash:"133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}`；
   新增 `arch` pin → `{id:"ARCH-0001", rev:19, hash:"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}`
   （字段名以 `@7` 校验器为准，先读 `src/codist/drawing_schema.py` 与 `drawing_checks.py`）；
   **每个任务**的 `traces.prd` 同步到 rev33/hash，`traces.req_refs` / `traces.ac_refs` 不变；
3. `@7` 的每条静态规则都要真满足（用校验器逐条收敛，别凭记忆）：
   - 每步有非空 `do` / `intent` / `expect`，`intent=green` 时 `run.expect_exit` 必须是 0，
     且 `expect` 要落到可观察产物（命令输出/断言/路径/退出码），不许写「退出 0」了事；
     `intent=red` 只允许是真 unittest（`E_STEP_RED_NOT_TEST`），CLI 反例放到 `wiring[].negative`；
   - `wiring` 每条都要有 `negative.error_code`，且码在 `codist.code_registry.KNOWN_REJECT_CODES` 闭集内；
     负例要**真的会走到**那条边（参数阶段就返回的写法属「没走到」类，必须改成行为负例：
     临时根 + 坏夹具，命中声明的拒绝码）；
   - `architecture.entrypoints` 的 EP-01 必须被某步 `invoke` 或 `e2e` 覆盖（`E_WIRING_UNWALKED`）；
     注意现有 T07/C-02 是 `{python} -m codist.claims --help`，`--help` 不算走查，必须换成真命令；
   - 每个 `deliverables` 的 `req_refs` 齐全（REQ-62 口径），`declarations.created` 与真实新增文件一致；
   - AC-95/AC-96 都要由本图某步点名（`expect` 里写明 AC 号与其分句）；
4. 顶部 prose 同步：rev4 的一句话（引 override seq）、`@5 → @7` 改了什么、本轮「没有改验收语义」、
   以及审计结论（哪几条分句是原来就有的、哪几条是本轮补的）；
5. `dispatch/DRW-0007/dry-run.md` **追加** rev4 小节（现有前缀逐字保留），
   内容 = 每步命令、真实输出摘要、退出码、实测 `drawing_hash`（`E_DRY_RUN_OPEN` 会读它）。

## 证据（必须真跑，落盘到 `dispatch/A2-DRW-0007/run/`）

- `run/dryrun/<step-id>.out`：首行 `[cmd] <命令>`，真实输出，末行 `[exit N]`；
  `run/dryrun/summary.json`：`{step_id: {cmd, exit, expect_exit, ok}}`；
- `run/negatives/<W-xx>.out` + `run/negatives/summary.json`：含 `declared_code`、`observed_code`、`exit`、`ok`；
  **声明码必须真的出现在输出里**（单测型负例则绑定测试内对该码的断言），观测不到就改负例或改判据；
- `run/01-check-list.out`：`python -m codist.drawing check --stage list drawings/DRW-0007.md`，
  目标 exit 0（唯一允许的拒绝是 `E_PLACEHOLDER_MISSING`；出现别的码就是没修完）；
- `run/02-target-tests.out`：`python -m unittest tests.test_anchor_claims tests.test_claims_store tests.test_claims_check tests.test_duplicate_req tests.test_claims_gate tests.test_claims_backfill tests.test_claims_e2e`
  以及你新增/改动的测试模块；
- `run/03-audit-red.out`：补测试前失败、补后通过的对照（命令 + 两次输出）。

## 收据

- `dispatch/A2-DRW-0007/receipt.md`：一张表覆盖 `@5→@7` 的每一类改动（pin / do-intent-expect / wiring 码 /
  入口覆盖 / 交付物回指 / AC 走查），每条给证据路径；再列「改了但没用机器判据证明」的项（如果有）。
- `dispatch/A2-DRW-0007/report.md`：`STATUS: done` 或 `blocked`，列各命令退出码、`drawing_hash`（按
  `codist.drawing_schema.drawing_hash` 排除 `confirmation` 重算）、md 字节数与 sha256、步数/接线数/入口数。

## 硬规矩

- 只许写：`drawings/DRW-0007.md`、`dispatch/DRW-0007/dry-run.md`（只追加 rev4 小节）、
  `tests/` 里为兑现判据所需的新增/改动（**只补不删既有断言**）、`dispatch/A2-DRW-0007/**`。
  **不要**写 `confirmation` 字段（签字由督导做）。
- 不许写：`ledger/`、`prd/`、`arch/`、`reviews/`、其它 `drawings/`、`docs/PROGRESS.md`、`docs/TODO.md`。
- 不许改 `src/` 生产代码：如果你认定某条 REQ/AC 的分句需要改生产代码才能兑现，停下写 `blocked.md`。
- 不许 Git 写；不许跑全量套件；不许注册（`--stage full`）；不许自己起 codex 评审。
- 不许为了变绿删判据、放宽断言、把未验写成已验。
