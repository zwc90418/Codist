# M7B T3 只读评审（r1）

只读 `F:\codist`；不改文件、不写 Git、不跑全量套件。T0 未注册/ T1/T2 既有失败不算 T3 代码缺陷，但 T3 不得借它们伪造 `@2` 通过。

## 输入

- 设计 §2.3、§3 T3、§4
- `dispatch/M7B/T3/prompt.md`、`draft-report.md`（若缺失记 P1）
- `dispatch/M7B/T3/run/*.out`
- 代码：`src/codist/impact_points.py`、`impact_cone_inputs.py`、`impact_cone.py`、`arch_impact.py`；记录 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`
- 测试：`tests/test_impact_cone.py`；既有 `test_arch_impact_diff`/`test_impact_prd_readonly`/`test_impact_matrix`/`test_layers`

## 必审

1. **行为保持**：`_channel_available`/`_point_hold`/`_gate_of` 抽取后四点位语义不变；既有测试不改；`arch_impact.py` 净增 ≤0。
2. **T0 @1→@2**：是否真升级同一路径；`cone.inputs[]` 是否覆盖 rev34→35 的 REQ-66/126/129；`three_defenses` 是否逐项覆盖 `second_order`；旧 `@1` 兼容是否只读、新 `@1` 是否拒。
3. **输入钉死**：`impact_cone.compute` 是否只接受显式清单；是否按 `(kind,id,rev,hash)` 排序；`sha256` 是否覆盖 inputs+结果；之后注册图纸/改源码是否不改哈希。
4. **一阶/二阶**：新增不进锥；旧∪新认领；两侧空才 `degraded_unknown`；二阶沿 wiring/produces-consumes/ref/depends_on/同组件/ADR；AST 只作 hint。
5. **强门**：`prd/arch register` 不因下游阻塞；新对修改/删除必须 `@2`；缺记录/sha 不符/二阶未答精确码退 2；`arch_impact.load_records` 接受 @1/@2，@1 不可新建。
6. **测试真实性**：5 项 `tests/test_impact_cone.py` 是否真实；记录后改源码/注册无关图仍 0；删除/无人认领/篡改；是否使用真实临时根或明确夹具；没有 `--no-strict`、mock 判定、未来码顶替。
7. **证据/行数**：`impact_points` ≤300、`impact_cone_inputs` ≤200、`impact_cone` ≤350；定向 151 结果与报告一致；全量失败归因诚实。
8. 有新 P0/P1/P2 给 `file:line` 最小修法；没有写 `P0=0 P1=0 P2=n P3=n`。不要建议重构。
