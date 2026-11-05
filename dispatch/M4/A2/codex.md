结论：按判据 **ACCEPT**。6 条修复均已闭合；唯一残留为只读扫描口径的 P2。

### P0

无。

- 派工已读取并传递图纸模块声明：[dispatch.py:360](F:/codist/src/codist/dispatch.py:360)、[dispatch.py:402](F:/codist/src/codist/dispatch.py:402)；`modules=None` 在 minor 受影响时阻断：[arch_impact.py:986](F:/codist/src/codist/arch_impact.py:986)。
- 派工、收口、里程碑确认均使用 `verified_events()`，坏链/坏 payload fail-closed：[dispatch.py:393](F:/codist/src/codist/dispatch.py:393)、[closure.py:549](F:/codist/src/codist/closure.py:549)、[milestones.py:557](F:/codist/src/codist/milestones.py:557)。
- 影响 diff 按账本注册历史取前版，并核对两侧正文 hash：[arch_impact.py:521](F:/codist/src/codist/arch_impact.py:521)、[arch_impact.py:497](F:/codist/src/codist/arch_impact.py:497)。
- ARCH 同版本改写先查验证事件；同 hash 幂等且不覆盖快照，异 hash 报 `E_ARCH_REVISION_REWRITTEN`：[arch_register.py:97](F:/codist/src/codist/arch_register.py:97)。
- `@3` 快照与事件 hash 绑定，legacy 物化正文篡改或空文件拒绝：[arch_snapshot.py:129](F:/codist/src/codist/arch_snapshot.py:129)。
- 四个阻塞点、三档等级、已完工豁免和复验债务逻辑均有对应实现：[arch_impact.py:43](F:/codist/src/codist/arch_impact.py:43)、[arch_impact.py:969](F:/codist/src/codist/arch_impact.py:969)、[drawing_arch_pin.py:525](F:/codist/src/codist/drawing_arch_pin.py:525)。

### P1

无。

- `verify_revert` 顺序完整：注册关系与最新 PRD → 当前/历史正文 revision → 两侧注册 `prd_hash` → 语义内容 → `major` 矛盾：[arch_impact.py:603](F:/codist/src/codist/arch_impact.py:603)–[arch_impact.py:668](F:/codist/src/codist/arch_impact.py:668)。阻塞点在 `events=None` 时先装载验证事件：[arch_impact.py:944](F:/codist/src/codist/arch_impact.py:944)；低层 helper 被直接传 `None` 才会跳过账本核验，未进入实际门路径。
- 全部 `events()` 调用分类后，没有喂给影响面或 ARCH 注册门的 raw 读取：`closure.py:609` 仅是已验证后的锁内幂等复检；`ledger.py:21` 是 schema 诊断；`plan_model.py:47` 是计划派生；`review_debt.py:89` 是债务枚举；`prd.py:142/164/168/267` 是 PRD 写路径幂等/冲突判断。
- 无 `ledger/` 时 `_segments()` 返回空集，`verified_events()` 返回零事件：[ledger_store.py:84](F:/codist/src/codist/ledger_store.py:84)、[ledger_store.py:162](F:/codist/src/codist/ledger_store.py:162)；已有账本缺 current、断链或 payload 非法会抛错，`milestones confirm` 退 2：[milestones.py:597](F:/codist/src/codist/milestones.py:597)。

### P2

- 图纸模块声明畸形时，只读 `prd_revision scan` 仍可能漏报 stale：[drawing_arch_pin.py:214](F:/codist/src/codist/drawing_arch_pin.py:214)。`_drawing_modules()` 返回 `None` 后被 `or ()` 折成空集；当影响记录只有 `affected.modules` 时，`stale_between()` 可能不报 `E_ARCH_STALE`。复现：minor 记录包含受影响模块，`architecture.modules` 为缺失、对象、`[{}]` 或 `[1]`；扫描可能通过。注册路径先经过结构校验：[drawing_checks.py:92](F:/codist/src/codist/drawing_checks.py:92)–[drawing_checks.py:103](F:/codist/src/codist/drawing_checks.py:103)，因此不构成放行缺陷，记 P2。

现有收据显示 19 组演练均为 `[exit] 0`，`ledger verify --full` 为 0，副本 172 条、真实账本 170 条。当前环境执行 `py -3` 返回 `No installed Python found`，本轮运行结果未验证，结论依据静态代码与收据。

P0=0 P1=0 P2=1