# 独立复审：DRW-0021/T03 r5（收敛）

只读复审。先读 `codex-review-r3.md`，只核对 target 前导空白旁路是否修复，以及是否引入新旁路。

**只报**会让 AC-175 直接失败或让 worker 绕过代码激活门的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/dispatch.py` 的 target 规范化与 `_looks_like_code_task`
- `tests/test_worker_contract.py` 的 `Activation`/`Stage`、`tests/test_dispatch_events.py`
- `dispatch/DRW-0021/T03/receipt.md` r5 节、`run/r5-*`

## 核对

- `" DRW-0022/T03"` 无 drawing_id、无三轴 → `E_DISPATCH_NO_STAGE`，runner 0、账本无新增；
- `"DRW-0022/T03"` + `drawing_id=DRW-0021` → `E_DRAWING_NOT_ACTIVE`；
- 普通 `T01`/`offline` legacy 仍兼容；
- 有无其他 target 写法（大小写、tab、全角空格、尾随 `/`）绕过前缀判定。
