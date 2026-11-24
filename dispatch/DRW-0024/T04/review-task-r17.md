# DRW-0024/T04 rev1 — R17 只读复审

按图纸 T04 与 ruling-1 到 ruling-9 静态核销 `review-r16.json`：第二轮正式报告的 `input.run_report` 被篡改为另一路径（已有首轮报告及不存在的路径）时，有、无候选都拒绝旧轮；指向仍完好的原报告的未签收副本不误阻签收。核对 `src/codist/review_report.py` 及 `tests/test_submit_review_report.py`，查找新 P0/P1，逐项列仍成立的 P2。只读，不运行测试，不改工作树、Git 或账本。

只输出 JSON 对象，不加围栏：{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}。
