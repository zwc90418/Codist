# 独立复审：DRW-0021/T03 r6（最终）

只读复审。核对 `codex-review-r4.md` 的大小写前缀 P1 是否修复，并检查是否还有同类 target 变体绕过。

**只报**会让 AC-175 失败或让 worker 绕过代码激活门的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/dispatch.py` 的 `target` 规范化/前缀判定
- `tests/test_worker_contract.py`、`tests/test_dispatch_events.py`
- `dispatch/DRW-0021/T03/receipt.md` r6 节

## 核对

- `drw-0022/T03`、`DrW-0022/T03` 无 drawing_id/三轴 → `E_DISPATCH_NO_STAGE`，runner 0、账本无新增；
- 小写目标 + `drawing_id=DRW-0021` → `E_DRAWING_NOT_ACTIVE`；
- 普通 `T01`/`offline` legacy 仍兼容；
- 其他等价变体（混合大小写、尾随空格、`DRW-0022` 无斜杠）是否仍可绕过。
