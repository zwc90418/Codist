DRW-0048 rev2 / T01 run3 已补齐 REQ-184 最窄接缝。C-02 走真实 `allocation_valid`：同一笔分配在十进制 seq 撤销前返回 `True`，撤销后返回 `False`。W-10 同时确认旧门 `_authorize` 拒绝并报 `E_ARCH_RATCHET_GROWTH`。

- `src/codist/arch_ratchet.py:163`：按绑定 seq 复核授权类型、到期和撤销；保留旧撤销引用的只读兼容，不新增事件类型。
- rev2 开工门禁和 10 条指定测试命令均退出 `0`；授权套件 10/10、事件形状回归 18/18、既有棘轮回归 19/19 通过。
- 写集已核对，退出码和日志已记入 `dispatch/DRW-0048/T01/draft.md:1`。未写 `report.md`，待督导安排 astra-r2 复核。