# 任务：起草 DRW-0057 rev3 候选（scope amend：加 T06 豁免契约 / T07 裁决契约）

你是图纸起草者。只写**两个**文件：

- `dispatch/DRW-0057/DRW-0057.candidate3.md`（rev3 候选正文 + 机器块）
- `reviews/DRW-0057.rev3.placeholder.json`（用 `codist.review_placeholder.make_placeholder` 生成，不许手写 `prompt`）

**不要**改 `drawings/DRW-0057.md`、不要改任何源码或测试、不要注册、不写账本。rev2 已注册（`drawing.validated` seq 1534，`drawing_hash=62dfc70b…`），你的候选是 **rev3**，`--of 2`。

## 0. 先读

1. `drawings/DRW-0057.md`（现行 rev2，含 T01–T05；T05 是"修 T01 打红的既有契约"的 repair 任务）。
2. `prd/PRD-0001.md` 机器块：`REQ-185` / `AC-211`（6 例）、`REQ-188` / `AC-214`（5 例）。用例命令**逐字照抄** `verify.cases[].cmd`。
3. `docs/plan.milestones.json`（rev37：REQ-185 / REQ-188 已归 M10A）。
4. `arch/ARCH-0001.md`（rev59）、`arch/ratchet.json`。
5. `src/codist/ledger_core.py`（`EVENT_TYPES` / `allowed_roles`）、`src/codist/ledger_shapes.py`（`SHAPES`）、`src/codist/closure.py`、`src/codist/drawing.py`、`src/codist/review_debt.py`、`src/codist/supervisor_authority.py`。

## 1. 要加的两个任务

### T06（`kind=build`）：REQ-185 性质豁免契约 —— AC-211 六例

- 交付面：`evidence.waived` 事件登记（`ledger_core.EVENT_TYPES` + 角色表 + payload 校验）、`ledger_shapes.SHAPES` 深形状、以及**消费者**：`closure` 报告单列（不计 verified）与 `drawing` 消费（注册/关图门）。
- 写集（每个文件都要在 `declarations.writes` 与 `modified[]/created[]` 里给理由）：`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/closure.py`、`src/codist/drawing.py`、**新建** `tests/test_m10_waiver.py`。
- 步骤：六条 `expect` 各点名 `AC-211/c1`…`/c6`，`run.cmd` 用 PRD 原命令（`{python} -m unittest tests.test_m10_waiver.Waiver.*`）。

### T07（`kind=build`）：REQ-188 gate 裁决契约 —— AC-214 五例

- 交付面：`ledger_shapes` 为 `finding.adjudicated` 增显式 `schema=finding.adjudicated@2` 的 gate 分支（必填 `source=gate`、`code`、`ruling`、`reason`、`artifact{kind,id,rev,hash}`，**不伪造 `fid`、不新开事件**）；不可裁决闭集；`gate_wrong` 待办（owner + 到期日，同码 3 次升级）与 `review_wrong` 校准；v1 行为不变（golden fixture）。
- 写集：`src/codist/ledger_shapes.py`、`tests/test_m10_adjudication.py`（新建），外加你在代码里**确认过**的裁决消费方（例如 `src/codist/closure_model.py` / `src/codist/drawing.py` / `src/codist/review_debt.py`）——**只写成真实存在的消费者，并在 `modified[].reason` 里指出行号**。
- 步骤：五条 `expect` 各点名 `AC-214/c1`…`/c5`。

## 2. 结构硬约束（校验器真会拒，我踩过）

1. **scope**：`scope.req_refs` 追加 `REQ-185`、`REQ-188`；`scope.ac_refs` 追加 `AC-211`、`AC-214`。别的条目一条不动。
2. **认领的每个 AC，其所有 case 必须在某个 step 的 `expect` 文字里被点名**（`AC-211/c1`…`/c6`、`AC-214/c1`…`/c5`），漏一条 = `E_AC_CASE_UNPROVEN`。
3. **step 的 `run.cmd` 只能引用本图 `created` 或 `modified` 过的测试文件**，否则 `E_CREATED_COVERAGE`。
4. **每个任务必须声明 `authority_of`**，值必须是 `architecture.wiring[].to` 里真实出现的 `模块id#符号`，且该模块在 `architecture.modules` 有条目（`id/layer/path_prefix/responsibility/change_reason`）。否则 `E_AUTHORITY_EMPTY` / `E_ORPHAN_AUTHORITY` / `E_WIRING_UNREACHABLE`。
5. 每个新任务要配 **一个入口** `EP-xx`（`kind=test`、`created_by`、`invoke`、`auth="none"`、`limits.timeout_s`、`resolution_by: []`、`e2e{cmd,expect_exit}`）与 **一条 wiring**（`id/from/to/e2e/negative{cmd,expect_exit,error_code}/negative_case`）。已用编号：EP-01…EP-05、W-01…W-05，请从 **EP-06 / W-06** 起。
6. **行数天花板（`arch/ratchet.json` 锚，超了必须停并报）**：`ledger_core.py` 1104（现 1039）、`ledger_shapes.py` 580（现 521）、`closure.py` 1476（现 1360）、`drawing.py` 1650（现 1567）、`closure_model.py` 906（现 842）、`review_debt.py` 1985（现 …）、`test_*` 不计。
7. `revision` = 3；`confirmation` = `{"by":"supervisor","at":<now>,"capability_ref":"operator@2026-12-01T13:39+08:00:ac223-contract-forward#DRW-0057-rev3","drawing_hash":<新哈希>}`。
8. `milestone` 仍是 `M10A`；`prd` pin 仍是 rev52（哈希 `8b10072b…`）。

## 3. 自验（必须做）

```powershell
$env:PYTHONPATH='F:\codist\src'
py -X utf8 -m codist.drawing amend --reason scope --of 2 --json dispatch/DRW-0057/DRW-0057.candidate3.md
```

反复改到输出 **`[]`**。把最后一次输出与 `drawing_hash` 贴进回执。（`amend` 不接 `--apply` 时只校验；**不要**加 `--apply`，注册由督导做。）

## 4. 回执 `dispatch/M10/drw0057-rev3-author-report.md`

写：两个任务的写集怎么定的（每个文件的行号依据）→ authority / 入口 / 接线 → `amend` 最终输出（`[]`）与 `drawing_hash` → 行数预算表（现值 vs 锚）→ 你发现我给的写集与代码不符的地方（**必须报，不许自己扩**）。
