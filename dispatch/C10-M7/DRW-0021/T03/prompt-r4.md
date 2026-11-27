# C10-M7 · DRW-0021/T03 r4：把 legacy 拒绝收窄到代码任务

r3 的 `require_stage(spec.stage)` 把所有无三轴的旧派工都拒了，导致 `tests.test_dispatch_events` 的 20+ 项历史用例失败。按 astra P1-2，只需拒绝「无三轴的**代码任务**新派工」，不要打断通用 legacy 派工。

## 改动

`src/codist/dispatch.py` 的 `once` 无三轴分支：

```python
else:
    legacy = _check_existing(store, spec)
    if legacy is not None:
        return legacy
    if spec.drawing_id is not None or _looks_like_code_task(spec.target):
        raise DispatchError("invalid_input", "E_DISPATCH_NO_STAGE: code dispatch requires the three axes")
```

- `_looks_like_code_task(target)`：`target` 以 `DRW-` 开头（如 `DRW-0021/T03`、`DRW-0021`）即为代码任务；普通 `T03`/`offline-stage-fixture` 不是。
- 去掉 `require_stage(spec.stage)` 对 legacy 通用派工的强制。
- 保留 r3 的「有历史两事件可只读重放」；历史回放不新写 started。

## 测试

- `tests.test_dispatch_events` 全量恢复通过（旧通用 spec 无三轴仍可派工）。
- T03 的 P1-2 用例仍拒：code spec 去掉三轴、保留 `drawing_id`/`drawing_revision` → `E_DISPATCH_NO_STAGE`，runner 0 次。
- `Stage`、`Activation`、`tests.test_dispatch_events` 全绿。

## 验证

```
py -m unittest tests.test_dispatch_events
py -m unittest tests.test_worker_contract.Stage tests.test_worker_contract.Activation
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r4」一节：收窄规则、旧通用派工恢复、代码任务仍拒、回归结果。保留 r1–r3。日志追加到 `run/`。

最后一行 `STATUS: done`。
