# C10-A1 只读评审（r2，增量）

仓库根 `F:\codist`。r1 判 block（P1：`first_claim_prd` 改变 `manual_ac_ids` 行为；P1：动态
`importlib.import_module` 隐藏依赖边；P2：缺 `tests.test_manual_milestone`）。r2 声称已修。
**只读**：不改文件、不跑全量、不写 Git。

## 相对 r1 的增量

- `checklist.py`：`manual_ac_ids` 改回 `load_prd(Path(root))`；删 `importlib.import_module`，
  改 `from . import checklist_inputs, drawing_inputs, drawing_readers`；
  `package_installed` 被移到 `checklist_inputs.package_installed`（原来在 checklist 里用
  `importlib.util.find_spec`）。
- `review_model.py`：改 `from . import plan_inputs, review_inputs, review_schema, review_store`；
  删动态导入。
- 新增 `tests.test_manual_milestone` 到 targeted 测试（88 项 OK）。

## 要挑的问题

1. **P1 是否真修好**：`manual_ac_ids` 是否恢复旧 `load_prd` 语义（不要求 findings 为空）？
   `repo_capability_claims` 继续用 `first_claim_prd` 是否与旧实现（`prd_parse.parse_document`
   + `not findings`）逐字等价？给出反例/证据。
2. **静态导入**：两处是否已无 `importlib.import_module`；是否有真实环被隐藏？给出
   `python -c "import codist.checklist, codist.review_model"` 与 grep 证据。
3. **`package_installed` 搬家**：把 `importlib.util.find_spec` 探测从 checklist 搬到
   `checklist_inputs`（io）是否必要？行为是否逐字一致（非法名、ImportError/AttributeError/
   ValueError）？这是否违反 R3（io 只做 I/O）？给 P 级与建议。
4. **P2 是否真覆盖**：`tests.test_manual_milestone` 是否覆盖 PRD 不可读、缺 verify/acceptance、
   非字符串引用等失败路径；88 项是否真的全绿。
5. **ARCH**：`arch check` 是否只有 4 条预期错误（2 `E_ARCH_MODULE_UNMAPPED` +
   2 `E_ARCH_LAYER_IMPORT_INPUT`，都因新模块未登记）与既有 5+1 warn；有没有其它新增。
6. **行数/范围**：`checklist.py` ≤1245、`review_model.py` ≤620、`drawing_inputs.py` ≤400；
   `git status` 是否只有 A1 相关文件。

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
