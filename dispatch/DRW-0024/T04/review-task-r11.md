# DRW-0024/T04 rev1 — R11 只读复审

以 drawings/DRW-0024.md 的 T04 和 dispatch/DRW-0024/T04/ruling-1.md 至 ruling-8.md 为合同，后裁定覆盖前文冲突。逐项核销 review-r10.json 的 4 项 P1，复查既有修复是否回退，并按新合同列出仍成立的 P0/P1/P2。只读静态核对源码和测试，不运行测试套件，不写工作树、Git 或账本。

重点核对 review.py → review_channel.publish_run_files → 原子 no-clobber 发布及整批回滚，正式 JSON 在同一个轮次锁内最后可见，扫描不把提交前的 staging 当作发布，也不因临时硬链接或发布后候选缺失而回到更早轮。对照 tests/test_submit_review_report.py 的真实发布钩子和三态。正式放行仍须重验快照、作答、前报、派发及 blast，历史回放不决定放行。核对 ReviewEntry 两个原不变量。

仅输出 JSON 对象，不加围栏：{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}。
