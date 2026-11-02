# 交接书：M2 第一张图已注册，下一棒做图生命周期（DRW-0004）

> 写给下一棒（新会话的督导）。写于 2026-11-02 12:00（Asia/Shanghai）。
> 你接手时的仓库状态：`HEAD = 5623b56`（本文件与它同批提交）、账本 **74** 条事件、`python -m unittest discover -s tests -t .` **862 全绿**。
> 先读这份，再读 `AGENTS.md`；然后按 §6 的顺序开工，不要凭记忆。

## 1. 一句话现状

M1 已经收口；M2 的**第一张图**（收口器）已从草稿走到注册（rev1→rev3 三版），PRD 也升到 rev14 并修掉了两个根因：
「写权移交是源码常量」和「收口后不能补修」。**图能收口了，但「图」本身的生命周期（收口任务、冻结、重开）还没实现**——那是下一棒要做的。

## 2. 账本与制品的精确坐标

| 制品 | 状态 | seq | 关键值 |
|---|---|---|---|
| PRD-0001 | rev14 | 68 | 75 REQ / 94 AC；`prd_hash = bbcd6d10…`、`digest = 4fe480bc…`；30 条 `E_AC_UNREACHABLE` warning（AC-92/93/94 指向还没写的测试） |
| 里程碑 plan | rev4 | 69 | 6 个里程碑 / 75 条需求；**M2 = 21 条**（REQ-34/35/36/38/39/56/58/59/62–71/73/74/75） |
| DRW-0002 | rev17 | 70 | `handover[]` 13 条（6 条自持 + 7 条交出）；T11「把移交改成注册产物里的数据」 |
| DRW-0002 | rev18 | 71 | T12 缩成「夹具 `milestone` 改指 M6」，已执行（`dispatch/DRW-0002/T12/receipt.md`） |
| DRW-0003 | rev1 / rev2 / rev3 | 72 / 73 / 74 | **当前合同 = rev3**（`drawing_hash = 912b3531…`）：7 任务 / 8 模块 / 13 接线；scope 只有 `REQ-56` + `AC-72` |
| 评审记录 | 见 `reviews/` | — | `PRD-0001.rev14.md`、`MILESTONES.rev4.md`、`DRW-0003.rev1/2/3.md` |

**移交已生效**（读注册产物，不读源码常量）：`ledger_core → DRW-0003/T01`、`drawing → T04`、`checklist → T05`、
`drawing_codes → T03`、`ownership → T04`、`declarations → T06`、`prd_revision → T06`。
两分钟自检：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"
py -3.12 -m codist.ledger verify --full          # 应 exit 0
py -3.12 -m codist.plan --check                  # 应 exit 0
py -3.12 -m codist.drawing check drawings\DRW-0003.md --require-checks   # 应 pass（重复校验不追加事件）
py -3.12 -m unittest discover -s tests -t .      # 应 862 OK
```

## 3. 前序发生了什么（按因果，不按时间）

1. **M1 收口的三个根因**（rev14 把它们写成需求）：写权移交写在 `src/codist/ownership.py` 的 `HANDOVER` 常量里，
   改表要 `ownership` 的写权、而写权又只能由表给出 → 单点移交自锁；收口即冻结，坏了不能补修；AC-72 要证据的
   stderr 首行码，而入口把码打到 stdout。
2. **rev14 的答案**：REQ-73（移交变成图纸注册产物里的数据、图的最后一步是收口任务）、REQ-74（已收口的图可授权重开）、
   REQ-75（证据可声明 `expect_code`）。
3. **rev17/T11 把第一半做了**：`ownership.py` 不再有移交常量，`handover[]` 从已注册图纸派生；生效条件是「承接图已在注册表」；
   同一模块多条按后写覆盖先写（用来表达「先自持、后交出」）。这带来一个**已知偏差 G-7**：REQ-73 要的是「声明图收口后才生效」，
   而现在生效得更早——收口模型落地后必须收紧。
4. **DRW-0003 四轮评审**（9 → 8 → 5 → 2 条 P0）。收敛后当前合同的口径：`closure check` 只说判据
   （全绿 0 / 有缺口 2 / 用法错 3），`closure confirm` 才写事件且幂等；判据与证据复跑在**账本锁外**；
   收口事件 payload 闭集 `{milestone_id, evidence_digest}`；**不新增错误码**（冻结用既有 `E_MILESTONE_NOT_READY`）。
5. **范围被砍过一次**（C2-8）：DRW-0003 本来想连「图级收口」一起收，被评审否掉——图级收口要任务终态，而任务状态机是 M3。
   于是 DRW-0003 只收里程碑这一级，**REQ-73 的图级部分、REQ-74、REQ-75 都还在等图**（G-9）。

## 4. 代码现状（改之前先看这几处）

| 位置 | 现状 |
|---|---|
| `src/codist/ownership.py` | `handover_map / handover_issues / registered_ids / handover_entries`；`_latest_blocks` 按注册表哈希钉版；`HANDOVER` 只剩只读「自持视图」（承接图=声明图），**不要把它改回常量** |
| `src/codist/drawing_schema.py` | 顶层白名单含 `handover`（数组）；语义校验在 `ownership.handover_issues`，schema 里不重复规则 |
| `tests/test_owner_handover.py` | 期望值从注册产物派生（不再写死 0002）；0003 注册后 `drawing` 归 0003/T04 |
| `tests/test_milestones_propose_prd.py` | 版本号从当版 PRD 读，**不要再写死 rev13/72 条**（PRD 每版都会涨） |
| `tests/fixtures/relations/milestone-not-ready.md` | `milestone = M6`（前置 M5，M1–M4 期间永远未收口）；M1 的 C-05 就靠它 |
| `drawings/DRW-0003.md` | rev3 已注册；**改它要升 rev4**（revision 必须 +1，且签名 `confirmation.drawing_hash` 要重算） |

## 5. 开放缺口（先读，别重复发现）

`docs/M2-INPUT-GAPS.md` 的 G-1…G-11。与本棒最相关的是：

| 缺口 | 影响 | 建议归属 |
|---|---|---|
| **G-4** 账本没有一条 `task.*` 事件 | 任务状态机（REQ-40）不存在；图级收口、`task_accepted` 跨图前置都靠它 | 先做 M3 的一小块（见 §6.1） |
| **G-7** 移交生效条件偏早 | 「收口即移交」还是纸上条文 | DRW-0004 |
| **G-9** REQ-73 图级 / REQ-74 / REQ-75 没有图认领 | M2 收口的 L0 会判 AC-92/93/94 未覆盖 | DRW-0004/0005 |
| **G-6** 两个测试文件没有 OWNERS 属主 | 改它们时只能登记为缺口 | 给图纸补 `owners` 条目，或 M4 做「收据必须可派生属主」 |
| **G-8** `docs/DRAWING-CODES.md` 属主是已收口任务 | 想加错误码要同时改码表+文档+收据，而文档改不动 | 需要新码时先解决文档属主 |
| **G-10** 夹具「完全自足 root」顺延 | M5 收口那一刻 `milestone-not-ready.md` 会反转 | DRW-0005 |
| **G-11** 属主派生的「已注册」索引是 REGISTRY，账本是权威 | 索引与账本漂移会连带属主漂移 | 改成从账本 fold |

## 6. 下一棒要做的事（按顺序）

### 6.1 先补 M3 的最小一块：任务终态事件

图级收口（REQ-73）与重开（REQ-74）都要判「任务是否已受理」。账本现在只有 `drawing.validated` / `prd.registered` /
`milestones.confirmed` 三类事件（G-4）。**不要**一上来做完整状态机：先要一个能判的最小集——
`task.started / task.completed / task.accepted`（能力只给 worker / reviewer / validator），加上一条 fold
（`task_state(task_id)`）。判据：一条任务从 pending 走到 accepted 能只用事件重放复现。

### 6.2 然后出 M2 第二张图（DRW-0004 rev1 草稿）

建议范围（与 M2 的 21 条对齐，可按评审再砍）：

- **图级收口**：一张图的最后任务是收口任务；收口后该图冻结、不再派工；移交记录只在收口后生效（收 G-7）。
- **重开（REQ-74）**：重开事件（reason、批准人、capability_ref、范围）；重开只能加 repair/fix；不得改已受理任务的
  traces 与断言；重开次数计入预算（REQ-39）；已交出的模块不能靠重开抢回。
- **`expect_code`（REQ-75）**：证据与 AC verify 可声明 `expect_code`；没声明只判退出码并在收口证据里记明；
  凡是内置码拒绝的入口把 `{code}: {detail}` 写到 stderr 首行（这会动 `drawing/prd/milestones/plan` 四个入口，注意 G-8）。
- 跨图依赖与 `task_accepted(DRW-xxxx/Tyy)` 谓词（REQ-36 / AC-53）。

**DRW-0005** 再收：严格门（REQ-64/65）、amend（REQ-38）、预算（REQ-39）、升版影响面（REQ-66）、锚点哈希（REQ-70）、
产物闭包（REQ-71）、M2 的收口（`closure confirm --milestone M2`，含 `deferred[]`/`ac_deferred[]`）。

### 6.3 每张图的注册流程（现行，别偷工）

1. 写草稿（正文 + 机器块），`drawing check <file> --stage list` 自检；
2. 写 `dispatch/<图纸>/dry-run.md`：编号缺口 + `处置` 表（编号全文唯一，含本轮 revision 或 hash 前 8 位）；
3. **两路评审**（codex + Claude/DSH 子代理），把每条 P0 逐条处置写进 `dispatch/<图纸>/review-round<n>.md`；
4. 签名：`confirmation{by:"supervisor", at, capability_ref:"operator@<日期>:<会话授权出处>#<hash>", drawing_hash}`；
5. `drawing check <file> --require-checks` ——**这一步就是注册**（追加 `drawing.validated` + 产物 + REGISTRY）；
6. 写 `reviews/<制品>-rev<n>.md`（机器校验结果 + 逐条意见 + 授权原文）；
7. `py -3.12 -m codist.plan --write` 重生成 `docs/PROGRESS.md`（不做会有 4 条 plan 测试红），然后跑全量测试再提交。

### 6.4 授权边界（operator 定过，不要扩权）

- **PRD 每版都要 operator 当版确认**；里程碑与图纸可一次性委派督导签收（你有签收权，但没有改 PRD 的权力）。
- 施工轮运行期间不写 Git；提交只在验证之后、只暂存本任务精确文件。
- 不要重启/停止 DSH；新会话是纯 API 操作（`python -m codist.dsh_bridge new --title T --prompt-file P --workspace 9db2834c-84db-43b5-a9a5-4b52b4b3c4cf --base http://127.0.0.1:50061`）。
  密钥只在内存，**不进文件、日志、prompt、账本**。

## 7. 操作层的坑（都是踩过的）

1. **PowerShell 没有 heredoc**：`py - <<'PY'` 会解析失败。把脚本写到 `F:\codist-review\*.py` 再跑。
2. **BOM**：用工具写文件时别带 UTF-8 BOM——`tests/test_layers.py` 会 `ast.parse` 失败（`invalid non-printable character U+FEFF`）。
3. **每次注册后都要 `plan --write`**：否则 `test_cli_exit` / `test_contract_e2e` / `test_install_clean_env` 里 4 条
   「PROGRESS 与派生一致」会红。
4. **`drawing check` 的 full 就是注册**：同一版重复跑是幂等复验（不追加事件），换内容必须升 revision。
5. **PRD 一升版，钉在旧版的断言全会红**：先查哪些测试写死了版本号（`grep "rev1[0-9]"`），能改成从 registry 读的就改。
6. **`E_REVISION_NOT_MONOTONIC`**：图纸首次注册必须从 rev1 开始，不能直接注册 rev2。

## 8. 验收口径（M2 还差什么才算完）

- 每张图都能「收口」：图的最后一步是收口任务，收口后冻结，写权按 `handover[]` 交给下一张图（G-7 收紧后）。
- M2 的 21 条 REQ、91+3 条 AC 全部被已注册图认领（现在 AC-92/93/94 还没有）。
- `closure confirm --milestone M2` 能跑通，产出 `docs/closure/M2.json`（含 `deferred[]` 与 `ac_deferred[]`）。
- 用一件真实需求跑一遍「讨论 → PRD → 里程碑 → 图纸 → 派工 → 施工 → 评审 → 收口」，把机器判据与人工判定
  的差值记下来（这是 M2 最初的目的，还没做）。

## 9. 你接手后第一件要回给 operator 的东西

一张**对照表**：§5 的 11 条缺口里，你打算在这一棒做哪几条、明确不做哪几条（及理由）、顺延到哪张图。
表没写清就不算开工（`AGENTS.md`「阶段与设计」那条规矩）。
