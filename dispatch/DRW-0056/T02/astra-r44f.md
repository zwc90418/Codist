fail

### P0

无。

### P1

1. **前驱缺快照仍能掩盖非法展示行。** 取带 PRD 上游的合法 baseline ARCH 包，保留 `upstream_lines` 的路径键，只把对应行号列表改为 `[0]`，重绑收据后移除规范 `.raw`。签发器只比较键集，因此会签发并尝试读取 `.raw`，随后将前驱记为 `missing_snapshot`。行号从 1 开始，这个矛盾在读快照前即可判定。建议在签发器中校验每个值都是严格递增的正整数列表，并把这个变体加入现有零签发、零读取、零派发断言。[doc_receipt_binding.py:220](F:/codist/src/codist/doc_receipt_binding.py:220) · [review_checks.py:1608](F:/codist/src/codist/review_checks.py:1608)

2. **证据分片缺路径也能取得 `.raw` 读取凭据。** 从合法前驱收据的 `evidence_shards[0]` 删除 `path`，保留 `sha256` 并重绑收据。分片数量和摘要列表都没变，`check_evidence_shards` 会放行。路径直到读取证据分片时才校验，缺 `.raw` 时根本走不到那里，损坏的清单会被归为可降级的快照缺失。建议签发前逐项校验分片路径、摘要与字节长度，拒因定位到具体清单项。[doc_receipt_binding.py:113](F:/codist/src/codist/doc_receipt_binding.py:113) · [review_checks.py:1529](F:/codist/src/codist/review_checks.py:1529)

3. **带仓库会话的非执行重建仍会外逸 `StoreError`。** 使用含未指定版本跨图依赖的合法图纸包，损坏图纸注册表，再以 `root`、候选 `raw` 和 `require_execution=False` 调用 `verify_document_receipt`。该分支经 `_replay_upstream_lines → _scope_and_pins → latest_revision` 读取注册表，绕过了 `_binding_materials` 中的异常转换。调用方拿不到 `E_REVIEW_RECORD_STALE` 和对象路径。建议在共用的跨图取证边界保留 `exc.path` 与 `exc.detail`，并让同一损坏注册表用例覆盖两种重放模式。[review_checks.py:1364](F:/codist/src/codist/review_checks.py:1364) · [doc_materials.py:381](F:/codist/src/codist/doc_materials.py:381)

### P2

1. **主报告可声明与受信执行记录矛盾的尝试次数。** 对一次成功执行的合法包，只将 `report.input.doc_receipt.attempt_count` 从 `1` 改成 `0`。生产端用 `len(exits)` 写入该字段，重放端核对了 exec 与收据的 `exits`，却没有将主报告计数与它们比较，因此重放仍可返回 `ok=True`。建议签发时按非布尔整数核对 `attempt_count == len(exits)`，并对该字段断言精确拒因。[doc_review.py:260](F:/codist/src/codist/doc_review.py:260) · [doc_receipt_binding.py:278](F:/codist/src/codist/doc_receipt_binding.py:278)

计数：P0 0，P1 3，P2 1。