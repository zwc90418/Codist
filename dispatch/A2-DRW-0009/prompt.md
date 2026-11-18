# A2-1：DRW-0009 迁 `codist/drawing@7`（rev3）+ 真证据

你是施工 worker，走 codex 通道。仓库根 `<repo>`（当前工作目录），Python 用 `python`，`PYTHONPATH=src`。
stderr 噪音可忽略；判断以退出码与证据文件为准。

## 背景与授权

- `drawings/DRW-0009.md` 是 `codist/drawing@4` **rev2**（M2，pin PRD **rev16**，无 ARCH pin），已注册。
- 账本 **seq279** 已写 `operator.override`（`scope={drawing_id:"DRW-0009", revision:3}`，
  `capability_ref=operator@2026-11-18T17:25+08:00:A2-old-drawings#milestone-override`），授权出 **rev3** 并迁 `@7`。
- 这是 A② 的第一张（试点）。**不改验收语义**：`scope.req_refs=[REQ-67]`、`scope.ac_refs=[AC-86]`、任务数、`must_not`、
  `done_when.fail` 都保持不变；只补 `@7` 要求的判据、证据与新 pin。

## 目标

把 `drawings/DRW-0009.md` 改写为 **rev3**：

1. `schema` → `codist/drawing@7`，`revision` → `3`；
2. 顶层 `prd` → `{id:"PRD-0001", rev:33, hash:"133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}`；
   新增 `arch` pin → `{id:"ARCH-0001", rev:19, hash:"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}`
   （字段名以 `@7` 校验器为准，先读 `src/codist/drawing_schema.py` 与 `drawing_checks.py`）；
   **每个任务**的 `traces.prd` 同步到 rev33/hash，`traces.req_refs` / `traces.ac_refs` 不变；
3. `@7` 的每条静态规则都要真满足（用校验器逐条收敛，别凭记忆）：
   - 每步有非空 `do` / `intent` / `expect`，`intent=green` 时 `run.expect_exit` 必须是 0，
     且 `expect` 要落到可观察产物（命令输出/断言/路径/退出码），不许写「退出 0」了事；
   - `wiring` 每条都要有 `negative.error_code`，且码在 `codist.code_registry.KNOWN_REJECT_CODES` 闭集内；
     负例要**真的会走到**那条边（现有两条都是 `scaffold propose --bad`，参数阶段就返回，属「没走到」类，必须改）；
   - 每个 `entrypoint` 都要被某步 `invoke` 或 `e2e` 覆盖（`E_WIRING_UNWALKED`）；
   - `deliverables` 的 `req_refs` 齐全（REQ-62 口径），`declarations.created` 与真实新增文件一致；
   - AC-86 的判据必须由本图某步点名（`expect` 里写明 AC-86 / 其 case）；
4. 顶部 prose 同步：rev3 的一句话（引 seq279 授权）、`@4 → @7` 改了什么、以及「本轮没有改验收语义」。

## 证据（必须真跑，落盘到 `dispatch/A2-DRW-0009/run/`）

- `run/dryrun/<step-id>.out`：首行 `[cmd] <命令>`，真实输出，末行 `[exit N]`；
  `run/dryrun/summary.json`：`{step_id: {cmd, exit, expect_exit, ok}}`（`ok` 由脚本算）；
- `run/negatives/<W-xx>.out` + `run/negatives/summary.json`：含 `declared_code`、`observed_code`、`exit`、`ok`；
  **声明码必须真的出现在输出里**（单测型负例则绑定测试内对该码的断言），观测不到就改负例或改判据，
  不许把码抄进汇总；
- `run/01-check-list.out`：`python -m codist.drawing check --stage list drawings/DRW-0009.md`，
  目标：exit 0（唯一允许的拒绝是 `E_PLACEHOLDER_MISSING`，因为评审还没落盘；出现别的码就是没修完）；
- `run/02-target-tests.out`：`python -m unittest tests.test_scaffold_gate`（以及你新增/改动的测试模块）。

## 收据

- `dispatch/A2-DRW-0009/receipt.md`：一张表覆盖 `@4→@7` 的每一类改动（pin / do-intent-expect / wiring 码 / 入口覆盖 /
  交付物回指 / AC 判据），每条给证据路径；再列「改了但没用机器判据证明」的项（如果有）。
- `dispatch/A2-DRW-0009/report.md`：`STATUS: done` 或 `blocked`，列各命令退出码、`drawing_hash`（按
  `codist.drawing_schema.drawing_hash` 排除 `confirmation` 重算）、md 字节数与 sha256、步数/接线数/入口数。

## 硬规矩

- 只许写：`drawings/DRW-0009.md`、`tests/` 里为兑现判据所需的新增/改动（**只补不删既有断言**）、
  `dispatch/A2-DRW-0009/**`。**不要**写 `confirmation` 字段（签字由督导做）。
- 不许写：`ledger/`、`prd/`、`arch/`、`reviews/`、其它 `drawings/`、`docs/PROGRESS.md`、`docs/TODO.md`。
- 不许 Git 写；不许跑全量套件；不许注册（`--stage full`）；不许自己起 codex 评审。
- 不许为了变绿删判据、放宽断言、把未验写成已验；某条确实做不到就写 `dispatch/A2-DRW-0009/blocked.md`
  说明卡在哪条规则。
