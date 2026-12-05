# 独立复审：DRW-0021/T06 回归接线与收口

只读复审。不跑测试套件、不写 Git、不改文件。按 P0/P1/P2 列问题；无阻塞写 `REVIEW: pass`。

## 对象

- 图纸：`drawings/DRW-0021.md` T06、§5、§6
- 实现：`src/codist/doctor.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`
- 测试：`tests/test_worker_contract.py` 的 `Regression`、`tests/test_event_payload_shapes.py`
- 文档：`docs/WORKER.md`、`docs/DISPATCH-TEMPLATE.md`
- `dispatch/DRW-0021/T06/receipt.md`、`run/`

## 重点

1. doctor 是否真把 `channel_probe` / `submit` / `activation` / `dry_run` / `teaching` 纳入自检；模块缺席或 ARCH modules 缺项是否 `E_DOCTOR_MISSING`；`doctor --skills` 是否输出五个名字。
2. `drawing.activated` 是否在事件闭集、能力表只 supervisor、payload `{drawing:{id,rev}}` 深校验；worker 写是否拒；`dispatch.deferred` 是否仍只 supervisor（未被本图抢登记）。
3. `tests/test_event_payload_shapes` 的 `dispatch.started` / `dispatch.deferred` / `drawing.activated` 正例是否补齐，且不是绕过形状判定。
4. 两份 docs 是否与图纸 §5/§6 的阶段名、门名、AC 对应；是否出现第二套阶段名。
5. C-01…C-10 是否有真实退出码与日志；M6 夹具是否 0。
6. 是否改了图纸/ARCH/根账本/注册表。

## 输出

P0/P1/P2 + 行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
