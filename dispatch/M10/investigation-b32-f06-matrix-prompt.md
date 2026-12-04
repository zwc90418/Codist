# B32 F-06 组合路径定向调查：持久化/内存标记与授权丢失

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-b32-f06-matrix.md`。中文，结论先行，附 file:line 与事实；可仅在仓外临时目录做动态复现。

## 背景

- astra r3 发现未标记 baseline 可直接签发 `ca-*`；r3 修复增加签发入口与内存采纳侧守卫。
- astra r4 确认上述修复通过，但发现新组合 P1：同一派工签名 persisted baseline 带累计标记，热 producer 内存标记为 `None`，且 `ca-*` 丢失；`_snapshot` 缺授权分支只看内存标记，随后普通 delta 可覆盖累计 bundle/diff。
- F-04/F-05 与风险 6.1/6.2/6.3 维持关闭；T02 五文件与累计 bundle/diff 冻结。

## 必读

- `dispatch/M10/toolfix-b32/astra-r4.md`
- `dispatch/M10/investigation-b32-f06.md`
- `dispatch/M10/toolfix-b32/implementation-r3.md`
- `src/codist/supervisor_bundle.py`（`authorize_cumulative_bundle`、`BundleProducer._snapshot`、`wrap_execute`）
- `src/codist/supervisor_bundle_state.py`（`load_persisted_baseline`）
- `tests/test_supervisor_bundle.py`（未标记内存实例、删除授权、普通派工用例）

## 调查任务

1. 建立完整真值表：persisted baseline 标记（无/有且与授权摘要同值/有但异值）、内存 producer 标记（无/同值/异值）、`ca-*`（无/合法同身份/异身份或异摘要）。逐格给出应允许还是拒绝，以及当前代码实际行为；明确普通派工、累计派工、损坏/回滚状态。
2. 动态复现 astra r4 的组合 P1，并检查是否还存在第三格反例。不得改仓内文件。
3. 评估最小修法：缺 `ca-*` 且内存标记为空时，用 `load_persisted_baseline` 核对同一派工签名标记；只要任一侧标记非空就拒绝普通回退。检查正常普通派工、标记派工、异身份 baseline、缺失 baseline 是否误伤，错误码/路径与副作用顺序是否一致。
4. 给出 ≤400 行约束下的精确改法、测试矩阵与写集；必须把 r4 的 `other` 加入删除授权回归，并保留普通无授权真实 delta 正例。
5. 给出 go/no-go：是否还需第三轮独立调查，还是该最小修法 + astra r5 即可收敛。

## 输出格式

- `结论`
- `完整真值表`
- `根因与动态复现`
- `最小修复设计`
- `测试矩阵与写集`
- `go/no-go`
