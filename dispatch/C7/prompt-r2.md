# C7-r2：pin-only 必须是「已证明的重钉」，不是「范围恰好为空」

`dispatch/C7/review-r1.md`：**P1=1**（真洞，必须修）：

> 删掉承载 `REQ-02` 的组件、把模块归并、保留原 pin、报告 coverage 四面全空 ⇒ `arch check` 只报
> `W_ARCH_REQ_UNCOVERED`（warning，不阻断）⇒ `gates` 给 `registration.verdict=pass`。
> 也就是说：**同时「丢 REQ 覆盖」和「重钉」可以借 pin-only 通道过门**。
> 根因：pin-only 是**从「scope 为空」推出来的**，而不是从「这确实是一次纯重钉」证明出来的。

P2（负例未区分失败原因）一并修。

## 授权与范围

只改：`src/codist/review_checks.py`、`src/codist/arch_register.py`、`tests/test_review_record_gate.py`、`dispatch/C7/**`。
不改 ARCH/PRD/图纸/账本；不注册、不签字、不 rebuild、不跑全量套件、不调 codex。

## 修法（照做，别再扩展）

1. **证明放在 arch_register**：新增 `_pin_only_proof(block, root, arch_id, revision) -> bool`：
   - 取**上一已注册 revision** 的机器块（沿用 `_review_scope` 已有的账本事实 + 快照复核路径，别写第二套读法）；
   - 把两版块各自去掉 `revision`、`confirmation`、`prd` 三个键后，做结构化比较（`canonical` 序列化后比字节）；
   - **完全相同** ⇒ 是纯重钉；有任何差异 ⇒ 不是。
   - 读不到上一版 / 复核失败 ⇒ 返回 `False`（fail-closed，走原来的非空范围路径）。
2. **scope 不再自证**：`review_record_gate.gate(...)` 增加显式参数 `pin_only: bool = False`，
   透传给 `review_checks.gates(..., pin_only=False)`；`gates` 里**删掉**「空 scope ⇒ 推断 pin_only」的逻辑，
   只在 `pin_only is True` 时才允许「四面全空 + pins 非空且逐条核实」放行。
3. `arch_register` 的注册入口与 `check_report` 的占位门都用 `_pin_only_proof` 的返回值填这个参数。
   其它类型（图纸/PRD/里程碑）不传，保持 `False`。
4. `_review_scope` 语义不变（仍是 `current − previous` 的 REQ 差集）。

## 必须补的测试（走真实 `arch.main("register", ...)`，不是直接调 gate）

1. 纯重钉（只改 `prd`/`revision`/`confirmation`）：注册 `0`，落 `arch.registered`。
2. **重钉 + 删除一个承载独占 REQ 的组件**（模块归并到别的组件）：注册必须 `2`，
   且 findings 里出现 `/artifact/scope`；账本不变、无新快照。
3. **pin 不变但改了组件内容**（例如给某组件加一个 `rejects`）：注册必须 `2`（同上路径）。
4. 旧 pin / `pins=[]` / 未知 kind / 未注册 id / 错 hash：各自断言**自己的**直接诊断
   （`E_REVIEW_RECORD_STALE /input/pins/N`、`E_FIELD_MISSING /input/pins`、`E_TYPE_MISMATCH ...`），
   不要再统一断言 `/artifact/scope`（这是 review-r1 的 P2）。
5. 非空 scope 的既有用例仍全绿（`test_req_delta_still_needs_coverage` 等）。

## 验证与收据

- `python -m unittest tests.test_review_record_gate tests.test_review_gate_roots tests.test_drawing_arch_pin tests.test_prd_register_review_gate` 全 OK，贴 `Ran N tests`。
- 报告写 `report-r2.md`：`STATUS`、`_pin_only_proof` 的判定方法、五组测试的退出码、`git diff --stat`。
- `arch check` 仍红（`E_ARCH_PRD_NOT_LATEST`），那是 ARCH rev21 的事，不算本轮失败。
