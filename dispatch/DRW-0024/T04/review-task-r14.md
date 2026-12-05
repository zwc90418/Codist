# DRW-0024/T04 rev1 — R14 只读复审

按图纸 T04 和 `ruling-1.md` 至 `ruling-9.md`，以后续裁定为准。静态核销 `review-r13.json` 的六项 P1：轮次 pins 对照、非 code 占位冲突、不覆盖改名前后中断、成功前同链核验、缺失/未实现的探测拒绝、确实持有的残留目录。查找新的 P0/P1，并逐项列仍成立的 P2。关注 `review_report.py`、`review.py` 的发布段及 `tests/test_submit_review_report.py`。只读，不运行测试、不改工作树/Git/账本。

只输出 JSON 对象，不加围栏：{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}。
