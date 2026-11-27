未发现阻断 AC-177 或绕过教学债清零的 P0/P1。原两条 P1 均已修复，两条 P2 中仅余 RUN10 撞墙计数的取证缺口。

- `check` 和 `confirm` 均透传 `now`。`waived` 要求操作员授权格式匹配且 `expires_at > now`。缺授权、恰好到期或已过期均产生 `E_REVIEW_DEBT_SHAPE` gap。[豁免判定](F:/codist/src/codist/teaching.py:156) · [到期边界用例](F:/codist/tests/test_worker_contract.py:3773)
- `baseline=false` 时，同一运行 ID 即使填入两份不同计数也会被拒。教学债缺 `owner`、`due` 或 `status` 均返回 `E_REVIEW_DEBT_SHAPE`。[同运行负例](F:/codist/tests/test_worker_contract.py:3739) · [缺字段断言](F:/codist/tests/test_worker_contract.py:3753)
- r2 日志记录 AC-177/c1–c4 均退出 0，M6 夹具缺口 0、退出 0。M7 集成用例验证教学 gap 只进入 `findings` 和 `gaps`，证据清单、摘要和工作树快照均保持一致。[r2 收据](F:/codist/dispatch/DRW-0021/T05/receipt.md:61) · [M6 日志](F:/codist/dispatch/DRW-0021/T05/run/r2-C-03-M6.out:2) · [隔离断言](F:/codist/tests/test_worker_contract.py:3808)
- **P2**　`f64c9d1` 的提交说明与历史日志均记载 3220 项测试、结果 OK、跳过 2 项。`wall_hits=0` 仍只注明“沿用 RUN10 原记录”，缺少可独立复核该计数的来源。补上原始撞墙记录的位置即可关闭此项。[RUN10 基线](F:/codist/dispatch/C10-M7/RUN10.json:10) · [历史日志](F:/codist/dispatch/C10-M7/T01/run/18-full-suite.out:113)

REVIEW: pass