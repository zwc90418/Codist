# 独立调查二：DRW-0056/T02 的「每跳可见窗口」证据判据

只读设计调查（`gpt-6.2-astra`，high，只读）。先读 `dispatch/DRW-0056/T02/astra-r22.md`（4 P1 + 3 P2）、`astra-r20.md`、`dispatch/M10/investigation-0056-evidence-design-result.md`、`src/codist/review_checks.py` 的 `_visible_line_ranges`/`_quote_hits`/`_hit_binding`/`_evidence_preserved`/`_line_ctx`、`doc_review.shard_text`/`verify_evidence`。

## 现象

R21 已按“来源只从可见范围派生绑定”修，但 R22 仍有三条误继承 + 一条误拒：

1. 上游引文移到新版第 160 字符之后（前面加 161 空格），展示验证失败，逐跳却在目标完整对象里找到并 `ok`。
2. 分片切在词元内部时，片外同词可替代片内命中；同片两处同词被 `dict.fromkeys` 去重成一个。
3. 无标签文档（PRD/ARCH/图纸 `obj_slice`）申报行范围跨围栏，换行 LF→CRLF 仍 `ok`（`_line_ctx` 用 `\n` 重拼）。
4. 重复 `id` 局部核验把“引文越过对象边界”判成 `cur_changed`（应为 `unverifiable`）。

## 待验证的根判据

**每一跳都必须在该跳的实际可见窗口内重建同一次命中，目标端禁止在完整对象里重搜。**
- 来源端记录：命中所在的材料/分片/摘录窗口（`start_byte/end_byte`、160 字符前缀、围栏内外）、命中在窗口内的相对区间、所属词元（含词元内区间）。
- 逐跳：从该跳已验的请求/分片/摘录（或 `prior_chain` 快照）重建同一窗口；命中必须落在窗口内且相对区间一致；重建不出窗口 → `unverifiable`，不得退回 `_line_ctx`/完整对象。
- 无标签整对象（`obj_slice`）与散文同样走这条；`_line_ctx` 只在能证明窗口等价时使用，且要保留原始换行。

## 请回答

1. 该根判据能否同时关闭 R22 四条与 R20/R18 旧例？指出任何仍可绕过的组合（尤其：窗口边界、CRLF、词元内切分、同词多处、跨对象边界、`prior_chain` 中间快照）。
2. 中间版没有窗口证据（只有确认投影或没有该跳请求）时，正确结果是 `unverifiable` 还是可局部证明？给出与 R21 P1-4「重复 id 进 current」兼容的判定。
3. 该方案是否需要在 `doc_review`/`review_report` 里持久化窗口（当前收据是否已含 `start_byte/end_byte`、摘录前缀、围栏）？若需要，是否仍在 T02 写集内、行数代价多少（现 1999/2000）。
4. 性能：同词多处、长字段重复命中，如何做到线性（缓存键、窗口内索引）。
5. 给最小实现要点（函数级）与需要新增/改写的回归清单；不要写完整代码。

## 输出

`verdict: sound | sound-with-changes | unsound`，逐条回答，最后给“若 sound-with-changes，必须改哪几处”。
