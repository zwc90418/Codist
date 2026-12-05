**C6 已完成。** `arch check` 现在扫描真实 Python 导入；即使候选的 `violations[]` 为空，新增未登记或已过期的越层边也会被拒绝。已消失的基线边只告警。

- 实测 **49 条**越层边，全部纳入基线；`M3` 例外有效至 ARCH rev20（含），rev21 起阻塞仍存在的越层边。
- 真仓检查退出 **0**，无阻塞、无陈旧例外告警。五个隔离用例符合预期，**47 项定向测试通过**，四个新码均已登记。
- ARCH 工作稿只更新了 `G-ARCH-LAYER-SCAN`：「已接线，存量违反见 `arch/layers-allowlist.json`」。未注册或改动已注册快照，未修改 `DRW-0008`。

逐条导入及源码行号见 `dispatch/C6/receipt.md:20`，验收结果见 `dispatch/C6/report.md:1`。