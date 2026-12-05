RUN10-FIX r3 已完成。`src/codist/teaching.py:271` 现在接受 `exit=N` 后的 ` | codes=...` 等尾随字段；仍拒绝空命令或缺少 `exit=` 的调用行，仍忽略注记和其他轮次。

`Teaching.test_c5` 验证了带 `codes` 的零与非零调用均被计入。RUN10 夹具经两种方法复算，仍为 **10 次调用、3 次非零**；绑定的 SHA-256 已更新。

Teaching（8 项）和 worker contract（178 项）均退出 0，各仅跳过同一个符号链接子用例。报告见 `dispatch/RUN10-FIX/report-r3.md:1`，测试输出与哈希见 `dispatch/RUN10-FIX/receipt-r3.md:1`。未改正式材料、未写 Git、未跑全量或嵌套 Codex。