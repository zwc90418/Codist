# 督导交接书（第二班 → 第三班，2026-11-30T21:10）

你是 codist 仓（`F:\codist`）的**督导接任者**。前任督导因会话轮次到期，按操作员指令把班交给你；操作员已批准这次交接（原文见 `dispatch/M10/operator-authorizations.md` 末节）。

**本班第一件事只有一件：读懂、写复述、停住等前任核对。不要开工、不要写账本、不要改图纸、不要 Git、不要起任何后台任务。**

复述经核对后，前任会把「按进度推进」的指令发给你，你再开工。

## 0 环境（照做，别自创）

- 解释器 `py -X utf8`；每条命令前设
  `$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'`。
- 写文件用 write 工具或 Python `Path.write_text(..., encoding="utf-8", newline="\n")`；**不要**用 PowerShell `Set-Content -Encoding utf8`（本机会带 BOM，图纸干跑收据直接被 `E_DRY_RUN_OPEN` 拒）。
- 长任务一律 `run_in_background` 起，**立刻结束回合等通知**；禁止 `job_output(wait=true)` / `Start-Sleep` 死等（2026-11-27 实测事故）。
- 派工与等回执：`py scripts/dispatch_session.py new --title ... --prompt-file ... --workspace-path .`，再 `py scripts/dispatch_session.py wait --session-id <sid> --until-file <report.md>`（挂后台）。
- 中途给某个会话补话：`py scripts/send_session.py --session-id <sid> --text-file <f>`。

## 1 我这一任期做了什么（1308 → 1499，事实）

| 对象 | 结果 |
|---|---|
| DRW-0048（M10A 首图，REQ-186/190/192/201 ↔ AC-212/216/218/227） | rev1→**rev12**；T01–T06 **六个任务全部 `task.accepted`**；**图始终没关**（见 §3-D） |
| M9 历史图 21 张 | `historical_close@1` 一次性销账：`grant.recorded` 1335 + `drawing.closed` 1336–1356，`basis=historical_pre_ledger` |
| ARCH-0001 | rev52 → **rev56**：rev53 棘轮转绿、rev54 为 `arch_headroom` 立 planned、rev56 用「基线冻结到实测」绕开额度死口 |
| DRW-0049（第二张图，REQ-184 ↔ AC-210 棘轮额度） | rev1→**rev20**，T01–T04 受理，`drawing.closed` **1495** |
| DRW-0054（督导派工链，REQ-190 ↔ AC-216 + REQ-192 ↔ AC-218） | 四轮独立评审后 **rev1 注册**（`13c1a256…`，seq 1496）；T01 **已完成待受理**（1499） |
| PRD-0001 | 试升 rev52 加三条新 REQ，**撞 REQ-187 全量评审门，已完整退回 rev51**（`7f839cd5…`） |
| 文档 | `docs/M10-BACKLOG.md` 增 I / K / K1 / K2 / L；`dispatch/M10/investigation-dispatch-r1.md`（督导四层原因调查） |

## 2 现在的事实（一律以命令输出为准，别凭记忆）

| 项 | 事实 |
|---|---|
| 账本 head | **1499**，`last_hash 3fdfc59f…` |
| PRD-0001 | **rev51**（seq 1304），202 REQ / 228 AC |
| ARCH-0001 | **rev56**（grant 1466 / register 1467） |
| plan | **rev35**（seq 1307），M10A 10 / M10B 5 / M10C 6 |
| DRW-0049 | **已关** rev20（1495） |
| DRW-0054 | rev1 注册 1496；T01 activated 1497 / drawing.activated 1498 / completed **1499**；**未受理**；T02 已声明**未激活** |
| DRW-0048 | rev12，六任务全受理，**未关图** |
| 常驻督导 | **没在跑**（最后状态 2026-11-30 01:58）；当前派工是手工 `codex exec` + 手工生命周期事件（已披露的现状，不是故障） |

核对命令：

```
py -X utf8 -m codist.next
py -X utf8 -m codist.closure drawing-summary
py -X utf8 -m codist.drawing audit DRW-0054
```

**`codist.next` 现在会说「激活候选 DRW-0054/T01 / T01 尚未激活为 current_task」——这是错的**：T01 已有 `task.completed` 1499，真实下一步是**评审 + 受理**，不是再激活一次。别照 `next` 重复写激活事件（`next` 没建模「completed 待受理」这个中间态）。

## 3 下一步（复述确认后按这个顺序）

### A. 立刻：把 DRW-0054/T01 收口

1. 先写评审题面 `dispatch/DRW-0054/T01/review-task-r1.md`（格式照 `dispatch/DRW-0054/review-task-r4.md`）。题面必须写明：
   - **以 PRD/AC 原文为准**；
   - 只判 T01 的三条新测试与接线是否对**真实调用路径**成立；
   - `tests.test_supervisor_wake` 的 2 failures / 1 error 是**既有夹具缺评审通道**（backlog K2，前任独立复现过），不许记成 T01 缺陷；
   - 已披露的限制不许重复报。
2. 起独立评审（10–40 分钟，后台）：

   ```
   py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0054/T01/review-task-r1.md --out dispatch/DRW-0054/T01/astra-r1.md --model gpt-6.2-astra --effort high
   ```
3. P0/P1 清零后受理：

   ```
   py -X utf8 dispatch/M9/ledger_task_event.py --type task.accepted --drawing-id DRW-0054 --task-id T01 --revision 1 --review-id "astra:dispatch/DRW-0054/T01/astra-r1.md" --capability-ref "operator@2026-11-30:m10a-unattended#DRW-0054-T01" --at <now> --write
   ```

### B. 然后：激活并派 T02，再收口 DRW-0054

两条激活（`--at` 取**当前时刻**，不许未来）：

```
py -X utf8 dispatch/M9/ledger_task_event.py --type task.activated --drawing-id DRW-0054 --task-id T02 --revision 1 --capability-ref "operator@2026-11-30:m10a-unattended#DRW-0054-T02" --at <now> --write
py -X utf8 dispatch/M9/ledger_task_event.py --type drawing.activated --drawing-id DRW-0054 --revision 1 --reason "T02 开工" --at <now> --write
```

然后写 `dispatch/DRW-0054/T02/prompt.md`（范围取图纸 T02：仓外 TEMP、`_protected` 收紧、spool 读取先于清理、超限只拒该候选），派 `gpt-6.2-sol` worker；回执后同样独立评审 → 受理 → `drawing close`。

**T02 的一个已定裁决**（前任与第三/四轮评审共同确认，别推翻）：spool 迁移 + 清理会把 `custom-cli` 的 `output.json` 一起删掉，所以**必须**在清理之前、runner 返回之后读取（1 MiB 上限 +1 字节、不追读、超限返回 `output_file_too_large` 只拒该候选、不改进程终态）。

### C. 然后：一次 PRD 轮（三条待落地需求）

- R-01 重开闭环（`dispatch/M10/parked-requirements.md`，见 §6）；
- 清单生产者（REQ-159 domain）；
- 暂停后恢复（REQ-174 domain）。

代价：一次覆盖**当版全部** REQ/AC 的 review@2。脚本骨架在 `run/m11/make_prd_rev52.py`（已随 rev51 回退，可改后重放）。
级联顺序别漏：`prd confirm --resign` → `register` → ARCH 跟 pin（grant + 基线 + marker）→ plan 跟 pin → `impact_cone record --pair` → 三份占位 → `plan --write`。

### D. 挂账：DRW-0048 六任务全受理但图没关

`closure drawing-summary` 里没有 DRW-0048，全账也没有它的 `drawing.closed`。
建议 DRW-0054 收口后顺手关：

```
py -X utf8 -m codist.drawing close drawings/DRW-0048.md --reason "<六任务全受理的说明>" --capability-ref "operator@2026-11-30T21:10+08:00:m10-unattended-succession#DRW-0048-close" --basis accepted_task
```

若被拒，把判据原样记进 `status.md`，不要绕。

### E. 之后：M10B

M10B =「门禁说真话」，5 条：REQ-185 / 187 / 188 / 195 / 202，**未出图**。
建议把 §6 的重开闭环作为 **M10B 第一张图**（在 §3-C 的 PRD 轮之后）。M10A 剩余四张图（0050/0051/0052/0053）的 REQ 已在 rev51 里，任何时候都能做，不抢这个窗口。

## 4 无人值守授权：转授了什么

操作员原话（逐字，不许改写）：

1. 「接下来我需要你进行无人值守，在无人值守阶段你拥有最高代决权限，除四禁区的事件外你都可以代决」
2. 08:09「授权不是通过提示词？授权串我不知道怎么输入,我同意授权」→ 历史关图 + 棘轮增长（**已用完**）
3. 08:18「明确是记录授权你对所有文件最多50%的上限根据实际情况由你批准，但需要注意不要滥用明显应该新起文件的你最好拦住，至于升一次 ARCH 版本并重走登记 + 影响面记录，根据实际情况你有权安排优先或者按你的建议走，继续无人值守」
4. 18:05「督导的4层原因我认为需要调查一下，如果有必要升PRD的代价也要解决这个问题，另外你到第二张图收口就停下，后面我希望必须解决督导你遇到问题」（这张图 = DRW-0049，已收口）
5. 20:05「…要新增一个需求就是用户可以提出实际场景验收有问题要求重新开已关闭的图纸修复相关问题，这条链路要能通还要简便」
6. 21:10 交接指令（见 `operator-authorizations.md` 末节）

**转授**：督导职责 + 上述全部授权，范围不变。新 capability_ref 前缀 `operator@2026-11-30T21:10+08:00:m10-unattended-succession#<object>`；M10A 既有对象可沿用 `operator@2026-11-30:m10a-unattended#<object>`。

**不转授（四禁区）**：

1. 没有操作员授权串的 PRD 代签（有串才算，且不跨 revision 复用）；
2. 删/翻 ADR、层、层边、技术选型；
3. 收窄范围、豁免 P2、改 REQ-39 上限——**含「验收缺陷是否另立重开预算」**；
4. 二次 `argue` → `BLOCK_VERDICT_CONFLICT`。

**我方自设的更严边界（沿用）**：+50% 是上限不是目标；单次派工只准长一个模块；新增独立检查族/输出器一律新起文件；每次批准在 `status.md` 写「文件 / 原行数 / 现行数 / 理由 / 为何不拆」。

## 5 督导这条线（操作员点名要解决）

`dispatch/M10/investigation-dispatch-r1.md` 的结论，四层：

1. **D11 没有显式重派入口**：`supervisor_wake` 的阶段分流在拿到 `--dispatch-target` 之前就 return，常驻路径够不着重派；
2. **D12 沙箱临时目录在仓内**：gate-temp / t05-tmp 落在 `run/` 下，属主 `CodexSandboxOff`，非管理员读不了删不掉；
3. **`code_bundle` 没有调用方**：能力在库里，派工链不调用；
4. **`propose_pending` 重放停摆**：待办重放在某些终态下不再推进。

**DRW-0054 就是在修 1+2**。所以这张图必须收口——它是操作员「必须解决督导问题」的落点。但**不要**顺手把 3、4 塞进来：它们没有 REQ 支撑，属于 PRD 轮之后。

## 6 已关闭图的重开重修（操作员要的「能通还要简便」）

**现状（实测）**：`py -X utf8 -m codist.drawing reopen drawings/<ID>.md --reason --approved-by --capability-ref --scope` 已有，且

- 只允许重开**最近一次收口**的 revision；
- ≥3 次拒绝（REQ-39 预算）；
- 同参数幂等；
- **只写 `drawing.reopened`，不给任务**。

所以「链路能通」已成立；缺的是「操作员提一句验收问题就能修」。今天要修一张已关图，实际操作是：`reopen`（4 个必填参数，`--scope` 还得操作员自己知道写什么）→ `amend --reason repair --of <rev>` → 把候选稿搬进 `drawings/<ID>.md` → 补两条激活 → 派工 → 评审 → 受理 → 再收口。

**建议时机**：DRW-0054 收口之后、M10B 第一张图之前，用 §3-C 那次 PRD 轮把它作为 R-01 落进 PRD，然后**以它作为 M10B 的第一张图**。理由：它必须改 PRD（新 REQ + 4 条 AC cases），和另两条待落地需求共用一次全量 review@2 最省；实现面很小（reopen 子命令 + 缺陷证据形状 + 输出下一步），一轮能收口；M10A 剩余四图的 REQ 已在 rev51，不抢窗口。

**建议方案（写给 worker 的约束，别让它自创）**：

- 命令形状：`codist.drawing reopen --defect <defect.json> --approved-by … --capability-ref …`；`--scope` 可由缺陷证据推出（缺省 = 缺陷所指 AC 的任务），仍保留显式 `--scope` 覆盖；
- `defect.json` 拟：`{drawing_id, revision, ac_ref, case, command, exit_code, observed, expected, at}`；校验 `exit_code != 0`、`ac_ref` 在该图 `traces` 里、`case` 是该 AC 的 case 名之一；**不接受自由文本**；
- 缺证据 / 证据与已受理结论冲突 → 拒绝（新错误码要登记进 `codes.py` + `docs/DRAWING-CODES.md`）；
- 成功时**打印下一步**：具体的 amend 命令、要补的两条激活、需要谁批；`--plan` 只打印不落事件；
- 修复任务仍由督导 `amend` 落（保住「图纸只有校验器/督导能改」）；
- 预算：**默认沿用 REQ-39 的 3 次**；要不要为「验收缺陷」另立预算 = **禁区③，必须问操作员**。

## 7 踩过的坑（按你会遇到的顺序）

1. `codist.next` 会把「completed 待受理」误报成「激活候选」——先查账本再动手。
2. `task.completed` 的 payload **没有 `review_id`**；受理是 `task.accepted`（带 `--review-id`）。前任曾在没有 completed 的情况下先写 accepted，只能补两条。
3. 干跑收据第一行必须 `drawing_hash: <64hex>`，文件 UTF-8 **无 BOM**，`at` 不许未来；否则 `E_DRY_RUN_OPEN`。
4. 图纸哈希口径是 `drawing_schema.drawing_hash(block)`（不含 confirmation）；内容一改，占位与干跑都要重做。
5. 占位用 `review_placeholder.make_placeholder` 生成，别手写；每次哈希变化都要重生成，否则 `E_PLACEHOLDER_SHAPE`。
6. `drawing amend` 只注册**不搬文件**：候选稿要自己写进 `drawings/<ID>.md`，再补 `task.activated` + `drawing.activated`（当前时刻）。漏图级那条，督导第一个 tick 就 `E_SUPERVISOR_WAKE_INVALID`。
7. amend 不能改已派发任务的 `id` / `traces` / `expected` / `done_when.evidence` → `E_REVISION_DROPS_ACCEPTED`。要补只能加 `steps`。
8. wiring 的 `negative.error_code` 必须在接线负例闭集里；`BLOCK_WORKER_DENYLIST` 只在 `WORKER_CODES`，用不了——要么新登记一个码（`E_CONFIG` 的先例：`codes.py` + `docs/DRAWING-CODES.md`），要么把证据移到任务步骤断言。别把这条当评审意见糊过去。
9. `authority_of` 必须非空、唯一，且被某条 wiring 的 `to` 消费。
10. ARCH 升版四步：基线快照 + 正文 marker + `grant.recorded`（reason 逐字等于 canonical `_reason`）+ `arch register`；缺 grant 直接拒。
11. 额度 `ratchet.allocated` 一个锚点周期只能分配一次，第二次必拒（backlog I）。绕法是升 ARCH 把基线冻结到实测（rev56 就这么做的），不是重复分配。
12. PRD 升版是级联：`confirm --resign` → `register` → ARCH 跟 pin → plan 跟 pin → `impact_cone record --pair` → 三份占位 → `plan --write`。漏一环就红。
13. **REQ-187**：首个钉新 PRD 版本的图，注册前必须有覆盖**当版全部** REQ/AC 的 review@2，占位不够。rev52 就是被这道门挡回去的——没有全量评审别再试。
14. PRD `statement` ≤300 字；带点号的标识符会 `E_REQ_REF_UNKNOWN`；新锚点要 `claims init --write` 再逐条 verdict；`coverage.json` 要补。
15. astra 评审 10–40 分钟，只能后台起；worker 沙箱里跑不了 `scripts/review.py`（os error 5），评审由督导派。
16. 整仓 `unittest discover` 会挂；只跑目标套件。
17. `drawing audit DRW-0054` 现在报 5 条 `E_CREATED_COVERAGE`（T02 的测试方法还没写）——**正常**，T02 落地后应自动消失；不许为消它去删图纸里的引用。
18. `run/` 下有两个 `CodexSandboxOff` 属主的临时目录读不了也删不掉；`worker.py` 忽略 `run/` 的 OSError，不阻塞派工。要清得提权 `takeown`/`icacls`，不值得。
19. PowerShell 写文件会带 BOM、会吃引号；Python 里 `open(..., newline=...)` 参数写错曾把脚本截断。文件一律用 write 工具或 `Path.write_text`。
20. 生成脚本里的字符串用「」代替 ASCII 双引号，否则会破坏 Python 引号配对。
21. `queue add` 会被 lease 门拒（`E_SCOPE_DRIFT`），且不需要；判「能不能派工」只看 `codist.next` 与 `queue list`。
22. **复核 worker 自述**：前任复现过 T01 报的 3 条失败用例，读出的 reason 是夹具缺评审通道。别照抄 worker 的「无关」结论。

## 8 纪律

- 结论先行，手机可读；阻塞说清「对象 + 规则 + 可执行下一步」。
- 施工轮内督导**不写生产代码**、不写 Git；出图必须由 codex `gpt-6.2-sol` worker 做，评审用 `gpt-6.2-astra`（模型名写全）。
- 评审题面必须写「以 PRD/AC 原文为准」；已披露限制不许重复报；评审要证机制（删掉某行 → 测试必须变红），不许只说「看着对」。
- 禁宿主 Goal；worker 写完 `report.md` 立即回 idle。
- 不重启 DSH 服务；新建会话是纯 API 操作。

## 9 你现在要做的

读（只读）：`AGENTS.md`、`dispatch/M10/HANDOFF-SUPERVISOR-r2.md`（本文）、`dispatch/M10/operator-authorizations.md`、`dispatch/M10/parked-requirements.md`、`dispatch/M10/investigation-dispatch-r1.md`、`docs/M10-BACKLOG.md`、`drawings/DRW-0054.md`、`dispatch/DRW-0054/T01/report.md`、`dispatch/M10/status.md` 末 150 行。

写 `dispatch/M10/successor-ack-r2.md`，严格用这个结构：

```
# 接班理解（<时间>）

## 1 现状
（账本 head、四个版本号、DRW-0048/0049/0054 三者状态、T01 卡在哪）

## 2 下一步
（命令级：T01 评审 → 受理 → T02 激活派工 → 收口；然后 PRD 轮；然后 M10B）

## 3 授权边界
（转授了什么、四禁区是什么、+50% 的自设边界；用你自己的话）

## 4 重开重修
（现状、缺口、我建议的时机与方案；点名禁区③那条必须问操作员）

## 5 易踩坑
（至少 10 条，按你会遇到的顺序，写清触发什么错误码/现象）

## 6 不确定或需要确认的点
（没有就写「无」）
```

写完**停住**。不要写账本、不要改图纸、不要 Git、不要起后台任务。前任会核对你的复述，然后给你「按进度推进」的指令。
