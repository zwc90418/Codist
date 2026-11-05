P0=0 / P1=1 / P2=0

1. **[P1，原问题部分未修] 原子性结论仍由模板代替实质判断。** 70/86 条理由仍共用后缀：“这是单一验收面（一个 AC 覆盖全部判据），拆开不会产生独立证据，故 keep”。[REQ-89](/F:/codist/reviews/PRD-0001.rev17.review.json:1481) 已引用真实 AC-108 判据与完整签名，但这些引用不能证明不可拆：问题数量、成本卡、driver、minimal 豁免已有各自独立的拒绝测试，本轮实跑相关 23 条测试全部通过。[split 集合断言](/F:/codist/tests/test_review_record.py:114) 仍按多个 AC、不同签名判 split，仅特判 REQ-69，因此遗漏单 AC 多独立判据。应逐条说明保留的业务耦合依据；可独立验收的应判 split，不能仅凭 AC 或命令数量决定。

已核，证据在[签名断言](/F:/codist/tests/test_review_record.py:133)：保留 REQ-69、替换其余 85 条理由的两种内存变异均报错；含全部 AC 编号及 `command:FAKE` 的变异在第 134 行失败。86 条理由的判据前 52 字、实际 `cmd`/`steps` 签名均匹配 PRD。

已核，证据在[替代报告](/F:/codist/dispatch/M3/B1c-fix/report.md:8)：完整哈希与重算的 `1c0887e6430ab1c49301ce8c09ee89ffe702e8ad9758e9f268b162c758d5a9ef` 一致；[注册步骤](/F:/codist/dispatch/M3/B1c/report.md:144)已引用该报告，第 8 步为 `1c0887e6`。无 `a470f768` 残留，`81a2e28f` 仅作已废止的历史记载。

已核，证据在[W-16 消费断言](/F:/codist/tests/test_blind_extraction.py:269)：内存移除包装层 `extraction_diff` 调用后测试报错。

本轮共 35 条只读测试通过，3 项内存变异均被拒绝；未修改文件，未重跑会落盘的全量测试。