# 独立复审：DRW-0021/T03 r9（最终，按正常输入边界）

只读复审。核对 `codex-review-r7.md` 的盘符路径 P1 是否修复。

**判定边界**：T03 只对**正常代码派工输入**（`DRW-xxxx/Txx`、`DRW-xxxx`）负责。任何含 `:`、`\`、前导 `.`/`/`、空段、`.`/`..` 段的 target 都是非法输入，只要在进入 legacy/runner 前被拒（`E_FIELD_OUT_OF_RANGE` 或 `E_DISPATCH_NO_STAGE`，runner 0、账本无新增），即算通过；不要为更极端的畸形字符串要求逐字符白名单。**只报**正常输入仍能绕过激活门的 P1。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/dispatch.py` 的 target 入口
- `tests/test_worker_contract.py`、`tests/test_dispatch_events.py`
- `dispatch/DRW-0021/T03/receipt.md` r9 节

## 核对

- `C:DRW-0022/T03`、`C:\DRW-0022/T03`、`file:DRW-0022/T03` → 拒，runner 0、账本无新增；
- `DRW-0022/T03` 正常目标 + `drawing_id=DRW-0021` → `E_DRAWING_NOT_ACTIVE`；
- `DRW-0021/T03` + `drawing_id=DRW-0021` + 已注册激活 → 放行；
- `T01`/`offline` legacy 仍兼容。
