**P0**　未发现。

**P1**

- **教学债可凭 `waived` 字段直接清零。** 教学门只检查 `due` 能否解析、`status` 是否属于已清状态。即使到期日早于收口日，也没有有效的操作员豁免，仍会放行。现有 c4 还把仅改状态的路径断言为成功。判据是按注入的收口时点核验到期与豁免，失效时产生 gap。见 [teaching.py:143](F:/codist/src/codist/teaching.py:143)、[P2 收口规则:1564](F:/codist/src/codist/review_debt.py:1564)、[图纸:1813](F:/codist/drawings/DRW-0021.md:1813)、[c4:3767](F:/codist/tests/test_worker_contract.py:3767)。
- **后续里程碑可以拿本次复跑与自身对比。** `baseline=false` 时只校验 `previous_run` 和 `previous_hits` 的类型。即使 `previous_run == run_id`，同一次运行填了两份不同的撞墙计数，也能通过。判据是这种材料必须产生 gap，两次不同运行的有效对比才可放行。见 [teaching.py:126](F:/codist/src/codist/teaching.py:126)、[图纸:1678](F:/codist/drawings/DRW-0021.md:1678)。

**P2**

- **W-16 的负例返回了错误的机器码。** 图纸指定教学债缺 `owner` 或 `due` 应返回 `E_REVIEW_DEBT_SHAPE`。实现返回 `E_FIELD_MISSING`，c4 断言的也是后者。因此 c4 的绿色回执不能证明 W-16 成立。见 [图纸:740](F:/codist/drawings/DRW-0021.md:740)、[teaching.py:142](F:/codist/src/codist/teaching.py:142)、[c4:3754](F:/codist/tests/test_worker_contract.py:3754)。
- **收据缺少可复核的 RUN10 基线来源。** 收据的“撞墙 12 次”指向测试夹具，c3 读取并打印同一组固定值。该记录证明基线格式可通过；图纸 D-04 还要求引用实际冷启动复跑的基线。见 [收据:46](F:/codist/dispatch/DRW-0021/T05/receipt.md:46)、[c3:3735](F:/codist/tests/test_worker_contract.py:3735)、[图纸:1759](F:/codist/drawings/DRW-0021.md:1759)。

其余重点已按代码与既有日志核对。M7 缺材料、非零踩坑缺增量、文档不存在或行号越界均有拒绝路径。M7 夹具通过真实 `closure.check` 验证了拒绝与放行，并比较了证据、摘要和文件快照。M6 回执记录退出 `0`。见 [M7 集成:3788](F:/codist/tests/test_worker_contract.py:3788)、[M6 回执:6](F:/codist/dispatch/DRW-0021/T05/run/C-03-M6.out:6)。

REVIEW: block