R43 按施工合同 §3.3 暂停，已写入 [blocked-r43.md](/F:/codist/dispatch/DRW-0056/T02/blocked-r43.md)。

现有测试要求 `SealedBytes` 的唯一构造点是 `doc_snapshot.seal_prior_bytes`。R42 要求把构造点迁到 `doc_receipt_binding`，R43 又要求同批删除旧工厂。请督导授权同步更新这条结构测试的扫描范围和预期位置，保留唯一构造点断言。[现有断言](/F:/codist/tests/test_doc_review_run.py:6205)

基线文档评审 **38 项通过**。发现冲突后未修改代码或测试，未运行后续回归和自评审，未提交。