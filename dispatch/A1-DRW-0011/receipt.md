# DRW-0011 rev2 收据

- 图纸：`drawings/DRW-0011.md`，`codist/drawing@7`，`revision=2`。
- `drawing_hash`：`1d8be3febe3028f1c5b5bad4a078db2379a11117cd9716470ca3c7f3d9cc2972`。
- md 文件字节：`48542` 字节，sha256 `41d794626245ca659cd4fdc0dd0912ed2ccfc16f39188d2a7c7459e3d545170f`。
- 评审记录：`reviews/DRW-0011.rev2.review.json`（`codist/review@2`、delta、`已出图未开工`、pass、0 findings）。
- 解冻授权：`operator.override` seq267，`operator@2026-11-18T02:50+08:00:A1-continue-DRW-0011#milestone-override`，
  `scope={drawing_id:"DRW-0011", revision:2}`。
- 注册：**督导执行**，`drawing.validated` seq268（`at=2026-11-18T03:33:06+08:00`，
  `drawing_hash=1d8be3fe…c2972`，`prd=rev33`，`task_ids=T01..T05`）；本 worker 未注册。

## 1. 5 条 rev1 findings 逐条处置

| # | 原问题 | 处置（落点） | 可复跑证据 |
|---|---|---|---|
| F-01 | 13 条 wiring 用 `--bogus` 代替断线负例 | 13 条边逐条有 `negative{cmd,expect_exit,error_code}` + `negative_case` 写清「断开哪条边 → 哪个拒绝码」；5 条入口边用参数负例，W-02/03/05/06 用死路/闭集外码行为探针，W-08/09 用已收口图派工（`E_SCOPE_FROZEN`，shared-by-design 说明），W-11 用重复 note（独占发布拒绝），W-13 用 `max_bytes=0` 输入校验；`--bogus` 不再出现在内部边 | `run/negatives.json`、`run/negatives/W-01..W-13.out`；13/13 退出码符合 |
| F-02 | T02 没有真实闭集外码反例 | T02 新增 C-03：`tests.test_flow_ladder.FlowCliFailureTest.test_ladder_failure_json_exits_two_and_keeps_machine_shape`（断言同一 CLI 入口退出 2 且 `issues[0].code=E_BLOCK_CODE_INVALID`）；同批进 `expected` X-03 与 `done_when.evidence` | `run/dryrun/T02-C-03.out`；`run/dryrun.json` |
| F-03 | 真值 note 的队列限制与 5 秒接手歧义 | T04 `must_not` 拆成两条：worker post 只落 inbox 与唤醒位、不进督导本轮 poll 队列；督导 poll 必须 5 秒内独立接手。AC-15 的人工断言照此改写（X-04） | 图纸 `/tasks/3/must_not/0..1`、X-04 |
| F-04 | 图纸允许 service→io，与 ARCH rev19 机器块冲突 | `layers.service.may_depend_on=["domain"]`、`must_not_depend_on=["cli","io"]`；13 条边无 service→io。ARCH 未改 | `run/01-check-list.out`（ARCH pin 门通过） |
| F-05 | 「原子 rename」与实现的 `os.link` 漂移 | D-01/D-03/X-01/concurrency/module responsibility 全文改为 `os.link` 原子发布；全文不再出现「原子 rename」 | 图纸全文；`build_rev2.py` 的 F-05 断言 |

## 2. `@7` 迁移：每批 finding 计数

| 批 | 做法 | findings | 组成 |
|---|---|---|---|
| 0 | 督导探针（只改 schema/revision） | **83** | `E_STEP_INTENT` 48、`E_WIRING_NO_NEGATIVE_CODE` 13、`E_DELIVERABLE_INDEX` 8、`E_CREATED_COVERAGE` 6、`W_WIRING_NEGATIVE_REUSED` 5、`E_PRD_HASH_MISMATCH` 1、`E_ARCH_STALE` 1、`E_PLACEHOLDER_MISSING` 1 |
| 1 | 一次写入 rev2：pins、layer、13 条 negative、17 步三件套、交付物索引、夹具覆盖 | **13** | `E_PRD_HASH_MISMATCH` 5（traces.prd 未随图钉）、`E_STEP_CONSUMES_BEFORE_PRODUCE` 4（测试交付物误用 produces）、`E_TYPE_MISMATCH` 2（fixture kind 不在闭集）、`E_DRY_RUN_OPEN` 1、`E_PLACEHOLDER_MISSING` 1 |
| 2 | traces.prd 统一 rev33；测试交付物改 `infrastructure`；夹具 kind 改 `artifact` | **2** | `E_DRY_RUN_OPEN` 1（rev1 干跑记录）、`E_PLACEHOLDER_MISSING` 1（rev2 评审记录） |
| 3 | 写 rev2 干跑（17 步 + 13 负例 + G-1…G-8） | **1** | `E_PLACEHOLDER_MISSING` 1 |
| 4 | 两轮 codex 自评审后落评审记录 | **0** | `check --stage list` exit 0 |

机器命令：`py -m codist.drawing check --stage list drawings/DRW-0011.md`（`run/01-check-list.out`，
最终 `pass` / exit 0）。原始探针留档在 `dispatch/A1-DRW-0011/probe-rev2.json`，本轮的中间探针在
`run/probe-1.json`、`run/probe-2.json`、`run/probe-3.txt`。

## 3. 上游 pin 重钉

| 字段 | 值 |
|---|---|
| `prd.rev` / `prd.hash` | 33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| `architecture.arch` | `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}` |
| 5 个任务的 `traces.prd` | 同步 rev33 / 同一 hash（批 1 的 5 条 `E_PRD_HASH_MISMATCH` 由此清零） |

## 4. 干跑

- `dispatch/DRW-0011/dry-run.md` 的 `## rev2 干跑`：**17 步全部实跑，17/17 与 `run.expect_exit` 一致**。
- **13 条 wiring 负例全部实跑，13/13 退出码符合**；W-08/W-09 跑完后夹具账本仍只有一条
  `drawing.closed`，成对事件数为 0。
- 缺口 **G-1…G-8 全部逐条处置**；`_gaps`/`_dispositions` 实测：8 个编号唯一、8 行处置、
  0 条命中 `未处置/待定/TODO/open`。
- 证据：`run/dryrun.json`、`run/dryrun/*.out`（17 个）、`run/negatives.json`、
  `run/negatives/*.out`（13 个）、`dispatch/A1-DRW-0011/neg/closed-drawing/**`。

## 5. 自评审

| 轮 | 提示 | 输出 | 结论 | 计数 |
|---|---|---|---|---|
| r1 | `review-task-r1.md` | `codex-r1.md` | pass-with-notes | P0/P1/P2 = 0/0/0；2 条 P3（证据路径、并行会话噪声） |
| r2 | `review-task-r2.md` | `codex-r2.md` | **pass** | P0/P1/P2/P3 = 0；两条 P3 均确认已消除 |

两轮命令均为 `codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C <repo> -o <out> -`（exit 0）。
评审者未跑测试套件、未改文件。**最终 0 finding**。

## 6. 自检与全量套件

| 门 | 命令 | 结果 |
|---|---|---|
| list | `py -m codist.drawing check --stage list drawings/DRW-0011.md` | exit 0，`pass` |
| review | `py -m codist.review check --type drawing --root .` | exit 0，`records=ok` |
| full（隔离副本） | `%TEMP%\codist-drw11-full` 上 `check --stage full --json` | exit 0，**0 findings**（`run/04-full-copy.out`） |
| 全量套件（本轮最后一批，基线更新前） | `py -m unittest discover -s tests -t .` | 3038 tests，**2 failures + 1 error**：1 条持久（已在下面修复）+ 2 条并发锁瞬态；`run/03-unittest-all.out`。全量由督导复跑 |
| 注册后基线（e2e） | `py -m unittest discover -s tests -p "test_contract_e2e.py" -t .` | **Ran 14 tests，OK，exit 0**（`run/07-contract-e2e.out`） |
| 注册后基线（review record） | `py -m unittest discover -s tests -p "test_review_record.py" -t .` | **Ran 14 tests，OK，exit 0**（`run/08-review-record.out`） |

### 全量套件失败的归因（`run/03-unittest-all.out`、`run/06-current-attribution.out`、`run/07-post-register-attribution.out`）

- **1 条持久（已按督导指示修复）**：`tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings`。
  该测试把当前工作树过滤成「PRD rev17 世界」，rev2 钉 rev33 被过滤掉，`codist.dispatch` /
  `codist.flow_model` / `codist.note` 在 rev17 世界里没有生产者（E_DELIVERABLE_NO_REQ）。
  按督导 03:33 后的指示：新增 `drawings/archive/DRW-0011.rev1.md`（`git show HEAD` 逐字节，
  `35848` 字节，sha256 `3be0224e…32bf`，rev1/@6/PRD rev17/ARCH rev3），并在
  `tests/test_review_record.py` 拷完 drawings 后把 rev1 快照复原成 `root/drawings/DRW-0011.md`
  （断言未改）。过滤跑 `test_review_record.py`：**Ran 14 tests，OK，exit 0**
  （`run/08-review-record.out`）。
- **1 条基线更新（督导改）**：`test_contract_e2e.test_first_line_matches_entrypoint` 的
  historical 名单从 2 张改 1 张、删 `DRW-0011`；过滤跑 `test_contract_e2e.py`：
  **Ran 14 tests，OK，exit 0**（`run/07-contract-e2e.out`）。
- **2 条瞬态**：`test_contract_e2e.RealRepoE2ETest.test_two_drawings_pass` 与
  `test_m5_gates.GatesTest.test_plan_check`，都报 `E_LEDGER_BUSY`（并行会话持锁）；无并发
  写者时单独重跑均通过。全量套件由督导跑，本 worker 只跑 07/08 两个过滤文件。
- 更早两次全量运行（`03-unittest-all.early.out` 注册前 10 条、`03-unittest-all.mid.out`
  注册瞬间 3 条）的失败已逐条归因：未注册期间的 registry/派生面不一致随 seq268 注册与
  并行测试更新转绿；`docs/PROGRESS.md` 的 `E_PROGRESS_STALE` 随重派生转绿；`test_drawing_arch_pin`
  的失败对象是 DRW-0004（并行 A① 会话）。**没有一条是 rev2 的代码/图纸回归。**

## 7. 登记项（不是 finding，留给督导）

`E_FLOW_DEAD_END`/`E_BLOCK_CODE_INVALID` 在 `src/codist/flow_model.py` 里真实存在，但不在
`code_registry.KNOWN_REJECT_CODES`；`note.py` 没有 E_* 码表。@7 的 `negative.error_code`
只能写已登记码，所以 W-02/03/05/06 的行为命令断言真码、`error_code` 取 `flow.py` 的
`E_USAGE` 作登记占位；W-11/13 取同义登记码 `E_ID_DUPLICATE`/`E_FIELD_OUT_OF_RANGE`。每条
`negative_case` 写明真码与命令实际拒绝文本。把 flow/note 码表并入 `code_registry` 要改
`src/codist/*`，不在本轮写权内。

## 8. 边界

- **本 worker 没有注册**：真实仓库没有跑 `--stage full`，没有写账本/registry；注册由督导完成
  （`drawing.validated` seq268）。隔离副本 `--stage full` 在注册前后各跑一次，均 exit 0 /
  0 findings（`run/04-full-copy.out` 留档为注册后那次）。
- **没有 Git 写命令**；只用 `git status --porcelain` 做过只读核对。
- **没碰账本**：`ledger/` 一字未写；seq267 的 `operator.override` 与 seq268 的注册事件都是
  督导写入的既有事实。
- 写入面：`drawings/DRW-0011.md`、`dispatch/DRW-0011/dry-run.md`、`dispatch/A1-DRW-0011/**`、
  `reviews/DRW-0011.rev2.review.json`；督导 03:33 指示后追加
  `drawings/archive/DRW-0011.rev1.md` 与 `tests/test_review_record.py`（rev17 世界复原三行，
  断言未改）。未写 `prd/`、`arch/`、已注册的 `drawings/DRW-0011.md`、其它图纸、债务 JSON、
  `docs/PROGRESS.md`；`gates.log` 未手工写入。`docs/PROGRESS.md`、
  `tests/test_contract_e2e.py`、`tests/test_drawing_arch_pin.py`、`drawings/DRW-0011.rev2.json`
  的改动来自督导/并行会话或注册工具。
- 评审记录落盘后，`drawings/DRW-0011.md`（sha256 `41d794…170f`）与
  `dispatch/DRW-0011/dry-run.md`（sha256 `18e91c7c…01f6c`）未再改动一个字节。
