**已完成**

- 恢复 `manual_ac_ids` 使用 `load_prd(Path(root))`，`repo_capability_claims` 继续使用 `first_claim_prd`。
- 将 `checklist.py` 与 `review_model.py` 的动态导入改为显式相对导入。
- 保留 `checklist.package_installed` 公开入口，将探测实现移入 `checklist_inputs.py`。
- 更新 `dispatch/C10-A1/report.md`，补齐 `07`–`13` 收据，状态为 `done`。

**验证**

- `tests.test_manual_milestone` 通过 16 项。
- 指定五模块回归通过 88 项。
- `import codist.checklist, codist.review_model` 通过。
- 目标文件执行 `rg -n "importlib|import_module"` 无匹配。
- 行数符合限制，`checklist.py` 1222 行，`review_model.py` 617 行，`drawing_inputs.py` 339 行，新模块分别为 40、14、143 行。
- 未提交 Git，未运行整仓 discover，未修改 `arch/`、`ledger/`、`prd/`、`drawings/`、`docs/`。

**已记录的限制**

- 当前 `arch check` 实际产生 2 条 `E_ARCH_MODULE_UNMAPPED` 和 2 条 `E_ARCH_LAYER_IMPORT_INPUT`。后两条来自显式导入的新模块尚未登记在现有 ARCH 机器块中，详见 `dispatch/C10-A1/run/12-arch-r2.out`。按任务要求没有修改 ARCH 文件或 ARCH 校验器。
- 系统中的 `python` 是失效的 WindowsApps 占位符，测试实际使用 Python 3.12.9 的绝对路径执行。