# A①-8：重开 DRW-0011（M3）→ rev2 修 2 P1 + 3 P2，并补到 `codist/drawing@7`

你是本仓施工 worker。督导已写好解冻授权（`operator.override`，账本 **seq267**，
`scope={drawing_id:"DRW-0011", revision:2}`）。本轮只做这一张图：修 findings、迁 `@7`、重钉上游、
干跑、自评审、写评审记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md` 停下）。

## 事实

- `drawings/DRW-0011.md` 现在是 **rev1**、`codist/drawing@6`、钉 PRD **rev17**、ARCH **rev3**，
  M3（已收口 `milestone.closed`），5 个任务（T01–T05）、16 个步骤、13 条 wiring、模块表 4 个。
- 补审记录 `reviews/DRW-0011.rev1.review.json`（`codist/review@2`，结论 **fail**）：

  | # | 级别 | 位置 | 问题 |
  |---|---|---|---|
  | F-01 | P1 | `architecture.wiring`（L219） | W-01～W-13 用参数错误（`--bogus`）代替断线负例，内部接线未被检验也可通过 |
  | F-02 | P1 | `tasks[1].steps`（L704） | T02 没执行真实的「闭集外码拒绝」反例，该能力回归时判据假绿 |
  | F-03 | P2 | `tasks[3].must_not`（L981） | 「真值 note 不进本轮队列」没区分 post 与督导 poll，与「5 秒接手」合同歧义 |
  | F-04 | P2 | `architecture.layers.service`（L58-62） | 图纸允许 service→io；ARCH rev19 机器块只允许 service→domain（ARCH 正文与机器块不一致） |
  | F-05 | P2 | `tasks[3].expected[0]`（L960） | 验收写「原子 rename」，实现与测试验证的是 `os.link`，机制描述漂移 |

- **`@7` 是首次注册新 revision 的硬门槛**。督导探针（只把 `schema` 改 `@7`、`revision` 改 2）当前报
  **83 条**：`E_STEP_INTENT` 48（16 步 ×3）、`E_WIRING_NO_NEGATIVE_CODE` 13（全部边）、
  `E_DELIVERABLE_INDEX` 8、`E_CREATED_COVERAGE` 6（`tests/fixtures/dispatch-once` /
  `tests/fixtures/note-inbox`）、`W_WIRING_NEGATIVE_REUSED` 5 组、`E_PRD_HASH_MISMATCH`、
  `E_ARCH_STALE`。另：真路径上还会多一条 `E_DRY_RUN_MISSING`（探针在 %TEMP% 副本，`dispatch/DRW-0011/`
  目前是空目录）。逐批迭代到 0：

  ```
  py -m codist.drawing check --stage list --json drawings/DRW-0011.md > dispatch\A1-DRW-0011\run\probe-N.json 2>&1
  ```

  探针原文在 `dispatch/A1-DRW-0011/probe-rev2.json`（督导跑的，可直接用）。

- 必须补的上游 pin：

  | 字段 | 值 |
  |---|---|
  | `prd.rev` / `prd.hash` | 33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
  | `architecture.arch` | `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}` |

- ARCH rev19 机器块（`arch/ARCH-0001.md` 的 `codist-arch` 块）层依赖是**权威**，
  正文那句「service 可经 io」与机器块冲突是已登记的 ARCH rev20 待办（见 `docs/TODO.md`）：

  ```
  domain → []
  service → [domain]
  io → [domain]
  cli → [service, domain, io]
  adapter → [io, domain]
  agent → [cli, service]
  ```

  四个模块的层也已与 ARCH rev19 一致，不用改：`flow_model`=dispatch/domain、`flow`=dispatch/cli、
  `dispatch`=dispatch/service、`note`=dispatch/io。

- `@7` 步骤标准形状（`action`/`run` 保留，补三件套）：

  ```json
  {"n": 1,
   "do": "先写红：状态机还没有非法出口判定",
   "intent": "red",
   "expect": "修前 red：AssertionError: test_illegal_exit 期待 accepted→blocked 被拒，flow_model 尚未实现，AC-10；同命令的修后绿灯见 C-02",
   "action": "先写红：状态机还没有非法出口判定",
   "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_flow_model", "expect_exit": 1}}
  ```

  `intent: red` 的 `expect` 必须点名断言（`AssertionError`/`assert`/`self.assert`/`test_*`）。

- wiring 的 `negative` 标准形状（每条都要有 `error_code`）：

  ```json
  "negative": {"cmd": "{python} -m codist.flow check --dead-ends --root <夹具>",
               "expect_exit": 2, "error_code": "E_FLOW_ILLEGAL_EXIT"}
  ```

  码必须是 `src/codist/flow.py` / `flow_model.py` / `dispatch.py` / `note.py` 里**真实存在**
  的拒绝码（按 `E_[A-Z_]+` 在源码里查），不许编。

## 要做的事

1. **读全**：`drawings/DRW-0011.md`、`reviews/DRW-0011.rev1.review.json`、
   `src/codist/flow.py`、`src/codist/flow_model.py`、`src/codist/dispatch.py`、`src/codist/note.py`
   （真负例只能从真实行为里取）、`arch/ARCH-0001.md` 的层表/模块表、`prd/PRD-0001.md` 里本图
   `scope` 的 REQ-06/07/09/10 与 AC-10/11/12/14/15。
2. **修 5 条 findings**：
   - **F-01**：13 条边逐条给**能证明这条边**的负例；`negative_case` 写清「断开哪条边 → 哪个拒绝码」。
     `--bogus`/`E_USAGE` 只能用于 `entrypoint:EP-*` 的入口边，**内部边一律要用行为负例**
     （例：非法出口、闭集外码、重复派工/租约占用、已收口任务再派工、note post 到已收口任务）。
     `W_WIRING_NEGATIVE_REUSED` 的 5 组要么换能区分的输入，要么在 `negative_case` 里写明
     为什么这一条命令能同时证明这两条边（写「shared-by-design」并给理由）。
   - **F-02**：给 T02 加一步真实 CLI 反例（闭集外 blocked 码 → 非 0 退出 + 具体码），并在
     `expected`/`done_when` 里点名它。
   - **F-03**：把 `must_not` 改成能区分的两条：worker 的 post 不进督导**本轮 poll** 队列；
     督导 poll 必须在 5 秒内独立接手。`AC-15` 的人工断言照此改写。
   - **F-04**：`layers.service.may_depend_on` 去掉 `io`、`must_not_depend_on` 加 `io`，
     与 ARCH rev19 机器块一致；同时核对 13 条边没有 service→io 的源/目标（当前没有）。
     **不许改 ARCH**；若某条边在本图职责内无法合法表达，写 `blocked.md` 并给 proposal。
   - **F-05**：`原子 rename` → 与实现一致的 `os.link`（含 `expected`/`done_when`/模块 responsibility 全文搜）。
3. **迁 `@7` 并迭代清零**：
   - `E_STEP_INTENT` 48 条：16 步全部补 `do`/`intent`/`expect`，红灯步的 `expect` 点名断言。
   - `E_DELIVERABLE_INDEX` 8 条 = 缺 `produces`/`infrastructure` 的交付物：
     `src/codist/flow.py`×3（T01/T03/T04）、4 个测试文件、`dispatch/DRW-0011/T05/receipt.md`。
     既有文件的用 `infrastructure{owner:<本任务>,reason:"既有 <文件>，本任务只加 <子命令/断言>"}`，
     新建的写真实 `produces`（路径 + shape）。
   - `E_CREATED_COVERAGE` 6 条：`tests/fixtures/dispatch-once`、`tests/fixtures/note-inbox` 是
     **既有目录**（`Test-Path` 为真），不要动 `created`；给 T03/T04 各加一个
     `infrastructure` 交付物，`name` 写 `tests/fixtures/dispatch-once`（名字含 `/` 即被视为覆盖），
     `reason` 写清它是夹具不是模块。
   - `confirmation` 按：

     ```json
     "confirmation": {"by": "supervisor", "at": "<本稿写盘时刻 +08:00>",
       "capability_ref": "operator@2026-11-18T02:50+08:00:A1-continue-DRW-0011#milestone-override",
       "drawing_hash": "<重算值>"}
     ```

     重算：`py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0011.md'); print(drawing_hash(b))"`。
4. **真干跑**：新建 `dispatch/DRW-0011/dry-run.md`，写 `## rev2 干跑`：逐任务逐步骤记 `cmd`/`exit`/输出摘要，
   **16 步全跑**；旧命令失效就换当前等价命令并记录映射；缺口按 `G-1..G-n` 编号并逐条写处置
   （处置行不许出现「未决/待办/TODO/open」这类词），文件里必须出现 `rev2` 或 `drawing_hash` 前 8 位。
5. **自评审**：写 `dispatch/A1-DRW-0011/review-task-r1.md` → `codex exec --skip-git-repo-check
   -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist
   -o dispatch/A1-DRW-0011/codex-r1.md -`（提示从 stdin 传）；修到 **0 finding**（允许
   `pass-with-notes`，notes 非阻断）。评审者不跑测试套件。每轮提示与输出都要留档（`codex-rN.md`）。
6. **写评审记录** `reviews/DRW-0011.rev2.review.json`（`codist/review@2`、`type:"drawing"`、
   `mode:"delta"`、`stage` 由 `py -m codist.review check` 算出、`artifact.sha256`/`bytes_len` = md 文件字节、
   `pins` = prd rev33 + arch rev19、`coverage` = 全部 traces + 全部 task id、`exits` 记真实调用、
   `conclusion` pass 或 pass-with-notes），然后 `py -m codist.review check --type drawing --root .` 过。
   **记录一旦落盘，`drawings/DRW-0011.md` 与 `dispatch/DRW-0011/dry-run.md` 就不许再改一个字节。**
7. **自检**：`check --stage list` 0 finding；整仓（含 `.git`）拷到 `%TEMP%` 副本跑 `--stage full`
   验证注册门（**真仓库不许跑 full**）；全量套件退出 0。

## 硬规矩

1. 只可写 `drawings/DRW-0011.md`、`dispatch/DRW-0011/dry-run.md`、`dispatch/A1-DRW-0011/**`、
   `reviews/DRW-0011.rev2.review.json`；不碰其它图纸、`prd/`、`arch/`、`ledger/`、债务 JSON、
   `docs/PROGRESS.md`、别人的未跟踪文件。
2. 不注册、不写账本、不 Git（任何 git 写命令禁止）；`--stage full` 只在 `%TEMP%` 副本。
3. 不许把 red 改 green、不许删断言/删 case/删交付物/删 wiring 边。
4. 报告只在评审落盘后写；`gates.log` 只许工具追加。
5. 若必须改 ARCH/PRD 才能修 → 写 `blocked.md` 停下（F-04 已裁决：按 ARCH 机器块改图纸）。

## 证据（`dispatch/A1-DRW-0011/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.drawing check --stage list drawings/DRW-0011.md   > run\01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run\02-review-check.out 2>&1
py -m unittest discover -s tests -t .                          > run\03-unittest-all.out 2>&1
rem 副本 --stage full 落 run\04-full-copy.out；干跑逐命令落 run\dryrun\*.out
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：5 条 findings 逐条处置、`@7` 各批 finding 的清零过程与计数、
重钉 pin、`drawing_hash` 与 md sha256/bytelen、干跑步数与缺口处置数、评审轮数与最终计数、
全量测试计数、明确「没注册 / 没 Git / 没碰账本」。
