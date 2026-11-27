# 独立复审：DRW-0021/T03 r4

只读复审。不跑测试套件、不写 Git、不改文件。先读 `codex-review-r2.md`，核对两条 P1 是否修复。

## 对象

- `src/codist/activation.py`、`src/codist/dispatch.py`
- `tests/test_worker_contract.py` 的 `Activation`/`Stage`、`tests/test_dispatch_events.py`
- `dispatch/DRW-0021/T03/receipt.md` r3/r4 节、`run/r3-*`、`run/r4-*`

## 核对

1. **既有激活不得绕过注册**：`require_active` 与 `activate` 的同键重放是否都要求同 `(id,rev)` 的 `drawing.validated`；只有 activated 的遗留账本是否拒；补 validated 后放行。
2. **无三轴代码任务不得新派工**：`once` 是否只对 `drawing_id` 存在或 `target` 以 `DRW-` 开头的无三轴 spec 返回 `E_DISPATCH_NO_STAGE`；普通 `T01`/`offline-stage-fixture` 的 legacy 通用派工是否仍可只读重放/兼容。
3. 是否引入新的放行旁路。

## 边界

- CLI supervisor actor 信任模型、legacy 通用两事件回放不在本轮阻塞范围；只判它们是否被用来绕过代码激活门。

## 输出

P0/P1/P2 + 行号；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
