# 自评审题目 r5：r4 的 3 条 P1 处理结果（FIX-REGISTER-PINS）

你是独立评审者。**只读、不跑测试套件**。不要 Git、不要改文件。先读
`dispatch/FIX-REGISTER-PINS/codex-r4.md`，再核对下面处理，并对仍存在的项给出
分级。输出格式同前。

## r4 P1-1（无事件回退按 `(kind,id)` 而非按 kind）——已修

**修复**（`src/codist/review_checks.py`）：
- 新增 `_event_kind_present(root, kind)`：账本里是否有**该 kind 的任意**
  `prd.registered` / `arch.registered` / `drawing.validated` 事件；
- `_check_pins` 分支改为三段：
  1. 该 id 有事件 → 事件为真值（rev=账本最大、hash=事件 hash、投影只交叉核对）；
  2. 该 id 无事件、但**同类**有事件 → 拒（“投影不能补造注册版本”）；
  3. 该 kind 一条事件都没有 → 退回旧读取面（离线输入夹具 / 冷启动根）。
- 新增 `test_t4e_projection_pin_for_another_id_is_refused`：账本有 PRD-0001，
  PRD-0002 只有投影+快照 → 拒绝。

**仍存的回退**：账本对某 kind **完全没有**注册事件时仍走投影（第 3 段）。原因不是
“读不到就放过”，而是既有离线夹具契约：`tests/test_m6_review.py::_input_root` 只写
注册表+快照（外加一条 `drawing.validated`），没有任何 `prd.registered` /
`arch.registered`；这些测试的断言（c2/c3/c4/c12）在硬规矩 1 下不可改。只要账本对该
kind 有任意事实，第 2/1 段就会拒绝投影补造。请判这是否可作为已记录的兼容边界。

## r4 P1-3（被评制品自身未过冲突检查）——已修

**修复**（`src/codist/review_checks.py::_check_artifact_content`）：
- 被评制品 kind 属于 prd/arch/drawing 时，先走 `_event_registrations`：同一 rev 两条
  不同 hash → `E_REVIEW_RECORD_STALE /input/artifact`；同 rev 同 hash 幂等；
- 空事件集不在这里判（与 `_check_pins` 第 3 段同一兼容口径），随后仍走
  `registered_content_hash`；
- 新增 `test_t4f_conflicting_events_on_the_artifact_itself_are_refused`：
  PRD rev1 两条冲突事件 + 报告绑定 H2 + 空 pins → `bind_inputs` 拒绝。

## r4 P1-2（`review_model.py:185` 伪“上一版”轴判定）——**受白名单约束，未改**

事实：
- 硬规矩 1 只允许写 `src/codist/review_record_gate.py`、`prd.py`、
  `arch_register.py`、`milestones.py`、`drawing_arch_pin.py`、
  `review_checks.py`、`tests/test_review_record_gate.py`、
  `dispatch/FIX-REGISTER-PINS/**`。`src/codist/review_model.py` 与
  `src/codist/review_store.py` **不在白名单内**。
- 该入口是 `codist.review` 的**评审轴**（baseline/delta 判定），不是本任务的
  「注册门 pin / scope / 上一次注册 revision」：
  - ARCH 注册差集已改为事件事实集（r3 P1-A）；
  - 注册门的报告 pins 在账本有该 kind 事实时已按事件校验（本 r4 P1-1）；
  - `review_model.previous_revisions` 的投影并集是**既有**行为，改动它需要动
    `review_model.py` 或 `review_store.registered_revisions`，两者都在白名单外，
    且会改变本题之外的评审轴契约。
- 硬规矩 D 另明确禁止改 `review_store.registered_upstream_pins` 的语义。

请判：在本任务的文件白名单内，这一条**是否可作为白名单外的遗留观察项**（P3 /
out-of-scope），而不是本任务的 P1？如果坚持 P1，请给出一个不改
`review_model.py` / `review_store.py` 即可落地的修法；否则本轮只能按“约束冲突”
记录到回执，不能违反硬规矩 1。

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
P0（阻断）| P1（必须修）| P2（应修）| P3（可选）| 观察（白名单外）
- file:line — 问题一句话
  evidence: 具体代码/行为/反例
  fix: 可执行下一步
```

最后给一句总判：`pass` / `pass-with-notes` / `fail`，以及 P0/P1/P2 计数。
