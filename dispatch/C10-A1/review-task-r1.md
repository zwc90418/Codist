# C10-A1 只读评审（r1）

仓库根 `F:\codist`。评审 `checklist`（7 处）+ `review_model`（2 处）读盘迁移到 io 的首轮改动。
**只读**：不改文件、不跑全量、不写 Git。

## 改动范围

- 新增 `src/codist/checklist_inputs.py`、`src/codist/review_inputs.py`（预期组件/层：
  gates/io、review/io）。
- `src/codist/checklist.py`：plan/baseline/AST/drawings/PRD/manual 六类读取改经 io。
- `src/codist/review_model.py`：制品文本改经 `review_inputs`，plan 改经
  `plan_inputs.read_milestone_json`；`_machine_block` 改为消费文本。
- `src/codist/plan_inputs.py`：新增 `read_milestone_json`、`first_claim_prd`。
- `src/codist/drawing_inputs.py`：新增 `working_drawing_paths`。
- `src/codist/drawing_readers.py`：新增 `read_working_text`。

收据在 `dispatch/C10-A1/run/`；`arch check` 预期新增 2 条 `E_ARCH_MODULE_UNMAPPED`
（`checklist_inputs`/`review_inputs`，ARCH rev22 才登记）。

## 要挑的问题（逐条给结论 + 证据）

1. **行为等价**：`manual_ac_ids` 原来用 `plan_inputs.load_prd`（正则取第一个 `codist-prd`
   块，**不要求 findings 为空**），现在改成 `first_claim_prd`（要求 findings 为空）。这是否
   改变了“PRD 块有 findings 时”的行为？请给反例并判定 P 级。
2. **行为等价**：`repo_capability_claims` 原来的 `parse_prd_document` + `not findings` 与
   `first_claim_prd` 是否逐字等价（排序、只读 `prd/*.md`、异常口径）？
3. **AST 两遍**：`_cli_modules` 与 `enumerate_inventory` 的排序、顶层 `def main`、第二遍
   失败时仍保留模块能力、`root=None` 时退回源码目录——是否都与改前一致？
4. **异常口径**：`load_baseline` 的 `(None, 原因)` 与原文案是否保持（`read_baseline_json`
   的 OSError/ValueError 分支）？`registered_drawings` 的目录缺失/解析失败/跳过逻辑是否保持？
   `manual` 的 `OSError` → `([], [])`、非法 UTF-8 抛出是否保持？
5. **依赖形态**：`checklist.py`/`review_model.py` 用 `importlib.import_module` 动态导入
   新模块，是否只是为了绕开某个真实循环？如果不是，是否应改成显式 `from . import ...`
   （R2 依赖方向/可读性）？请给证据（是否存在 `checklist_inputs → ... → checklist` 的环）。
6. **新模块**：`checklist_inputs.source_paths(root=None)` 用 `__file__.parents[1]` 的退回
   路径是否与原 `CODIST_SRC` 完全一致？`read_working_text` 是否只是搬 I/O、没有吞异常？
7. **测试与差分**：`run/03-before/after-checklist.json`（85758 字节）与 `04-*review.json`
   （1482 字节）是否真的覆盖了改动分支？72 项 targeted 测试是否覆盖 `manual_ac_ids`
   的失败路径？有没有断言被弱化？
8. **ARCH**：新模块的 component/layer 是否与 `arch check` 的预期一致；有没有其它新增
   findings（除 2 条 `E_ARCH_MODULE_UNMAPPED` 与既有 5+1 条 warn）。

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
