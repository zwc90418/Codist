### P0

未发现。影响面判定路径均使用 `verified_events()`：

- 派工：[dispatch.py:413](F:/codist/src/codist/dispatch.py:413)，`once` 在执行 worker 前先于 [dispatch.py:455](F:/codist/src/codist/dispatch.py:455) 验证账本。
- 里程碑确认：[milestones.py:557](F:/codist/src/codist/milestones.py:557)。
- 收口：[closure.py:572](F:/codist/src/codist/closure.py:572)。
- 默认影响面读取：[arch_impact.py:960](F:/codist/src/codist/arch_impact.py:960)、[arch_impact.py:1174](F:/codist/src/codist/arch_impact.py:1174)。
- PRD/impact CLI 也分别使用验证读取。

剩余 raw `events()` 仅用于 schema 报告、写路径幂等检查、进度派生和评审债务枚举，不进入影响面判定。

### P1

未发现。

空账本仍返回零事件：[ledger_store.py:84-90](F:/codist/src/codist/ledger_store.py:84) 与 [ledger_store.py:162-166](F:/codist/src/codist/ledger_store.py:162)。半账本会抛 `LedgerError`，`milestones confirm` 返回 2：[milestones.py:597-602](F:/codist/src/codist/milestones.py:597)。

`_drawing_modules()` 返回 `None` 时，派工 hold 正确 fail-closed：[arch_impact.py:986-992](F:/codist/src/codist/arch_impact.py:986)。

总核对未发现 P1：`arch@3`、`plan-milestones@2`、`impact@1`、`placeholder@1`、四阻塞点、四通道、三档语义、完工豁免/复验债务及旧版本只读兼容的静态接线均成立。A2 收据显示 19 组命令退出 0，真实账本 170 条，`ledger verify --full` 收据退出 0。

### P2

- `_stale_applies` 仍把未知模块集合折成空集：[drawing_arch_pin.py:214](F:/codist/src/codist/drawing_arch_pin.py:214)。若影响记录只有 `affected.modules`，且图纸 `architecture.modules` 缺失/非法，`_drawing_modules()` 返回 `None` 后被 `or ()` 转为空集，`stale_between()` 可能漏报 `E_ARCH_STALE`。注册主路径会先被结构门挡住（[drawing.py:689-691](F:/codist/src/codist/drawing.py:689)），所以当前不构成 P1；只读 `prd_revision scan` 仍有口径残留。

测试未能在本环境运行：`py -3` 报 `No installed Python found`，`python` 也不可用；以上运行结论标为未验证，依据静态代码与现有收据。

P0=0 P1=0 P2=1