rev16 两条 P2 已修复，回执见 `dispatch/DRW-0049/T04/report-r6.md:1`（`STATUS: done`）。

- `headroom` 只读一次账本，按文件查分配。`400 → 405` 的分配在 400 / 401 / 405 行时，实测 `remaining` 为 **5 / 4 / 0**，`default_remaining` 均为 **200**。
- `E_CONFIG` 已登记进拒绝码闭集并同步文档。负例现在断言结构化返回码为 `E_CONFIG`，`E_TYPE_MISMATCH` 只在消息中检查。图纸与 `W-11` 未改，留待 rev17 翻绑定。
- 十条指定证据命令均通过，共 221 项测试。实仓 `ledger_core` 为 **1104/1170**，余额为 **66 / 200**。账本哈希不变，未运行评审或启用宿主 Goal。