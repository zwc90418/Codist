# 独立复审：ARCH-0001 rev25（M7 worker 模块登记）

只读复审。不跑测试套件、不写 Git、不改文件。按 P0/P1/P2 列问题；无阻塞写 `REVIEW: pass`。

## 对象

- 草案：`dispatch/C10-M7/ARCH-0001.rev25.draft.md`
- 基线：`dispatch/C10-M7/ARCH-0001.rev25.baseline.json`、`dispatch/C10-M7/rev25-meta.json`
- 当前注册版：`arch/ARCH-0001.md`（rev24）
- 施工证据：`src/codist/{worker_runtime,worker_receipt,channel_probe,submit,activation,dry_run,teaching}.py`、DRW-0020/T06、DRW-0021/T02–T06 收据

## 重点

1. 七个模块 `planned → existing` 是否都有 `current_state` 证据，`path`/`line` 是否指向真实代码行。
2. 是否只改模块 status、current_state、confirmation、revision、ratchet 基线；组件、层、gaps、prd、drivers 是否逐字不变。
3. 基线增长：`dispatch.py` 720→800、`ledger_store.py` 493→800、新 `submit.py` 690→800，是否只覆盖本轮实际增长；其他文件是否只随实际行数下降/不变。
4. `confirmation` 的 `capability_ref` 是否是可核的 M7 容量授权；`by=supervisor` 是否合规。
5. 是否存在「把未实现模块写成 existing」或「容量审批掩盖未交付代码」。
6. `arch check` 预期：0 error，允许 1 条预算未校准 warning。

## 输出

P0/P1/P2 + 行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
