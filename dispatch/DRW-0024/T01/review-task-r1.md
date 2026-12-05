# DRW-0024 rev1 / T01 独立自评审

只读检查当前工作树。不要运行测试套件、改文件、写 Git 或写账本。忽略派工前已有的无关工作树改动。只评审下面七个实现/夹具文件与其生产调用路径：

- src/codist/code_bundle.py、src/codist/review.py、src/codist/submit.py
- tests/test_code_bundle.py、tests/test_worker_contract.py、tests/test_agents_config.py、tests/test_review_channel.py

依据：drawings/DRW-0024.md rev1 的 T01/W-01/EP-01，prd/PRD-0001.md 的 REQ-159/AC-185，dispatch/M8/M8B/dry-run-disposition3.md 的 P1-3/P2-1，dispatch/DRW-0024/T01/ruling-1.md。T02–T05 的结论、报告写出和通道改造不属于本轮。

重点找可复核的 P0/P1/P2：两种定位是否同一对象；裸制品是否可能绕过放行；canonical 字节、diff 与证据绑定；路径和输入边界；代码或任务证据变化后共同拒绝且不动旧字节；code 与其他评审类型兼容；裁定一旧断言是否保留；净行数不增、依赖方向正确。区分实际契约漏洞、T02–T05 已分工事项与无证据推测。只输出 JSON 对象，不加围栏：{"verdict":"pass|needs-fix","findings":[{"severity":"P0|P1|P2","path":"repo-relative path","line":1,"evidence":"code or contract","fix":"minimal remedy"}],"summary":"short explanation"}。没有 findings 时返回 verdict=pass。
