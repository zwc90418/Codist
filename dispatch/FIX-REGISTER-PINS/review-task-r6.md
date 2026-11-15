# 自评审题目 r6：r5 P1 修复复审（FIX-REGISTER-PINS）

你是独立评审者。**只读、不跑测试套件**。不要 Git、不要改文件。先读
`dispatch/FIX-REGISTER-PINS/codex-r5.md`，核对下面修复，并**另外**找新的 P0/P1/P2。

> 注：工作树在此期间有**并发操作员动作**（新提交 `34500a4` 注册 ARCH rev18、
> `c0e5675` 历史评审债清零；`docs/MILESTONES.draft.md` 正在改成 rev23）。这些不是
> worker 写的，也不在本次评审范围；请不要把真实仓库状态变化算到本轮改动上。

## r5 P1：整类无事件时，真实注册门仍接受纯投影上游

**修复**（`src/codist/review_checks.py`，白名单内）：
- `_check_pins(..., require_events: bool = False)`；
- **注册门口径**：`_check_claimed_binding(..., required_pins=...)` 在
  `required_pins is not None` 时调用 `_check_pins(..., require_events=True)`。
  本次要注册的机器块显式给出必需 pin，上游就必须有账本注册事件；没有事件时
  投影+快照一律不接受（不管该 kind 有没有其它事件）；
- **历史输入绑定**：`bind_inputs` 与未传显式 pins 的 `gates` 调用保持
  `require_events=False`（离线夹具/冷启动根的既有契约，`c2/c3/c4/c12` 不改）；
- 新增 `test_t4g_registration_requires_an_event_for_every_upstream_pin`：
  根里只有 PRD 投影+快照、**没有任何 `prd.registered`**，ARCH rev2 真实注册入口
  → `E_REVIEW_RECORD_STALE`、无新事件、无 rev2 快照。

**请判**：
- `require_events` 是否只影响“注册门给了显式 pins”的路径？有没有别的调用面
  （`gates` 的注册判定、`bind_inputs`、`prd_registration`）被意外收紧或放宽？
- 三段分支（该 id 有事件 / 同类有事件 / 整类无事件）在 `require_events=True` 时
  是否都拒绝纯投影？`required_pins=[]`（PRD）是否也按注册门口径？
- 测试是否真的走 `arch_register.register_file` 入口，而不是只调 `_check_pins`？

## r5 观察项（白名单外，已按观察项接受）

- `src/codist/review_model.py:185`：评审轴仍可能把投影版本当上一版。r5 已确认
  该文件不在硬规矩 1 白名单内；本轮按“范围外遗留”记录，不计本任务 P1。请复核
  r5 的观察项结论是否成立（不要重新升为 P1，除非能给出不改
  `review_model.py` / `review_store.py` 的落地修法）。

## r4/r5 已认可项（本轮未改）

- 图纸绑定（P1-1 r1）、ARCH 上一版事件化与冲突检测（P1-2 r1 / P1-A r3）、
  被评制品自身冲突检查（P1-3 r4）、CRLF 原始字节（P2 r1）、显式/报告侧坏 pin
  形状（P2 r1/r2）均已关闭。

## 仍请复核的总合同

1. 单一判定：`@2` 只经 `review_checks.gates`，无第二张 P0–P3/stale/coverage 表。
2. 死锁：新版本未注册时必需 pin 全部来自本次机器块，无回落。
3. legacy：占位/`@1` 仍走 `require_record`；`@2` 才求值的函数不得在 legacy 路径读盘。
4. fail-closed：快照/路径/上一版/坏 pin/空 scope/冲突事件/无事件上游都拒。
5. 放行：`pass-with-notes` 债务、P2 owner/due、显式 pin 删除不得被绕过。
6. PRD 行为不变（t1–t7 断言不改）；里程碑未注册 rev 跳过计划绑定的取舍。
7. 范围：worker 只写白名单文件；没有改 `arch/ARCH-0001.md`、
   `reviews/ARCH-0001.rev18.review.json`、`docs/MILESTONES.draft.md`、
   `drawings/`、账本、注册表；没有 Git。

## 输出格式

```
P0（阻断）| P1（必须修）| P2（应修）| P3（可选）| 观察（白名单外）
- file:line — 问题一句话
  evidence: 具体代码/行为/反例
  fix: 可执行下一步
```

最后给一句总判：`pass` / `pass-with-notes` / `fail`，以及 P0/P1/P2 计数。
