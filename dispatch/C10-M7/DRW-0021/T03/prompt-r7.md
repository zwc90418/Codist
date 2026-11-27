# C10-M7 · DRW-0021/T03 r7：跨图 target 解析失败必须拒

r5 复审只剩一条 P1：`DRW-0022\T03` 或 `DRW-0022 /T03` 被识别为 `DRW-` 代码目标，但图号解析失败，跨图比较被跳过，已激活的 `DRW-0021` 可放行。

## 改动

- 统一 `_drawing_of_target(target)`：
  - `target.strip().replace("\\", "/")`，按 `/` 取第一段；
  - 第一段必须匹配 `DRW-\d+`（大写规范化）；
  - 解析失败返回 `None`。
- `once` 在代码派工激活门前：
  - 若 `target` 规范化后以 `DRW-` 开头且 `_drawing_of_target` 为 `None` → `E_FIELD_OUT_OF_RANGE`（已登记码），runner 0 次、无 started；
  - 解析出的图号与 `spec.drawing_id` 不等 → `E_DRAWING_NOT_ACTIVE`；
  - 相等 → `require_active`。
- 去掉两套解析：`_looks_like_code_task`、跨图比较、`_drawing_closed_reason` 共用同一规范化。
- 补测试：`DRW-0022\T03`、`DRW-0022 /T03`、`DRW-0022/T03/extra` 无 drawing_id/三轴 → 拒，runner 0、账本无新增；`DRW-0021/T03` + drawing_id=DRW-0021 + 已注册激活 → 放行。

## 验证

```
py -m unittest tests.test_dispatch_events
py -m unittest tests.test_worker_contract.Stage tests.test_worker_contract.Activation
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r7」一节；保留 r1–r6。日志追加到 `run/`。

最后一行 `STATUS: done`。
