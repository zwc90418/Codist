# A①-10：重开 DRW-0013（M3）→ rev2 修 3 P1 + 1 P2，并补到 `codist/drawing@7`

你是本仓施工 worker。督导已写好解冻授权（`operator.override`，账本 **seq271**，
`scope={drawing_id:"DRW-0013", revision:2}`）。本轮只做这一张图：修 findings、迁 `@7`、重钉上游、
干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git（`git show`/`git diff` 只读可以），不调 `ask_user_question`（无人值守；卡住写 `blocked.md` 停下）。

## 事实

- `drawings/DRW-0013.md` 现在是 **rev1**、`codist/drawing@6`、钉 PRD **rev17**、ARCH **rev3**，
  M3（已收口），7 个任务（T01–T07）、29 个步骤、19 条 wiring、6 个入口。
- 补审记录 `reviews/DRW-0013.rev1.review.json`（`codist/review@2`，结论 **fail**，4 条）：

  | # | 级别 | 位置 | 问题 |
  |---|---|---|---|
  | F1 | P1 | `tasks[3]`（L1132） | T04 的交付超出其模块写权（交付物落在别的模块的作用域里） |
  | F2 | P1 | L503 | 把「应报告的能力缺口」当成坏输入，阻断评估报告 |
  | F3 | P1 | `tasks[6]`（L1675） | T07 指定的收据没有提供合同要求的**独立 PRD 评审** |
  | F4 | P2 | `architecture.wiring`（L406） | W-06/W-07 的反例没有到达它所验证的那次调用 |

- **`@7` 是首次注册新 revision 的硬门槛**。督导探针（`schema`→`@7`、顶层 `revision`→2）报 **149 条**：
  `E_STEP_INTENT` 87（29 步 ×3）、`E_DELIVERABLE_INDEX` 34、`E_WIRING_NO_NEGATIVE_CODE` 19、
  `W_WIRING_NEGATIVE_REUSED` 5、`E_CREATED_COVERAGE` 1、`E_PRD_HASH_MISMATCH`、`E_ARCH_STALE`、
  `E_PLACEHOLDER_MISSING`。探针原文在 `dispatch/A1-DRW-0013/probe-rev2.json`。逐批迭代到 0：

  ```
  py -m codist.drawing check --stage list --json drawings/DRW-0013.md > dispatch\A1-DRW-0013\run\probe-N.json 2>&1
  ```

- **唯一的 `E_CREATED_COVERAGE`** 指向 `tests/test_prd_revision.py`（`tasks/1/steps/2/run/cmd`）：
  先 `Test-Path` 确认它在树里是否存在。**存在** → 不改 `created`，用
  `infrastructure{owner,reason}` 交付物（`name` 写该路径，理由写「既有测试」）覆盖；
  **不存在** → 说明命令已失效，换成当前等价命令并把映射写进干跑记录与 receipt。

- 必须补的上游 pin：

  | 字段 | 值 |
  |---|---|
  | `prd.rev` / `prd.hash` | 33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
  | `architecture.arch` | `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}` |

- ARCH rev19 机器块的层依赖是**权威**（正文允许 service→io 的那句是已登记的 ARCH rev20 待办）：

  ```
  domain → []
  service → [domain]
  io → [domain]
  cli → [service, domain, io]
  adapter → [io, domain]
  agent → [cli, service]
  ```

  `layers`/`modules` 的层归属按 ARCH rev19 模块表对齐，**不许改 ARCH**；某条边无法合法表达就写
  `blocked.md` + proposal。

- `@7` 步骤标准形状（`action`/`run` 保留，补三件套）：

  ```json
  {"n": 1,
   "do": "先写红：评估报告还没有「能力缺口」与「坏输入」的分支",
   "intent": "red",
   "expect": "修前 red：AssertionError: test_capability_gap 期待缺口进报告而不是抛错，evaluate 尚未分支，AC-…；同命令的修后绿灯见 C-02",
   "action": "先写红：评估报告还没有「能力缺口」与「坏输入」的分支",
   "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_prd_revision", "expect_exit": 1}}
  ```

  `intent: red` 的 `expect` 必须点名断言（`AssertionError`/`assert`/`self.assert`/`test_*`）。

- wiring 的 `negative` 标准形状（19 条每条都要 `error_code`）：

  ```json
  "negative": {"cmd": "{python} -m codist.prd_revision scan --bogus", "expect_exit": 2,
               "error_code": "E_USAGE"}
  ```

  `error_code` 取 `src/codist/code_registry.py` 的 `KNOWN_REJECT_CODES` 里**已登记**的码；
  真实码没登记就把它写进 `negative_case` 并在报告里列出，**不要伪造**。`--bogus` 只许用于
  `entrypoint:EP-*` 入口边；内部边必须用**行为负例**（能力缺口、坏输入、越权写、缺独立评审等）。
  F4 的 W-06/W-07 要修成「负例真的到达它声称验证的那次调用」。

## 要做的事

1. **读全**：`drawings/DRW-0013.md`、`reviews/DRW-0013.rev1.review.json`、`arch/ARCH-0001.md` 的层表/模块表、
   `prd/PRD-0001.md` 里本图 `scope` 的 REQ/AC、`src/codist/{evaluate,prd_revision,drawing,ownership,declarations}.py`
   （真实符号与真实拒绝码；F2 的「缺口 vs 坏输入」分支、F3 的独立 PRD 评审合同都在这几处）。
2. **修 4 条 findings**（逐条真修；补测试可以，删/改弱断言不行）。F1 的越权要么把交付物改到
   T04 有写权的模块，要么把该模块的写权在 `declarations` 里正当移交给 T04——两个方向都要在 receipt 里
   说清选了哪个、为什么。
3. **迁 `@7` 并迭代清零**：`schema` → `codist/drawing@7`、`revision` → 2、补 `architecture.arch`、重钉 PRD；
   按探针逐批修到 0。`confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-18T05:35+08:00:A1-continue-DRW-0013#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0013.md'); print(drawing_hash(b))"`。
4. **真干跑**：`dispatch/DRW-0013/dry-run.md` 追加 `## rev2 干跑`：逐任务逐步骤记 `cmd`/`exit`/输出摘要，
   **29 步全跑**；旧命令失效就换当前等价命令并记录映射；缺口按 `G-1..G-n` 编号并逐条处置
   （处置行不许出现「未决/待办/TODO/open」），文件里必须出现 `rev2` 或 `drawing_hash` 前 8 位。
5. **自评审**：写 `dispatch/A1-DRW-0013/review-task-r1.md` → `codex exec --skip-git-repo-check
   -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist
   -o dispatch/A1-DRW-0013/codex-r1.md -`（提示从 stdin 传）；修到 **0 finding**（允许
   `pass-with-notes`）。评审者不跑测试套件。每轮留档。
6. **写评审记录** `reviews/DRW-0013.rev2.review.json`（`codist/review@2`、`type:"drawing"`、`mode:"delta"`、
   `stage` 由 `py -m codist.review check` 算出、`artifact.sha256`/`bytes_len` = md 字节、
   `pins` = prd rev33 + arch rev19、`coverage` = 全部 traces + 全部 task id、`exits` 记真实调用、
   `conclusion` pass 或 pass-with-notes），然后 `py -m codist.review check --type drawing --root .` 过。
   **记录一旦落盘，图纸与干跑记录不许再改一个字节。**
7. **自检**：`check --stage list` 0 finding；整仓拷到 `%TEMP%` 副本跑 `--stage full`（**真仓库不许跑**）；
   目标模块测试退出 0（全量套件由督导在注册后跑）。

## 硬规矩

1. 只可写 `drawings/DRW-0013.md`、`dispatch/DRW-0013/dry-run.md`、`dispatch/A1-DRW-0013/**`、
   `reviews/DRW-0013.rev2.review.json`；不碰其它图纸、`prd/`、`arch/`、`ledger/`、债务 JSON、
   `docs/PROGRESS.md`、`tests/`、`src/`、别人的未跟踪文件。
2. 不注册、不写账本、不 Git 写；`--stage full` 只在 `%TEMP%` 副本。
3. 不许把 red 改 green、不许删断言/删 case/删交付物/删 wiring 边。
4. 报告只在评审落盘后写；`gates.log` 只许工具追加。
5. 若必须改 ARCH/PRD/src 才能修 → 写 `blocked.md` 停下（F1 走「改交付物或改 declarations」，
   F2/F3 只改图纸的判据与收据要求，不改生产代码）。

## 证据（`dispatch/A1-DRW-0013/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0013.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
rem 副本 --stage full 落 run\04-full-copy.out；干跑逐命令落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：4 条 findings 逐条处置（含 F1 选了哪个方向）、
`@7` 各批 finding 的清零过程与计数、那条 `E_CREATED_COVERAGE` 的判定（文件在/不在）、重钉 pin、
`drawing_hash` 与 md sha256/bytelen、干跑步数与缺口处置数、评审轮数与最终计数、
没登记的拒绝码清单、明确「没注册 / 没 Git / 没碰账本」。
