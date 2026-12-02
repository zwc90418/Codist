**`propose(repair)`：无锚绕过已修复，但 rev9 写集内无法让十组全绿。** `check_repository` 在无锚时使用空基线，不再读取工作副本；棘轮算法、额度算术和固定 400 行口径未改。

- 缺省配置、无锚、无分配时，400→450 行在手填工作副本前后均报 `E_ARCH_RATCHET_NEW`；真实注册 450 行锚后检查通过。
- 八组全绿，共 151/155 项通过。实仓 `arch check` 无 `block`，8 笔旧额度断言单独复跑通过。
- `test_arch_ratchet_anchor` 通过 18/19，`test_arch_v4_gates` 通过 8/11。四个失败用例仍要求信任无锚工作副本；请授权将这两个测试文件加入写集，以迁移夹具而不放宽生产规则。

回执和完整证据见 `dispatch/DRW-0049/T02/report-r5.md:1`。