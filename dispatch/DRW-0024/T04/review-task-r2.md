# DRW-0024/T04 rev1 只读复审 R2

读 `drawings/DRW-0024.md` 的 T04、此目录三份裁定和 `review-r1.json`。核对工作树中的 `review_report.py`、`review.py`、`submit.py`、`codes.py`，以及 `test_review_report.py`、`test_submit_review_report.py`、经授权的码表测试输入和历史清单迁移。逐条核销 R1 七项 P1，查新的 P0/P1/P2；不要运行测试套件、不要写文件/账本/Git，也不要把 `check` 当成放行。

重点：正式 JSON 生产失败零产物；校验与提交同一束、同一已读取报告的结构、闭集、活材料、快照、作答、前报与派发轮次；静态夹具和可重放历史不放宽运行报告；blast 正例非空、显式 break 引用、无正式对应 finding 拒；非 code 原判；冻结旧字节、派生视图确定性；已有通道和历史消费者读旧文件后缀/路径，是否需要另行授权迁移。检查越权和架构层级。

仅输出 JSON 对象（无围栏）：`{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}`。只报可定位问题；没有问题时 findings 为空。
