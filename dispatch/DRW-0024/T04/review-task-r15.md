# DRW-0024/T04 rev1 — R15 只读复审

按图纸 T04 和 ruling-1 至 ruling-9，后续裁定覆盖前文。静态核销 `review-r14.json` 四项 P1：损坏的派发归属和正式路径不让最高轮回退；轮锁内检查占位且零写证据；预登记前后与不可覆盖改名前后中断；正式文件不误认成目录残留。核对对应的 `tests/test_submit_review_report.py` 用例，并查找新 P0/P1。仍成立的 P2 逐项列出。只读，不运行测试，不改工作树、Git 或账本。

只输出 JSON 对象，不加围栏：{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}。
