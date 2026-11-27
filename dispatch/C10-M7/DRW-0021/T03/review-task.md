# 独立复审：DRW-0021/T03 图纸激活与幂等

只读复审。不跑测试套件、不写 Git、不改文件。按 P0/P1/P2 列问题；无阻塞写 `REVIEW: pass`。

## 对象

- 图纸：`drawings/DRW-0021.md` §5「激活（T03）」、§6、§7
- 需求：REQ-150、AC-175（c1–c5）
- 实现：`src/codist/activation.py`、`src/codist/dispatch.py`（`DispatchSpec`、`once`、`main`）、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`
- 测试：`tests/test_worker_contract.py` 的 `Activation`；`dispatch/DRW-0021/T03/receipt.md`、`run/`

## 重点

1. `drawing.activated` 是否真进事件闭集、能力表只允许 supervisor、形状 `{drawing:{id,rev}}` 深校验；worker 能否写。
2. 幂等键是否含 `(drawing_id, revision)`；同键重复激活是否只留一条，跨归档/重启是否仍幂等；不同 revision 是否各自独立。
3. 旧版本激活是否不能放行新版本；`require_active` 是否精确匹配 revision。
4. 代码派工是否在 `requested` 之后、`started` 之前判激活；未激活/缺 `drawing_id`/`drawing_revision` 是否 `E_DRAWING_NOT_ACTIVE` 且 runner 不调用、不写 started。
5. 手工 `codist.dispatch activate` 与 tick 是否只调用同一 `activation.activate`；事件是否同形（除 at/hash）。
6. 非督导发起是否拒；拒绝是否留 `capability.denied`（若实现）。
7. 干跑是否未被误加激活要求（T04 接缝）。

## 输出

P0/P1/P2 + 文件行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
