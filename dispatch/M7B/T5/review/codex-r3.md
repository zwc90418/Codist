**复审通过。** 基线确认为 `d29dbcc`。r2 残留的 3 项 P1 和 1 项 P2 advisory 均已闭环，原已闭环的 7 项未见回退。本次只读核对代码与落盘收据，未修改文件、未运行测试套件。

| 项目 | 核验结果 |
|---|---|
| P1-4 | F7a 的 ARCH 写入绑定了已声明的状态变更，两条 CLI 均从 `alt_remedy` 渲染并绑定索引 0、1。空引用有直接失败断言；明细收据记录了三步绑定，最后一步清除了 `E_IMPACT_HOLD` 和 `E_ALIGNMENT_REQUIRED`。见 `tests/test_gate_liveness.py:1520`、`dispatch/M7B/T5/liveness-report.json:1473`。 |
| P1-5 | F9 在过滤目标码**之前**校验退出码与诊断码：退出 3 必须含 `E_LEDGER_EMPTY`。原反例 `(3, "", "E_INPUT: missing file")` 现在抛出 `ProbeError`，合法空账本诊断仍被接受。见 `tests/test_gate_liveness.py:223`、`tests/test_gate_liveness.py:1746`。 |
| P1-8 | 两条被拒替换后，真实 `closure check` 计数为 0；合法替换写入同一隔离仓，经 `verified_events()` 回读核对 AC 对象及全部四字段，并检查全链验账退出码。随后 `check` 和 `confirm` 均断言 M1 为 1、M2 为 0。见 `tests/test_six_ac_tightening_e2e.py:813`、`tests/test_six_ac_tightening_e2e.py:840`、`tests/test_six_ac_tightening_e2e.py:874`。 |
| P2 advisory | 阶段二在 M1、M2 均确认收口后，对**同一在途根**再次执行 `prd_revision scan`，独立断言退出 0 且 `stale_drawings == []`，不再借用阶段一结果。见 `tests/test_six_ac_tightening_e2e.py:884`。 |

**契约与余量：** `src/codist/closure.py:1068` 的生产差异仅为新增按本里程碑 AC 过滤的替换计数，以及两项原计数的等价换行调整。既有计数、收口门禁和证据摘要逻辑未变。行数由 1439 降至 1436，距 1440 上限尚余 4 行。

**既有七项：** 扫描分类、占位修复不改候选字节、人工 remedy、真实快照缺失与篡改、已关闭图历史豁免、全量唯一已知红、里程碑确认双观察点均保留。收据分类为 `30 + 26 + 363 = 419`；F1–F9 全部零 override、终态活跃集为空。全量收据为 3454 项、3 项跳过、1 项失败；唯一失败仍是获准的 M6 已知红，并非全绿。见 `dispatch/M7B/T5/liveness-summary.json:2`、`dispatch/M7B/T5/full-suite.out:189`、`dispatch/M7B/T5/full-suite.out:364`。

P0=0 P1=0 P2=0 P3=0
CONCLUSION: pass