# A①-9：重开 DRW-0012（M3）→ rev2 修 3 P1 + 2 P2 + 1 P3，并补到 `codist/drawing@7`

你是本仓施工 worker。督导已写好解冻授权（`operator.override`，账本 **seq269**，
`scope={drawing_id:"DRW-0012", revision:2}`）。本轮只做这一张图：修 findings、迁 `@7`、重钉上游、
干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git（`git show`/`git diff` 等只读可以），不调 `ask_user_question`（无人值守；卡住写 `blocked.md` 停下）。

## 事实

- `drawings/DRW-0012.md` 现在是 **rev1**、`codist/drawing@6`、钉 PRD **rev17**、ARCH **rev3**，
  M3（已收口），6 个任务（T01–T06）、19 个步骤、21 条 wiring、5 个入口（EP-01…EP-05）。
- 补审记录 `reviews/DRW-0012.rev1.review.json`（`codist/review@2`，结论 **fail**）：

  | # | 级别 | 位置 | 问题 |
  |---|---|---|---|
  | F-01 | P1 | `architecture.wiring`（L417） | W-11～W-14 把业务拒绝的退出码误写成 3，且没有约束拒绝码 → 假红与无关错误假绿 |
  | F-02 | P1 | `tasks[3]`（L1088） | T04 要求拒绝全部 n−1/n/n+1，与「合法上一版 `--of`」正例冲突；绑定测试也没证明该断言 |
  | F-03 | P2 | `tasks[4]`（L1298） | T05 的 C-03 指向通用封套测试，目标字段断言实际在别处 → 证据映射漂移 |
  | F-04 | P1 | `tasks[5]`（L1486） | T06 的 close/reopen 直接复用持久夹具；重复验收耗尽重开预算后会假红 |
  | F-05 | P2 | `tasks[3]`（L1176） | T04「事件先于产物」的提交合同违反 ARCH ADR-009；「失败三处均不变」没区分提交阶段 |
  | F-06 | P3 | L480 | W-16～W-20 的 `negative_case` 文本还在引用旧编号 W-18～W-22 |

- **`@7` 是首次注册新 revision 的硬门槛**。督导探针（把 `schema` 改 `@7`、顶层 `revision` 改 2）报 **118 条**：
  `E_STEP_INTENT` 57（19 步 ×3）、`E_DELIVERABLE_INDEX` 26、`E_WIRING_NO_NEGATIVE_CODE` 21、
  `E_CREATED_COVERAGE` 6、`W_WIRING_NEGATIVE_REUSED` 3、**`E_WIRING_UNREACHABLE` 2**、
  `E_PRD_HASH_MISMATCH`、`E_ARCH_STALE`、`E_PLACEHOLDER_MISSING`。探针原文在
  `dispatch/A1-DRW-0012/probe-rev2.json`。逐批迭代到 0：

  ```
  py -m codist.drawing check --stage list --json drawings/DRW-0012.md > dispatch\A1-DRW-0012\run\probe-N.json 2>&1
  ```

- **两条 `E_WIRING_UNREACHABLE` 是真的结构缺口**：EP-03（`ref` 指 `DRW-0004 rev5/EP-06`）与
  EP-04（指 `DRW-0004 rev5/EP-07`）各**没有一条出边**。入口必须有至少一条 wiring：
  给它们各补一条到本图消费方（`drawing#amend` / `drawing#close` 一类**真实存在的符号**）的边 +
  `e2e` + `negative`。`DRW-0004` 已升到 **rev6**，`ref` 的 `revision: 5` 可用（rev5 有
  `drawings/archive/DRW-0004.rev5.md` 快照），但更干净的做法是改指 rev6 并确认符号名没变。

- **`E_CREATED_COVERAGE` 的 6 条都是「没有本图 created 覆盖」，不是文件不存在**（提示文案会误导）：
  `tests/test_drawing_codes_have_fix.py`、`tests/test_ledger_schema.py`、`tests/fixtures/close-cycle`、
  `tests/fixtures/close-cycle/drawings/DRW-9001.md` **四个路径在树里都存在**（`Test-Path` 为真）。
  不要动 `created`；给相关任务加 `infrastructure{owner,reason}` 交付物，`name` 写这些路径
  （名字含 `/` 即视为覆盖），`reason` 写清「既有测试/夹具，不是本图新建」。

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

  图纸里 `layers` 与 `modules` 的层归属按 ARCH rev19 模块表对齐，**不许改 ARCH**；
  若某条边在本图职责内无法合法表达，写 `blocked.md` 并给 proposal。

- `@7` 步骤标准形状（`action`/`run` 保留，补三件套）：

  ```json
  {"n": 1,
   "do": "先写红：任务冻结门还没有实现",
   "intent": "red",
   "expect": "修前 red：AssertionError: test_frozen_task 期待 accepted 任务改动被拒，drawing 尚未有冻结判定，AC-…；同命令的修后绿灯见 C-02",
   "action": "先写红：任务冻结门还没有实现",
   "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_task_freeze", "expect_exit": 1}}
  ```

  `intent: red` 的 `expect` 必须点名断言（`AssertionError`/`assert`/`self.assert`/`test_*`）。

- wiring 的 `negative` 标准形状（每条都要 `error_code`）：

  ```json
  "negative": {"cmd": "{python} -m codist.drawing amend --bogus", "expect_exit": 2,
               "error_code": "E_USAGE"}
  ```

  `error_code` 必须是 `src/codist/code_registry.py` 的 `KNOWN_REJECT_CODES` 里**已登记**的码；
  若真实码没登记（如某些 `flow`/`note` 码），把真码写进 `negative_case` 并在报告里登记，
  **不要伪造**。`--bogus` 只能用于 `entrypoint:EP-*` 的入口边；内部边要用**行为负例**
  （冻结任务改动、闭集外码、预算耗尽、重复 close 等）。

## 要做的事

1. **读全**：`drawings/DRW-0012.md`、`reviews/DRW-0012.rev1.review.json`、`arch/ARCH-0001.md` 的层表/模块表、
   `prd/PRD-0001.md` 里本图 `scope` 的 REQ/AC、`src/codist/{drawing,drawing_schema,drawing_graph,plan_model,ledger_core}.py`
   （真实符号与真实拒绝码）、`arch/ARCH-0001.md` 的 ADR-009（F-05 要按它改提交合同）。
2. **修 6 条 findings**（逐条真修；补测试可以，删/改弱断言不行）。
3. **迁 `@7` 并迭代清零**：`schema` → `codist/drawing@7`、`revision` → 2、补 `architecture.arch`、重钉 PRD；
   按探针逐批修到 0。`confirmation` 按：

   ```json
   "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
     "capability_ref": "operator@2026-11-18T04:20+08:00:A1-continue-DRW-0012#milestone-override",
     "drawing_hash": "<重算值>"}
   ```

   重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0012.md'); print(drawing_hash(b))"`。
4. **真干跑**：新建/追加 `dispatch/DRW-0012/dry-run.md` 的 `## rev2 干跑`：逐任务逐步骤记
   `cmd`/`exit`/输出摘要，**19 步全跑**；旧命令失效就换当前等价命令并记录映射；缺口按 `G-1..G-n`
   编号并逐条写处置（处置行不许出现「未决/待办/TODO/open」），文件里必须出现 `rev2` 或
   `drawing_hash` 前 8 位。
5. **自评审**：写 `dispatch/A1-DRW-0012/review-task-r1.md` → `codex exec --skip-git-repo-check
   -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist
   -o dispatch/A1-DRW-0012/codex-r1.md -`（提示从 stdin 传）；修到 **0 finding**（允许
   `pass-with-notes`）。评审者不跑测试套件。每轮留档 `codex-rN.md` + `review-task-rN.md`。
6. **写评审记录** `reviews/DRW-0012.rev2.review.json`（`codist/review@2`、`type:"drawing"`、
   `mode:"delta"`、`stage` 由 `py -m codist.review check` 算出、`artifact.sha256`/`bytes_len` = md 字节、
   `pins` = prd rev33 + arch rev19、`coverage` = 全部 traces + 全部 task id、`exits` 记真实调用、
   `conclusion` pass 或 pass-with-notes），然后 `py -m codist.review check --type drawing --root .` 过。
   **记录一旦落盘，`drawings/DRW-0012.md` 与干跑记录不许再改一个字节。**
7. **自检**：`check --stage list` 0 finding；整仓（含 `.git`）拷到 `%TEMP%` 副本跑 `--stage full`
   （**真仓库不许跑 full**）；目标模块测试退出 0（全量套件由督导在注册后跑）。

## 硬规矩

1. 只可写 `drawings/DRW-0012.md`、`dispatch/DRW-0012/dry-run.md`、`dispatch/A1-DRW-0012/**`、
   `reviews/DRW-0012.rev2.review.json`；不碰其它图纸、`prd/`、`arch/`、`ledger/`、债务 JSON、
   `docs/PROGRESS.md`、`tests/`、`src/`、别人的未跟踪文件。
2. 不注册、不写账本、不 Git 写（`git show`/`git diff` 只读可以）；`--stage full` 只在 `%TEMP%` 副本。
3. 不许把 red 改 green、不许删断言/删 case/删交付物/删 wiring 边。
4. 报告只在评审落盘后写；`gates.log` 只许工具追加。
5. 若必须改 ARCH/PRD/src 才能修 → 写 `blocked.md` 停下（F-05 已裁决：按 ADR-009 改图纸的提交合同，不改 ARCH）。

## 证据（`dispatch/A1-DRW-0012/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0012.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
rem 副本 --stage full 落 run\04-full-copy.out；干跑逐命令落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：6 条 findings 逐条处置、`@7` 各批 finding 的清零过程与计数、
两条不可达入口补了哪条边、重钉 pin、`drawing_hash` 与 md sha256/bytelen、干跑步数与缺口处置数、
评审轮数与最终计数、把没登记的拒绝码列出来、明确「没注册 / 没 Git / 没碰账本」。
