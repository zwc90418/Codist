P0=0 / P1=1 / P2=1

1. **[P1，第 1 项] 原子性理由仍以模板代替逐条判断，签名断言仍可绕过。** 70/86 条理由共用“都回到同一判断；拆开会重复 owner/due，故 keep”后缀。单一验证命令可能包含多个独立判据，不能据此证明需求不可拆分，例如 [REQ-89](F:/codist/reviews/PRD-0001.rev17.review.json:1481)。[测试第 130 行](F:/codist/tests/test_review_record.py:130)只检查冒号，没有核对理由中的真实验证签名。内存保留 REQ-69，将其余 85 条替换为“各自 REQ＋全部 AC 编号＋`command:FAKE`＋同一句话”，测试仍通过。应补逐条拆分或保留的依据，并核对所引用签名与 PRD 一致。

2. **[P2，第 3 项] 注册指引引用不存在的替代报告，且仍残留旧哈希。** [第 5 步](F:/codist/dispatch/M3/B1c/report.md:145)要求从 `dispatch/M3/B1c-fix/report.md` 取得签名哈希，但该文件不存在；[第 8 步](F:/codist/dispatch/M3/B1c/report.md:150)仍称当前哈希为 `a470f768`。本轮重算为 `1c0887e6430ab1c49301ce8c09ee89ffe702e8ad9758e9f268b162c758d5a9ef`。应补齐替代报告并同步第 8 步，使注册指引可执行。

已核，证据在 [原子性测试](F:/codist/tests/test_review_record.py:129)：指定的“85 条仅保留 REQ 编号＋同一句话”变异确实变红；REQ-05 拆分有 [AC-08/AC-09](F:/codist/prd/PRD-0001.md:1250) 的不同验收标准与命令支持；REQ-69 的 split、六条、AC-88 断言通过。

已核，证据在 [W-16 negative](F:/codist/dispatch/M3/B1c/DRW-0013.candidate.md:545)及[报告消费测试](F:/codist/tests/test_blind_extraction.py:269)：仅在内存移除包装层调用，指定测试即因报告字段为 `None` 变红，不再靠另一处复算兜底。

已核，证据在 [报告顶部废止注记](F:/codist/dispatch/M3/B1c/report.md:3)及[正式复核命令](F:/codist/dispatch/M3/B1c/report.md:139)：非 strict 指令已移除，`81a2e28f…` 已明确废止。

本轮实跑 11 条只读测试通过；strict drawing check、scan 均返回 0，evaluate 为 8/8、pending 为空。未重跑会落盘的完整测试集；未修改文件。