# C7 评审：纯重钉修订的「pin-only 范围」

你是独立评审者（只读）。**不许改文件、不许注册、不许跑全量套件**。可以读代码、在临时目录构造夹具跑真实入口
（`codist.arch register` 太慢就改用 `review_checks.bind_inputs` / `review_checks.gates` 的真实调用面 + 账本夹具）。

## 背景（已实测的死锁）

PRD rev34 注册后 `arch check` 只剩 `E_ARCH_PRD_NOT_LATEST`；修法是 ARCH rev21 只换 `prd` pin。
但 `arch_register._review_scope` = 「本版组件 REQ 并集 − 上一已注册版并集」，纯重钉为**空范围**，
`review_checks.bind_inputs` 原本直接判「空范围不算覆盖」⇒ ARCH 永远注册不了。C7 只放宽这一处。

## 对象

- `src/codist/review_checks.py`：`_check_pins`（新增 `pin_only`）、`_check_claimed_binding`（返回是否 pin-only）、`gates`（注册门 pin-only 结论）。
- `tests/test_review_record_gate.py`：`PinOnlyRegistrationTest` 五格 + 里程碑 pin-only 一格。
- 收据：`dispatch/C7/report.md`。

## 必须逐条回答（每条写出核了什么、怎么核的、引用 文件:行号）

1. **放宽的边界**：pin-only 放行的**全部**前提是什么？逐条列出，并逐条试着破坏一次（少一个 pin、pin 指旧版本、
   pin.hash 错、pins 为空、pin.kind 未知、pin.id 未注册），给出真实退出码/结论。
2. **能否被滥用成「删掉 REQ 覆盖来换取空范围」**：构造一份 ARCH，把某个组件的 `req_refs` 清空或删掉组件，
   使 `_review_scope` 变空，同时 REQ 覆盖并不完整。机器会不会先在 `arch check` 阶段就报
   `W_ARCH_REQ_UNCOVERED`/`E_ARCH_REQ_UNREADABLE`？如果不会，pin-only 是否就成了绕道？给结论与证据。
3. **pin 的事实来源**：pin-only 的每条 pin 是否都走「账本最新注册版本 + 内容哈希重算」？投影（REGISTRY）能不能
   单独证明一个 pin？里程碑 pin 走 `plan_binding` 时，缺 `plan_digest` 的历史事件是被拒还是被降级？
4. **非 pin-only 路径没被放宽**：非空 scope 仍逐项核 coverage；图纸注册、PRD 注册、里程碑确认三条原有测试
   是否全绿（跑对应单模块并给退出码）。
5. **测试是否真判**：`PinOnlyRegistrationTest` 的断言是不是走真实注册门（没有把 gate 打桩成永真），
   五格各自的失败原因是否互不重叠。
6. **代码卫生**：`_check_claimed_binding` 改成返回 bool 后，所有调用点是否都消费了返回值；
   `pin_only` 在 `_check_pins` 里是否只加严不加宽；有没有为了这条例外把原有判据挪走/复制一份。

## 结论格式

首行：`**P0：n；P1：n；P2：n。{可以/不可以}作为 C7 提交。**`
然后逐项复核表，最后"最小修复面"（无 P1 就写"无"）。P1 必须附可复现证据（夹具内容 + 退出码/结论）。
