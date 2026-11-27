**T03 复审阻塞。** `once` 的正常路径已按三事件接线，但 `Ledger.append` 仍能写入回放器拒绝的生命周期。

- **P1 · 直写允许无请求启动、重复结束。** 没有 `requested` 时，直写首条 `started` 会成功。正常三事件结束后，再直写同 ID 的第二条 `ended` 也会成功。两种情况都会写行并推进 HEAD，随后 `dispatch_events` 回放该 ID 时拒绝。应在持锁写入前校验完整迁移，并为两条路径断言拒绝前后段文件和 HEAD 字节一致。[写入判定](F:/codist/src/codist/ledger_core.py:198) · [回放判定](F:/codist/src/codist/worker_runtime.py:91)
- **P1 · 结束事件可借用其他对象的启动记录。** 直写门禁只接收 `payload.dispatch_id`。已有 A 的 `started` 时，传入 `object.id=B`、`payload.dispatch_id=A` 的 `ended` 仍能落账，实际没有 B 的 `started`。应在追加前核对新事件的 `object` 与 payload 身份一致。[直写入口](F:/codist/src/codist/ledger_store.py:324)
- **P2 · 缺字段负例没有验证图纸指定的错误码。** `ended` 缺 `outcome` 确实被拒绝，但诊断只有通用 `E_PAYLOAD_SCHEMA` 和中文缺键文案。测试也只匹配文案，图纸 §4 指定的 `E_FIELD_MISSING` 没有得到验证。[图纸要求](F:/codist/drawings/DRW-0020.md:131) · [形状校验](F:/codist/src/codist/ledger_shapes.py:391) · [测试断言](F:/codist/tests/test_worker_contract.py:1133)
- **P2 · 跨图改动缺施工前哈希。** 收据中的七个最终 SHA-256 均与工作区一致，但 `ledger_core.py`、`ledger_shapes.py`、`dispatch.py` 只有改后值。应补入可追溯的 T03 开工基线，尤其是已由 T02 修改的 `dispatch.py`。[任务要求](F:/codist/dispatch/C10-M7/T03/prompt.md:50) · [收据](F:/codist/dispatch/C10-M7/T03/receipt.md:33)

其余重点已核对。四类派发事件均限 supervisor。`once` 在 runner 前落 `started`、返回后落 `ended`，单轮预算只取两个事件的 `at`，超时归零。迁移测试保留了缺 `started` 时段文件和 HEAD 不变、运行中同 ID 冲突、三轮预算独立及历史两事件只读回放的断言。单独写 `deferred` 只产生一条事件，本轮证据没有把假探针当成 DRW-0021 的全失败路径。

既有 r2 日志记录 17 项、AC-171 五例逐项及 190 项回归通过。本次只读审查未跑套件。Git 状态未见注册图纸或账本差异，其他未跟踪文件无法仅凭当前状态归因于 T03。`arch check` 已按约排除。只读权限下无法写入 `dispatch/C10-M7/T03/codex-review-r2.md`，结论以本回复交付。

REVIEW: block