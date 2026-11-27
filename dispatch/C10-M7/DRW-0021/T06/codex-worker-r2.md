T06 r2 已完成，[收据](/F:/codist/dispatch/DRW-0021/T06/receipt.md:57) 保留 r1，并追加了五份验证日志。

- W-10 恢复 `Regression.test_c1`。移除临时 ARCH 中的 `submit` 后，doctor 报 `E_DOCTOR_MISSING` 并指向 `src/codist/submit.py`。整个 `Regression` 共 8 项通过。
- W-11 按图纸使用缺少 `drawing.rev` 的 `drawing.activated` 夹具。封套校验通过，`ledger verify --schema` 报 `E_LEDGER_SCHEMA` 并如期退出 2。[验证日志](/F:/codist/dispatch/DRW-0021/T06/run/r2-W-11.out:1)
- doctor 在含 `src/codist` 的根缺 ARCH 时报告缺失，轻量夹具仍通过。`doctor --skills` 列出五个模块，六个合同类共 88 项通过。
- 干跑模板明确由督导或工具仅写 `dry-run.md`，记录 `review=not_applicable`。评审和施工回执步骤仅适用于施工轮。[派工模板](/F:/codist/docs/DISPATCH-TEMPLATE.md:63)

本机 `py` 未登记解释器，验证直接使用 Python 3.12.9。

STATUS: done