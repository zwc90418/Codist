**P1**

- `first_claim_prd` 改变了旧行为。旧 `load_prd` 会从首个 `codist-prd` 围栏直接取 JSON，即使文档存在 parser findings。现在 `first_claim_prd` 要求 `findings` 为空，见 `src/codist/plan_inputs.py:21` 和 `src/codist/plan_inputs.py:27-30`。例如带 BOM 的单块 PRD，或含两个机器块的 PRD，旧路径会返回首块，新路径会返回 `None`。这会使 `manual_ac_ids` 抛出 `ValueError`，并使 `repo_capability_claims` 丢失全部 PRD claims，见 `src/codist/checklist.py:602-607` 和 `src/codist/checklist.py:1047-1052`。旧行为仍可由 `src/codist/plan_inputs.py:35-48` 对照确认。

- 新增依赖使用 `importlib.import_module`，见 `src/codist/checklist.py:14-30` 和 `src/codist/review_model.py:17-26`。`checklist_inputs`、`review_inputs` 及相关输入模块没有反向导入 `checklist` 或 `review_model`，没有真实循环需要绕开。ARCH 静态门只识别 `Import` 和 `ImportFrom`，运行时字符串导入不可见，见 `arch/ARCH-0001.md:403-407`。这会隐藏 gates/review 到 io 的依赖边，应该改为显式导入。

**P2**

- 72 项定向测试的命令没有包含 `tests.test_manual_milestone`。因此没有覆盖本轮实际改变的 `manual_ac_ids` 分支，尤其是 PRD 不可读、缺 `verify`、缺 `acceptance` 和非字符串引用等失败路径，见 `tests/test_manual_milestone.py:154-164` 和 `tests/test_manual_milestone.py:195-208`。`03-*` 与 `04-*` 收据只证明真实仓库当前 happy path 输出逐字一致，不能证明上述迁移分支等价。

- 其余核对项未发现独立问题。AST 两遍读取、排序、顶层 `main`、异常映射、drawing 精确匹配、manual 的 UTF-8 行为、`source_paths(root=None)` 回退路径和 review 的文本读取均保持。`06-arch-after.out:1-8` 只有预期的两条 `E_ARCH_MODULE_UNMAPPED`，以及既有的 5 条 ratchet warning 和 1 条 budget warning。

REVIEW: block