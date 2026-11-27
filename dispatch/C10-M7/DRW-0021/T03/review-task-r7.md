# 独立复审：DRW-0021/T03 r8（最终）

只读复审。核对 `codex-review-r6.md` 的点路径/绝对路径 P1 是否修复，并检查同类 target 变体。

**只报**会让 AC-175 失败或让 worker 绕过代码激活门的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/dispatch.py` 的 target 规范化（`_dispatch_target`/`_drawing_of_target`）
- `tests/test_worker_contract.py`、`tests/test_dispatch_events.py`
- `dispatch/DRW-0021/T03/receipt.md` r8 节

## 核对

- `./DRW-0022/T03`、`.\DRW-0022/T03` 无 drawing_id/三轴 → 拒，runner 0、账本无新增；
- `//DRW-0022/T03`、`DRW-0022/../T03`、`DRW-0022 /T03` 等点段/绝对路径 → 拒；
- `./DRW-0021/T03` + drawing_id=DRW-0021 + 已注册激活 → 放行；
- 普通 `T01`/`offline` legacy 仍兼容；
- 是否还有未覆盖的 target 写法。
