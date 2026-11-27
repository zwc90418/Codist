# 独立复审：DRW-0021/T03 r2

只读复审。不跑测试套件、不写 Git、不改文件。先读 `codex-review.md`，核对 P1-1、P1-2、W-06 是否修复。

## 对象

- `src/codist/activation.py`、`src/codist/dispatch.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`
- `tests/test_worker_contract.py` 的 `Activation`（10 项）
- `dispatch/DRW-0021/T03/receipt.md` r2 节、`run/r2-*`

## 验收

1. **P1-1 目标图号**：`once` 是否核对 `spec.target` 的图号与 `drawing_id`；不同图号即使别的图已激活也拒，runner 0 次、无 started。
2. **P1-2 注册前置**：`activate` 是否要求同 `(drawing_id, revision)` 的 `drawing.validated`；未注册版本是否拒且不追加；归档中的注册是否可放行。
3. **W-06 缺参**：缺 `--revision` 是否 `E_FIELD_MISSING` 退出 2。
4. 是否引入新的放行旁路。

## 边界（本轮不作为阻塞）

- 手工 CLI 的 supervisor actor 是工具上下文约定（与 `review`/`arch`/`dispatch` 既有命令相同）；worker 入口是 API，直接 actor 已由能力表拒。若部署允许 worker 调用 CLI，这是全仓信任模型问题，不在 T03 单独修。
- 无三轴的 legacy spec 按 REQ-146 历史兼容；不在 T03 补激活门。只有当它能让**新代码派工**绕过激活时才算 P1，请给出具体调用形状。

## 输出

P0/P1/P2 + 行号；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
