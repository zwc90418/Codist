# T3-FIX2 独立只读复审（r2）

仓库 `F:\codist`。只读，不改文件，不跑全量套件，不改 Git。

## 输入

- 上一轮评审原文：`dispatch/M7B/T3-P0/review/codex-r3.md`（4 P1 / 2 P2）
- 本轮回执：`dispatch/M7B/T3-FIX2/report.md`
- 改动文件：`src/codist/impact_cone.py`、`impact_cone_inputs.py`、`impact_points.py`、`arch_impact.py`、`tests/test_impact_cone.py`
- 真实记录：`arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json`

## 必须核对

1. `ledger_seq` 必填、不可回退；缺省必须拒。
2. 旧正文不可用时必须读带 `scope` 的快照；取不到判 `degraded_unknown`。
3. 同组件模块固定点迭代是否真的追踪消费者；`plan#main → DRW-0001/T06` 是否有实跑证据。
4. `record --write` 是否接受显式里程碑、写前执行消费者 `verify_content`；真实 `check --pair` 是否 0。
5. P2：非 T0 对 `@1/rev1` 原地覆盖必须拒；`423 != 402` 的 21 项差异必须单列。
6. 行数与写集：三模块 ≤300/200/350，`arch_impact` 净增 ≤0；不得越界到 T0/T2 文件。

## 输出

按 P0/P1/P2/P3 分组，逐条给 `file:line`、证据、最小修法。最后一行 `P0=n P1=n P2=n P3=n`，并给 `CONCLUSION: pass|pass-with-notes|fail`。
