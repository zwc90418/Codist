# DRW-0016/T12 只读评审 r3（复核 r2 的 3 P1 + 2 P2）

**只读**，不要运行测试套件，不要改文件。工作区 `F:\codist`。

r1 = `codex-r1.md`（7 P1 + 4 P2），r2 = `codex-r2.md`（3 P1 + 2 P2）。本轮针对 r2 修改，
请逐条复核是否关闭，并再答 `review-task-r1.md` 的七问。只报 P0/P1/P2；没有就 0/0/0。

## r2 的 P1

1. **实际绑定可跳过 / pins 不完整** → `review_checks.gates`：只要传了 `@2` 报告就
   **必须**有独立 `artifact`，否则注册门 `E_FIELD_MISSING /artifact`；`_check_claimed_binding`
   把报告 `input.artifact` 的 sha256/bytes_len 钉到盘上字节、逐条核材料哈希与上游 pin，
   并从已注册制品取**必需** pin 集合（`registered_upstream_pins`）要求报告逐条写出；
   PRD 无上游 pin，其余 kind 读不出已注册制品即拒。
   测试：`ReviewGates.test_c10`（含“省略 artifact”）、`test_c12_required_pins_cannot_be_omitted`、
   `ReviewGatesConsumers.test_c2`。
2. **超期转债后仍可无裁决核销** → `review_debt.unadjudicated_dispute_ids(root)`：
   账本里有 `finding.disputed` 且没有 `finding.adjudicated` 的 fid，`close_p2` 与
   `set_status(...,closed/waived)` 一律拒（不再看当前 status）。
   测试：`ReviewArgue.test_c2`（裁决前拒；M7 落裁决后才可核销）、
   `ReviewArgue.test_c3`（argue→overdue→close 仍拒）。
3. **无摘要计划删 ARCH pin 仍放行** → `_plan_pin_count_problem`：事件带 ARCH 时，
   计划缺 `arch{id,rev,hash}` 或不可解析即 `E_FIELD_MISSING`，不再跳过比较。
   测试：`ReviewGates.test_c11_plan_arch_pin_deleted_is_rejected`。

## r2 的 P2

1. **有效豁免仍挡真实派工** → `dispatch.review_gate(root, now=...)` 用 `dispatch.once`
   的 `requested.at` 同一个时钟；`dispatch.once` 已用 `now=lambda` 测试未过期放行、
   过期拒绝。
2. **查询层仍把过期豁免当已清** → `review_debt.open_severity(..., now=...)` 与
   `review.counts_as_cleared(..., now=...)` 统一调用 `review_debt.cleared`；
   `now` 缺失按未清（fail-closed）。测试：`ReviewGates.test_c8`。

## 请特别核

- 新的“传报告必须有 artifact”是否让某个真实消费面只能拒绝（`write_confirmation`
  一定传 artifact；dispatch/closure 不传报告，应为 no-op）。
- `_check_claimed_binding` 对 PRD（无上游 pin）与已注册 drawing/arch（必需 pin）两条路径
  是否都 fail-closed，且 `required` 集合不是报告自己声明的。
- `unadjudicated_dispute_ids` 在账本不可读时返回空集是否会被利用（读不了 → 不阻止核销）；
  若认为应 fail-closed，请指出最小修法。
- `_plan_pin_count_problem` 的 ARCH 分支有没有误伤历史事件（事件没有 ARCH 时不比较）。
- 证据会把全量测试与 16 条命令重跑（见 `run/`），r2 提到证据仍是旧数字的问题已在本轮修正。

## 输出

```
P0: ...
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```
