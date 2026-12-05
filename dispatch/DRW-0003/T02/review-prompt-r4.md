# 独立只读评审（第四轮）：DRW-0003 / T02 的最后一轮复核

你是独立评审者，只读。仓库根：`F:\codist`。第三轮只剩 1 条 P1（例外行数）与 1 条 P2（file 证据内容摘要）。

本轮修复：
1. `closure_model.evidence_entries` 的 `kind:"file"` 条目补 `content_sha256 = output_sha256`（文件内容哈希），
   文件内容变化现在会改变 `content_digest`。
2. `DRW-0003` 升 rev6（seq 78）：`ratchet_exceptions` 更新为
   `src/codist/closure.py: 560`、`src/codist/closure_model.py: 418`，owner=supervisor、due=DRW-0005。
   T02 的代码到此冻结，之后不再改这两个文件。

请核对：
- 实际行数是否正好 560 / 418（用你选的方式数）；
- file 证据的 `content_digest` 是否随文件内容变化，且 `evidence_digest` 仍是幂等键；
- rev6 除例外、revision、hash 外有没有改别的合同内容；
- 有没有新 P0/P1。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收（P0/P1 未清）**。
