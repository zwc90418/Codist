# 独立复审：DRW-0021/T03 r7（最终）

只读复审。核对 `codex-review-r5.md` 的跨图 target 解析 P1 是否修复，并检查同类变体。

**只报**会让 AC-175 失败或让 worker 绕过代码激活门的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/dispatch.py` 的 `_drawing_of_target` / `_dispatch_target` / 激活门
- `tests/test_worker_contract.py`、`tests/test_dispatch_events.py`
- `dispatch/DRW-0021/T03/receipt.md` r7 节

## 核对

- `DRW-0022\T03`、`DRW-0022 /T03`、`DRW-0022/T03/extra` 无 drawing_id/三轴 → 拒，runner 0、账本无新增；
- 解析出的图号与 `drawing_id` 不等 → `E_DRAWING_NOT_ACTIVE`；相等且已注册激活 → 放行；
- 普通 `T01`/`offline` legacy 仍兼容；
- 是否还有未覆盖的路径变体。
