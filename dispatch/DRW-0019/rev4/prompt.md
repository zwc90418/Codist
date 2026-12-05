# DRW-0019 rev4：把「测试当入口、探针当负例」改成真实产品入口（出图轮，不是施工轮）

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
本轮**只改图纸** `drawings/DRW-0019.md`（rev3 → rev4）并注册，不写实现、不跑施工。

## 一、为什么要改（事实，可复跑）

`dispatch/RUN8/compare.md` 与 `dispatch/RUN8/compare.py` 实测 DRW-0019 rev3：

| 项 | 值 |
|---|---|
| 入口 | 16 个，其中 **12 个是 `-m unittest` 目标** |
| 接线负例 | 16 条，其中 **12 条是 unittest 探针** |
| `e2e.covers` | 0 条 |
| AC / REQ | 12 AC / 8 REQ（AC-22/26/27/28/40/41/42/43/46/47/48/73） |
| 任务/步骤 | 3 任务 / 27 步 |

这 12 条 AC 的 `verify.kind` 是三类，**入口必须跟着 kind 走**：

- `command`（4 条）：AC-26 `codist.findings --severity p2 --open`、AC-41 `codist.rules check`、
  AC-42 `codist.plan --check`、AC-48 `codist.doctor --skills` —— 入口就是这些命令。
- `cases`（3 条）：AC-27（通道探针）、AC-28（退避/复用）、AC-73（P1/P2 未清时收口被拒）。
  产品面是 `codist.review`（REQ-127 的子命令闭集：run / check / status / request / tick / argue / waive）
  与 `codist.closure`；**不许**再拿 `-m unittest` 当入口。
- `file` / `manual`（5 条）：AC-22（提示词文件）、AC-40/43/46/47（人工记录）。
  **这些 AC 不允许挂 CLI 入口**：它们的证据是文件与人工记录，挂命令入口等于把人工判据伪装成可执行。

## 二、要做的事

1. **重写 `architecture.entrypoints`**：只保留真实产品入口（预计 6–8 个）。
   - 每条 `invoke` 与 `e2e.cmd` 必须是 `{python} -m codist.<模块> …`，**一个 `-m unittest` 都不许有**；
   - 每条的 `e2e` 加 `covers`（写明它证明哪条 wiring 边），照 RUN8 的形状：
     `{"cmd": "…", "expect_exit": 0, "covers": ["W-03"]}`；
   - **不许发明产品面**：命令必须是（a）`src/codist/` 里已实现、或（b）PRD REQ 原文点名的入口
     （`codist.findings` / `codist.rules` / `codist.review` / `codist.closure`），
     子命令必须是 REQ-127 的闭集或该模块已有帮助里的命令。拿不准就写 `propose.md`，不要编 flag。
2. **重写 `architecture.wiring`**：边仍然从入口指到 `模块#符号`，但
   - 每条 `negative.cmd` 是真实 CLI（不许 `-m unittest`），`expect_exit` 与 `error_code` 必须是
     **已登记码**且是这条命令真会返回的（能区分相邻两条边，不要 16 条挤在 1–2 个码上）；
   - `negative_case` 用一句话说清"这条边被拒绝的具体输入"；
   - 同一个 `from` 入口可以带多条边，但每条边的码要能证伪。
3. **对齐步骤（steps）**：
   - `red` 步骤**仍然必须是测试/探针**（`-m unittest`、`expect_exit` 非 0、`expect` 点名断言）——
     这是 @7 的硬规则，不要为了"去测试化"把 red 改成 CLI 坏输入（会报 `E_STEP_RED_NOT_TEST`）；
   - `green` 步骤的 `run.cmd` 可以继续用测试类（那是测试），但**认领 case 的那一步必须落到 CLI 入口**，
     `expect` 里点名的 `EP-xx` 必须真实存在；被删掉的 EP 编号不许再被引用（`E_STEP_INTENT`）；
   - 每条 `verify.kind == "cases"` 的 AC 的每个 `case id`（AC-27/c1…c4、AC-28/c1…c4、AC-73/c1…cN）
     必须继续被认领它的任务的某一步 `expect` 点名（`E_AC_CASE_UNPROVEN`）。
4. **不许动**：`scope`（12 AC / 8 REQ 一条不增不减）、`milestone`（M6）、任务 id（T01/T02/T03）、
   `traces` 的 AC/REQ 集合、其它图纸（DRW-0016 本轮不动）。
   如果改入口不得不动 scope 或 milestone，**停下**写 `propose.md`，不要强推。
5. **注册 rev4**：改完先 `py -m codist.drawing check drawings/DRW-0019.md --stage list` 到 `pass`，再：
   - `confirmation`：`by="supervisor"`、`at` 带时区、
     `capability_ref` 写 `arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id`
     （与 rev3 同一来源；操作员已一次性授权督导签图纸）；
   - `confirmation.drawing_hash` 必须等于重算的 `codist.drawing_schema.drawing_hash(block)`；
   - 注册：`py -m codist.drawing amend drawings/DRW-0019.md --reason repair --of 3 --no-strict`
     （`--no-strict` 照 rev1–rev3 的既有口径：PRD 里尚未实现的 unittest 目标按 `E_AC_UNREACHABLE` warn）；
   - 记录账本新事件 seq（`ledger/current.jsonl` 末条）。
6. **反向证明**（写进 receipt）：
   - 旧 12 个 `-m unittest` 入口逐个说明"换成了哪个真实入口 / 为什么该 AC 不该有入口"；
   - 旧 12 条探针负例逐个说明"换成了哪条真实命令 + 哪个码"；
   - 新口径的机械计数：`entrypoints` 数、`invoke`/`e2e.cmd` 里 `-m unittest` = 0、
     负例里 `-m unittest` = 0、`covers` 覆盖了几条边。

## 三、硬规矩

1. 只写 `drawings/DRW-0019.md` 与 `dispatch/DRW-0019/rev4/`。
2. 不 Git；不改 `src/`、`tests/`、`prd/`、`arch/`、`ledger/`（注册除外）、`reviews/`。
3. 不伪造：`drawing check` 的真实输出要留；注册失败就把失败原文写进 `blocked.md`。
4. 报告只能在评审产物落盘后写（`report.md` 首行 `STATUS: done`；未完成写 `blocked.md`）。
5. 卡住/需要越权就写 `dispatch/DRW-0019/rev4/propose.md`：`propose(repair | fix-only | continue)` + 理由 + 需要的决定。

## 四、证据（`> dispatch/DRW-0019/rev4/run/NN-*.out 2>&1`，逐条写 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check drawings/DRW-0019.md --stage list   > run/01-stage-list.out 2>&1
py -m codist.drawing audit drawings/DRW-0019.md                > run/02-audit.out 2>&1
py -m codist.drawing check drawings/DRW-0019.md                > run/03-full.out 2>&1
py -m codist.drawing amend drawings/DRW-0019.md --reason repair --of 3 --no-strict > run/04-amend.out 2>&1
py -m codist.drawing registry rebuild --check                    > run/05-registry.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md --stage list     > run/06-drw0016.out 2>&1
py -m codist.prd check prd/PRD-0001.md                           > run/07-prd.out 2>&1
py -m codist.plan --check                                        > run/08-plan.out 2>&1
py -m codist.claims check                                        > run/09-claims.out 2>&1
py -m unittest discover -s tests -t .                            > run/10-unittest-all.out 2>&1
```

口径：01/02/03/05/06/07/08/09/10 全 exit 0（07 允许 117 warn 基线债，但 block=0）；
04 是注册，成功时 exit 0 且账本多一条 `drawing.validated`（rev=4）。

## 五、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①新入口是否都是真实产品面（有没有编 flag/子命令）；
②负例的码是否能区分边、是否是已登记码；③`covers` 是否真的指对边；④manual/file AC 是否被硬挂 CLI；
⑤scope/milestone/task id 是否一条没动；⑥步骤里被删的 EP 是否还有残留引用。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0019/rev4/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0019/rev4/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0（P3 记录）。

## 六、回执

- `dispatch/DRW-0019/rev4/receipt.md`：旧→新逐个映射（入口/负例/步骤）、机械计数、`drawing check` 输出、
  注册事件 seq、没碰的目录、没 Git。
- `dispatch/DRW-0019/rev4/report.md`（首行 `STATUS: done`）：结论、差异表、证据表、评审计数、
  已知边界（例如"人工 AC 不挂入口"的决定）、没做的。
- 写完 report 后给督导发：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0019 rev4 done: dispatch/DRW-0019/rev4/report.md"`
