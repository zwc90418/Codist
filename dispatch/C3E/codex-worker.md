**C3E 已完成。** `arch/REGISTRY.json:1` 已从 2 条重建为 17 条，覆盖 `ARCH-0001` rev3–rev19。原有 rev3、rev4 未改动；写后预演确认新增 0 条、删除 0 条，完整投影与落盘 JSON 一致。

新增 `tests/test_arch_registry_complete.py:20`，只读调用生产重建函数，比较条数和每条完整记录。以后注册 ARCH 却忘了重建索引，测试就会失败。

指定的 36 个测试全部通过，`plan --check` 和 `ledger verify --full` 均退出 `0`。证据见 `dispatch/C3E/receipt.md:1` 和 `dispatch/C3E/report.md:1`；未提交 Git。