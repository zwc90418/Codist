**已完成**

- 将 `checklist` 与 `review_model` 的读盘收敛到新增 `io` 模块，保留原解析顺序、异常映射和公开签名。
- 新增 `checklist_inputs.py`、`review_inputs.py`，并补充 `plan_inputs`、`drawing_inputs`、`drawing_readers` 的指定入口。
- `checklist.py` 当前 1177 行，`review_model.py` 551 行，`drawing_inputs.py` 309 行。
- 目标回归测试改前、改后均为 72 项通过。
- checklist 输出前后 85758 字节逐字一致，review_model 输出前后 1482 字节逐字一致。
- `arch check` 只新增预期的两条 `E_ARCH_MODULE_UNMAPPED`，未修改 ARCH。

**收据**

- 报告 `dispatch/C10-A1/report.md`
- 自评审任务 `dispatch/C10-A1/review-task-r1.md`
- 测试与输出收据位于 `dispatch/C10-A1/run/`
- 未写 Git。按任务硬规矩未嵌套执行 `codex exec`，外部只读复审留给督导发起。