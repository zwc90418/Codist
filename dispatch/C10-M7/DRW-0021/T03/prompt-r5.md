# C10-M7 · DRW-0021/T03 r5：修 target 前导空白旁路

r3 复审只剩一条 P1：`parse_spec` 保留 `target` 原值，`_looks_like_code_task` 直接看原值，前导空白的 `" DRW-0022/T03"` 会进入通用 legacy 分支，跳过代码激活门。

## 改动

- `dispatch.py` 中所有把 `target` 当图号/任务判定的地方先 `strip()`（或统一规范化函数）：
  - `_looks_like_code_task`：`target.strip().startswith("DRW-")`；
  - `_drawing_of_target` / 激活前前缀比较：`spec.target.strip().partition("/")[0]`；
  - `_drawing_closed_reason` 等已有 target 解析保持同一规范化，不要出现两套。
- `parse_spec` 可以把 `target` 规范化为 `strip()` 后存储，从源头消除差异；若改存储，确认既有断言仍通过。
- 补测试：`target=" DRW-0022/T03"`、无 `drawing_id`、无三轴 → `E_DISPATCH_NO_STAGE`，runner 0 次、账本无新增；`target="DRW-0022/T03"` 且 `drawing_id="DRW-0021"` 仍拒。

## 验证

```
py -m unittest tests.test_dispatch_events
py -m unittest tests.test_worker_contract.Stage tests.test_worker_contract.Activation
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r5」一节：target 规范化、空白旁路、新增断言、回归结果。保留 r1–r4。日志追加到 `run/`。

最后一行 `STATUS: done`。
