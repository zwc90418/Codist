已修复 T03 账本直写。`Ledger.append` 在写锁内基于已验证的前驱校验 `started`、`ended` 和 `deferred`，并核对四类派工事件的对象 ID。拒绝用例逐字节确认段文件和 HEAD 保持原样。

`ended` 缺 `outcome` 时，诊断文本包含 `E_FIELD_MISSING`，`error_class` 仍为 `payload_schema`，账本拒绝码仍为 `E_SEGMENT_TAMPERED`。

`Events` + `Budget` 共 21 项、AC-171/c1–c5 逐项及指定回归 190 项均退出 `0`。日志索引和三组前后 SHA-256 已写入 [T03 收据](/F:/codist/dispatch/C10-M7/T03/receipt.md:9)。`dispatch.py` 的基线采用 T02 收据所载摘要，T02 r3 未另记交接摘要。

STATUS: done