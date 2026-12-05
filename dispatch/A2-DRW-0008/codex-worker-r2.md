**STATUS: blocked**。`DRW-0008` 保持 `codist/drawing@5` rev4，未修改图纸、追加 rev5 dry-run 或注册。

**阻塞项是 AC-104.4。** 隔离夹具中，清单外新增的 `domain → cli` 导入在未自报时仍退出 0；只有加入 `violations` 自报项才退出 2，报 `E_ARCH_RATCHET_NEW`。这与 ARCH rev20 的 `G-ARCH-LAYER-SCAN` 缺口一致。实测见 `dispatch/A2-DRW-0008/run/05-layer-gate.out:14`。

指定的 54 项测试和补充的 46 项定向测试均通过；`drawing --stage list` 和 `plan --check` 均退出 0，但只证明现有基线。AC-104.3 仍按 `G-3` 挂账，未标为通过。逐分句证据见 `dispatch/A2-DRW-0008/run/03-audit-matrix.out:8`。

已在 `dispatch/A2-DRW-0008/blocked.md:3` 记录 `propose(repair)`：请督导先派工补齐源码越层增量门，再恢复 rev5 迁移。