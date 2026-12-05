P0=0 / P1=1 / P2=0

1. **[P1，原问题未完全修复] keep 仍以验证形式代替原子性判断。** 原“70/86 同一后缀”已变为三种模板：command 32 条、manual 16 条、file 1 条，但没有补足业务不可拆的依据。[REQ-88 的理由](F:/codist/reviews/PRD-0001.rev17.review.json:1513)仍称“拆开不会产生第二条命令”，而 ADR 可证伪性、评审事实核对、规模债增长与逾期已有独立检查，见[相关测试](F:/codist/tests/test_arch_review.py:20)，本轮实跑通过。正文 marker 与命令数量不足以识别这些独立要求。内存变异进一步确认：保留 AC 引用，将所有 keep 结尾轮换为 `same conclusion 0/1/2`，测试仍绿；将 REQ-88 改为 split，反而被[集合断言](F:/codist/tests/test_review_record.py:132)拒绝。应逐条判断业务耦合与独立验收面，并据此修正记录及断言。

已核，证据在 [REQ-89](F:/codist/reviews/PRD-0001.rev17.review.json:1523)：已判 split，四组拒绝测试支持理由；改回 keep 的内存变异测试失败。

已核，证据在[原子性断言](F:/codist/tests/test_review_record.py:114)：37 split / 49 keep 与声明的 marker、不同签名及特判规则一致；86 条理由均包含对应判据前 52 字及签名。所有 keep 替换为同一句理由，或仅统一结尾，测试均失败。

本轮 72 条只读测试通过，完成 5 项内存变异；未修改文件，未重跑会落盘的全量测试。