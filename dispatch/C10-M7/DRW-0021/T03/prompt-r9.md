# C10-M7 · DRW-0021/T03 r9：target 拒绝盘符/反斜杠/点前缀

r7 复审只剩 Windows 盘符相对路径（`C:DRW-0022/T03`）绕过。不要再逐个补变体，直接在 target 规范化入口做拒绝：

## 改动

`dispatch.py` 的统一 target 入口（`_dispatch_target` / `_normalize_target`）：

- `text = target.strip()`；
- 含 `:` 或 `\` → `E_FIELD_OUT_OF_RANGE`（盘符/Windows 路径）；
- 以 `.` 或 `/` 开头 → 拒；
- 按 `/` 分段，任一段为空、`.`、`..` → 拒；
- 只有通过上述检查后，才做 `DRW-` 代码目标与 legacy 分流。

这样 `C:DRW-0022/T03`、`C:\DRW-0022/T03`、`./DRW-...`、`//DRW-...`、`DRW-0022/../T03` 都在分派前被拒，runner 0、账本无新增。

补测试覆盖 `C:DRW-0022/T03`、`C:\DRW-0022/T03`、`file:DRW-0022/T03`；保留 `DRW-0021/T03`、`T01`、`offline` 兼容。

## 验证

```
py -m unittest tests.test_dispatch_events
py -m unittest tests.test_worker_contract.Stage tests.test_worker_contract.Activation
```

指定回归同 r1。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T03/receipt.md` 追加「r9」一节；保留 r1–r8。日志追加到 `run/`。

最后一行 `STATUS: done`。
