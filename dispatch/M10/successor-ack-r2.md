# 接班理解（2026-11-30T21:14+08:00）

> 本文件是本班对 `dispatch/M10/HANDOFF-SUPERVISOR-r2.md`（下称「交接书」）的复述，按交接书 §9 的六节结构写。
> 本班只读了交接书 §9 点名的文件：`AGENTS.md`、交接书、`dispatch/M10/operator-authorizations.md`、`dispatch/M10/parked-requirements.md`、`dispatch/M10/investigation-dispatch-r1.md`、`docs/M10-BACKLOG.md`、`drawings/DRW-0054.md`、`dispatch/DRW-0054/T01/report.md`、`dispatch/M10/status.md` 末 150 行。
> **没有**写账本、没有改图纸、没有动 `src/`、没有 Git、没有起后台任务、没有派工。文中的数字一律是**交接书 §2 / status.md 的记录值**，本班本轮未跑核对命令（见 §6-1）。

## 1 现状

| 项 | 记录值 | 出处 |
|---|---|---|
| 账本 head | **1499**，`last_hash 3fdfc59f…` | 交接书 §2；status.md :1310 起的暂停点 |
| PRD-0001 | **rev51**（`7f839cd5…`，seq 1304），202 REQ / 228 AC | 交接书 §2 / §1 |
| ARCH-0001 | **rev56**（`ccdb6250…`；grant 1466 / register 1467） | 交接书 §2；DRW-0054 的 `architecture.arch` 也钉 rev56 |
| plan | **rev35**（seq 1307），M10A 10 / M10B 5 / M10C 6 | 交接书 §2 |
| DRW-0048 | **rev12**，T01–T06 六个任务**全部 `task.accepted`**，**图始终没关**（`closure drawing-summary` 无它，全账无它的 `drawing.closed`） | 交接书 §1/§3-D |
| DRW-0049 | **rev20，已关**（`drawing.closed` 1495，basis `accepted_task`） | 交接书 §2 |
| DRW-0054 | **rev1 注册 1496**（`13c1a256…`）；T01 `task.activated` 1497 / `drawing.activated` 1498 / `task.completed` **1499**；**T01 未受理**；T02 已声明、**未激活** | 交接书 §2；status.md :1296–1348 |
| 常驻督导 | **没在跑**（最后状态 2026-11-30 01:58）；当前派工是手工 `codex exec` + 手工生命周期事件——已披露的现状，不是故障 | 交接书 §2 |

**T01 具体卡在哪**：T01 的代码已落地、12 条证据全 0、`report.md` 是 `STATUS: done`、`task.completed` 已入账（1499），但**没有独立评审**，所以没有 `task.accepted`。

- 真实下一步只有两步：**起独立评审 → 受理**。
- `codist.next` 现在输出「激活候选 DRW-0054/T01 / T01 尚未激活为 current_task」是**错的**：`next` 没建模「completed 待受理」这个中间态。照它再写一条 `task.activated` 只会污染账本，不改阻塞。
- T01 的实际尺寸（决定后续派工空间）：`supervisor_wake` 398→**400/400**、`supervisor_preview` 399→**400/400**、`worker` 457→**452**、`supervisor_judge` 506→**546/706**、新测试 `tests/test_m10_dispatch_wiring.py` 109/110。**wake/preview 已零余量**，M10B 若还要动这两个文件，先得升 ARCH 额度。
- `drawing audit DRW-0054` 现有 5 条 `E_CREATED_COVERAGE`，全部指向 T02 的三个测试方法（还没写），**属预期**，T02 落地后应自动消失。

## 2 下一步

顺序是死的：**T01 评审 → 受理 → T02 激活派工 → 收口 DRW-0054 → 顺手关 DRW-0048 → 一次 PRD 轮 → M10B**。每一步都要能落到命令。

### A. 立刻：T01 收口

1. 写题面 `dispatch/DRW-0054/T01/review-task-r1.md`（格式照 `dispatch/DRW-0054/review-task-r4.md`），必须写明四件事：
   - 以 **PRD/AC 原文**为准；
   - 只判 T01 的三条新测试与接线对**真实调用路径**是否成立；
   - `tests.test_supervisor_wake` 的 2 failures / 1 error 是**既有夹具缺评审通道**（backlog K2，前任独立复现过），**不许记成 T01 缺陷**；
   - 已披露的限制不许重复报。
2. 后台起评审（10–40 分钟，`run_in_background`，起完立即结束回合）：
   `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0054/T01/review-task-r1.md --out dispatch/DRW-0054/T01/astra-r1.md --model gpt-6.2-astra --effort high`
3. P0/P1 清零后受理（`--at` 取当前时刻，不许未来）：
   `py -X utf8 dispatch/M9/ledger_task_event.py --type task.accepted --drawing-id DRW-0054 --task-id T01 --revision 1 --review-id "astra:dispatch/DRW-0054/T01/astra-r1.md" --capability-ref "operator@2026-11-30:m10a-unattended#DRW-0054-T01" --at <now> --write`

### B. 然后：激活并派 T02，再收口图

两条激活，`--at` 都取**当前时刻**：

```
py -X utf8 dispatch/M9/ledger_task_event.py --type task.activated --drawing-id DRW-0054 --task-id T02 --revision 1 --capability-ref "operator@2026-11-30:m10a-unattended#DRW-0054-T02" --at <now> --write
py -X utf8 dispatch/M9/ledger_task_event.py --type drawing.activated --drawing-id DRW-0054 --revision 1 --reason "T02 开工" --at <now> --write
```

然后写 `dispatch/DRW-0054/T02/prompt.md`，范围取图纸 T02（`worker`/`channel_adapter` + `tests/test_m10_dispatch_wiring.py` 追加 + `tests/test_channel_adapter.py` 迁移；`tests/test_m10_preflight.py` 与 `review_channel.py` 只读），派 **`gpt-6.2-sol`** worker；回执后同样**督导起独立评审** → 受理 → `drawing close DRW-0054`。

**T02 有一条已定裁决，我不得推翻**：spool 迁出 + 清理会把 `custom-cli` 的 `output.json` 一起删掉，所以必须在**清理之前、runner 返回之后**读取——复用既有 1 MiB 上限、最多读「上限 + 1 字节」、不追读不重开、超限只把**该候选**标 `output_file_too_large` 并丢弃其字节，**不改进程执行终态**、不截断、不回退 stdout；同批 `lens-answer.json` 照常交付。

### C. 挂账：关 DRW-0048

`closure drawing-summary` 里没有 DRW-0048，全账也没有它的 `drawing.closed`；六个任务已全受理。

`py -X utf8 -m codist.drawing close drawings/DRW-0048.md --reason "<六任务全受理的说明>" --capability-ref "operator@2026-11-30T21:10+08:00:m10-unattended-succession#DRW-0048-close" --basis accepted_task`

被拒就把判据原样记进 `status.md`，**不绕**。

### D. 一次 PRD 轮（三条待落地需求）

- R-01 重开闭环（`dispatch/M10/parked-requirements.md`，见 §4）；
- 清单生产者（REQ-159 domain）；
- 暂停后恢复（REQ-174 domain）。

代价是**一次覆盖当版全部 REQ/AC 的 review@2**（REQ-187 的门，rev52 就栽在这）。骨架脚本在 `run/m11/make_prd_rev52.py`（随 rev51 回退，可改后重放）。
级联顺序不许漏：`prd confirm --resign` → `register` → ARCH 跟 pin（grant + 基线 + marker）→ plan 跟 pin → `impact_cone record --pair` → 三份占位 → `plan --write`。

### E. 之后：M10B

M10B =「门禁说真话」5 条：REQ-185 / 187 / 188 / 195 / 202，**未出图**。建议把 §4 的重开闭环作为 **M10B 第一张图**（排在 §2-D 的 PRD 轮之后）。M10A 剩余四张图（0050/0051/0052/0053）的 REQ 已在 rev51，任何时候都能做，不抢这个窗口。

## 3 授权边界

**转授给我的**（范围不变，全部随督导职责承继）：

1. **督导职责本身**：派工、按 `report.md` + 证据验收；施工轮内不写生产代码、不写 Git。
2. 2026-11-30 的各条授权：08:09 历史关图（**已用完**）+ 棘轮增长；08:18 单文件增长 ≤ 基线 **+50%** 且逐例由我裁量、ARCH 升版时机由我排；18:05 督导派工链调查、**必要时可升 PRD**（代价由操作员承担）；20:05 「验收缺陷触发重开已关图」这条需求必须落地。
3. `capability_ref` 前缀：新对象用 `operator@2026-11-30T21:10+08:00:m10-unattended-succession#<object>`；M10A 既有对象可沿用 `operator@2026-11-30:m10a-unattended#<object>`。

**四禁区（不转授，碰了就停）**：

1. **没有操作员授权串的 PRD 代签**——有串才算，且**不跨 revision 复用**；
2. 删/翻 **ADR、层、层边、技术选型**；
3. **收窄范围、豁免 P2、改 REQ-39 上限**——其中**「验收缺陷是否另立重开预算」明确属于本禁区，必须问操作员**；
4. **二次 `argue` → `BLOCK_VERDICT_CONFLICT`**。

**我自设的更严边界（沿用，不因为我接班而放松）**：

- +50% 是**上限不是目标**；
- 一次派工只准长**一个**模块；
- 新增独立检查族/输出器一律**新起文件**，即使旧文件还在 +50% 以内；
- 每次批准在 `status.md` 写「文件 / 原行数 / 现行数 / 理由 / 为何不拆」；
- 改判据不得为了让测试变绿而动测试（改口径 vs 改夹具，改口径）。

## 4 重开重修

**现状（交接书 §6 的实测结论，我照抄不加工）**：`codist.drawing reopen` 已存在，四参数必填（`--reason/--approved-by/--capability-ref/--scope`）；只允许重开**最近一次收口**的 revision；**≥3 次拒绝**（REQ-39 预算）；同参数幂等；**只写 `drawing.reopened`，不给任务**。

**所以「链路能通」已成立，缺的是「操作员提一句验收问题就能修」**。今天真要修一张已关图，实际动作是：`reopen`（四个参数，`--scope` 还得操作员自己知道写什么）→ `amend --reason repair --of <rev>` → 把候选稿搬进 `drawings/<ID>.md` → 补两条激活 → 派工 → 评审 → 受理 → 再收口。八步，操作员记不住。

**我建议的时机**：DRW-0054 收口之后、M10B 第一张图之前，用 §2-D 那次 PRD 轮把它当 **R-01** 落进 PRD，然后**以它作为 M10B 的第一张图**。理由：必须改 PRD（新 REQ + 4 条 AC cases），与另两条待落地需求共用一次全量 review@2 最省；实现面很小（reopen 子命令 + 缺陷证据形状 + 输出下一步），一轮能收口；M10A 剩余四图的 REQ 已在 rev51，不抢窗口。

**我建议的方案（写给 worker 的约束，不许它自创）**：

- 命令形状 `codist.drawing reopen --defect <defect.json> --approved-by … --capability-ref …`；`--scope` 可由缺陷证据推出（缺省 = 缺陷所指 AC 的任务），仍保留显式 `--scope` 覆盖；
- `defect.json`：`{drawing_id, revision, ac_ref, case, command, exit_code, observed, expected, at}`；校验 `exit_code != 0`、`ac_ref` 在该图 `traces` 里、`case` 是该 AC 的 case 名之一；**不接受自由文本**；
- 缺证据、或证据与已受理结论冲突 → 拒绝（新错误码要同时登记 `codes.py` 与 `docs/DRAWING-CODES.md`）；
- 成功时**打印下一步**：具体的 amend 命令、要补的两条激活、需要谁批；`--plan` 只打印不落事件；
- 修复任务仍由督导 `amend` 落，保住「图纸只有校验器/督导能改」；
- 预算**默认沿用 REQ-39 的 3 次**。**要不要为「验收缺陷」另立预算 = 禁区③，必须操作员显式决定，我不代决。**
- 验收用例按 `parked-requirements.md` 的 c1–c4 命名（`tests.test_m10_reopen_loop.ReopenLoop.test_*`），随实现提交，蓝图阶段只过 `drawing check --stage list`。

## 5 易踩坑（按我实际会遇到的顺序）

1. **`codist.next` 会把「completed 待受理」误报成「激活候选」**（现在就是）。动手前先查账本末几条事件；照 `next` 重复写 `task.activated` = 污染账本，阻塞一点没少。
2. **评审只能督导起**：worker 沙箱里跑 `scripts/review.py` 会 `os error 5`（codex 套 codex），实测多次。astra 一轮 **10–40 分钟**，只能 `run_in_background`，起完立刻结束回合。
3. **`task.completed` 的 payload 没有 `review_id`**；`task.accepted` 才带 `--review-id`。顺序不能反——前任曾在没有 completed 的情况下先写 accepted，只能补两条。
4. **T02 的激活是两条事件**：`task.activated` + `drawing.activated`。漏图级那条，督导第一个 tick 就 `E_SUPERVISOR_WAKE_INVALID: active drawing does not match the verified next route`。`--at` 一律当前时刻，写未来时间会「账本里明明有、督导读不到」。
5. **写文件带 BOM 直接红**：PowerShell `Set-Content -Encoding utf8` 会加 BOM，图纸干跑收据被 `E_DRY_RUN_OPEN` 拒（前任已踩过一次）。一律用 write 工具或 `Path.write_text(..., encoding="utf-8", newline="\n")`。干跑记录还要求**首行** `drawing_hash: <64hex>`、`at` 不许未来。
6. **`drawing amend` 只注册、不搬文件**：候选稿要自己写进 `drawings/<ID>.md`，否则 `next` 报「图纸正文 revision 与注册事件不一致」（`drawing_drift`）。
7. **占位每次哈希变化都要重生成**：用 `review_placeholder.make_placeholder`，别手写，否则 `E_PLACEHOLDER_SHAPE`；`amend` 也要按新 `drawing_hash` 生成 `reviews/<ID>.rev<N>.placeholder.json`，否则 `E_PLACEHOLDER_MISSING` 卡在 dry 检查。
8. **`E_AMEND_DROPS_ACCEPTED`**：amend 不能改已派发任务的 `id`/`traces`/`expected`/`done_when.evidence`。T01 已受理后若发现测试文件不在写集，只能加 `steps` 或另开图，不能改那四项。
9. **wiring 的 `negative.error_code` 必须在接线负例闭集里**：`BLOCK_WORKER_DENYLIST` 只在 `WORKER_CODES`，用不了。要么新登记一个码（`codes.py` + `docs/DRAWING-CODES.md` 两处，`E_CONFIG` 就是先例），要么把证据挪到任务步骤断言（DRW-0054 的 T02/C-06 就是这么做的）。别当评审意见糊过去。
10. **`authority_of` 必须非空、唯一，且被某条 wiring 的 `to` 消费**，否则 `drawing check` 红。
11. **棘轮第一道门是 ARCH 升版四步**：基线快照 + 正文 marker + `grant.recorded`（`reason` 逐字等于 canonical `_reason(marker, parent_sha, changes)`）+ `arch register`；缺 grant 直接拒，**即使基线字节没变**也要 grant（rev54 现场踩过）。
12. **`ratchet.allocated` 一个锚点周期只能分配一次**（backlog I）：追加要求 `from == 当时实测`，回放守卫要求 `from ≤ anchor`，合起来就是「第二次必拒」。绕法是升 ARCH 把基线冻结到实测（rev55/rev56 就这么做的），不是重复分配。这件事 M11 前要定夺。
13. **PRD 升版是七步级联**：`confirm --resign` → `register` → ARCH 跟 pin → plan 跟 pin → `impact_cone record --pair` → 三份占位 → `plan --write`。漏一环就红；影响面还会因 `E_IMPACT_AFFECTED_NARROW` 追着要你点名受影响里程碑。
14. **REQ-187 的门**：首个钉新 PRD 版本的图，注册前必须有覆盖**当版全部** REQ/AC 的 review@2，占位与增量报告都不算。rev52 就是被这道门挡回去并完整退回 rev51 的——没有全量评审别再试。
15. **PRD 文本门**：`statement` ≤300 字；带点号的标识符会 `E_REQ_REF_UNKNOWN`；新锚点要 `claims init --write` 再逐条 verdict；`coverage.json` 要补。这几条一起忘，会连着红。
16. **`drawing audit DRW-0054` 现在 5 条 `E_CREATED_COVERAGE` 是预期的**（T02 三个测试方法还没写），T02 落地后自动消失；**不许**为消它去删图纸里的引用。
17. **跑测试只跑目标套件**：整仓 `unittest discover` 会挂；`tests/test_supervisor_wake.py` + `preview` 现 2 failures + 1 error 是 K2 的夹具缺评审通道（reason 是 `review-model: … at least 1 available channel required`），不是本图缺陷——但也**不许**照抄 worker 说的「无关」，要自己复现并读 reason。
18. **环境杂物**：`run/` 下有两个 `CodexSandboxOff` 属主的临时目录读不了也删不掉（`worker.py` 忽略 `run/` 的 OSError，不阻塞派工，要清得提权 `takeown`/`icacls`，不值得）；PowerShell 写文件会带 BOM、吃引号；生成脚本里的字符串用「」代替 ASCII 双引号，否则破坏 Python 引号配对。
19. **`queue add` 会被 lease 门拒（`E_SCOPE_DRIFT`）且不需要**：判「能不能派工」只看 `codist.next` 与 `queue list`。
20. **复核 worker 自述**：前任复现过 T01 报的 3 条失败用例并读出 reason 是夹具缺评审通道。worker 的「无关」结论只能当线索，不能当结论；评审要证机制（删掉某行 → 测试必须变红），不许只说「看着对」。

## 6 不确定或需要确认的点

1. **§1 的数字我没独立复核**。本轮只读了 §9 清单里的文件，没跑 `codist.next` / `closure drawing-summary` / `drawing audit DRW-0054` / `ledger verify --full`。开工第一条命令应是这几条，**若与 §1 的 1499 / rev51 / rev56 / rev35 / rev1 不符，以命令输出为准**，并先查清差在哪再动手。
2. **全量 PRD 评审（REQ-187 门）的可执行形状我还没见过**：题面怎么写、10–40 分钟的 astra 能否覆盖 205 REQ / 231 AC、产物放哪、`review@2` 的 `review_id` 怎么钉，本班未读到实例（`run/m11/make_prd_rev52.py` 与那道门的判定细节都没读）。到 §2-D 之前我要先补这一课，否则会像 rev52 那样白跑。
3. **DRW-0048 的关图命令是否会过**：六任务全受理，但它是「全受理、图没关」的历史状态，`drawing close --basis accepted_task` 是否要求收口任务/入口任务处于特定状态，我没验证。若被拒，按交接书 §3-D 原样把判据记进 `status.md`，不绕。
4. **T02 是否要顺带把 `tests/test_m10_dispatch_wiring.py` 的行数上限（≤225）当约束**：图纸是这么写的，但 T01 已用到 109 行，追加空间是否够、不够时该走 amend 升版还是新文件，我倾向**不够就 amend 加额度前先看是否该新起文件**（R16），到 T02 出图时再定，不在本班代决。
5. **禁区③那条必须问操作员**：验收缺陷触发的重开是否另立预算（还是沿用 REQ-39 的 3 次）。我在 §4 写的是「默认沿用 3 次 + 必须问」，**在操作员明示前我不会按「另立预算」施工**。
6. **常驻督导的定位**：交接书说它没在跑、当前派工是手工 `codex exec` + 手工生命周期事件，属已披露现状。我理解为「本轮不重启督导、继续手工派工」，但没看到明确指令说这一班不许起督导——我按最保守执行：**未得到「按进度推进」指示前不起任何后台任务**；推进后若要起，只走 `scripts/supervisor_watch.py` 受管后台任务那一条路。
