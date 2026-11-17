# A①-9 回执：DRW-0012 rev2（M3）

## 0. 结论与身份

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0012.md` — **rev2**，`codist/drawing@7` |
| `drawing_hash` | `a33906cb8554030930432533839159dbc152bd96fced01dbdf06cb01907b00e4`（前 8 位 `a33906cb`） |
| md sha256 / 字节 | `4da3d3350d91e4285eb3275215f3e9440d580f5d3effa273342025ddef71dc5c` / `75964` |
| PRD pin | `PRD-0001` rev**33** `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH pin | `ARCH-0001` rev**19** `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| 解冻授权 | `operator.override` 账本 seq269，`scope={drawing_id:"DRW-0012", revision:2}`（督导写，本 worker 未碰） |
| 评审记录 | `reviews/DRW-0012.rev2.review.json`（`codist/review@2`、`type=drawing`、`mode=delta`、`stage=已出图未开工`、`conclusion=pass-with-notes`、`findings=[]`） |
| 结论 | `check --stage list` **0 finding**；`review check --type drawing --root .` 过；`--stage full` 在 `%TEMP%` 副本 `pass` |

## 1. 6 条 findings 逐条处置

| # | 级别 | 处置（真修，不是改措辞） | 落点 |
|---|---|---|---|
| F-01 | P1 | 23 条 wiring 的 `negative` **逐条**补 `error_code`（值全部来自实跑/直证）；W-11～W-15 的 `expect_exit` 由 3 改成**实测 2**；`negative_case` 逐条写清「断开这条边 → 哪个拒绝码」。注：图纸正文里「21 条负例全部补 `negative.error_code`」中的 21 指 rev1 既有的 21 条；rev2 现有 23 条（新增 W-22/W-23 同样带码），逐条实跑结果见 `run/negatives/*.out` | `architecture.wiring[*].negative`；`run/negatives/*.out`、`negatives/*.code.txt` |
| F-02 | P1 | 删掉「拒绝 n−1/n/n+1」的错误断言：改为**只接受上一版 1，`0 / 2 / 9` 三个非上一版值都被 `E_REVISION_NOT_MONOTONIC` 拒且不写 rev2 产物**；C-03 改跑 `AmendRepairTest.test_wrong_of_is_refused`（真证明该断言）**+** `CommitAtomicityTest`（原子性） | T04/X-03、T04/C-03、T04/D-04 `shape` |
| F-03 | P2 | T05/C-03 从通用封套测试 `tests.test_ledger_schema` 改指 **`tests.test_skip_resume.SkipLedgerShapeTest`**（`task.resumed` 进闭集、`capability_ref`/`reason`/`superseded_by` 的字段断言都在这里）；X-03 同步 | T05/C-03、T05/X-03 |
| F-04 | P1 | close/reopen 不再被当成可重复验收证据：C-04/C-05 的 `expect` 写明**单次入口 e2e + 验收前用版本库字节复位夹具**（并写清夹具已有 2 次 `drawing.reopened`、本次是第 3 次、预算上限 3）；可重复的等价证据改指 **C-01 里把夹具复制到临时根再真跑 CLI 的 `EntryE2ETest`**；X-04/X-05、D-01 `shape`、D-02 `reason` 同口径 | T06/C-04、C-05、X-04、X-05、D-01、D-02；实测 `run/dryrun/second-acceptance.out` |
| F-05 | P2 | 提交合同按 ARCH **ADR-009「产物 → 事件 → 索引」**重写：临时产物 + 临时 REGISTRY → 追加 `drawing.validated` → 两次原子替换发布产物与索引；「三处都不变」拆成**提交前失败（三处逐字不变）**与**替换阶段失败（事件已进链、重跑按事件幂等重建）**两段，与 `CommitAtomicityTest` 的 5 条用例逐条对上 | T04 `declarations.idempotency.transaction`、D-01/D-04 `shape`、X-03、`must_not[1]` |
| F-06 | P3 | W-16～W-20 的 `negative_case` 文本编号由旧编号 W-18～W-22 改回**自身编号** | `architecture.wiring[15..19].negative_case` |

没有删任何断言 / case / 交付物 / wiring 边；`expected` 的四处改写都是把口径改**严**或补上阶段区分
（T04/X-03、T05/X-03、T06/X-04、T06/X-05）。步骤命令只改 2 条（T04/C-03、T05/C-03）。

## 2. `@7` 各批 finding 的清零过程与计数

| 批 | 状态 | finding 数 | 主要码 |
|---|---|---|---|
| A | 督导探针（只把 `schema`→`@7`、`revision`→2） | **118** | `E_STEP_INTENT` 57（19 步×3）、`E_DELIVERABLE_INDEX` 26、`E_WIRING_NO_NEGATIVE_CODE` 21、`E_CREATED_COVERAGE` 6、`W_WIRING_NEGATIVE_REUSED` 3、`E_WIRING_UNREACHABLE` 2、`E_PRD_HASH_MISMATCH`/`E_ARCH_STALE`/`E_PLACEHOLDER_MISSING` 各 1（原文 `dispatch/A1-DRW-0012/probe-rev2.json`） |
| B | 全量改完首跑 | **7** | `E_DRY_RUN_OPEN` 1、`E_INTEGRATION_NOT_LAST` 2（EP-03/EP-04 e2e 没被 T06 步覆盖）、`E_ENTRY_REF_CONFLICT` 2（引用入口要 `resolution_by`）、`E_CREATED_COVERAGE` 1（expect 里写了不存在的 rev2 产物路径）、`E_PLACEHOLDER_MISSING` 1 |
| C | 补 `resolution_by`、C-04/05 改回 e2e 逐字命令、expect 去掉不存在路径 | **2** | `E_DRY_RUN_OPEN`（干跑记录不是这一稿）、`E_PLACEHOLDER_MISSING` |
| D | 写 `## rev2 干跑` 首版 | **3** | 多出 2 条 `E_DRY_RUN_OPEN`：G-1/G-7 的处置文本里含 `reopen`，被 `_OPEN_WORDS` 的 `open` 子串命中 |
| E | 处置文本改成「收口/重开」措辞 | **1** | 只剩 `E_PLACEHOLDER_MISSING`（落评审记录前必然） |
| F | 落 `reviews/DRW-0012.rev2.review.json` | **0** | `run/01-check-list.out` = `pass`、`run/probe-2.json` = `[]` |

`E_WIRING_UNREACHABLE` 2 条的处置见 §3；`E_CREATED_COVERAGE` 6 条见 §4。

## 3. 两条不可达入口补了哪条边

EP-03（`ref` = DRW-0004 **rev6** / EP-06，close）与 EP-04（EP-07，reopen）原来各无出边，现各补一条：

| 边 | from → to | 语义 | e2e | negative / 拒绝码 |
|---|---|---|---|---|
| **W-22** | `entrypoint:EP-03` → **`drawing#amend`** | 收口状态由 amend 的 closed 门消费（`drawing.amend_file` → `E_SCOPE_FROZEN`） | EP-03 的 close e2e（退 0） | `CloseCliTest.test_close_unregistered_drawing_exits_two_with_code` / `E_SCOPE_FROZEN` |
| **W-23** | `entrypoint:EP-04` → **`drawing#amend`** | 重开把写权还给 amend；未收口不能重开（同一拒绝码） | EP-04 的 reopen e2e（退 0） | `ReopenCliTest.test_reopen_requires_closed_state_and_exits_two` / `E_SCOPE_FROZEN` |

配套：两条引用入口的 `ref.revision` 由 **5 → 6**（DRW-0004 已注册 rev6；逐字核对 rev6 的
EP-06/EP-07 符号名与 `invoke` 未变）；引用入口一旦有出边就必须写非空 `resolution_by`，
链上唯一外部属主是 `drawing#amend` 的 **T04**，故写 `resolution_by: ["T04"]`。
两项都在 `run/` 的实跑里验过（`run/dryrun/summary.json` W-22/W-23 exit=0；
`run/negatives/W-22.code.txt` = 退 2 + `E_SCOPE_FROZEN`）。

## 4. `E_CREATED_COVERAGE` 的 6 条与 3 个既有路径

6 条都不是「文件不存在」（`Test-Path` 全为真），而是「没有本图 created 覆盖」。处置：

- T01：新增交付物 `tests/test_drawing_codes_have_fix.py`（`infrastructure{owner:T01}`，
  reason 写明「既有测试，不是本图新建」）→ 覆盖 C-03 的引用。
- T05：新增交付物 `tests/test_ledger_schema.py`（同上）→ 覆盖 T05 原 C-03 的引用。
- T06：新增交付物 `tests/fixtures/close-cycle/`（同上，一个目录名覆盖 `…/drawings/DRW-9001.md`）
  → 入口 e2e 引用的夹具登记为「既有夹具」。
- `created` 一个都没动；26 个原交付物全部补上 `infrastructure{owner,reason}`
  （原 `owner:"supervisor"` 的两条按真归宿改成 `drawing_codes` / `T01`）。

## 5. 干跑

- 位置：`dispatch/DRW-0012/dry-run.md` 的 `## rev2 干跑`。
- 步数：**19/19** 全跑，`exit` 与 `run.expect_exit` 逐条相等（`run/dryrun/summary.json` + `run/dryrun/NN-*.out`）。
- 接线：**23/23** 条 wiring 的 `negative` 实跑，`exit` 与 `negative.expect_exit` 逐条相等；
  23 条声明的 `error_code` 全部在实跑输出里出现（W-20～W-23 是 unittest 型，用例内部断言的码由
  `run/negatives/W-20..W-23.code.txt` 直证：`E_SEGMENT_TAMPERED` / `E_LEDGER_SCHEMA` /
  `E_SCOPE_FROZEN`×2）。
- 环境：整仓镜像到 `%TEMP%\d12-dry` 后按 `cwd=<副本根>` 跑；每条命令前把可变夹具从真仓库镜像回来
  （`T06/C-05` 例外：必须跑在 C-04 的 close 之后）。**真仓库的 `tests/` 一个字节未改**。
- 缺口：**8 条（G-1…G-8）**，逐条处置，处置行无「未决/待办/TODO/open」：
  G-1 close/reopen 单次性（实测第 2 轮 reopen 退 2，见 `run/dryrun/second-acceptance.out`）、
  G-2 `W-10` 负例从 `--stage bogus`（退 3 无码）换成坏账本段（退 2 + `E_SEGMENT_TAMPERED`）、
  G-3 F-01 的退出码 3→2、G-4 两个未登记真码、G-5 两组「同一条命令」负例、
  G-6 引用入口的 `resolution_by`、G-7 本 CLI 的 `--bogus` 语义、G-8 `ref.revision` 5→6。

## 6. 自评审轮数与最终计数

| 轮 | 提示 | 结论 | P0 | P1 | P2 | P3/notes |
|---|---|---|---|---|---|---|
| r1 | `review-task-r1.md` | `pass-with-notes` | 0 | 0 | 0 | 4（确认性记录 + 流程备注） |
| r2 | `review-task-r2.md`（修掉 r1 后我自查出的两处散文残留：T06/D-01 的 `E2E-E1/E2E-E2` 残留措辞、T06/D-02 与 F-04 处置矛盾的 reason） | `pass-with-notes` | 0 | 0 | 0 | 5（确认性记录；末条是「并发工作树分区」的过程建议，非本图纸缺陷） |

调用（提示从 stdin 传，评审者只读、不跑套件）：

```
codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high \
  -s read-only -C F:\codist -o dispatch/A1-DRW-0012/codex-r1.md -
codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high \
  -s read-only -C F:\codist -o dispatch/A1-DRW-0012/codex-r2.md -
```

两次 `exit=0`。最终计数：**P0=0 / P1=0 / P2=0 / P3-notes=9（两轮合计，均非缺陷）**，
评审记录 `findings: []`。

## 7. 没登记的拒绝码（不伪造）

| 真码 | 出处（实测） | 为什么没写进 `error_code` | 本轮的落地 |
|---|---|---|---|
| `E_PAYLOAD_SCHEMA` | `ledger_core` 的 payload 形状拒绝；W-10/W-20 的输出里可见 | 不在 `code_registry.KNOWN_REJECT_CODES` | 外层码 `E_SEGMENT_TAMPERED`（已登记）写进 `negative.error_code`；真码写进 W-10/W-20 的 `negative_case` 与本表；直证 `run/negatives/W-20.code.txt` |
| `E_INPUT` | `check` 读不到候选文件时（退出 3） | 同上 | 没有用作任何 `error_code`；证据 `run/negatives/unregistered-E_INPUT.out` |

顺带实测的另一条口径（已写进 G-7 与 `negative_case`）：本 CLI 的**用法错误**（如
`{python} -m codist.drawing amend --bogus`）是 **退 3 且不打印任何 `E_*` 码**，
不是「2 + `E_USAGE`」——所以入口边一律用行为负例，不用 `--bogus`。

## 8. 硬规矩自查

- **没注册**：没在真账本上跑 `drawing check --stage full`，没写 `drawing.validated`/`REGISTRY`，
  没写 `drawings/DRW-0012.rev2.json`；注册由督导执行。
- **没 Git 写**：本轮只有 `git status` 只读调用；没有 `add`/`commit`/`checkout`/`stash`。
- **没碰账本**：`ledger/current.jsonl` 的 ` M` 是本轮开始前督导写的 `operator.override` seq269
  （`run/workspace-scope.out` 记录：该文件 mtime 04:21:43，早于本轮第一分钟；本轮写入路径只有三处）。
  没有写 `gates.log`（仓库里不存在该文件，未创建）。
- **只写了四类路径**：`drawings/DRW-0012.md`、`dispatch/DRW-0012/dry-run.md`、
  `dispatch/A1-DRW-0012/**`、`reviews/DRW-0012.rev2.review.json`。
  `tests/`、`src/`、`prd/`、`arch/`、其它图纸、债务 JSON、`docs/PROGRESS.md` 的
  `git status --porcelain` 计数为 **0**（`run/git-status-after.out`）。
- **落盘冻结**：评审记录写于 `04:58:12`；`drawings/DRW-0012.md`（`04:44:34`）与
  `dispatch/DRW-0012/dry-run.md`（`04:44:38`）此后未再改动一个字节；
  记录的 `artifact.sha256`/`bytes_len` 与磁盘重算一致。
- **`--stage full` 只在副本**：`%TEMP%\d12-full`（含 `.git` 的整仓镜像）里 `pass`，
  `run/04-full-copy.out`。
- **目标模块测试**：216 条 `OK`（`run/05-target-tests.out`，退出 0）。
