P0=0 / P1=1 / P2=0

1. **P1：keep 仍以验证形式代替业务原子性判断，第五轮问题未完全修复。**

   15 条 keep 并非全部只有一个验收面，明确反例包括：

   - [REQ-08](/F:/codist/reviews/PRD-0001.rev17.review.json:816)：空转不落账、单 tick 最多推进一个动作，可分别失败；理由仍是“只有这一条验证命令”。
   - [REQ-10](/F:/codist/reviews/PRD-0001.rev17.review.json:835)：督导在 5 秒内接手、worker 不停轮，是两个独立可检查的要求；理由仍是“只有这一条人工验收记录”。
   - [REQ-18](/F:/codist/reviews/PRD-0001.rev17.review.json:894)：能查询、能核销、禁止自动降级，包含三个验收面，却因一条查询命令而 keep。

   [测试规则](/F:/codist/tests/test_review_record.py:114)复算的是关键词与签名，漏掉上述通过逗号、“且”等表达的独立要求，并把错误结论锁定为预期。单句判据不等于单一验收面。

   **修复要求：**逐条按业务义务能否独立失败复核 keep，说明保留所依据的业务耦合；测试应锁定经复核的结论与反例，不能仅复刻关键词规则。

已核，证据在 [REQ-88 记录](/F:/codist/reviews/PRD-0001.rev17.review.json:1576)：已为 split；当前确为 71 split / 15 keep。[原子性测试](/F:/codist/tests/test_review_record.py:90)基线通过，内存中逐条将 15 条 keep 改成 split、逐条将理由替换为同一句，30 次变异均被拦截；全程未改文件。