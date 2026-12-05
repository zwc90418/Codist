# DRW-0012 / T06 收据：变更与依赖

- 图纸：`drawings/DRW-0012.md` rev1（已注册，`codist/drawing@6`）
- PRD：`PRD-0001` rev17（`prd.hash` 见机器块）；ARCH-0001 rev3
- scope：REQ-34 / REQ-35 / REQ-36 / REQ-38 / REQ-40；AC-44 / 50 / 51 / 52 / 53 / 56
- 施工轮：B4（施工会话不注册、不写账本、不提交 Git）
- 环境：Windows，Python 3.12，`$env:PYTHONPATH='F:\codist\src'`

## 1. 入口 e2e（C-01…C-06）

全部在 `F:\codist` 下真跑，命令与 exit code 逐条记录：

| id | 命令 | 观测 exit | 结果 |
|---|---|---|---|
| C-01 | `py -m unittest tests.test_change_dependency_e2e` | 0 | 7 tests OK：五个入口 e2e + 冻结→scope→跨图→amend→skip/resume 集成链 |
| C-02 | `py -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle` | 0 | 写出 `DRW-9002.rev2.json`、REGISTRY 多一条、`drawing.validated{reason:repair}`；rev1 字节不变 |
| C-03 | `py -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root .` | 0 | 候选稿 list 自检 pass |
| C-04 | `py -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle` | 0 | `drawing.closed DRW-9001 rev1` |
| C-05 | `py -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle` | 0 | `drawing.reopened DRW-9001 rev1` |
| C-06 | `py -m codist.drawing amend tests/fixtures/scope-change/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change` | 0 | rev2 + `drawing.validated{reason:scope}`；`scope_change.removed_refs` 为 `AC-02`、`REQ-02`，各带 to/approved_by/at |

> C-04 / C-05 会消耗 close-cycle 夹具的重开预算（REQ-39 默认 3）：跑完一组后该夹具
> 累计 2 次 `drawing.reopened`，再跑一组仍可（第 3 次），第 4 次按预算拒绝。夹具本身
> 由 `tests/test_change_dependency_e2e.py` 复制到临时根后重放，不依赖这串副作用。

## 2. 逐条 AC

### AC-44（REQ-34）已派发/已受理任务冻结 —— 机器结论 + 人工步骤

机器结论（exit 0，`tests.test_task_freeze`，15 tests）：

- `accepted_freeze` 纯函数对“删任务 / 换 id / 改 traces / 改 expected / 改 done_when.evidence”
  五类各自产出 `E_REVISION_DROPS_ACCEPTED`；未派发任务改动不报。
- 已受理任务的五类改法在真注册路径上都被拒，且拒绝后事件条数、`REGISTRY.json` 字节、
  全部 `*.rev*.json` 字节与拒绝前逐字相同（`NoArtifactOnRejectTest`）。
- 只改描述（id / traces / expected / evidence 不动）升版通过，rev1 产物仍在。
- 读不到上一版产物时 fail-closed（报 `E_REVISION_DROPS_ACCEPTED`，不拿工作树冒充）。

人工步骤（**未替签**，留给督导/操作员）：

1. 在任一张已派工的图上删一个已受理任务，再跑 `check --stage full`；
2. 预期观察：`E_REVISION_DROPS_ACCEPTED`、退出 2、`drawings/<id>.rev<n+1>.json` 不存在；
3. 恢复任务只改 `title`，再跑；预期通过、rev n 与 rev n+1 的产物并存；
4. 签字点：收据第 5 节。

### AC-50（REQ-38）repair 自动产出新 revision —— 机器结论 + 人工步骤

机器结论（C-02 exit 0；`tests.test_drawing_amend`）：

- rev1 已注册、T01 未受理的图上新增 `kind=repair` 任务 → `amend --reason repair --of 1`
  写出 rev2、REGISTRY 两条、`drawing.validated` 的 `reason` 为 `repair`；
- `DRW-9002.rev1.json` 字节不变；已受理 T01 的 `task_id`/`traces` 在 rev2 里逐字保留；
- 同一条 amend 重跑：不新增事件、不改字节（幂等）。

人工步骤：

1. 对一张已派过工的图加一个 repair 任务并 `amend --reason repair --of <n>`；
2. 预期观察：rev n+1 产物、REGISTRY 多一条、账本 `reason=repair`、rev n 仍在；
3. 签字点：第 5 节。

### AC-51（REQ-38）越界 repair 被拒 —— 机器结论 + 人工步骤

机器结论（`tests.test_drawing_amend` + 反例夹具）：

- repair 新任务的 traces 越出 scope → `E_AMEND_OUT_OF_SCOPE`（`bad-out-of-scope` 夹具
  CLI 退出 2，`E_AMEND_OUT_OF_SCOPE` 在 stdout 首行）；
- 动 scope → `E_SCOPE_FROZEN`（`bad-scope` 夹具）；动 milestone → `E_SCOPE_FROZEN`；
- 借 amend 加 `kind=build` 任务 → `E_SCOPE_FROZEN`（点名“只允许 repair / fix-only”）；
- 三种拒绝都不写新 revision。

人工步骤：

1. 让 repair 任务 traces 指到 scope 外的 REQ/AC，跑 amend；预期 `E_AMEND_OUT_OF_SCOPE`、无新 revision；
2. 改成动 scope 或 milestone，跑 amend；预期 `E_SCOPE_FROZEN` 且提示转操作员；
3. 签字点：第 5 节。

### AC-52（REQ-35）scope 增删与 removed_refs —— 机器结论 + 人工步骤

机器结论（`tests.test_scope_change_log`，13 tests + C-06）：

- 加 REQ-02/AC-02 并挂任务 → 通过，事件 `scope_change.added_refs=["AC-02","REQ-02"]`；
- 移出只被未派发任务引用的 REQ-02/AC-02 → 通过，`removed_refs` 每条含
  `ref/to/approved_by/at` 四段去向；
- 普通升 revision 只要 scope 真有增删，同样写 `reason:"scope"` 的范围记录（REQ-35
  的“每次变更留一条范围记录”不区分入口）；
- 缺 `removed_refs`、缺其中一段、虚报一条不在差集里的条目 → `E_AMEND_OUT_OF_SCOPE`
  （缺字段同时被结构层 `E_FIELD_MISSING` 拒）；
- 已受理任务仍 traces 已移出条目 → `E_SCOPE_FROZEN` 并点名该任务；
- `--reason scope` 也不能顺手删已受理任务（两种理由共用冻结门，AC-44）；
- 普通升 revision 悄悄缩 scope → `E_AMEND_OUT_OF_SCOPE`（`bad-missing` 夹具）。

人工步骤：

1. 给已动工的图加一个新 REQ 进 scope 并挂任务，跑 `amend --reason scope`；预期通过；
2. 把只被未派发任务引用的 REQ 移出并写去向；预期通过，事件里有谁批/增删/去向；
3. 把已受理任务引用的 REQ 移出；预期 `E_SCOPE_FROZEN`；
4. 签字点：第 5 节。

### AC-53（REQ-36）跨图依赖 —— 机器结论 + 人工步骤

机器结论（`tests.test_multi_drawing`，11 tests）：

- 同里程碑注册第二张图后，第一张图的任务可写 `depends_on: ["DRW-9005/T01"]` 并通过；
- 指到未注册图 → `E_DEPEND_UNKNOWN_DRAWING` 并点名 `DRW-9999`；目标任务不存在 → 同名码并点名 `T09`；
- 跨图写法指向本图 → `E_DEPEND_UNKNOWN_DRAWING`（提示改用本图 `Txx`）；形状非法 → `E_ID_FORMAT`；
- 跨图边参与全局环判定：`DRW-9002/T02 → DRW-9005/T01 → DRW-9002/T02` 报 `E_DEPENDS_CYCLE`；
- `plan_model.ready_tasks` 的就绪顺序由 `depends_on` 决定，`DRW-0002/T02` 依赖
  `DRW-9999/T01` 时 9999 先出（图号不参与排序）。

人工步骤：

1. 同里程碑注册第二张图；2. 让第一张图的任务依赖第二张图的 `T01`；预期校验通过、派工顺序按依赖；
3. 把依赖指向不存在的图；预期 `E_DEPEND_UNKNOWN_DRAWING`；4. 签字点：第 5 节。

### AC-56（REQ-40）skip/resume —— 机器结论 + 人工步骤

机器结论（`tests.test_skip_resume`，21 tests）：

- `task.skipped{kind:"superseded",superseded_by:"T07"}` → `retarget("T02") == "T07"`，
  下游边自动改指；`task.resumed` 复活 superseded → `SkipStateError`（出图时同一序列报
  `E_DEPEND_SKIPPED`，`bad-fold` 夹具 CLI 退出 2）；
- `deferred` + `task.resumed` → 回 `pending`、`task_id` 不变、离开 skip 表；`ready_tasks`
  里仍排在依赖之后（不插队）；
- 任何 revision 的 `depends_on` 指向 skipped 任务 → `E_DEPEND_SKIPPED`（`bad-skipped`
  / `multi-drawing/bad-skipped` 夹具）；superseded 的承接任务不存在同样报；
- `task.resumed` 已进事件闭集，能力表只给 supervisor；skipped/resumed 缺
  `capability_ref`/`reason`、superseded 缺 `superseded_by`、deferred 带 `superseded_by`、
  resumed 带 `kind` 都被 `ledger_core` 拒收（`bad-state` 夹具在账本读面被拒，退出 2）。

人工步骤：

1. 把 T02 标 superseded 并带 `superseded_by T07`；确认 T03 依赖自动改 T07；
2. 试着复活 T02；确认被拒；3. 把 T04 标 deferred 再 resume；确认回 pending、id 不变、
   没有插到队首；4. 出一张 `depends_on` 指向 skipped 任务的图；确认 `E_DEPEND_SKIPPED`；
5. 签字点：第 5 节。

## 3. 夹具

| 目录 | 内容 |
|---|---|
| `tests/fixtures/amend-cycle/` | EP-01 正例（rev1 已注册 + rev2 repair 候选）+ `bad-scope` / `bad-accepted` / `bad-missing-refs` / `bad-dependency` / `bad-unknown-drawing` / `bad-superseded` / `bad-out-of-scope` 七个反例根 |
| `tests/fixtures/scope-change/` | EP-05 正例（rev1 两个任务 + rev2 缩减候选带四段去向）+ `bad-missing` / `bad-no-record` |
| `tests/fixtures/multi-drawing/` | 两张同里程碑已注册图 + `bad-unknown` / `bad-skipped` |
| `tests/fixtures/skip-resume/` | 已注册图 + superseded/resumed 事件序列 + `bad-fold`（复活 superseded）/ `bad-state`（缺授权字段） |
| `tests/fixtures/task-freeze/` | 已受理 T01 的 rev1/rev2 + `candidates/{drop,rename,traces,expected,evidence}.md` |
| `dispatch/M3/B4/build-fixtures.py` | 以上夹具的生成器（`tests.change_support` 同源，可复跑） |

夹具账本只写临时/夹具根；真账本（`ledger/`）与本图、其它已注册图一个字节都没动。
`tests/change_support.py` 在临时根里真跑 `drawing.check_file` 注册 rev1，再派生候选。

## 4. 新增码 / 开关（能力基线待督导补）

新增 block 码（已登记 `drawing_codes.py` + `docs/DRAWING-CODES.md` §8.18 + 测试）：

- `E_REVISION_DROPS_ACCEPTED`（T01）、`E_SCOPE_FROZEN`（T04）、
  `E_AMEND_OUT_OF_SCOPE`（T04）、`E_DEPEND_UNKNOWN_DRAWING`（T03）、
  `E_DEPEND_SKIPPED`（T05）

新增 CLI 能力：`codist.drawing amend` 子命令 + `--reason`（`repair|scope`）、
`--of`、`--json`、`--strict/--no-strict`、`--root`。

`drawing.validated` 事件新增三个**可选**键（旧事件与幂等键不变）：
`reason`（`repair|scope`）、`scope_change{added_refs,removed_refs[]}`（范围记录）、
`milestone`（差集门的可信比较面；旧事件没有时退回 hash 对得上的已注册正文，
再没有就 fail-closed，不拿未核验索引冒充上一版）。判据见
`docs/DRAWING-CODES.md` §8.18。

`docs/capability-baseline.json` 按派工硬约束**未改**；`tests.test_code_capability_trace`
因此仍是红（差集正是上面 5 个码 + `cli:codist.drawing#amend` + `cli:codist.drawing#opt:--of`），
由督导统一补基线并更新冻结摘要。全量测试数见第 5 节。

## 5. 全量测试与签字点

- `py -m unittest discover -s tests`：**1797 tests**，1 failure = `test_code_capability_trace.
  BaselineMatchesEnumerationTest.test_baseline_is_exactly_the_current_inventory`（上面第 4 节，
  基线文件按派工约定不归施工会话改）。
- 与本图相关的套件全绿：`tests.test_task_freeze`(15) / `tests.test_scope_change_log`(16) /
  `tests.test_multi_drawing`(11) / `tests.test_drawing_amend`(20) / `tests.test_skip_resume`(31) /
  `tests.test_change_dependency_e2e`(7)。
- `py -m codist.drawing check --stage full drawings/DRW-0012.md --root F:\codist`：exit 0，pass。

人工 AC 签字点（施工会话**未**代签）：

| AC | 需签字人 | 签字位置 |
|---|---|---|
| AC-44 / AC-50 / AC-51 / AC-52 / AC-53 / AC-56 | supervisor（operator 代签需 capability_ref） | 本表下一行 |

签字：`__________`（by / at / capability_ref）
