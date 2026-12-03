# DRW-0056/T02 R39 只读自评审

本班职责：复核 DRW-0056 rev4 的 T02 R39 增量，逐条给出 P0/P1/P2 与文件、行号、触发条件、影响和证据。首行写 `P0=<n> P1=<n> P2=<n>`，空档计 0。

只读。不要编辑文件、写 Git、运行测试套件或触碰账本、图纸、ARCH、`reviews/`。读 `dispatch/DRW-0056/T02/prompt-repair-r39.md` 与 `investigation-r37-result.md` 的 #6、#7、#8 和统一处置建议第 1、5 条。

本轮仅改 `src/codist/review_checks.py`、`src/codist/doc_delta.py`、`tests/test_doc_review_run.py`。从 `run/r39/08-review-diff.patch` 读相对开工工作树的增量，定位后核对当前文件。`git diff -- src/codist/review_checks.py tests/test_doc_review_run.py` 含前轮改动，`doc_delta.py` 开工时已存在于未跟踪工作树。`dispatch.py`、`submit.py` 等在途改动超出本轮评审范围。已跑证据在 `run/r39/`，其中 `07-audit.out` 记录 #6 两个负例的实际 finding 路径及断言 AST 对照。

1. 核对执行重放和前驱核验在签发 `.raw` 读取凭据前均校验宿主绑定、主报告/收据/exec 身份、材料条目与 pin 一一对应、路径到原文 SHA 的精确映射及 seal。查漏检或误杀，核对合法空 pin 和空材料、缺 `.raw` 与 `.raw` I/O 故障的分流、`SealedBytes` 构造和字节读取边界。
2. 核对非空 pin 会逐件比较受信整件的身份、路径、原文 SHA、长度和内容哈希。查仅给摘录、靠等价转义替换或替换来源是否还能通过，并核对展示元数据只消费核验结果。
3. 核对 #6 使用真实 exec 只更新篡改字段及受影响绑定，PRD `/rubric`、ARCH `/coverage/lines` 确实各自到达目标。核对 #7 改用的观察断言、原链精确转交一次、独占缓存写点及 #8 合法 rev1 baseline 与错版真 exec 的组合是否仍严格，并查看是否存在为了过测试而写的特判。
4. 核对 `doc_delta._obj_raw_bytes` 的空元组缺项与曾用 `None` 的逐跳结果等价，保持双缺不可核、单缺为变化、有片段时按整组原始字节比较。
