# 自评审题目 r3：r2 的 P1/P2 修复复审（FIX-REGISTER-PINS）

你是独立评审者。**只读、不跑测试套件**（工作树仍处于验收前状态：ARCH rev18 未注册、
`reviews/P2-DEBT.json` 有 4 条未清 P2、`docs/PROGRESS.md` 落后于 PRD rev32）。
不要 Git、不要改文件。先读 `dispatch/FIX-REGISTER-PINS/codex-r2.md`，再逐条核对下面
修复，并**另外**找新的 P0/P1/P2。输出格式同 r1/r2。

## r2 的 1 条 P1（必须修）

### P1 注册投影仍能制造“上一版”，缩小必审差集

r2 反例：账本只有 rev1，向 `arch/REGISTRY.json` 投影加入无事件的 rev2（配快照与
投影哈希），本次提交 rev3 → `registered_revisions()` 取并集会把 rev2 当上一版，
差集从 `{REQ-02}` 缩成 `{REQ-01}`。

**修复**（`src/codist/arch_register.py::_review_scope`）：
- 上一版 revision 与 hash **只来自已验证账本的 `arch.registered` 事件**：遍历
  `Ledger(root).verified_events()`，逐条收集 `(revision, arch_hash)`；缺/坏形状
  （rev 非 bool 正整数、hash 非 64 位小写 hex）→ `GateInputsUnreadable`；
- 选 `max(rev < 本次 revision)`；
- 投影只做交叉核对：`review_store.registered_content_hash()` 返回的哈希必须等于
  事件哈希，否则按“注册事实矛盾”拒；
- 上一版快照必须按**事件哈希**重算 `arch_schema.content_digest`，不符 → 拒；
- 新增 `test_t1d_projection_only_revision_cannot_shrink_the_scope`：账本 rev1
  `{REQ-01}`、投影+快照伪造 rev2 `{REQ-02}`、提交 rev3 `{REQ-01,REQ-02}`，报告只覆盖
  `{REQ-01}` → 断言拒绝（`/coverage/req_refs`）、无事件、无 rev3 快照。

**请判**：事件遍历是否覆盖所有 `arch.registered` 写法（legacy `@2` 无 schema、
`@3` 带 snapshot）？`registered_content_hash` 的投影交叉核对是否足够？还有没有
其它“投影/快照/账本并集”入口能造出伪上一版？

## r2 的 2 条 P2（应修）

### P2-1 显式 pin 的 `kind` 容器值仍抛 TypeError

**修复**（`src/codist/review_checks.py::_explicit_pin_problem`）：先
`isinstance(kind, str)` 再做闭集查找。`test_t4b` 新增 `kind=[]` / `kind={}`。

### P2-2 报告侧坏 pin 在必需 pin 匹配时抛 TypeError

**修复**（`src/codist/review_checks.py::_required_pin_missing`）：集合只收
`_explicit_pin_problem(pin) is None` 的报告 pin；坏形状被过滤后必需 pin 判“缺失”
（拒绝），不会静默放行。新增 `test_t4c_report_side_bad_pin_shape_does_not_crash`
（报告 pin `hash=[]` + 显式必需 pin 合法 → 结构化拒绝、无事件、不抛异常）。

**请判**：过滤坏报告 pin 会不会造成“删 pin 就能过”？`_check_pins` 与
`_required_pin_missing` 的先后顺序是否还有未覆盖的形状（如 `id` 为容器、`rev=True`）？

## 本轮改动清单（相对 r2）

- `src/codist/arch_register.py::_review_scope`：事件为真值 + 投影交叉核对。
- `src/codist/review_checks.py::_explicit_pin_problem`：kind 类型先判。
- `src/codist/review_checks.py::_required_pin_missing`：只匹配形状可核的报告 pin。
- `tests/test_review_record_gate.py`：t1d、t4b（+2 例）、t4c（18 条）。

## 仍请复核的总合同（同 r1/r2）

1. 单一判定：`@2` 只经 `review_checks.gates`，无第二张 P0–P3/stale/coverage 表。
2. 死锁：新版本未注册时必需 pin 全部来自本次机器块，无回落。
3. legacy：占位/`@1` 仍走 `require_record`；`@2` 才求值的函数（含 `snapshot`）不得
   在 legacy 路径读盘。
4. fail-closed：快照/路径/上一版/坏 pin/空 scope 都拒。
5. 放行：`pass-with-notes` 债务、P2 owner/due、显式 pin 删除不得被绕过。
6. PRD 行为不变（t1–t7 断言不改）；里程碑未注册 rev 跳过计划绑定的取舍。
7. 范围：没有改 `arch/ARCH-0001.md`、`reviews/ARCH-0001.rev18.review.json`、
   `docs/MILESTONES.draft.md`、`drawings/`、账本、注册表；没有 Git。

## 输出格式

```
P0（阻断）| P1（必须修）| P2（应修）| P3（可选）
- file:line — 问题一句话
  evidence: 具体代码/行为/反例
  fix: 可执行下一步
```

最后给一句总判：`pass` / `pass-with-notes` / `fail`，以及 P0/P1/P2 计数。
