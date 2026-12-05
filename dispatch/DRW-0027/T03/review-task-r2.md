# DRW-0027 T03 自评审任务（R2 复审）

你是只读评审者。**严禁修改任何文件，严禁运行全量或单项测试套件**（只允许读文件、读 diff、读落盘收据与静态审查）。

## 审查范围（仅限本任务写集）

1. `src/codist/drawing_relations.py`（≤400 行上限）
2. `tests/test_dry_run_timestamp_gate.py`（≤200 行上限）
3. `tests/change_support.py`（仅对齐 `write_dry_run` 的默认干跑时间戳）
4. 落盘收据：`dispatch/DRW-0027/T03/run/01-red.out`、`02-c02.out`、`03-c03.out`、`04-c04.out`、`05-new-all.out`、`06-drawing-mods.out`、`07-gates.out`、`gates.log`。

## R1 逐条处置对照

| R1 编号 | 级别 | 处置状态 | 说明 |
|---|---|---|---|
| R1-F2 | P1 | **已修** | `drawing_relations.py::_registration_at` 区分「无 `confirmation`（或为 `None`，兼容未签草稿与旧单测）」与「已带 `confirmation` 但 `confirmation.at` 缺失/非法」；后者不再静默跳过，直接 fail-closed 报 `E_DRY_RUN_OPEN`（`severity="block"`）。已补单测覆盖无时区/非法分隔符/空串 `confirmation.at`。 |
| R1-F4 | P2 | **已修** | `_parse_at` 改为精确整数秒 + 去尾零小数串 `(whole_utc_seconds, frac_digits)`，消除 `fromisoformat` 6 位微秒截断；已补 `.0000001Z > .0000000Z` 阻断与 `.0000000Z == .000Z` 放行单测。 |
| R1-F5 | P2 | **已修** | 引入严格正则 `_ISO_AT`，只接受 ISO-8601 日期时间分隔符 `[Tt ]` 与明确时区 `[Zz]|[+-]\d{2}:?\d{2}`，拒绝 `2026-11-05X00:00:00Z` 等非标分隔符（`now` 抛 `ValueError`，干跑 `at:` 报 `E_DRY_RUN_OPEN` block）。已补单测。 |
| R1-F6 | P3 | **已修** | `test_dry_run_timestamp_gate.py` 改为断言 `code == ... and severity == "block"`，且合法早于/等于用例断言 `_dry_run_findings(...) == []`（同时排除 `E_DRY_RUN_MISSING` 与 `E_DRY_RUN_OPEN`）。 |
| R1-F1 | P1 | **合同冻结边界（转交督导，写集外）** | `src/codist/drawing.py`（1519/1519 行棘轮冻结）与 `CHECK_MODULES` 三参签名被 `drawings/DRW-0027.md` T03 `must_not` / `done_when.fail` 明令禁止修改。T03 不可越权改 `drawing.py`，将在 `report.md` 明确向督导 `propose` 后续接线修复。 |
| R1-F3 | P1 | **合同冻结边界（转交督导，写集外）** | `tests/test_drawing_relations.py:247,252`（`test_not_a_repo_drawing_skips_dry_run`、`test_different_repo_drawing_hash_skips_dry_run`）明文锁定 `_is_repo_drawing` 跳过行为，且 T03 `must_not` 禁止修改既有测试语义与 `drawing.py`。同样将在 `report.md` 明确向督导 `propose` 后续入口收敛。 |

## R2 核对重点

1. 验证 R1-F2 / R1-F4 / R1-F5 / R1-F6 四项写集内修复是否彻底、无新回归、无绕过边界（含负时间戳/1970 前、闰日非法日期、无时区、混合多条 `at:`、已注册 DEC-08 豁免、`change_support.write_dry_run`）。
2. 核对物理行数：`drawing_relations.py` ≤400、`test_dry_run_timestamp_gate.py` ≤200，无 D-CH21 AST 折叠技巧。
3. 核对 `dispatch/DRW-0027/T03/run/` 下 C-01（red）与 C-02/C-03/C-04（green）及回归收据是否齐全一致。
4. 明确区分「T03 写集内 findings」与「冻结边界（`drawing.py` / 既有锁定测试）需督导后续立项项」。

## 输出格式要求

1. 开头给出清晰计数行：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`（仅计 T03 写集内未闭环缺陷；若冻结边界项仍需提示，请单列「写集外冻结边界说明」，并明确说明 T03 写集内是否放行）。
2. 每条 finding 标注严重度、`file:line` 及 `drawings/DRW-0027.md` T03 的 `expect` / `must_not` / `done_when` 或 `prd/PRD-0001.md` `AC-197` 依据。
