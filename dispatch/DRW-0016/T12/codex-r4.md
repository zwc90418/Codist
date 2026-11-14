P0: 0

P1: 1 — **独立 artifact 的 `scope` 值仍可绕过校验。**  
[review_checks.py:1540](/F:/codist/src/codist/review_checks.py:1540) 先检查原始范围非空，随后在 1548 行静默过滤非字符串项。其余输入合法时，`scope={"anchors":[123]}` 会通过非空检查，再变成全空范围，覆盖核对不产生任何拒绝项。应复用已有 `_scope_view` 拒绝坏项，并检查校验后的范围非空；补对应负例。r3 第一条尚未完全关闭。

P2: 1 — **正式证据与收据仍未更新。**  
[全量结果:75](/F:/codist/dispatch/DRW-0016/T12/run/90-unittest-all.out:75) 仍为 2842 项，[注册门结果:19](/F:/codist/dispatch/DRW-0016/T12/run/02-review-gates.out:19) 仍为 8 项；[收据:87](/F:/codist/dispatch/DRW-0016/T12/receipt.md:87) 仍写 2842 项、44 条未决拆分。修复后需由 worker 重跑正式命令、追加日志并更新收据。

其余重点复核：七字段缺项检查已接入；路径无报告回退；identity、哈希和长度比较已接通。`add_rows` 合并、新插入均防止未裁决争议变为 `closed/waived`，账本读取失败会拒写；拒绝注册先落债也经过该入口。未发现三处受控入口之外的生产核销写路径。

结论: **不可收口**

本轮仅静态只读复核，未运行测试套件、未改文件。