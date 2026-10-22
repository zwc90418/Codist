propose(repair)：rev21 的规则③存在冲突，已停止实现。

证据：

- T01 的 `authority_of` 包含 `ledger_store#events`。
- W-18：`drawing#main → ledger_store#events`；W-19：`milestones#main → ledger_store#events`。
- 按“与 authority 符号直接相连那条边的另一端模块”，规则③会放行这两个文件，跳过 `import_only`，导致 `impl-line.diff` 退出 **0**；合同要求退出 **2**。

需明确 wiring 是否**仅沿 authority 符号的出边**判定，再继续施工。

Python **3.12.9**；基线 **334 条通过，退出 0**。未运行 Git，未修改文件。

T05 回执结束。