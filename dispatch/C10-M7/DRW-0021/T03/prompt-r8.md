# C10-M7 · DRW-0021/T03 r8：点路径前缀不得落入 legacy

r6 复审只剩一条 P1：`./DRW-0022/T03`、`.\DRW-0022/T03` 以点路径前缀开头，`_looks_like_code_task` 为假，落入 legacy。

## 改动

统一目标规范化（`dispatch.py` 一处函数，所有 target 解析共用）：

- `text = target.strip().replace("\\", "/")`；
- 去掉开头的 `./`（可重复）；
- 若 `text` 以 `/` 开头、含 `/./`、含 `/../`、或等于 `..` → 视为非法代码目标；
- 取第一段，`re.fullmatch(r"DRW-\d+", first, re.IGNORECASE)`；
- 非法但 `text.upper().startswith("DRW-")` 或含 `DRW-` 段 → 拒，不能进 legacy。

`once` 在 legacy 分流前用该函数：
- 解析不出图号但目标明显是图纸/代码路径 → `E_FIELD_OUT_OF_RANGE`；
- 解析出图号且与 `drawing_id` 不等 → `E_DRAWING_NOT_ACTIVE`；
- 相等 → `require_active`。

补测试：`./DRW-0022/T03`、`.\DRW-0022/T03`、`//DRW-0022/T03`、`DRW-0022/../T03` 无 drawing_id/三轴 → 拒，runner 0、账本无新增；`./DRW-0021/T03` + drawing_id=DRW-0021 + 已注册激活 → 放行（如果合法）或按同一规则拒绝，测试与实现一致。

## 验证

```
py -m unittest tests.test_dispatch_events
py -m unittest tests.test_worker_contract.Stage tests.test_worker_contract.Activation
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r8」一节；保留 r1–r7。日志追加到 `run/`。

最后一行 `STATUS: done`。
