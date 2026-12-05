# C7 复评（r2）：pin-only 的「证明」是否成立 + 重构有没有丢检查

上一轮（`dispatch/C7/review-r1.md`）P1：删组件 + 丢 REQ 覆盖 + 保持原 pin，能借空 scope 过门。
P2：负例断言不区分失败原因。r2 声称两条都修了，并顺带把 `review_checks.py` 的 pin 判定重构（净行数 0）。
**这一轮要判：证明是否真的成立，重构是否静默删掉了检查。**

只读；不许改文件、不许注册、不许跑全量套件。可以读代码、在临时根构造夹具、跑只读命令与单模块 unittest。

## 对象

- `src/codist/arch_register.py`：`_pin_only_proof`（新增）、注册入口与 `check_report` 的接线。
- `src/codist/review_checks.py`：`gates(pin_only=...)`、`_check_claimed_binding`、`_check_pins`。
- `src/codist/review_record_gate.py`：`pin_only` 透传。
- `tests/test_review_record_gate.py`：`PinOnlyRegistrationTest` 五组。
- 收据：`dispatch/C7/report-r2.md`。
- 基线：`git show HEAD:<file>` 是改动前版本。

## 必须逐条回答（每条写出核了什么、怎么核的、引用 文件:行号）

1. **P1 是否关闭（正反两面）**：
   a. 纯重钉（只改 `prd`/`revision`/`confirmation`）仍能注册 —— 给真实入口退出码。
   b. **重钉 + 删组件**、**pin 不变但改设计**、**只升 revision 不改 pin** 三类都必须被拒 —— 逐类给退出码与命中的路径。
   c. 证明读不到上一版快照 / 账本事件冲突时，是 `False` 还是静默当"纯重钉"？给证据。
2. **`_pin_only_proof` 的比较是否漏掉可变面**：它去掉 `revision`/`confirmation`/`prd` 后逐字节比较。
   请判断：`gaps`、`components`、`modules`、`target_state`、`migrations`、`drivers` 里任何一项变化是否都会被抓到；
   有没有"在允许被改的键里夹带设计改动"的写法（例如把组件内容塞进 `prd` 对象？`prd` 只允许 `{id,rev,hash}` 吗？）。
3. **重构没丢检查**：把 `review_checks.py` 相对 HEAD 的删除行逐条对照，说明每一条被删的逻辑现在由哪一行承担；
   如果发现某条判据在 pin-only 或非 pin-only 路径上**消失**了，按 P1 报（附最小反例）。
4. **放松面仍只在 pin-only**：`require_events`、`pin_only` 两个参数在非 pin-only 路径上的取值是否与 HEAD 相同；
   `gates` 对 `/coverage` finding 的过滤是否只在 `pin_coverage` 为真时生效。
5. **负例诊断**：五组测试是否各自断言**自己的**直接诊断（旧 pin → `/input/pins/N` 的 stale；空 pins →
   `/input/pins` 的 missing；未知 kind → `/input/pins/N` 的 type mismatch；未注册 id / 错 hash → stale）。
6. **回归**：`tests.test_review_record_gate`、`tests.test_review_gate_roots`、`tests.test_prd_register_review_gate`
   的真实退出码（贴 `Ran N tests`）。`tests.test_drawing_arch_pin` 里 `DRW-0008` 的 @5/@7 断言是**测试事实同步**
   （另有 r3 处理），不属本轮 P1。

## 结论格式

首行：`**P0：n；P1：n；P2：n。{可以/不可以}提交 C7。**`
然后逐项复核表，最后"最小修复面"（无 P1 就写"无"）。P1 必须附可复现证据（夹具/命令 + 退出码）。
