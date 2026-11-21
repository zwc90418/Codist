RUN10-FIX r4 已完成。`arch check` 和 `portability check --all` 均退出 0；架构门禁仅有允许的既有警告。

- `src/codist/teaching.py:1` 从 432 行压到 **398 行**，两种计数结果一致，修改前后 AST 指纹相同。
- `tests/test_worker_contract.py:3842` 不再触发 UNC 误报，传入的 Windows 反斜杠路径值和拒绝断言不变。
- Teaching 运行 8 项，worker contract 运行 178 项，均为 `OK (skipped=1)`。

报告见 `dispatch/RUN10-FIX/report-r4.md:1`，验证命令、退出码、行数和 SHA-256 见 `dispatch/RUN10-FIX/receipt-r4.md:1`。未改夹具或正式材料，未写 Git，未跑全量或嵌套 Codex。