# DRW-0024/T04 rev1 — R12 只读复审

合同：T04 与 ruling-1.md 至 ruling-8.md，后裁定覆盖前文冲突。只读静态核销 review-r11.json 的 5 项 P1，复查有无新 P0/P1，逐项列仍成立的 P2。不得写工作树、Git 或账本，不运行测试。请集中读取 src/codist/review.py 的 run 发布段及旧报告扫描段、review_channel.py 的轮锁、review_report.py 的 verify_run_evidence 和 latest_completed_round，以及对应的 tests/test_submit_review_report.py、tests/test_review_lenses.py；用测试代码核对指定反例。RV-0007 当前正式 JSON 采用同批候选的确切字节，历史冻结夹具未改。

仅输出 JSON 对象，不加围栏：{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}。
