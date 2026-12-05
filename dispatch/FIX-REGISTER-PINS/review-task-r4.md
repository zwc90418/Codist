# 自评审题目 r4：r3 的 2 条 P1 修复复审（FIX-REGISTER-PINS）

你是独立评审者。**只读、不跑测试套件**（工作树仍处于验收前状态：ARCH rev18 未注册、
`reviews/P2-DEBT.json` 有 4 条未清 P2、`docs/PROGRESS.md` 落后于 PRD rev32）。
不要 Git、不要改文件。先读 `dispatch/FIX-REGISTER-PINS/codex-r3.md`，再逐条核对下面
修复，并**另外**找新的 P0/P1/P2。输出格式同前。

## r3 的 P1-A：同一 revision 冲突事件被静默覆盖

**修复**（`src/codist/review_checks.py::_event_registrations`，新增）：
- 从**已验证账本**收集 ``(kind,id)`` 的 ``revision → 内容哈希``；
- 同一 revision 出现两个不同 hash → 抛 ``review_store.StoreError``
  （E_FIELD_MISSING，“注册事实矛盾”）；同 hash 幂等去重；
- revision/hash 形状坏（bool rev、非 64 位小写 hex）→ 抛；
- `arch_register._review_scope` 改用这一份事件事实（不再自己遍历、不再 last-wins），
  投影只做交叉核对；
- 新增 `test_t1e_conflicting_registration_events_are_refused`：同一 rev1 两条不同
  arch_hash → 拒绝、无事件、无 rev2 快照。

**请判**：冲突检测是否覆盖“同 rev 同 hash 幂等”“同 rev 不同 hash 拒绝”？这条 helper
的 ledger 读取失败是否 fail-closed？

## r3 的 P1-B：投影可以补造上游 pin

r3 场景：账本只有 PRD rev19，投影+快照加一个无事件的 rev20，`_check_pins` 之前会把它
认作最新已注册版本。

**修复**（`src/codist/review_checks.py::_check_pins`）：
- 对 ``prd`` / ``arch`` / ``drawing`` 三类 pin，先读**账本事件事实**
  `_event_registrations`；
- 账本对该 kind **有**事件时：`pin.rev` 必须等于账本最大 revision、`pin.hash` 必须等于
  事件哈希；`registered_content_hash` 只做投影交叉核对，投影与事件不符 → 拒；
- 新增 `test_t4d_projection_only_upstream_pin_is_refused`：账本只有 PRD rev19，
  投影+快照伪造 rev20，pin rev20 → 拒绝。

**已知取舍（请判是否可接受）**：账本对该 kind **一条注册事件都没有**时，退回旧读取面
（投影+快照）。原因：`tests/test_m6_review.py::_input_root` 等既有离线评审夹具只写
注册表+快照（外加一条 drawing 事件），没有任何 `prd.registered` / `arch.registered`
事件；硬规矩 1 不允许改这些测试，硬规矩 D 也不允许改
`review_store.registered_upstream_pins` 的语义。一旦账本有该 kind 的事件，上面的
事件口径就是唯一分支——r3 的具体反例（账本有 rev19）已被拒绝。

## r3 认可项

- P2 两条（显式 pin kind 容器、报告侧坏 pin）已在 r3 关闭，本轮未改。
- 图纸绑定、CRLF、ARCH 上一版内容哈希复核在 r3 已认可，本轮未改。

## 仍请复核的总合同

1. 单一判定：`@2` 只经 `review_checks.gates`，无第二张 P0–P3/stale/coverage 表。
2. 死锁：新版本未注册时必需 pin 全部来自本次机器块，无回落。
3. legacy：占位/`@1` 仍走 `require_record`；`@2` 才求值的函数不得在 legacy 路径读盘。
4. fail-closed：快照/路径/上一版/坏 pin/空 scope/冲突事件都拒。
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
