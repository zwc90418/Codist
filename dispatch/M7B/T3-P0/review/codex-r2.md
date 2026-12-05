**r2 不通过。按 r1 原编号计数：`P0=1 P1=4 P2=2 P3=0`。** 四点位拒绝缺失或旧版 `@2` 的分支已修；P0 未关闭是因为旧 CLI 仍能写入新 `@1`，不是因为 grant 还能放行。

| r1 项 | 复核结论 |
|---|---|
| **P0** | **部分修复。** 四点位在 grant 放行前返回 `E_IMPACT_HOLD`（`src/codist/arch_impact.py:1402`）。但旧 CLI 接受 `--revert-of`，写前只校验形状和记录内的 diff；只要带 `revert_of`，写入口就跳过新 `@1` 禁令（`src/codist/impact.py:595`、`src/codist/arch_impact.py:202`）。 |
| **P1-1** | **部分修复。** 固定 `ledger_seq` 后，删基线或删图再重算会被拒。但 `ledger_seq` 仍是可选字段，省略时回退到**当前对注册时**，不是**记录写入时**。两者之间注册的图仍可从清单漏掉而通过重算（`src/codist/impact_points.py:63`、`src/codist/impact_cone_inputs.py:113`、`src/codist/impact_cone.py:162`）。 |
| **P1-2** | **部分修复。** 已对装入的旧、新版本取认领并集。但旧正文不可用时仍接受不含 `scope` 的注册 JSON；仅在旧 `scope` 中的认领会丢失（`src/codist/impact_cone.py:110`、`src/codist/impact_cone_inputs.py:63`、`src/codist/drawing_registry.py:500`）。 |
| **P1-3** | **仍存在。** 同组件模块在闭包达到定点、即将返回时才并入，不再追踪消费者。T0 记录列有二阶模块 `plan`，仍漏掉消费 `plan#main` 的 `DRW-0001/T06`（`src/codist/impact_points.py:285`、`src/codist/impact_points.py:289`）。 |
| **P1-4** | **已修复。** `@2` 证据复核显式传入钉住的图纸索引；装载失败即拒绝，空索引也不会回退到当前 `drawings_index(root)`（`src/codist/arch_impact.py:652`、`src/codist/arch_impact.py:625`）。 |
| **P1-5** | **部分修复。** `affected.drawings` 已按钉住的图计算，也有写前自检；但 `affected.milestones` 固定为空，CLI 无填写入口。只要 ARCH diff 有 `flags`，合法记录也会在写前被拒；写前检查也未执行消费者的 `verify_content`（`src/codist/impact_cone.py:325`、`src/codist/impact_cone.py:333`、`src/codist/impact_points.py:133`）。 |
| **P2-1** | **部分修复。** 已有 `@2` 时，同内容复用修订、不同内容升修订；但任意对的 `@1/revision=1` 都可原地覆盖，不限于获准的 T0 对（`src/codist/impact_cone.py:242`、`src/codist/impact_cone.py:267`）。 |
| **P2-2** | **已修复。** 测试从真实账本的 `drawing.validated` 事件独立构造期望图纸集，不再从被测 `cone.inputs` 反推（`tests/test_impact_cone.py:273`）。 |
| **P2-3** | **仍存在。** 全量收据明确为 `423 != 402`，差额是 **T3 新增的 21 个 CLI 能力**；草稿未将这项失败单列（`dispatch/M7B/T3/run/03-unittest-discover.out:631`、`dispatch/M7B/T3/draft-report.md:8`）。 |

本轮只读核查，未改文件、未写 Git、未运行测试。`7/7 OK` 来自已有收据 `dispatch/M7B/T3-P0/run/01-test-impact-cone.out:25`。