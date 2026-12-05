# A①-11：重开 DRW-0014（M4）→ rev2 修 2 P1 + 2 P2，补到 `codist/drawing@7`，并解掉 `ledger#main` 双属主

你是本仓施工 worker。督导已写好解冻授权（`operator.override`，账本 **seq273**，
`scope={drawing_id:"DRW-0014", revision:2}`）。本轮只做这一张图：修 findings、迁 `@7`、重钉上游、
干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git（`git show`/`git diff` 只读可以），不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

## 事实

- `drawings/DRW-0014.md` 现在是 **rev1**、`codist/drawing@6`、钉 PRD **rev19**、ARCH **rev4**，
  M4（已收口），8 个任务（T01–T08）、42 个步骤、37 条 wiring、13 个入口。**本图是剩余 A① 里最大的一张**，
  探针 223 条，请按批处理、不要试图一次改完。
- 补审记录 `reviews/DRW-0014.rev1.review.json`（`codist/review@2`，结论 **fail**，4 条）：

  | # | 级别 | 位置 | 问题 |
  |---|---|---|---|
  | F1 | P1 | `tasks`（L1401） | 「回滚缺影响面记录就拒绝」的判据没有兑现（说了但不判） |
  | F2 | P1 | L2648 | 「四类制品矩阵」实际只覆盖两类制品的阻塞判定 |
  | F3 | P2 | `architecture.wiring`（L927） | 派工与收口的接线方向与实际调用关系不符 |
  | F4 | P2 | L2774 | 固定版本断言绑定了会随工作区变化的正文（应该绑不可变的事实） |

- **`@7` 是首次注册新 revision 的硬门槛**。督导探针（`schema`→`@7`、顶层 `revision`→2）报 **223 条**：
  `E_STEP_INTENT` 126（42 步 ×3）、`E_DELIVERABLE_INDEX` 45、`E_WIRING_NO_NEGATIVE_CODE` 37、
  `W_WIRING_NEGATIVE_REUSED` 12、`E_PRD_HASH_MISMATCH`、`E_ARCH_STALE`、`E_PLACEHOLDER_MISSING`。
  探针原文在 `dispatch/A1-DRW-0014/probe-rev2.json`。逐批迭代（每批 ≤~40 条）到 0：

  ```
  py -m codist.drawing check --stage list --json drawings/DRW-0014.md > dispatch\A1-DRW-0014\run\probe-N.json 2>&1
  ```

- **额外必做：解掉 `ledger#main` 双属主**（`docs/TODO.md` 已登记，owner=supervisor，到期就是本轮）。
  `DRW-0001` 的 T01 与 `DRW-0014` 的 T08 都声明 `authority_of: ledger#main`，干净副本会报
  `E_OWNER_DUPLICATE`；本图 T07 交付 `src/codist/ledger_core.py`，是真正的实现方。
  **T08 的那条 `ledger#main` 声明是错的**：把 T08 的 `declarations.authority_of` 改成它真实做的事
  （集成/离线复跑），或把该模块的声明交给 T07，并在 receipt 里写清选了哪个、为什么。
  改完本图的 `E_OWNER_DUPLICATE` 必须归零。

- 必须补的上游 pin：

  | 字段 | 值 |
  |---|---|
  | `prd.rev` / `prd.hash` | 33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
  | `architecture.arch` | `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}` |

- ARCH rev19 机器块的层依赖是**权威**（正文允许 service→io 那句是已登记的 ARCH rev20 待办）：

  ```
  domain → []
  service → [domain]
  io → [domain]
  cli → [service, domain, io]
  adapter → [io, domain]
  agent → [cli, service]
  ```

  `layers`/`modules` 按 ARCH rev19 模块表对齐，**不许改 ARCH**；某条边无法合法表达就写 `blocked.md`。

- `@7` 步骤标准形状（`action`/`run` 保留，补三件套）：

  ```json
  {"n": 1,
   "do": "先写红：回滚缺影响面记录时还没有拒绝判据",
   "intent": "red",
   "expect": "修前 red：AssertionError: test_rollback_requires_impact 期待缺记录被拒，drawing 尚无该判据，AC-…；同命令的修后绿灯见 C-02",
   "action": "先写红：回滚缺影响面记录时还没有拒绝判据",
   "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_drawing_lifecycle", "expect_exit": 1}}
  ```

  `intent: red` 的 `expect` 必须点名断言（`AssertionError`/`assert`/`self.assert`/`test_*`）。

- wiring 的 `negative` 标准形状（37 条每条都要 `error_code`）：

  ```json
  "negative": {"cmd": "{python} -m codist.drawing amend --bogus", "expect_exit": 2,
               "error_code": "E_USAGE"}
  ```

  `error_code` 取 `src/codist/code_registry.py` 的 `KNOWN_REJECT_CODES` 里**已登记**的码；
  真实码没登记就写进 `negative_case` 并在报告里列出，**不要伪造**。`--bogus` 只许用于
  `entrypoint:EP-*` 入口边；内部边必须用**行为负例**。12 组 `W_WIRING_NEGATIVE_REUSED`
  要么换能区分的输入，要么在 `negative_case` 写 `shared-by-design` 并给理由。

## 要做的事

1. **读全**：`drawings/DRW-0014.md`、`reviews/DRW-0014.rev1.review.json`、`arch/ARCH-0001.md` 的层表/模块表/ADR-009、
   `prd/PRD-0001.md` 里本图 `scope` 的 REQ/AC、`src/codist/{drawing,declarations,ownership,ledger_core,closure,dispatch}.py`。
2. **修 4 条 findings**（逐条真修；补测试可以，删/改弱断言不行）。
3. **解掉 `ledger#main` 双属主**（见上）。
4. **迁 `@7` 并分批次清零**：`schema` → `codist/drawing@7`、`revision` → 2、补 `architecture.arch`、重钉 PRD。
   `confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-18T06:30+08:00:A1-continue-DRW-0014#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0014.md'); print(drawing_hash(b))"`。
5. **真干跑**：`dispatch/DRW-0014/dry-run.md` 追加 `## rev2 干跑`：逐任务逐步骤记 `cmd`/`exit`/输出摘要，
   **42 步全跑**；旧命令失效就换当前等价命令并记录映射；缺口按 `G-1..G-n` 编号逐条处置
   （处置行不许出现「未决/待办/TODO/open」），文件里必须出现 `rev2` 或 `drawing_hash` 前 8 位。
6. **自评审**：写 `dispatch/A1-DRW-0014/review-task-r1.md` → `codex exec --skip-git-repo-check
   -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist
   -o dispatch/A1-DRW-0014/codex-r1.md -`；修到 **0 finding**（允许 `pass-with-notes`）；
   每轮留档。评审者不跑测试套件。
7. **写评审记录** `reviews/DRW-0014.rev2.review.json`（`codist/review@2`、`type:"drawing"`、`mode:"delta"`、
   `stage` 由 `py -m codist.review check` 算出、`artifact.sha256`/`bytes_len` = md 字节、
   `pins` = prd rev33 + arch rev19、`coverage` = 全部 traces + 全部 task id、`exits` 记真实调用、
   `conclusion` pass 或 pass-with-notes），然后 `py -m codist.review check --type drawing --root .` 过。
   **记录一旦落盘，图纸与干跑记录不许再改一个字节。**
8. **自检**：`check --stage list` 0 finding（含 `E_OWNER_DUPLICATE` 归零）；整仓拷到 `%TEMP%` 副本跑
   `--stage full`（**真仓库不许跑**）；目标模块测试退出 0（全量套件由督导在注册后跑）。

## 硬规矩

1. 只可写 `drawings/DRW-0014.md`、`dispatch/DRW-0014/dry-run.md`、`dispatch/A1-DRW-0014/**`、
   `reviews/DRW-0014.rev2.review.json`；不碰其它图纸、`prd/`、`arch/`、`ledger/`、债务 JSON、
   `docs/PROGRESS.md`、`tests/`、`src/`、别人的未跟踪文件。
2. 不注册、不写账本、不 Git 写；`--stage full` 只在 `%TEMP%` 副本。
3. 不许把 red 改 green、不许删断言/删 case/删交付物/删 wiring 边。
4. 报告只在评审落盘后写；`gates.log` 只许工具追加。
5. 若必须改 ARCH/PRD/src 才能修 → 写 `blocked.md` 停下（双属主走「改 T08 的声明」，不改代码）。

## 证据（`dispatch/A1-DRW-0014/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0014.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
rem 副本 --stage full 落 run\04-full-copy.out；干跑逐命令落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：4 条 findings 逐条处置、`ledger#main` 双属主怎么解的、
`@7` 各批 finding 的清零过程与计数、重钉 pin、`drawing_hash` 与 md sha256/bytelen、
干跑步数与缺口处置数、评审轮数与最终计数、没登记的拒绝码清单、明确「没注册 / 没 Git / 没碰账本」。
