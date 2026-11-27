# C10-A1 r2：修 P1 行为回归 + 恢复显式 import + 补 manual 测试

## 0. 背景

外层 astra r1 判 block，四条：

- **P1** `first_claim_prd` 改变了 `manual_ac_ids` 的旧行为（旧 `load_prd` 不要求 findings 为空）。
- **P1** `checklist.py`/`review_model.py` 用 `importlib.import_module` 动态导入新 io 模块；
  没有真实环，却让 ARCH 静态门看不到依赖边（ARCH 只认 `Import`/`ImportFrom`）。
- **P2** 72 项定向测试没含 `tests.test_manual_milestone`，没覆盖 `manual_ac_ids` 改动的分支。
- 其余核对项 astra 未发现独立问题。

## 1. 必改

1. **`manual_ac_ids` 恢复旧 loader**（`src/codist/checklist.py:` 约 L1100）：
   把 `prd = first_claim_prd(root)` 改回 `prd = load_prd(Path(root))`，保留原 `try/except`
   与错误文案；`load_prd` 仍在 `plan_inputs`（io），债务不受影响。
   `first_claim_prd` 继续只给 `repo_capability_claims` 用（它原本就是
   `prd_parse.parse_document` + `not findings`，逐字等价）。
   在 report 里写清这两处各自的旧实现对照。
2. **静态导入**：
   - `checklist.py`：删 `import importlib` 与三行 `importlib.import_module(...)`，改成
     `from . import checklist_inputs, drawing_inputs, drawing_readers`；
   - `review_model.py`：删 `import importlib` 与 `review_inputs = importlib.import_module(...)`，
     改成 `from . import review_inputs`（放在既有 `from . import plan_inputs, review_schema, review_store` 同一行或下一行）。
   - 若静态导入真的触发循环，**不要再用动态导入绕**：把冲突的共享常量/函数挪到
     `checklist_inputs`/`review_inputs`（io）或更底层模块，写进 report；并给出
     `python -c "import codist.checklist, codist.review_model"` 的收据。
3. **补 targeted 基线**：把 `tests.test_manual_milestone` 加进改动前/后命令，必须 OK；
   如它暴露 `manual_ac_ids` 失败路径差异，按旧行为修（不是改测试）。
4. 保持行数：`checklist.py` ≤1245、`review_model.py` ≤620、`drawing_inputs.py` ≤400；
   新模块 <400。

## 2. 证据（`dispatch/C10-A1/run/NN-*.out`，追加不覆盖）

- `07-manual-tests-before.out` / `08-manual-tests-after.out`：
  `{python} -m unittest tests.test_manual_milestone -v`（改前用 `git stash` 不允许——
  直接记录当前改后的结果，并用 `git show HEAD:src/codist/checklist.py` 对照说明旧 loader；
  如无法跑“改前”，在 report 里如实写）。
- `09-imports.out`：`python -c "import codist.checklist, codist.review_model; print('ok')"`，
  以及 `rg -n "importlib|import_module" src/codist/checklist.py src/codist/review_model.py`
  （应为空）。
- `10-targeted-after.out`：`tests.test_contract_checklist tests.test_review_model
  tests.test_code_capability_trace tests.test_capability_claim_binding tests.test_manual_milestone`
  → OK。
- `11-diff.out`：`git status --short` + `git diff --stat`（只应有 A1 相关文件）。

## 3. 交付

- 更新 `dispatch/C10-A1/report.md`：加“r2：P1/P2 修复”，列出静态 import、旧 loader 恢复、
  manual 测试结果、行数、`arch check` 仍只有 2 条 `E_ARCH_MODULE_UNMAPPED`；`STATUS: done`。
- 不写 Git；不跑整仓 discover；不嵌套 codex；不碰 ARCH/ledger/prd/drawings/docs。
