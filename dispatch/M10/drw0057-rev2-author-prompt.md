# 任务：起草 DRW-0057 rev2 候选（scope amend：加 T05 / T06 / T07）

你是图纸起草者。只写**一个**文件：`dispatch/DRW-0057/DRW-0057.candidate2.md`（rev2 候选）。不注册、不改 `drawings/DRW-0057.md`、不写账本、不改任何源码或测试。

## 0. 先读（按序）

1. `drawings/DRW-0057.md` —— 现行 rev1 正本（schema `codist/drawing@7`，5 个顶层段：`schema/drawing_id/revision/title/milestone/entry/prd/scope/tasks/architecture/forbidden/confirmation`）。**你的候选就是在这个 JSON 上加三个任务、扩 scope、补 architecture、改 revision 与 confirmation**。
2. `prd/PRD-0001.md` 机器块里的 `REQ-185` / `AC-211`（6 例）与 `REQ-188` / `AC-214`（5 例）——**用例命令必须逐字照抄 PRD 里 `verify.cases[].cmd`**。
3. `docs/plan.milestones.json`（rev37）：REQ-185 / REQ-188 已归 M10A。
4. `arch/ARCH-0001.md`（rev59）与 `arch/ratchet.json`。
5. `src/codist/ledger_core.py`（事件闭集 `EVENT_TYPES` 与角色表 `allowed_roles`）、`src/codist/ledger_shapes.py`（`SHAPES`）、`src/codist/closure.py`、`src/codist/drawing.py`。

## 1. 要加的三个任务

### T05（`kind=build`）：REQ-185 性质豁免契约 —— AC-211 六例

- 交付面：`evidence.waived` 事件登记（`ledger_core.EVENT_TYPES` + 角色表 + payload 校验）、`ledger_shapes.SHAPES` 深形状、以及**消费者**：`closure` 报告单列（不计 verified）与 `drawing` 消费（注册/关图门）。
- 写集（必须全部落在 `declarations` 与 `writes`）：`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/closure.py`、`src/codist/drawing.py`、**新建** `tests/test_m10_waiver.py`。
- 步骤：每条 `expect` 必须点名对应的 `AC-211/cN`（六条全点），`run.cmd` 用 PRD 里 `tests.test_m10_waiver.Waiver.*` 原命令。

### T06（`kind=build`）：REQ-188 gate 裁决契约 —— AC-214 五例

- 交付面：`ledger_shapes` 为 `finding.adjudicated` 增显式 `schema=finding.adjudicated@2` 的 gate 分支（必填 `source=gate`、`code`、`ruling`、`reason`、`artifact{kind,id,rev,hash}`，不伪造 `fid`、不新开事件）；不可裁决闭集；`gate_wrong` 待办与 `review_wrong` 校准；v1 行为不变（golden fixture）。
- 写集：`src/codist/ledger_shapes.py`、`src/codist/closure_model.py`（或你读代码后确认的裁决消费者，必须是真实存在且职责相符者）、**新建** `tests/test_m10_adjudication.py`。若消费者在 `drawing.py` / `review_debt.py`，按实际改，但每个文件都要在 `writes` 里给出理由。
- 步骤：五条 `expect` 各点名 `AC-214/cN`，`run` 用 PRD 原命令。

### T07（`kind=repair`）：修 T01/T02 打红的既有契约

只修、不加范围。写集：`src/codist/ledger_store.py`、`src/codist/drawing_rituals.py`、`tests/test_gate_decoupling.py`、`tests/test_m10_rituals.py`、`src/codist/supervisor_wake.py`（`_advance` 形参被删导致 `tests.test_p2_debt_gate:354` 报 `TypeError`）、**新建** `tests/test_m10_repair.py`。

三条步骤，命令只能用本图声明过的测试文件：

1. `{python} -m unittest tests.test_m10_rituals`（点名 `AC-219/c1`…`c5`）；
2. `{python} -m unittest tests.test_m10_repair tests.test_gate_decoupling`；
3. `{python} -m unittest tests.test_p2_debt_gate`（`_advance` 恢复 5 参，或改成既有调用点一致；**不许改 `tests/test_p2_debt_gate.py`**）。

T07 的 `expected` / `must_not` 要写明：不许删未来容差反例、不许改 `test_gate_decoupling` 基线常量、不许改 `test_m10_grant.py` / `test_m10_close_basis.py` / `test_plan_segments.py`。

## 2. 结构硬约束（这些是校验器真会拒的，我踩过）

1. **scope**：顶层 `scope.req_refs` 追加 `REQ-185`、`REQ-188`；`scope.ac_refs` 追加 `AC-211`、`AC-214`。
2. **认领的每个 AC，其所有 case 都必须在某个 step 的 `expect` 文字里被点名**（`AC-211/c1`…`/c6`，`AC-214/c1`…`/c5`）。漏一条 → `E_AC_CASE_UNPROVEN`。
3. **step 的 `run.cmd` 只能引用本图 `created` 或 `modified` 过的测试文件**，否则 `E_CREATED_COVERAGE`。T05/T06 的新测试文件要进各自任务的 `created`。
4. **每个任务必须声明 `authority_of`**，且该值必须是 `architecture.wiring[].to` 里真实出现的 `模块id#符号`，模块必须在 `architecture.modules` 里有条目（`id/layer/path_prefix/responsibility/change_reason`）。否则 `E_AUTHORITY_EMPTY` / `E_ORPHAN_AUTHORITY` / `E_WIRING_UNREACHABLE`。
5. 新接线同时要加**入口** `EP-xx`（`kind=test, created_by=<task>, invoke, auth="none", limits.timeout_s, resolution_by: [], e2e{cmd,expect_exit}`），每条 wiring 要有 `e2e` 与 `negative{cmd,expect_exit,error_code}`。
6. **行数天花板（`arch/ratchet.json` 锚，不许超）**：`ledger_core.py` 1104（现 1039）、`ledger_shapes.py` 580（现 521）、`closure.py` 1476（现 1360）、`drawing.py` 1650（现 1567）、`ledger_store.py` 413（现 402）、`drawing_rituals.py` 228（现 228）、`supervisor_wake.py` 400（现 396）。**超了就是停，不许写"另行申请"糊过去**——在回执里写清哪个文件要多少行。
7. `revision` 改 2；`confirmation` 用 `{"by":"supervisor","at":<now>,"capability_ref":"operator@2026-12-01T13:39+08:00:ac223-contract-forward#DRW-0057-rev2","drawing_hash":<新哈希>}`。

## 3. 验收你自己的产物（必须做，做不了就写清卡在哪）

```powershell
$env:PYTHONPATH='F:\codist\src'
py -X utf8 -m codist.drawing amend --reason scope --of 1 --json dispatch/DRW-0057/DRW-0057.candidate2.md
```

反复改到**输出 `[]`**（零 findings）。把最后一次输出与 `drawing_hash` 贴进回执。注意：

- `amend` 只做校验、不注册，可以反复跑。
- 占位文件 `reviews/DRW-0057.rev2.placeholder.json` 的 `prompt` 必须由 `codist.review_placeholder.make_placeholder` 生成（不许手写），`hash` 必须等于候选的 `drawing_hash`。

## 4. 回执 `dispatch/M10/drw0057-rev2-author-report.md`

写：三个任务的写集与 authority/入口/接线怎么定的 → `amend` 最终输出（`[]`）与 `drawing_hash` → 行数预算（每个文件的现值与锚）→ 你在读代码时发现的、与我给的写集不一致的地方（**必须报，不许自己扩**）。
