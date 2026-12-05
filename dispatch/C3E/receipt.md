# C3E 收据

- 改前：2 条（`ARCH-0001` rev3 为 legacy，rev4 有快照）。预演从已验证事件与快照派生出 17 条：新增 rev5…rev19 共 15 条，删除 0 条，原有两条内容不变，孤儿快照 0 个。见 `run/01-dry-run-before.out`。
- 写回：在仓库根设置 `PYTHONPATH=src` 后运行 `python -m codist.arch rebuild`，退出码 `0`。见 `run/02-rebuild.out`。
- 改后：17 条，按顺序覆盖 `ARCH-0001` rev3…rev19。再次预演退出码 `0`，新增 0 条、删除 0 条，完整 JSON 与落盘投影相等。见 `run/03-dry-run-after.out`。
- 门禁：`python -m codist.plan --check` 和 `python -m codist.ledger verify --full` 均退出 `0`。

此前陈旧的原因：M4.2 写回 rev4 后，ARCH 注册继续写快照并追加账本事件，但不自动重建 `arch/REGISTRY.json`。注册门和里程碑门都读账本，不读这个派生索引，因此未因索引陈旧报错。

新测试从真实账本读取已验证事件，调用生产重建函数的只读模式，分别断言条数相等和整条记录逐条相等。目标测试退出 `0`，输出见 `run/06-targeted-tests.out`：

```text
test_registry_matches_all_registered_revisions (tests.test_arch_registry_complete.ArchRegistryCompleteTest.test_registry_matches_all_registered_revisions) ... ok
Ran 36 tests in 2.776s
OK
```
