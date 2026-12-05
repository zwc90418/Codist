# A①-10 回执：DRW-0013 rev2（M3）

## 0. 结论与身份

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0013.md` — **rev2**，`codist/drawing@7` |
| `drawing_hash` | `a695503e20de18b40da07b14cfd9d5b49c357e5f7065572b42ad9be71ba2f4c9`（前 8 位 `a695503e`） |
| md sha256 / 字节 | `4e29c3dc0fec54caa8dcf43679d3a0429b4bcac757e35c88ee6eb2e4db76d03e` / `93209` |
| PRD pin | `PRD-0001` rev**33** `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH pin | `ARCH-0001` rev**19** `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| 解冻授权 | `operator.override` 账本 seq271，`scope={drawing_id:"DRW-0013", revision:2}`（督导写，本 worker 未碰） |
| 评审记录 | `reviews/DRW-0013.rev2.review.json`（`codist/review@2`、`type=drawing`、`mode=delta`、`stage=已出图未开工`、`conclusion=pass`、`findings=[]`） |
| 结论 | `check --stage list` **0 finding**；`review check --type drawing --root .` 过；`--stage full` 在 `%TEMP%` 副本 `pass`；目标模块 186 tests OK |

## 1. 4 条 findings 逐条处置

| # | 级别 | 处置（真修，不是改措辞） | 落点 |
|---|---|---|---|
| F1 | P1 | **选“在 declarations 里正当移交”方向**：T04 的 `authority_of` 增 `prd_revision#review_gate`，即声明它在该模块里要交付的符号，按 `ownership.judge_file` 的 `task_modules` 取得写权。没有把 D-08 挪到别的模块：`review_gate` 必须留在 service 且由既有 `check_milestone` 调用；挪到 `checklist` 会把读盘编排带进 domain，挪到 `evaluate` 要改调用与职责，都超出本轮写权。新增 W-20（`entrypoint:EP-01` → `prd_revision#review_gate`）消费该声明，EP-01 按有序链写 `resolution_by:["T04"]`；`handover[prd_revision→T02]` 仍表达收口后的承接，与正文 §1 的“同图按各自声明符号分界”一致 | `tasks[3].declarations.authority_of`、`architecture.wiring[19]`、`EP-01.resolution_by` |
| F2 | P1 | 把“能力无生产者”与“可报告差距”分开：**可报告**（没有记录时的原子性候选与近重复、合法记录里的 `new_req`/`merge` 待兑现）进 `review.pending[]` 且退 0；**提供的**记录缺结论、差异处置不合法按输入坏退 2（W-08/W-09/W-15 的 CLI 负例就是这两种退出码）；“能力无生产者”是记录与产物集不一致，走输入坏退 2，由 W-13/W-14 的 wrapper/纯函数测试断言 `E_DELIVERABLE_NO_REQ`，注册口用同一 findings 拒绝。T03/C-01 的 `PendingReviewTest` 证明“重复 REQ 进 pending 而 machine 全绿”仍退 0 | 图纸 §2.1（L79–L87）、§4 REQ-68、W-13/W-14、T03/C-01、干跑 G-2 |
| F3 | P1 | T07 D-04 改指 `dispatch/A1-DRW-0013/prd-review.md`：绑定被评审的 `PRD-0001` rev17/hash `fbf19548…c1c447`，并写明本轮 pin 是 rev33/hash `133accf1…c29a5`；转录独立评审者（`read_prd=false` / `read_first_extraction=false`）对原子性 86 条、架构 90 条、能力 3 条、独立抽取 2 条差异的逐条结论；核对本图 8 REQ/8 AC 在 rev17 与 rev33 上逐字相同（rev18+ 新增 REQ 不在本图 scope，不声称已评审）。X-07 同步点名该路径 | `T07/D-04`、`T07/X-07`、`dispatch/A1-DRW-0013/prd-review.md`、`run/prd-scope-equality.out` |
| F4 | P2 | W-06 改绑 `tests.test_evaluate.DeterminismTest.test_report_is_sorted_json_without_timestamps_or_absolute_paths`（断言 `machine.total/passed/pass_rate`），W-07 改绑 `...test_same_input_twice_is_byte_identical`（断言 `report_json` 字节）；两条负例都真的经过 `run_chain → machine_pass_rate / report_json`。抽掉目标调用后变红的直证：置空 `machine_pass_rate` → `TypeError`；删 `report_json` → 测试模块 `ImportError` | `architecture.wiring[5..6]`、`run/negatives/W-06.removal-red.out` |

没有删任何断言 / case / 交付物 / wiring 边；步骤仍 29 条（未新增/删除），交付物 34→35（新增既有测试
`tests/test_prd_revision.py` 的覆盖项），wiring 19→20（新增 W-20 消费 T04 的符号声明）。

## 2. `@7` 各批 finding 的清零过程与计数

| 批 | 状态 | finding 数 | 主要码 |
|---|---|---|---|
| 0 | 督导探针（`schema`→`@7`、`revision`→2） | **149** | `E_STEP_INTENT` 87（29 步×3）、`E_DELIVERABLE_INDEX` 34、`E_WIRING_NO_NEGATIVE_CODE` 19、`W_WIRING_NEGATIVE_REUSED` 5、`E_CREATED_COVERAGE` 1、`E_PRD_HASH_MISMATCH`/`E_ARCH_STALE`/`E_PLACEHOLDER_MISSING` 各 1（原文 `dispatch/A1-DRW-0013/probe-rev2.json`） |
| A | 改 schema/pin/layers/交付物索引/29 步三件套/19 条 negative.error_code 后首跑 | **3** | `E_DRY_RUN_OPEN`、`E_ORPHAN_AUTHORITY`、`E_PLACEHOLDER_MISSING`（`run/probe-1.json`） |
| B | 加 W-20 但 `from` 是 `prd_revision#check_milestone` | **5** | 多 `E_WIRING_UNREACHABLE`×2（`run/probe-2.json`） |
| C | 改 W-20 `from` 为 `entrypoint:EP-01` | **3** | 多 `E_ENTRY_CROSS_AUTHORITY`（`run/probe-3.json`） |
| D | EP-01 补 `resolution_by:["T04"]` | **2** | `E_DRY_RUN_OPEN` + `E_PLACEHOLDER_MISSING`（`run/probe-4.json`） |
| E | 写 `## rev2 干跑`（29 步 + 20 负例 + G-1…G-8） | **1** | 只剩 `E_PLACEHOLDER_MISSING`（`run/probe-6.json`…`probe-10.json`） |
| F | 落 `reviews/DRW-0013.rev2.review.json` | **0** | `run/01-check-list.out` = `pass`、`run/probe-final.json` = `[]` |

## 3. `E_CREATED_COVERAGE` 的判定

- 指向 `tasks[1]/steps[2]/run/cmd` 的 `tests/test_prd_revision.py`。
- `Test-Path tests/test_prd_revision.py` = **True**，`46176` 字节（既有文件）。
- 处置：**不改 `created`**；在 T02 新增交付物 `tests/test_prd_revision.py`，登记
  `infrastructure{owner:"T02", reason:"既有测试：C-03 复用 tests/test_prd_revision.py，不随本图创建"}`。
  命令仍是 `{python} -m unittest tests.test_prd_revision`，不需要换等价命令。

## 4. 重钉 pin 与哈希

- `prd.rev` / `prd.hash` → `33` / `133accf1…c29a5`；7 个任务的 `traces.prd` 同步。
- `architecture.arch` → `{arch_id:"ARCH-0001", revision:19, hash:"9377c816…cef2d"}`。
- `layers` 六层按 ARCH rev19 机器块对齐：domain→[]、service→[domain]、io→[domain]、
  cli→[service,domain,io]、adapter→[io,domain]、agent→[cli,service]；5 个模块层归属不变。
- `drawing_hash = a695503e20de18b40da07b14cfd9d5b49c357e5f7065572b42ad9be71ba2f4c9`；
  md sha256 / 字节 = `4e29c3dc…d03e` / `93209`；`confirmation` 的 hash 与本值一致。

## 5. 干跑

- 位置：`dispatch/DRW-0013/dry-run.md` 的 `## rev2 干跑`。
- 步数：**29/29** 全跑，`exit` 与 `run.expect_exit` 逐条相等（`run/dryrun/summary.json` + `run/dryrun/NN-*.out`）。
- 接线：**20/20** 条 wiring 的 `negative` 实跑，`exit` 与 `negative.expect_exit` 逐条相等
  （`run/negatives/summary.json` + `run/negatives/W-*.out`）。unittest 型负例的码由测试内部断言直证；
  W-20 用 `tools/probe_w20.py` 的 entry/disconnected 对照（`W-20.entry.out` / `W-20.disconnected.out`）。
- 缺口：**8 条（G-1…G-8）**，逐条处置，处置行无「未决/待办/TODO/open」：G-1 既有测试覆盖、
  G-2 能力缺口/坏输入口径、G-3 W-06/W-07 换测试负例、G-4 W-05 换真实拒绝码、G-5 三条同命令说明、
  G-6 F1 的 declarations 移交与 W-20、G-7 F3 的收据改指、G-8 六层对齐 ARCH rev19。
- 旧命令失效：无。29 步命令全部沿用；5 条既有 wiring 负例重绑（W-05/W-06/W-07/W-13/W-14），
  并新增 W-20（entry/disconnected probe）；这些改动已记在 G-2/G-3/G-4/G-6。

## 6. 自评审轮数与最终计数

| 轮 | 提示 | 结论 | P0 | P1 | P2 | P3/notes |
|---|---|---|---|---|---|---|
| r1 | `review-task-r1.md` | `fail` | 0 | 0 | 2 | 2 |
| r2 | `review-task-r2.md`（只复核 r1 的 2 P2 + 2 notes） | `pass` | 0 | 0 | 0 | 0 |

r1 的两条 P2 与两条 notes 已逐条修：F2 报告口径、W-20 入口接线（新增 `tools/probe_w20.py` 的
entry/disconnected 对照）、`run/git-status.out`、W-13 的 `T03/C-01` 与 T04/D-02 的 `ARCH rev19`。
调用（提示从 stdin 传，评审者只读、不跑套件）：

```
Get-Content dispatch/A1-DRW-0013/review-task-r1.md -Raw -Encoding UTF8 |
  codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high \
  -s read-only -C F:\codist -o dispatch/A1-DRW-0013/codex-r1.md -
Get-Content dispatch/A1-DRW-0013/review-task-r2.md -Raw -Encoding UTF8 |
  codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high \
  -s read-only -C F:\codist -o dispatch/A1-DRW-0013/codex-r2.md -
```

两次 `exit=0`。最终 `findings: []`、`conclusion: pass`。

## 7. 没登记的拒绝码（不伪造）

| 真码 | 出处 | 为什么没写进 `error_code` | 本轮落地 |
|---|---|---|---|
| `E_NOT_IN_BASELINE` | W-01/W-02 的 CLI 输出（能力棘轮 message 里的能力 id 前缀） | 不在 `code_registry.KNOWN_REJECT_CODES` | `negative.error_code` 用同一次拒绝已登记的 `E_DELIVERABLE_NO_REQ`；真码写在 `negative_case` 与本表 |

其余在负例输出里出现的码（`E_AC_UNREACHABLE` / `E_CONFIRMATION_MISSING` / `E_DECISION_INCOMPLETE` /
`E_DECISION_MISSING` / `E_DELIVERABLE_NO_REQ` / `E_DRY_RUN_MISSING` / `E_FIELD_MISSING` /
`E_FIELD_OUT_OF_RANGE` / `E_MODULE_UNREACHABLE` / `E_ORPHAN_AUTHORITY` / `E_PRD_HASH_MISMATCH` /
`E_TYPE_MISMATCH`）全部在 `KNOWN_REJECT_CODES` 里。

## 8. 硬规矩自查

- **没注册**：没在真账本上跑 `drawing check --stage full`，没写 `drawing.validated`/`REGISTRY`，
  没写 `drawings/DRW-0013.rev2.json`；注册由督导执行。
- **没 Git 写**：本轮只有 `git show` / `git status` / `git diff --no-index` 只读调用；没有
  `add`/`commit`/`checkout`/`stash`。
- **没碰账本**：`ledger/current.jsonl` 的 ` M` 是本轮开始前督导写的 `operator.override` seq271
  （`run/git-status.out` 记录：`at=2026-11-17T21:15:01.277Z` = 05:15:01+08:00，早于本轮第一次写盘
  05:22:52+08:00；`scope={drawing_id:"DRW-0013", revision:2}`）。没有写 `gates.log`（不存在，未创建）。
- **只写了四类路径**：`drawings/DRW-0013.md`、`dispatch/DRW-0013/dry-run.md`、
  `dispatch/A1-DRW-0013/**`、`reviews/DRW-0013.rev2.review.json`。`src/`、`tests/`、`prd/`、`arch/`、
  其它已跟踪图纸、债务 JSON、`docs/PROGRESS.md` 的 `git status` 计数为 **0**
  （`run/git-status.out` 的 `[other]` 中未跟踪文件属于其它任务/督导，不归因于本 worker；
  本轮开始时未单独保存 `git status` 快照，故只能给完成时对照 + seq271 的 `at`/scope 作为时间证据）。
- **落盘冻结**：评审记录写于 `2026-11-18T06:08:27+08:00`；`drawings/DRW-0013.md`
  （`93209` 字节）与 `dispatch/DRW-0013/dry-run.md` 此后未再改一个字节；记录的
  `artifact.sha256`/`bytes_len` 与磁盘重算一致。
- **`--stage full` 只在副本**：`%TEMP%\d13-full`（整仓子集）里 `pass`，`run/04-full-copy.out`。
- **目标模块测试**：186 条 `OK`（`run/05-target-tests.out`，退出 0）；全量套件由督导在注册后跑。
