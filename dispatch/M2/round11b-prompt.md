# 只读复审请求（第 11 轮复评 `round11b`：两条 P1/P2 修复后）

你是只读复审。仓库是当前工作目录（`-C` 已指到仓库根），**不要修改任何文件、不要写账本、不要联网取凭据**。
`{python}` 指本机 ≥3.12 的解释器；跑模块命令前设 `PYTHONPATH=<仓库根>/src`（仓库已装则不必）。
只读沙箱里做不了的事（例如需要临时目录/写文件的全量测试、`closure check`）请如实写"没跑"，不要把没跑说成通过。

## 背景

上一轮（`round11`）你判：**P0 = 0；P1 = 2**（① `DRW-0002` EP-11 残留；② `ref.reason` 放宽未限制为
更早/同里程碑）；**P2 = 1**（纯消费引用把**已填写的**非法 `resolution_by` 也一起跳过）。

本轮只修 ② 与 P2，①（EP-11）**不在本轮授权内**（要第 3 条 override，见
`dispatch/M2/round-2026-11-04d-blocked.md`），仍按“P1 残留”计。

## 改了什么

1. **P1 ②：`ref.reason` 只替代“更早或同里程碑”的依赖边**
   - 新增 `src/codist/drawing.py::load_milestone_ranks`：读 `docs/plan.milestones.json`，按 `after`
     做拓扑序（同层按声明序）；文件缺失/坏 JSON/`milestones` 非数组/前置成环 → 返回空表（不可证）。
   - `src/codist/drawing_selfproof.py::_milestone_order_problem`：没有依赖边、但有 `ref.reason` 时，
     要求**直接目标**与**引用链最终入口**两处都带 `milestone`、都在已确认划分里、且 rank ≤ 本图
     rank；任一不成立 → `E_ENTRY_REF_NO_DEPENDENCY`（失败方向是拒）。
   - 可信 view 现在带 `milestone`（`drawing._read_referenced_drawing`，只从**已注册且可信**的 md 机器块取；
     产物 json 里没有这个字段）。
   - 传参链：`drawing.check_file` / `drawing_audit.audit_drawing` → `validate_machine` →
     `drawing_checks.run_checks` → `check_references(milestone_ranks=...)`。
2. **P2：允许省略 ≠ 填了免检**
   - `check_references` 的纯消费分支现在只在 `resolution_by` 为 `None`/`[]` 时跳过；填了任何值都落回
     `_resolution_issue`，照老口径判类型、未知任务、重复、凑数。
3. **测试**：`tests/test_entry_relabel.py` 15 → **19** 条，新增/改写：
   - 同里程碑（M1 ← M1）无依赖边引用通过；
   - 引用**更晚**里程碑（M1 图引用 M2 入口）→ `E_ENTRY_REF_NO_DEPENDENCY`（含“更晚”文案）；
   - 目标 view 没带 `milestone` / 划分表读不到 → 拒（不可证）；
   - 纯消费引用里填 `resolution_by: 42` / `["T99"]` / `["T01","T01"]` → 分别
     `E_ENTRY_REF_CONFLICT` / `E_ENTRY_REF_RESOLUTION` / `E_ENTRY_REF_RESOLUTION`。
4. **文档**：`docs/DRAWING-CODES.md` §8.16 写清“能证明不晚于本图 + 不可证就拒 + 允许省略≠填了免检”。

## 请复核

1. 上面 ② 与 P2 是否真的修掉了？**有没有新的绕过口子**？（尤其：`milestone_ranks` 为 `None`/空表时的
   失败方向、直接目标与最终入口不一致时是否两处都判、`@4` 旧图是否完全不受影响）
2. 两条已注册图（`DRW-0002` rev23 引用 M1、`DRW-0003` rev15 引用 M1）在新规则下是否仍然 0 findings？
   它们的 `ref.reason` 是否仍在“更早/同里程碑”范围内？
3. `DRW-0001` 的 audit 是否仍是 **101** 条（红线：文件一字未动）？其它 7 张图是否仍 0？
4. `E_ENTRY_RELABELED` 是否仍只按“逐字同签名”判、且 `load_registered_entrypoints` 只收可信内容？
5. 新增/改动的测试是否真的覆盖了这两条（不是只覆盖 happy path）？

## 请跑的只读检查（能跑就跑，跑不了写"没跑 + 原因"）

```text
{python} -m codist.drawing audit drawings/DRW-0002.md --json
{python} -m codist.drawing audit drawings/DRW-0003.md --json
{python} -m codist.drawing audit drawings/DRW-0001.md --json
{python} -m codist.drawing check drawings/DRW-0002.md --stage list
{python} -m codist.drawing check drawings/DRW-0003.md --stage list
{python} -m unittest tests.test_entry_relabel
{python} -m unittest tests.test_entrypoint_reference tests.test_drawing_audit
```

## 输出格式

1. **结论**：你上一轮的两条 P1/P2 是否已处置；本轮 P0 / P1 / P2 数量；`DRW-0002` EP-11 是否仍算 P1 残留。
2. **逐条表**：上一轮 P1-②、P2 → 已修 / 未修 / 有残留 + 依据（路径或命令输出）。
3. **新发现**：等级、位置（文件:行）、最小复现、建议。
4. **没跑成的检查**与原因。
