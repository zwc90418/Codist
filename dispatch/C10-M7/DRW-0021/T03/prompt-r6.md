# C10-M7 · DRW-0021/T03 r6：target 图号前缀大小写

r4 复审只剩一条 P1：`drw-0022/T03` 这类小写/混合大小写图号不会命中 `startswith("DRW-")`，会落进 legacy 分支。

## 改动

- `_looks_like_code_task` 用规范化后的 `target.strip().upper().startswith("DRW-")`；`_drawing_of_target` / 前缀比较同样 `upper()`，但图号本身仍按契约大写比较。
- 补测试：`"drw-0022/T03"`、`"DrW-0022/T03"` 无 drawing_id、无三轴 → `E_DISPATCH_NO_STAGE`，runner 0 次、账本无新增；`"drw-0022/T03"` + `drawing_id="DRW-0021"` → `E_DRAWING_NOT_ACTIVE`。
- 普通 `T01`/`offline` 仍兼容。

## 验证

```
py -m unittest tests.test_dispatch_events
py -m unittest tests.test_worker_contract.Stage tests.test_worker_contract.Activation
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r6」一节；保留 r1–r5。日志追加到 `run/`。

最后一行 `STATUS: done`。
