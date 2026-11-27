**T03 r3 仍有一条 P2 未关闭：`dispatch.py` 的开工基线缺少可核验的来源。** 两条 P1 和缺字段诊断的 P2 均已关闭。

- **收据基线**　三组前后哈希均已列出，三个改后值与工作区字节一致。`ledger_core.py`、`ledger_shapes.py` 的改前值也与 `f64c9d1` 一致。`dispatch.py` 的 `47bb81b5…` 来自 T02 早期收据，之后 T02 r3 又修改了 `once` 的入口校验顺序。关闭此项需要能对应到 T02 r3 完工或 T03 开工时点的文件快照或摘要。[T03 收据](F:/codist/dispatch/C10-M7/T03/receipt.md:42) · [T02 摘要](F:/codist/dispatch/C10-M7/T02/receipt.md:51) · [T02 r3 评审](F:/codist/dispatch/C10-M7/T02/codex-review-r3.md:4)
- **直写拒绝**　`Ledger.append` 在锁内验证前驱，先于轮转、写行和更新 HEAD。无同 ID `requested` 的 `started`、重复 `started` 或 `ended`、借用 A 的 `started` 给 B 写 `ended` 均被拒绝。负例逐字节比较当前段、归档段和 HEAD，并区分 HEAD 缺失。[写入门禁](F:/codist/src/codist/ledger_store.py:324) · [迁移判定](F:/codist/src/codist/ledger_core.py:196) · [快照断言](F:/codist/tests/test_worker_contract.py:864)
- **缺字段诊断**　`ended` 缺 `outcome` 时，测试同时断言诊断含 `E_FIELD_MISSING` 和字段名、`error_class` 为 `payload_schema`、账本码仍为 `E_SEGMENT_TAMPERED`。账本错误码闭集未变。[形状校验](F:/codist/src/codist/ledger_shapes.py:393) · [错误断言](F:/codist/tests/test_worker_contract.py:1215)
- **旧测试迁移**　缺 `started` 时拒写、运行中同 ID 冲突且第二个 runner 调用为零、三轮预算逐轮独立核算、历史两事件只读回放的断言均保留。历史回放还检查原始段字节一致、HEAD 仍缺失。[同 ID 冲突](F:/codist/tests/test_worker_contract.py:1063) · [缺 started](F:/codist/tests/test_worker_contract.py:1097) · [三轮预算](F:/codist/tests/test_worker_contract.py:1132) · [历史回放](F:/codist/tests/test_worker_contract.py:1185)

本次仅作只读复核，未运行套件，未写入 `dispatch/C10-M7/T03/codex-review-r3.md`。

REVIEW: block