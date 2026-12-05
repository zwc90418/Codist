**T04 rev13 实现已落地，验收仍阻塞。** 回执：`dispatch/DRW-0049/T04/report-r3.md:1`。

追加和按事件顺序回读都直接调用 `ledger_core` 的纯规则；`arch_headroom` 只做薄委派，保留原错误语义。三条反例、委派一致性、快照篡改和跨段回放均通过。未发现越层导入或新增依赖环。

- **闭集测试：** 两条写集外断言仍固定旧基线。实测只新增 `arch.module.provisional`，45 → 46，无删除。需授权更新 `tests/test_arch_schema_versions.py:150` 和 `tests/test_ledger_core_closure.py:158`。
- **ARCH 增长门禁：** seq 1459 的 `from=1046` 高于注册锚点 1039，被现行规则跳过；有效上限仍是 1052，低于实测 1070。需督导按现行流程补一笔与锚点相容的有效额度。

未写实仓账本、ARCH、白名单或 Git，未运行评审或宿主 Goal。